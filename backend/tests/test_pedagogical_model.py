from __future__ import annotations

from hashlib import sha256
from pathlib import Path

import pytest

from app.inference import pedagogical_model


def test_qwen_artifact_is_pinned_to_the_selected_revision_and_checksum():
    assert pedagogical_model.MODEL_ID == "Qwen/Qwen3-8B-GGUF"
    assert pedagogical_model.MODEL_REVISION == "7c41481f57cb95916b40956ab2f0b139b296d974"
    assert pedagogical_model.MODEL_FILENAME == "Qwen3-8B-Q4_K_M.gguf"
    assert pedagogical_model.MODEL_SHA256 == (
        "d98cdcbd03e17ce47681435b5150e34c1417f50b5c0019dd560e4882c5745785"
    )
    assert pedagogical_model.LLAMA_CPP_REVISION == "72874f559c598b8f89fbb24864868337cf5afb4c"


def test_ready_requires_the_exact_gguf_hash(tmp_path: Path, monkeypatch):
    artifact = tmp_path / pedagogical_model.MODEL_FILENAME
    artifact.write_bytes(b"prepared model")
    monkeypatch.setattr(pedagogical_model, "MODEL_SHA256", sha256(b"prepared model").hexdigest())

    assert pedagogical_model.qwen3_8b_ready(models_dir=tmp_path)

    artifact.write_bytes(b"corrupt model")

    assert not pedagogical_model.qwen3_8b_ready(models_dir=tmp_path)


def test_download_skips_an_existing_verified_gguf(tmp_path: Path, monkeypatch):
    artifact = tmp_path / pedagogical_model.MODEL_FILENAME
    artifact.write_bytes(b"prepared model")
    monkeypatch.setattr(pedagogical_model, "MODEL_SHA256", sha256(b"prepared model").hexdigest())

    pedagogical_model.download_qwen3_8b(
        models_dir=tmp_path,
        download=lambda **_: pytest.fail("a verified artifact must not download again"),
    )


def test_download_rejects_a_wrong_checksum(tmp_path: Path):
    def download(**kwargs):
        Path(kwargs["local_dir"]).mkdir(parents=True, exist_ok=True)
        path = Path(kwargs["local_dir"]) / kwargs["filename"]
        path.write_bytes(b"wrong bytes")
        return str(path)

    with pytest.raises(RuntimeError, match="checksum"):
        pedagogical_model.download_qwen3_8b(models_dir=tmp_path, download=download)
