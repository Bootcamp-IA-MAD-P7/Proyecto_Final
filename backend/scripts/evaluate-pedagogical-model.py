"""Evaluate a locally prepared GGUF model over CoTeach's synthetic pedagogical corpus.

The script never downloads a model, sends a request outside localhost, or writes evidence into the
repository. See docs/evaluation/kaggle-pedagogical-model-evaluation.md for a notebook procedure.
"""

from __future__ import annotations

import argparse
import hashlib
import platform
import subprocess
import sys
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.evaluation.llama_cpp import (
    LlamaCppCandidate,
    LlamaCppServer,
    LlamaCppSettings,
    ModelArtifact,
    nvidia_device_metadata,
    nvidia_memory_mib,
)
from app.evaluation.report import write_reports
from app.evaluation.runner import EvaluationRun, EvaluationRunner, Measurement, MetricSource


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _child_peak_memory_mib() -> float | None:
    try:
        import resource

        return resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss / 1024
    except ImportError:
        return None


def _runs_with_child_memory(
    runs: tuple[EvaluationRun, ...], memory_mib: float | None
) -> tuple[EvaluationRun, ...]:
    source = MetricSource.OBSERVED if memory_mib is not None else MetricSource.UNAVAILABLE
    return tuple(
        replace(run, peak_memory_mib=Measurement(value=memory_mib, source=source)) for run in runs
    )


def _llama_version(binary: Path) -> str:
    completed = subprocess.run(
        [str(binary), "--version"], capture_output=True, check=True, text=True, timeout=30
    )
    version = (completed.stdout or completed.stderr).strip()
    if not version:
        raise ValueError("llama.cpp did not report a version")
    return version


def parser() -> argparse.ArgumentParser:
    result = argparse.ArgumentParser(description=__doc__)
    result.add_argument("--llama-server", type=Path, required=True)
    result.add_argument("--model-path", type=Path, required=True)
    result.add_argument("--model-name", required=True)
    result.add_argument("--model-repository", required=True)
    result.add_argument("--model-revision", required=True)
    result.add_argument("--model-sha256", required=True)
    result.add_argument("--quantization", required=True)
    result.add_argument("--license", dest="license_name", required=True)
    result.add_argument("--output-dir", type=Path, required=True)
    result.add_argument("--context-tokens", type=int, default=4096)
    result.add_argument("--max-tokens", type=int, default=1024)
    result.add_argument("--seed", type=int, default=42)
    result.add_argument("--temperature", type=float, default=0.2)
    result.add_argument("--gpu-layers", type=int, default=0)
    result.add_argument("--context-overhead-tokens", type=int, default=512)
    result.add_argument(
        "--disable-thinking",
        action="store_true",
        help="start llama.cpp with --reasoning off (required for the Qwen3 comparison)",
    )
    result.add_argument("--repetitions", type=int, default=1)
    result.add_argument("--port", type=int, default=8080)
    return result


def main(arguments: list[str] | None = None) -> int:
    args = parser().parse_args(arguments)
    if args.repetitions < 1:
        raise ValueError("repetitions must be at least one")
    if not args.model_path.is_file() or not args.llama_server.is_file():
        raise ValueError("llama-server and model-path must be existing files")
    actual_sha256 = _sha256(args.model_path)
    if actual_sha256.lower() != args.model_sha256.lower():
        raise ValueError("model SHA-256 does not match --model-sha256")

    settings = LlamaCppSettings(
        context_tokens=args.context_tokens,
        max_tokens=args.max_tokens,
        seed=args.seed,
        temperature=args.temperature,
        gpu_layers=args.gpu_layers,
        context_overhead_tokens=args.context_overhead_tokens,
        disable_thinking=args.disable_thinking,
    )
    artifact = ModelArtifact(
        name=args.model_name,
        repository=args.model_repository,
        revision=args.model_revision,
        filename=args.model_path.name,
        sha256=actual_sha256,
        quantization=args.quantization,
        license_name=args.license_name,
    )
    llama_version = _llama_version(args.llama_server)
    with LlamaCppServer(args.llama_server, args.model_path, settings, port=args.port) as server:
        candidate = LlamaCppCandidate(server.endpoint, artifact, settings)
        runner = EvaluationRunner(
            memory_probe=lambda: None,
            gpu_memory_probe=nvidia_memory_mib,
        )
        runs = tuple(runner.run(candidate) for _ in range(args.repetitions))
        startup_seconds = server.startup_seconds
        gpu_metadata = nvidia_device_metadata()
    runs = _runs_with_child_memory(runs, _child_peak_memory_mib())
    write_reports(
        runs,
        args.output_dir,
        execution_metadata={
            "llama_cpp_version": llama_version,
            "startup_seconds": startup_seconds,
            "repetitions": args.repetitions,
            "server_port": args.port,
            "mode": "local_llama_server",
            "hardware": {
                "cpu": platform.processor() or "unavailable",
                "gpu": gpu_metadata,
                "gpu_memory_measurement": "nvidia-smi sample after each repetition",
                "cpu_memory_measurement": "resource.RUSAGE_CHILDREN after server exit",
            },
        },
        limitations=(
            "Only synthetic corpus inputs were used.",
            "Human pedagogical review is pending.",
            "GPU memory is unavailable when nvidia-smi cannot observe it.",
            "Cases marked context_exceeded were not truncated or retried with a shorter input.",
        ),
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
