"""Batch rehearsal (scripts/rehearse.py) against a simulated API and synthetic logs."""

from __future__ import annotations

import hashlib
import importlib.util
import json
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from app.auth.principal import Principal, Role
from app.auth.tokens import verify_token
from app.settings import Settings

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "rehearse.py"
START = datetime(2026, 12, 2, 22, 0, tzinfo=UTC)


@pytest.fixture(scope="module")
def rehearse():
    spec = importlib.util.spec_from_file_location("rehearse", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    # Dataclasses look their module up in sys.modules while the script runs.
    sys.modules["rehearse"] = module
    spec.loader.exec_module(module)
    yield module
    sys.modules.pop("rehearse", None)


class Clock:
    """Wall and monotonic clock moved only by sleep()."""

    def __init__(self) -> None:
        self.seconds = 0.0

    def now(self) -> datetime:
        return START + timedelta(seconds=self.seconds)

    def monotonic(self) -> float:
        return self.seconds

    def sleep(self, seconds: float) -> None:
        self.seconds += seconds


class FakeService:
    """The routes the rehearsal uses, with idempotency by key and tokens that expire."""

    def __init__(self, rehearse, clock: Clock, token_ttl: float = 3600) -> None:
        self.rehearse = rehearse
        self.clock = clock
        self.token_ttl = token_ttl
        self.tokens: dict[str, float] = {}
        self.classes: dict[str, dict] = {}
        self.jobs: dict[str, dict] = {}
        self.polls_to_finish: dict[str, int] = {}
        self.outcomes: dict[str, str] = {}
        self.uploads: list[dict] = []
        self.reject: dict[str, str] = {}

    def request(self, method, path, *, headers=None, body=None):
        headers = headers or {}
        if path == "/ready":
            return {"status": "ready"}
        if path == "/dev/token":
            token = f"token-{len(self.tokens) + 1}"
            self.tokens[token] = self.clock.monotonic() + self.token_ttl
            return {"access_token": token, "expires_in": self.token_ttl}
        token = headers.get("Authorization", "").removeprefix("Bearer ")
        if self.tokens.get(token, -1) <= self.clock.monotonic():
            raise self.rehearse.ApiError(401, "unauthorized")
        if method == "POST" and path == "/v1/classes":
            return self._submit(headers, b"".join(body))
        job = self.jobs[path.rsplit("/", 1)[1]]
        remaining = self.polls_to_finish.get(job["job_id"], 0)
        if remaining > 0:
            self.polls_to_finish[job["job_id"]] = remaining - 1
            job.update(state="transcribing", attempt=1)
        else:
            outcome = self.outcomes.get(job["job_id"], "ready_for_review")
            job.update(state=outcome, attempt=1)
            if outcome == "failed":
                job["error"] = {"code": "processing_failed", "message": "x", "retryable": False}
        return dict(job)

    def _submit(self, headers, payload: bytes):
        assert int(headers["Content-Length"]) == len(payload)
        key = headers["Idempotency-Key"]
        metadata = json.loads(payload.split(b"\r\n\r\n", 1)[1].split(b"\r\n", 1)[0])
        self.uploads.append({"metadata": metadata, "payload": payload})
        if key in self.reject:
            raise self.rehearse.ApiError(422, self.reject[key])
        if key not in self.classes:
            number = len(self.classes) + 1
            self.classes[key] = {"class_id": f"class-{number}", "job_id": f"job-{number}"}
            self.jobs[f"job-{number}"] = {
                "job_id": f"job-{number}",
                "class_id": f"class-{number}",
                "state": "queued",
                "stage": None,
                "attempt": 0,
                "error": None,
            }
        accepted = self.classes[key]
        return {**accepted, "state": self.jobs[accepted["job_id"]]["state"]}


def audio_folder(tmp_path: Path, *contents: bytes, voices: dict | None = None) -> Path:
    folder = tmp_path / "audio"
    folder.mkdir()
    for number, content in enumerate(contents, start=1):
        (folder / f"Clase de Ana {number}.mp3").write_bytes(content)
    if voices is not None:
        (folder / "voices.json").write_text(json.dumps(voices), encoding="utf-8")
    return folder


def run_batch(rehearse, service, folder, clock, timeout_seconds=3600, poll_seconds=30):
    api = rehearse.Api(service, monotonic=clock.monotonic)
    return rehearse.submit_batch(
        api,
        folder,
        probe=lambda path: 30.0,
        timeout_seconds=timeout_seconds,
        poll_seconds=poll_seconds,
        clock=clock.now,
        monotonic=clock.monotonic,
        sleep=clock.sleep,
    )


def test_sends_every_audio_and_waits_for_every_job(rehearse, tmp_path):
    clock = Clock()
    service = FakeService(rehearse, clock)
    service.polls_to_finish = {"job-1": 2, "job-2": 4}
    folder = audio_folder(tmp_path, b"one", b"two", voices={"Clase de Ana 2.mp3": 4})

    batch = run_batch(rehearse, service, folder, clock)

    assert batch.complete
    assert [run.state for run in batch.classes] == ["ready_for_review", "ready_for_review"]
    assert [run.voices for run in batch.classes] == [2, 4]
    second = service.uploads[1]["metadata"]
    assert second["participant_count"] == 4
    assert {p["role"] for p in second["participants"]} == {"teacher", "student"}
    for upload in service.uploads:
        assert b"Ana" not in upload["payload"]
        assert all("display_name" not in p for p in upload["metadata"]["participants"])


def test_a_failed_job_does_not_stop_the_batch(rehearse, tmp_path):
    clock = Clock()
    service = FakeService(rehearse, clock)
    service.outcomes = {"job-1": "failed"}
    service.reject = {hashlib.sha256(b"three").hexdigest(): "invalid_audio_duration"}
    folder = audio_folder(tmp_path, b"one", b"two", b"three")

    batch = run_batch(rehearse, service, folder, clock)

    assert batch.complete
    assert [(run.state, run.error_code) for run in batch.classes] == [
        ("failed", "processing_failed"),
        ("ready_for_review", None),
        ("rejected", "invalid_audio_duration"),
    ]


def test_the_timeout_keeps_the_last_state_and_reports_an_incomplete_batch(rehearse, tmp_path):
    clock = Clock()
    service = FakeService(rehearse, clock)
    service.polls_to_finish = {"job-2": 1000}
    folder = audio_folder(tmp_path, b"one", b"two")

    batch = run_batch(rehearse, service, folder, clock, timeout_seconds=600)

    assert not batch.complete
    assert [run.state for run in batch.classes] == ["ready_for_review", "transcribing"]
    assert clock.seconds >= 600


def test_sending_the_same_folder_again_does_not_duplicate_classes(rehearse, tmp_path):
    clock = Clock()
    service = FakeService(rehearse, clock)
    folder = audio_folder(tmp_path, b"one", b"two")

    first = run_batch(rehearse, service, folder, clock)
    second = run_batch(rehearse, service, folder, clock)

    assert len(service.classes) == 2
    assert [run.job_id for run in second.classes] == [run.job_id for run in first.classes]
    assert service.uploads[0]["metadata"] == service.uploads[2]["metadata"]


def test_a_batch_longer_than_a_token_renews_it(rehearse, tmp_path):
    clock = Clock()
    service = FakeService(rehearse, clock, token_ttl=600)
    service.polls_to_finish = {"job-1": 100}
    folder = audio_folder(tmp_path, b"one")

    batch = run_batch(rehearse, service, folder, clock, timeout_seconds=36000, poll_seconds=60)

    assert batch.complete
    assert batch.tokens_issued >= 10


def test_a_token_rejected_early_is_renewed_once(rehearse, tmp_path):
    clock = Clock()
    service = FakeService(rehearse, clock)
    folder = audio_folder(tmp_path, b"one")
    api = rehearse.Api(service, monotonic=clock.monotonic)
    api.ready()
    accepted = api.submit(folder / "Clase de Ana 1.mp3", rehearse.class_metadata("a" * 64, 2), "k")

    service.tokens.clear()  # the API restarted with another secret
    job = api.job(accepted["job_id"])

    assert job["state"] == "ready_for_review"
    assert api.tokens_issued == 2


def without_issuer(rehearse, clock):
    class NoIssuer(FakeService):
        def request(self, method, path, **kwargs):
            if path == "/dev/token":
                raise rehearse.ApiError(404, "resource_not_available")
            return super().request(method, path, **kwargs)

    return NoIssuer(rehearse, clock)


def test_without_the_test_issuer_or_a_secret_it_stops_with_a_hint(rehearse, tmp_path):
    clock = Clock()
    folder = audio_folder(tmp_path, b"one")

    with pytest.raises(SystemExit, match="AUTH_SECRET"):
        run_batch(rehearse, without_issuer(rehearse, clock), folder, clock)


def test_in_a_server_without_the_test_issuer_it_signs_the_token(rehearse, tmp_path, monkeypatch):
    monkeypatch.setenv("AUTH_SECRET", "rehearsal-secret-with-enough-length-0123")
    sign = rehearse._token_signer()
    clock = Clock()
    service = without_issuer(rehearse, clock)
    folder = audio_folder(tmp_path, b"one")
    signed: list[str] = []

    def signing(user):
        answer = sign(user)
        signed.append(answer["access_token"])
        service.tokens[answer["access_token"]] = clock.monotonic() + answer["expires_in"]
        return answer

    api = rehearse.Api(service, monotonic=clock.monotonic, sign=signing)
    api.submit(folder / "Clase de Ana 1.mp3", rehearse.class_metadata("a" * 64, 2), "k")

    principal = verify_token(Settings.from_env(), signed[0])
    assert principal == Principal("demo-teacher", Role.TEACHER)


# --- Report -----------------------------------------------------------------------------------


def worker_log(job_id: str, attempt: int, claimed: datetime, seconds: dict[str, float]) -> list:
    lines = [
        "Some library warning, not JSON",
        json.dumps(
            {
                "time": claimed.isoformat(),
                "event": "job claimed",
                "job_id": job_id,
                "attempt": attempt,
            }
        ),
    ]
    for stage, duration in seconds.items():
        lines.append(
            json.dumps(
                {
                    "time": claimed.isoformat(),
                    "event": "job stage finished",
                    "job_id": job_id,
                    "stage": stage,
                    "attempt": attempt,
                    "outcome": "succeeded",
                    "duration_seconds": duration,
                }
            )
        )
    return lines


def class_run(key: str, job_id: str | None, state: str, minutes: float = 30.0, **extra) -> dict:
    return {
        "key": key,
        "audio_minutes": minutes,
        "audio_mb": 14.5,
        "voices": 2,
        "class_id": job_id and job_id.replace("job", "class"),
        "job_id": job_id,
        "submitted_at": START.isoformat(),
        "state": state,
        "attempts": 1 if job_id else None,
        "error_code": None,
        **extra,
    }


def write_work(work: Path, classes: list[dict], log: list[str], *, figures: bool = True) -> Path:
    work.mkdir(parents=True, exist_ok=True)
    batch = {
        "started_at": START.isoformat(),
        "finished_at": (START + timedelta(hours=1)).isoformat(),
        "complete": True,
        "tokens_issued": 1,
        "classes": classes,
    }
    (work / "batch.json").write_text(json.dumps(batch), encoding="utf-8")
    (work / "worker.log").write_text("\n".join(log), encoding="utf-8")
    if figures:
        (work / "db-before").write_text("10485760\n", encoding="utf-8")
        (work / "db-after").write_text("12582912\n", encoding="utf-8")
        (work / "memory-worker").write_text(f"{6 * 1024**3}\n", encoding="utf-8")
    return work


STAGE_SECONDS = {"normalizing": 30, "transcribing": 360, "diarizing": 1260, "analyzing": 120}


def test_the_report_computes_the_figures_of_each_class_and_of_the_batch(rehearse, tmp_path):
    claimed = START + timedelta(minutes=5)
    work = write_work(
        tmp_path / "work",
        [class_run("a" * 64, "job-1", "ready_for_review"), class_run("b" * 64, "job-2", "failed")],
        worker_log("job-1", 1, claimed, STAGE_SECONDS),
    )

    report = rehearse.write_report(work, tmp_path)

    first, second = report["classes"]
    assert first["class"] == 1 and first["queue_wait_seconds"] == 300
    assert first["stages"] == STAGE_SECONDS
    assert second["stages"] == dict.fromkeys(rehearse.STAGES)
    batch = report["batches"][0]
    assert batch["compute_seconds_per_audio_minute"] == {
        "normalizing": 1.0,
        "transcribing": 12.0,
        "diarizing": 42.0,
        "analyzing": 4.0,
        "total": 59.0,
    }
    assert batch["audio_minutes_per_hour"] == 30.0
    assert batch["db_growth_mib"] == 2.0
    assert batch["memory_peak_mib"]["worker"] == 6144.0
    assert report["totals"]["states"] == {"failed": 1, "ready_for_review": 1}


def test_a_figure_that_cannot_be_read_is_not_available(rehearse, tmp_path):
    work = write_work(
        tmp_path / "work", [class_run("a" * 64, "job-1", "failed")], [], figures=False
    )

    report = rehearse.write_report(work, tmp_path)

    batch = report["batches"][0]
    assert batch["memory_peak_mib"]["worker"] is None
    assert batch["db_growth_mib"] is None
    assert batch["compute_seconds_per_audio_minute"]["total"] is None
    markdown = (tmp_path / "report.md").read_text(encoding="utf-8")
    assert "n/d" in markdown


def test_the_report_has_no_file_names_or_text(rehearse, tmp_path):
    work = write_work(
        tmp_path / "work",
        [class_run("a" * 64, "job-1", "ready_for_review")],
        worker_log("job-1", 1, START, STAGE_SECONDS),
    )

    rehearse.write_report(work, tmp_path)

    for name in ("report.json", "report.md"):
        content = (tmp_path / name).read_text(encoding="utf-8")
        assert "Ana" not in content and ".mp3" not in content


def test_batches_accumulate_in_one_report(rehearse, tmp_path):
    out = tmp_path / "out"
    out.mkdir()
    first = write_work(
        tmp_path / "work-1",
        [
            class_run("a" * 64, "job-1", "ready_for_review"),
            class_run("b" * 64, "job-2", "transcribing"),
        ],
        worker_log("job-1", 1, START, STAGE_SECONDS),
    )
    rehearse.write_report(first, out)
    # Night two: the unfinished class is sent again with a new one; the first one is not.
    second = write_work(
        tmp_path / "work-2",
        [
            class_run("b" * 64, "job-2", "ready_for_review"),
            class_run("c" * 64, "job-3", "ready_for_review", minutes=60),
        ],
        worker_log("job-2", 1, START, STAGE_SECONDS)
        + worker_log("job-3", 1, START, {k: v * 2 for k, v in STAGE_SECONDS.items()}),
    )

    report = rehearse.write_report(second, out)

    assert [r["class"] for r in report["classes"]] == [1, 2, 3]
    assert [r["batch"] for r in report["classes"]] == [1, 1, 2]
    assert report["classes"][1]["state"] == "ready_for_review"
    assert [b["classes"] for b in report["batches"]] == [[1, 2], [2, 3]]
    totals = report["totals"]
    assert totals["batches"] == 2
    assert totals["states"] == {"ready_for_review": 3}
    assert totals["processed_audio_minutes"] == 120
    assert totals["compute_seconds_per_audio_minute"]["total"] == 59.0
    assert totals["db_growth_mib"] == 4.0
    assert totals["duration_seconds"] == 7200
    markdown = (out / "report.md").read_text(encoding="utf-8")
    assert "| 3 | 2 | 60 |" in markdown


def test_a_class_measured_earlier_keeps_its_figures_when_sent_again(rehearse, tmp_path):
    out = tmp_path / "out"
    out.mkdir()
    done = class_run("a" * 64, "job-1", "ready_for_review")
    rehearse.write_report(
        write_work(tmp_path / "w1", [done], worker_log("job-1", 1, START, STAGE_SECONDS)), out
    )

    report = rehearse.write_report(write_work(tmp_path / "w2", [done], []), out)

    assert len(report["classes"]) == 1
    assert report["classes"][0]["stages"] == STAGE_SECONDS
    assert report["classes"][0]["queue_wait_seconds"] == 0


def test_files_without_an_audio_extension_are_skipped(rehearse, tmp_path):
    folder = audio_folder(tmp_path, b"one")
    (folder / "Thumbs.db").write_bytes(b"x")
    (folder / "desktop.ini").write_bytes(b"x")

    assert [path.name for path in rehearse.audio_files(folder)] == ["Clase de Ana 1.mp3"]


def test_a_transient_api_error_while_waiting_does_not_end_the_batch(rehearse, tmp_path):
    class Flaky(FakeService):
        failures = 3

        def request(self, method, path, **kwargs):
            if path.startswith("/v1/jobs/") and self.failures:
                self.failures -= 1
                if self.failures % 2:
                    raise ConnectionRefusedError
                raise rehearse.ApiError(503, "service_unavailable")
            return super().request(method, path, **kwargs)

    clock = Clock()
    folder = audio_folder(tmp_path, b"one")

    batch = run_batch(rehearse, Flaky(rehearse, clock), folder, clock)

    assert batch.complete
    assert batch.finished_at is not None


def test_the_whole_flow_writes_no_file_name(rehearse, tmp_path):
    clock = Clock()
    service = FakeService(rehearse, clock)
    folder = audio_folder(tmp_path, b"one", b"two", voices={"Clase de Ana 2.mp3": 3})
    work = tmp_path / "work"
    work.mkdir()
    api = rehearse.Api(service, monotonic=clock.monotonic)
    batch = rehearse.submit_batch(
        api,
        folder,
        probe=lambda path: 30.0,
        timeout_seconds=600,
        poll_seconds=30,
        clock=clock.now,
        monotonic=clock.monotonic,
        sleep=clock.sleep,
        save=rehearse._save_to(work / "batch.json"),
    )
    out = tmp_path / "out"
    out.mkdir()

    rehearse.write_report(work, out)

    assert batch.complete
    for path in [work / "batch.json", out / "report.json", out / "report.md"]:
        content = path.read_text(encoding="utf-8")
        assert "Ana" not in content and ".mp3" not in content
    for record in json.loads((out / "report.json").read_text(encoding="utf-8"))["classes"]:
        assert len(record["key"]) == 16


def test_processed_classes_without_timings_give_no_rate_per_hour(rehearse, tmp_path):
    work = write_work(tmp_path / "work", [class_run("a" * 64, "job-1", "ready_for_review")], [])

    report = rehearse.write_report(work, tmp_path)

    assert report["batches"][0]["audio_minutes_per_hour"] is None
    assert report["totals"]["audio_minutes_per_hour"] is None


def test_a_class_refused_when_sent_again_keeps_its_state(rehearse, tmp_path):
    out = tmp_path / "out"
    out.mkdir()
    rehearse.write_report(
        write_work(
            tmp_path / "w1",
            [class_run("a" * 64, "job-1", "transcribing")],
            [],
        ),
        out,
    )
    refused = class_run("a" * 64, None, "rejected", error_code="idempotency_conflict")

    report = rehearse.write_report(write_work(tmp_path / "w2", [refused], []), out)

    assert report["classes"][0]["state"] == "transcribing"
    assert report["classes"][0]["job_id"] == "job-1"


def test_the_report_is_complete_once_a_later_batch_finishes_what_timed_out(rehearse, tmp_path):
    out = tmp_path / "out"
    out.mkdir()
    pending = class_run("a" * 64, "job-1", "transcribing")
    first = write_work(tmp_path / "w1", [pending], [])
    batch = json.loads((first / "batch.json").read_text(encoding="utf-8"))
    batch["complete"] = False
    (first / "batch.json").write_text(json.dumps(batch), encoding="utf-8")
    assert not rehearse.write_report(first, out)["totals"]["complete"]

    done = class_run("a" * 64, "job-1", "ready_for_review")
    report = rehearse.write_report(
        write_work(tmp_path / "w2", [done], worker_log("job-1", 1, START, STAGE_SECONDS)), out
    )

    assert report["totals"]["complete"]
