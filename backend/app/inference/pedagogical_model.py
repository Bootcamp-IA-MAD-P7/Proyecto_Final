"""Pinned local Qwen artifact used by the pedagogical-analysis adapter.

Preparing weights is intentionally separate from worker processing.  The worker only accepts the
exact GGUF already present in ``MODELS_DIR`` and never downloads it while handling a class.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from hashlib import sha256
from pathlib import Path

from app.inference.models import ModelSpec, register
from app.settings import Settings

MODEL_ID = "Qwen/Qwen3-8B-GGUF"
MODEL_REVISION = "7c41481f57cb95916b40956ab2f0b139b296d974"
MODEL_FILENAME = "Qwen3-8B-Q4_K_M.gguf"
MODEL_SHA256 = "d98cdcbd03e17ce47681435b5150e34c1417f50b5c0019dd560e4882c5745785"
MODEL_LICENSE = "Apache-2.0"
LLAMA_CPP_REVISION = "72874f559c598b8f89fbb24864868337cf5afb4c"
"""llama.cpp b9879, the revision evaluated in #74."""


def model_path(models_dir: Path | None = None) -> Path:
    settings = Settings.from_env()
    return Path(models_dir or settings.models_dir) / MODEL_FILENAME


def file_sha256(path: Path) -> str:
    digest = sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def qwen3_8b_ready(*, models_dir: Path | None = None) -> bool:
    artifact = model_path(models_dir)
    return artifact.is_file() and file_sha256(artifact) == MODEL_SHA256


def download_qwen3_8b(
    *,
    models_dir: Path | None = None,
    download: Callable[..., str] | None = None,
) -> None:
    """Prepare the fixed GGUF once and reject any unexpected bytes.

    This function is called only by ``make models``. The normal worker always runs offline.
    """
    target_dir = Path(models_dir or Settings.from_env().models_dir)
    if qwen3_8b_ready(models_dir=target_dir):
        return
    if download is None:
        from huggingface_hub import hf_hub_download

        download = hf_hub_download
    download(
        repo_id=MODEL_ID,
        filename=MODEL_FILENAME,
        revision=MODEL_REVISION,
        local_dir=str(target_dir),
    )
    if not qwen3_8b_ready(models_dir=target_dir):
        raise RuntimeError("Qwen3-8B GGUF checksum does not match the pinned artifact")


def measure_qwen3_8b() -> Mapping[str, str]:
    """Static provenance only; runtime resource measurement belongs to task 2.4."""
    return {
        "model": MODEL_ID,
        "revision": MODEL_REVISION,
        "filename": MODEL_FILENAME,
        "sha256": MODEL_SHA256,
        "quantization": "Q4_K_M",
        "license": MODEL_LICENSE,
        "llama_cpp_revision": LLAMA_CPP_REVISION,
    }


register(
    ModelSpec(
        name=MODEL_ID,
        revision=MODEL_REVISION,
        download=download_qwen3_8b,
        measure=measure_qwen3_8b,
        ready=qwen3_8b_ready,
    )
)
