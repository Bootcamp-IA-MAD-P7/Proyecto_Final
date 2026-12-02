"""Seconds per minute of audio and peak memory of each stage (task 6.4, RNF-04).

Usage, inside the worker image with the models prepared (root `make measure-stages AUDIO=...`):

    python scripts/measure-stages.py <audio> [--out <folder>]

Each stage runs in its own process, so its peak memory is its own: FFmpeg normalizes the file to
a private temporary WAV, faster-whisper and Community-1 process that WAV with the adapters of the
worker, and their output is kept only in that temporary directory for the pedagogical analysis.
Only numbers are printed, one JSON line per stage: never text, turns or names. The analysis also
prints its number of fragments and the peak of the llama-server child process.

Only with --out (a folder outside the repository, root `make measure-stages ... OUT=...`) the
result is kept for review in <folder>/<audio name>/: the transcript with its speakers, the
pedagogical analysis and the numbers of every stage. Without it nothing about the recording is kept.
"""

from __future__ import annotations

import contextlib
import json
import os
import resource
import subprocess
import sys
import tempfile
import time
import wave
from dataclasses import asdict
from pathlib import Path
from typing import Any


def _peak_mib(who: int) -> float:
    return resource.getrusage(who).ru_maxrss / 1024  # KiB on Linux


