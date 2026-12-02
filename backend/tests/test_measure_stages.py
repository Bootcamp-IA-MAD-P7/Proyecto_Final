from __future__ import annotations

import importlib.util
import json
import sys
import wave
from pathlib import Path
from types import ModuleType, SimpleNamespace

import pytest

from app.contract import Analysis
from app.inference.speakers import assign_speakers
from app.inference.types import Phrase, Turn, Word

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "measure-stages.py"


@pytest.fixture
def measure(monkeypatch):
    # The worker runs in Linux; this script imports `resource`, absent on Windows hosts.
    resource = ModuleType("resource")
    resource.RUSAGE_SELF = 1
    resource.RUSAGE_CHILDREN = 2
    resource.getrusage = lambda who: SimpleNamespace(ru_maxrss=0)
    monkeypatch.setitem(sys.modules, "resource", resource)

    spec = importlib.util.spec_from_file_location("measure_stages", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def phrases() -> list[Phrase]:
    return [Phrase(words=[Word("Hola", 0, 500), Word("clase", 500, 1000)])]


def turns() -> list[Turn]:
    return [Turn(0, 1000, "speaker-1")]


def wav_file(path: Path) -> Path:
    with wave.open(str(path), "wb") as output:
        output.setnchannels(1)
        output.setsampwidth(2)
        output.setframerate(16000)
        output.writeframes(b"\0\0" * 16000)
    return path


def fake_analysis_request(url: str, payload: object) -> dict[str, object]:
    content = Analysis(general_summary="Resumen.", items=[]).model_dump_json()
    return {"choices": [{"message": {"content": content}}]}


def test_transcribing_and_diarizing_keep_their_output_for_the_analysis(
    measure, tmp_path: Path, monkeypatch
) -> None:
    import app.inference.diarization as diarization
    import app.inference.transcription as transcription

    class FakeTranscriber:
        def __init__(self, **kwargs) -> None:
            pass

        def load(self) -> None:
            pass

        def transcribe(self, wav: Path) -> list[Phrase]:
            return phrases()

        def close(self) -> None:
            pass

    class FakeDiarizer:
        def __init__(self, **kwargs) -> None:
            pass

        def load(self) -> None:
            pass

        def diarize(self, wav: Path, max_speakers: int) -> list[Turn]:
            return turns()

        def close(self) -> None:
            pass

    monkeypatch.setattr(transcription, "FasterWhisperTranscriber", FakeTranscriber)
    monkeypatch.setattr(diarization, "PyannoteDiarizer", FakeDiarizer)

    wav = wav_file(tmp_path / "audio.wav")
    measure.run_stage("transcribing", wav)
    measure.run_stage("diarizing", wav)

    assert json.loads((tmp_path / "audio.phrases.json").read_text(encoding="utf-8")) == [
        {
            "words": [
                {"text": "Hola", "start_ms": 0, "end_ms": 500},
                {"text": "clase", "start_ms": 500, "end_ms": 1000},
            ]
        }
    ]
    assert json.loads((tmp_path / "audio.turns.json").read_text(encoding="utf-8")) == [
        {"start_ms": 0, "end_ms": 1000, "speaker_id": "speaker-1"}
    ]


def test_analyzing_uses_the_saved_transcript_and_prints_only_numbers(
    measure, tmp_path: Path, monkeypatch, capsys
) -> None:
    import app.inference.llama_runtime as runtime
    import app.inference.pedagogical as pedagogical

    (tmp_path / "audio.phrases.json").write_text(
        json.dumps(
            [
                {
                    "words": [
                        {"text": word.text, "start_ms": word.start_ms, "end_ms": word.end_ms}
                        for word in phrase.words
                    ]
                }
                for phrase in phrases()
            ]
        ),
        encoding="utf-8",
    )
    (tmp_path / "audio.turns.json").write_text(
        json.dumps(
            [
                {"start_ms": turn.start_ms, "end_ms": turn.end_ms, "speaker_id": turn.speaker_id}
                for turn in turns()
            ]
        ),
        encoding="utf-8",
    )

    captured: dict[str, object] = {}

    class FakeAnalyzer:
        def __init__(self, *args, **kwargs) -> None:
            captured["kwargs"] = kwargs

        def load(self) -> None:
            pass

        def close(self) -> None:
            captured["closed"] = True

        def analyze(self, transcript) -> Analysis:
            captured["transcript"] = transcript
            for _ in range(2):
                captured["kwargs"]["request"]("http://local/v1/chat/completions", {})
            return Analysis(general_summary="Resumen.", items=[])

    monkeypatch.setattr(pedagogical, "PedagogicalAnalyzer", FakeAnalyzer)
    monkeypatch.setattr(runtime, "post_json", fake_analysis_request)

    measure.run_stage("analyzing", wav_file(tmp_path / "audio.wav"))

    lines = capsys.readouterr().out.strip().splitlines()
    assert len(lines) == 1
    report = json.loads(lines[0])
    assert report["stage"] == "analyzing"
    assert report["chunks"] == 2
    assert all(isinstance(report[key], (int, float)) for key in report if key != "stage")
    assert captured["transcript"] == assign_speakers(phrases(), turns())
    assert captured["closed"] is True
    kwargs = captured["kwargs"]
    assert {"context_tokens", "max_tokens", "gpu_layers", "request"} <= set(kwargs)


def test_analysis_peak_includes_the_llama_server_child(
    measure, tmp_path: Path, monkeypatch, capsys
) -> None:
    import app.inference.pedagogical as pedagogical

    (tmp_path / "audio.phrases.json").write_text("[]", encoding="utf-8")
    (tmp_path / "audio.turns.json").write_text("[]", encoding="utf-8")

    class FakeAnalyzer:
        def __init__(self, *args, **kwargs) -> None:
            pass

        def load(self) -> None:
            pass

        def close(self) -> None:
            pass

        def analyze(self, transcript) -> Analysis:
            return Analysis(general_summary="", items=[])

    def rusage(who: int) -> SimpleNamespace:
        mib = 100 if who == measure.resource.RUSAGE_SELF else 256
        return SimpleNamespace(ru_maxrss=1024 * mib)

    monkeypatch.setattr(pedagogical, "PedagogicalAnalyzer", FakeAnalyzer)
    monkeypatch.setattr(measure.resource, "getrusage", rusage)

    measure.run_stage("analyzing", wav_file(tmp_path / "audio.wav"))

    report = json.loads(capsys.readouterr().out.strip())
    assert report["peak_memory_mib"] == 256.0
    assert report["chunks"] == 0


def test_model_check_runs_before_measuring_and_remits_to_make_models(
    measure, tmp_path: Path, monkeypatch
) -> None:
    import app.inference.models as models

    calls: list[str] = []

    def missing(command: str) -> None:
        calls.append(command)
        raise SystemExit("models not downloaded: qwen")

    monkeypatch.setattr(models, "main", missing)
    monkeypatch.setattr(
        measure.subprocess, "run", lambda *args, **kwargs: pytest.fail("measured without models")
    )

    with pytest.raises(SystemExit, match="make models"):
        measure.main(tmp_path / "audio.ogg")

    assert calls == ["check"]


def test_wrong_pipeline_error_remits_to_the_configuration(
    measure, tmp_path: Path, monkeypatch
) -> None:
    import app.inference.models as models

    def wrong_pipeline(command: str) -> None:
        raise SystemExit("INFERENCE_PIPELINE is not 'models' in backend/.env")

    monkeypatch.setattr(models, "main", wrong_pipeline)

    with pytest.raises(SystemExit, match="INFERENCE_PIPELINE=models"):
        measure.main(tmp_path / "audio.ogg")


def test_temporary_directory_is_removed_when_a_stage_fails(
    measure, tmp_path: Path, monkeypatch
) -> None:
    import app.inference.models as models
    import app.inference.normalization as normalization

    monkeypatch.setattr(models, "main", lambda command: None)
    created: dict[str, Path] = {}

    class FakeNormalizer:
        def normalize(self, audio: Path, work_dir: Path) -> Path:
            created["dir"] = work_dir
            return wav_file(work_dir / "audio.wav")

    def failing_run(*args, **kwargs) -> None:
        raise RuntimeError("stage failed")

    monkeypatch.setattr(normalization, "FfmpegNormalizer", FakeNormalizer)
    monkeypatch.setattr(measure.subprocess, "run", failing_run)

    audio = tmp_path / "input.ogg"
    audio.write_bytes(b"fake")
    with pytest.raises(RuntimeError, match="stage failed"):
        measure.main(audio)

    assert not created["dir"].exists()