def _report(
    stage: str,
    seconds: float,
    minutes: float,
    peak: float,
    *,
    chunks: int | None = None,
    answers: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    report: dict[str, Any] = {
        "stage": stage,
        "audio_minutes": round(minutes, 2),
        "seconds": round(seconds, 1),
        "seconds_per_minute": round(seconds / minutes, 2),
        "peak_memory_mib": round(peak, 1),
    }
    if chunks is not None:
        report["chunks"] = chunks
    if answers is not None:
        report["answers"] = answers
    print(json.dumps(report), flush=True)
    return report


def _output_path(wav: Path, name: str) -> Path:
    """Keep every intermediate result next to the WAV, inside the private temporary directory."""
    return wav.with_name(f"{wav.stem}.{name}.json")


def _save_output(values: list[Any], path: Path) -> None:
    path.write_text(json.dumps([asdict(value) for value in values]), encoding="utf-8")


def _load_phrases(path: Path) -> list[Any]:
    from app.inference.types import Phrase, Word

    return [
        Phrase(words=[Word(**word) for word in item["words"]])
        for item in json.loads(path.read_text(encoding="utf-8"))
    ]


def _load_turns(path: Path) -> list[Any]:
    from app.inference.types import Turn

    return [Turn(**item) for item in json.loads(path.read_text(encoding="utf-8"))]


def run_stage(stage: str, wav: Path) -> None:
    """One stage in this process: load its model, process the WAV and release it."""
    from app.inference.diarization import PyannoteDiarizer
    from app.inference.llama_runtime import post_json
    from app.inference.pedagogical import PedagogicalAnalyzer
    from app.inference.pedagogical_model import model_path
    from app.inference.speakers import assign_speakers
    from app.inference.transcription import FasterWhisperTranscriber
    from app.settings import Settings

    settings = Settings.from_env()
    models_dir = Path(settings.models_dir)
    with wave.open(str(wav), "rb") as source:
        minutes = source.getnframes() / source.getframerate() / 60
    started = time.perf_counter()
    if stage == "transcribing":
        transcriber = FasterWhisperTranscriber(
            model=settings.asr_model,
            device=settings.asr_device,
            compute_type=settings.asr_compute_type,
            language=settings.asr_language,
            models_dir=models_dir,
        )
        transcriber.load()
        phrases = transcriber.transcribe(wav)
        transcriber.close()
        _save_output(phrases, _output_path(wav, "phrases"))
    elif stage == "diarizing":
        diarizer = PyannoteDiarizer(models_dir=models_dir)
        diarizer.load()
        turns = diarizer.diarize(wav, int(os.getenv("DIARIZATION_MAX_SPEAKERS", "2")))
        diarizer.close()
        _save_output(turns, _output_path(wav, "turns"))
    elif stage == "analyzing":
        transcript = assign_speakers(
            _load_phrases(_output_path(wav, "phrases")),
            _load_turns(_output_path(wav, "turns")),
        )
        chunks = 0
        # Numbers of every answer, never its text: seconds, why it stopped and its tokens.
        answers: list[dict[str, Any]] = []

        def counted_request(url: str, payload: object) -> object:
            nonlocal chunks
            if not url.endswith("/v1/chat/completions"):
                return post_json(url, payload, timeout=settings.analysis_request_timeout_seconds)
            chunks += 1
            asked = time.perf_counter()
            # Same wait for each llama.cpp answer as the worker: ANALYSIS_REQUEST_TIMEOUT_SECONDS.
            response = post_json(url, payload, timeout=settings.analysis_request_timeout_seconds)
            answers.append(_answer_numbers(response, time.perf_counter() - asked))
            return response

        analyzer = PedagogicalAnalyzer(
            Path(settings.analysis_llama_server_path),
            model_path(models_dir),
            context_tokens=settings.analysis_context_tokens,
            max_tokens=settings.analysis_max_tokens,
            context_overhead_tokens=settings.analysis_context_overhead_tokens,
            seed=settings.analysis_seed,
            temperature=settings.analysis_temperature,
            gpu_layers=settings.analysis_gpu_layers,
            request=counted_request,
        )
        try:
            analyzer.load()
            analysis = analyzer.analyze(transcript)
        except Exception as error:
            # A failed analysis still reports the numbers of the answers it got, never their text.
            failure = {
                "stage": stage,
                "failed": type(error).__name__,
                "causes": _causes(error),
                "answers": answers,
            }
            print(json.dumps(failure), flush=True)
            raise
        finally:
            analyzer.close()
        # Kept in the private temporary directory; main copies them only to an explicit --out.
        _output_path(wav, "transcript").write_text(transcript.model_dump_json(), encoding="utf-8")
        _output_path(wav, "analysis").write_text(analysis.model_dump_json(), encoding="utf-8")
        elapsed = time.perf_counter() - started
        # llama-server is a child process: its peak is added after the deterministic shutdown.
        peak = max(_peak_mib(resource.RUSAGE_SELF), _peak_mib(resource.RUSAGE_CHILDREN))
        _report(stage, elapsed, minutes, peak, chunks=chunks, answers=answers)
        return
    else:
        raise SystemExit(f"unknown stage: {stage}")
    _report(stage, time.perf_counter() - started, minutes, _peak_mib(resource.RUSAGE_SELF))


def _causes(error: BaseException) -> list[dict[str, Any]]:
    """Exception chain by type, and the type and location of validation errors: never values."""
    causes: list[dict[str, Any]] = []
    current: BaseException | None = error
    while current is not None and len(causes) < 5:
        cause: dict[str, Any] = {"type": type(current).__name__}
        errors = getattr(current, "errors", None)
        if callable(errors):
            with contextlib.suppress(TypeError):  # only pydantic errors() take these options
                cause["errors"] = [
                    {"type": item.get("type"), "loc": [str(part) for part in item.get("loc", ())]}
                    for item in errors(include_input=False, include_context=False)[:10]
                ]
        causes.append(cause)
        current = current.__cause__ or current.__context__
    return causes


def _answer_numbers(response: object, seconds: float) -> dict[str, Any]:
    """Seconds, finish reason and token counts of one llama.cpp answer, without its content."""
    numbers: dict[str, Any] = {"seconds": round(seconds, 1)}
    try:
        numbers["finish_reason"] = response["choices"][0].get("finish_reason")  # type: ignore[index]
    except (KeyError, IndexError, TypeError, AttributeError):
        numbers["finish_reason"] = None
    usage = response.get("usage") if isinstance(response, dict) else None
    if isinstance(usage, dict):
        for key in ("prompt_tokens", "completion_tokens"):
            if isinstance(usage.get(key), int):
                numbers[key] = usage[key]
    return numbers


KEPT = ("phrases", "turns", "transcript", "analysis")
"""Outputs copied to the review folder: raw stage outputs, transcript and analysis."""


def _keep_results(wav: Path, stages: list[dict[str, Any]], destination: Path) -> None:
    """Copy what has finished to the review folder: numbers and every output present."""
    destination.mkdir(parents=True, exist_ok=True)
    (destination / "stages.json").write_text(json.dumps(stages, indent=2), encoding="utf-8")
    for name in KEPT:
        source, kept = _output_path(wav, name), destination / f"{name}.json"
        if source.exists():
            kept.write_bytes(source.read_bytes())
        else:  # never leave the result of an earlier run next to these numbers
            kept.unlink(missing_ok=True)


def main(audio: Path, out: Path | None = None, *, reuse: bool = False) -> None:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    import app.inference.models as models

    try:
        models.main("check")
    except SystemExit as error:
        hint = (
            "run make models (README, Modelos de inferencia)"
            if "models not downloaded" in str(error)
            else "set INFERENCE_PIPELINE=models in backend/.env"
        )
        raise SystemExit(f"{error}; {hint}.") from error

    with tempfile.TemporaryDirectory() as temporary:
        from app.inference.normalization import FfmpegNormalizer

        started = time.perf_counter()
        wav = FfmpegNormalizer().normalize(audio, Path(temporary))
        elapsed = time.perf_counter() - started
        with wave.open(str(wav), "rb") as source:
            minutes = source.getnframes() / source.getframerate() / 60
        stages = [_report("normalizing", elapsed, minutes, _peak_mib(resource.RUSAGE_CHILDREN))]
        pending = ["transcribing", "diarizing", "analyzing"]
        if reuse and out is not None:
            # Analyze again what an earlier run kept, without transcribing and diarizing again.
            kept = out / audio.stem
            for name, stage in (("phrases", "transcribing"), ("turns", "diarizing")):
                if (kept / f"{name}.json").exists():
                    _output_path(wav, name).write_bytes((kept / f"{name}.json").read_bytes())
                    pending.remove(stage)
                    stages.append({"stage": stage, "reused": True})
        try:
            for stage in pending:
                try:
                    finished = subprocess.run(
                        [sys.executable, __file__, "--stage", stage, str(wav)],
                        check=True,
                        stdout=subprocess.PIPE,
                        text=True,
                    )
                except subprocess.CalledProcessError as error:
                    _record(error.stdout or "", stages)
                    raise
                _record(finished.stdout, stages)
        finally:
            if out is not None:
                _keep_results(wav, stages, out / audio.stem)


def _record(output: str, stages: list[dict[str, Any]]) -> None:
    """Show the numbers a stage printed and keep them, also when the stage failed."""
    print(output, end="", flush=True)
    stages.extend(json.loads(line) for line in output.splitlines() if line.startswith("{"))


if __name__ == "__main__":
    if len(sys.argv) == 4 and sys.argv[1] == "--stage":
        sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
        run_stage(sys.argv[2], Path(sys.argv[3]))
    elif len(sys.argv) == 2:
        main(Path(sys.argv[1]))
    elif len(sys.argv) in (4, 5) and sys.argv[2] == "--out" and sys.argv[4:] in ([], ["--reuse"]):
        main(Path(sys.argv[1]), Path(sys.argv[3]), reuse=sys.argv[4:] == ["--reuse"])
    else:
        raise SystemExit("usage: measure-stages.py <audio> [--out <folder> [--reuse]]")
