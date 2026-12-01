import json
import logging
import os
import threading
from datetime import UTC, datetime, timedelta

import pytest

from app.contract import ClassMetadata, JobState, PublicationMode, PublicationStatus, Result
from app.jobs import AudioAsset, InMemoryJobStore, JobStore, PostgresJobStore
from app.logs import JsonFormatter
from app.maintenance import Maintenance
from app.storage import DiskAudioStorage
from tests.conftest import load_fixture

NOW = datetime(2026, 11, 27, 12, tzinfo=UTC)
EXPIRED = datetime(2026, 11, 26, 12, tzinfo=UTC)


def make_store(expires_at: datetime = EXPIRED, key: str = "audio-01"):
    store = InMemoryJobStore()
    metadata = ClassMetadata.model_validate(load_fixture("valid/class-metadata.json"))
    audio = AudioAsset(
        audio_id=key,
        storage_key=key,
        format="opus",
        size_bytes=1024,
        duration_seconds=60,
        sha256="a" * 64,
        received_at=datetime(2026, 11, 25, 12, tzinfo=UTC),
        expires_at=expires_at,
    )
    return store, store.create_class(metadata, "demo-teacher", audio=audio)


class FailingOnceStorage:
    """Fails the first physical deletion, as a busy disk could."""

    def __init__(self, inner: DiskAudioStorage) -> None:
        self.inner = inner
        self.fail = True

    def delete(self, key: str) -> None:
        if self.fail:
            self.fail = False
            raise OSError("disk busy")
        self.inner.delete(key)

    def list(self):
        return self.inner.list()


def test_runs_a_cycle_each_interval_until_stopped(caplog):
    maintenance = Maintenance()
    stop = threading.Event()
    original = maintenance.run_cycle

    def cycle():
        original()
        if maintenance.cycles == 3:
            stop.set()

    maintenance.run_cycle = cycle

    with caplog.at_level(logging.INFO, logger="app.maintenance"):
        thread = threading.Thread(target=maintenance.run, args=(stop, 0.01))
        thread.start()
        thread.join(timeout=5)

    assert not thread.is_alive()
    events = [record.message for record in caplog.records]
    assert events[0] == "maintenance ready"
    assert events.count("maintenance cycle completed") == 3
    assert events[-1] == "maintenance stopped"


def test_a_cycle_is_logged_as_a_json_line():
    record = logging.LogRecord("app.maintenance", logging.INFO, __file__, 1, "cycle", None, None)
    record.count = 2

    entry = json.loads(JsonFormatter("maintenance").format(record))

    assert entry["process"] == "maintenance"
    assert entry["event"] == "cycle"
    assert entry["count"] == 2


def test_expired_audio_is_purged_and_its_job_expires(tmp_path):
    storage = DiskAudioStorage(tmp_path / "audio")
    temporary = storage.write_temporary(iter([b"audio"]))
    storage.commit(temporary, "audio-01")
    store, stored = make_store()

    Maintenance(store, storage, clock=lambda: NOW).run_cycle()

    assert store.get_job(stored.job_id).state is JobState.EXPIRED
    assert not storage.path("audio-01").exists()
    assert store.get_audio(stored.class_id).deleted_at == NOW


def test_a_failed_deletion_is_retried_in_the_next_cycle(tmp_path, caplog):
    storage = FailingOnceStorage(DiskAudioStorage(tmp_path / "audio"))
    temporary = storage.inner.write_temporary(iter([b"audio"]))
    storage.inner.commit(temporary, "audio-01")
    store, stored = make_store()
    maintenance = Maintenance(store, storage, clock=lambda: NOW)

    with caplog.at_level(logging.WARNING, logger="app.maintenance"):
        maintenance.run_cycle()

    assert store.get_audio(stored.class_id).deleted_at is None
    assert storage.inner.path("audio-01").exists()
    assert [record.message for record in caplog.records] == ["audio deletion failed"]
    assert "audio-01" not in caplog.text

    maintenance.run_cycle()

    assert store.get_audio(stored.class_id).deleted_at == NOW
    assert not storage.inner.path("audio-01").exists()


def test_orphans_older_than_the_grace_are_removed(tmp_path):
    storage = DiskAudioStorage(tmp_path / "audio")
    old = storage.write_temporary(iter([b"old"]))
    fresh = storage.write_temporary(iter([b"fresh"]))
    old_file = storage.path(old)
    fresh_file = storage.path(fresh)
    os.utime(old_file, (NOW.timestamp() - 7200, NOW.timestamp() - 7200))
    os.utime(fresh_file, (NOW.timestamp(), NOW.timestamp()))
    store, _ = make_store(expires_at=datetime(2027, 1, 1, tzinfo=UTC))

    Maintenance(store, storage, clock=lambda: NOW).run_cycle()

    assert not old_file.exists()
    assert fresh_file.exists()


def test_a_finished_job_keeps_its_result_when_its_audio_is_purged(tmp_path):
    storage = DiskAudioStorage(tmp_path / "audio")
    temporary = storage.write_temporary(iter([b"audio"]))
    storage.commit(temporary, "audio-01")
    store, stored = make_store()
    job = store.claim_next()
    result = Result.model_validate(
        {**load_fixture("valid/result-draft.json"), "class_id": stored.class_id}
    )
    store.complete(job.job_id, result)

    Maintenance(store, storage, clock=lambda: NOW).run_cycle()

    assert store.get_job(job.job_id).state is JobState.READY_FOR_REVIEW
    assert store.get_result(stored.class_id) == result
    assert not storage.path("audio-01").exists()


def test_a_cycle_runs_before_the_first_wait():
    maintenance = Maintenance(clock=lambda: NOW)
    stop = threading.Event()
    stop.set()

    maintenance.run(stop, 60)

    assert maintenance.cycles == 1


# --- Automatic publication (result-publication) -----------------------------------------------

DUE = datetime(2026, 12, 11, 10, tzinfo=UTC)
"""Review deadline of the result-draft fixture."""


def finished_class(store):
    metadata = ClassMetadata.model_validate(load_fixture("valid/class-metadata.json"))
    stored = store.create_class(metadata, "demo-teacher")
    job = store.claim_next()
    store.complete(
        job.job_id,
        Result.model_validate(
            {**load_fixture("valid/result-draft.json"), "class_id": stored.class_id}
        ),
    )
    return stored


class RecordingStore(InMemoryJobStore):
    """Records the order of the maintenance calls."""

    def __init__(self) -> None:
        super().__init__()
        self.calls: list[str] = []

    def expire_jobs(self, now):
        self.calls.append("expire_jobs")
        return super().expire_jobs(now)

    def publish_due(self, now):
        self.calls.append("publish_due")
        return super().publish_due(now)

    def audios_to_purge(self, now):
        self.calls.append("audios_to_purge")
        return super().audios_to_purge(now)


def test_a_cycle_publishes_after_expiring_jobs_and_before_purging_audio(tmp_path):
    store = RecordingStore()

    Maintenance(store, DiskAudioStorage(tmp_path / "audio"), clock=lambda: DUE).run_cycle()

    assert store.calls == ["expire_jobs", "publish_due", "audios_to_purge"]


def test_a_cycle_leaves_a_result_unpublished_before_its_deadline():
    store = InMemoryJobStore()
    stored = finished_class(store)

    Maintenance(store, clock=lambda: DUE - timedelta(minutes=1)).run_cycle()

    assert store.get_result(stored.class_id).publication.status is PublicationStatus.UNPUBLISHED
    assert store.get_job(stored.job_id).state is JobState.READY_FOR_REVIEW


@pytest.fixture(params=["memory", "postgres"])
def any_store(request) -> JobStore:
    if request.param == "memory":
        return InMemoryJobStore()
    return PostgresJobStore(request.getfixturevalue("pg"))


def test_a_result_due_while_stopped_is_published_once_at_startup(any_store, caplog):
    store = any_store
    stored = finished_class(store)
    restarted_at = DUE + timedelta(days=2)
    stop = threading.Event()
    stop.set()

    with caplog.at_level(logging.INFO, logger="app.maintenance"):
        Maintenance(store, clock=lambda: restarted_at).run(stop, 60)

    published = store.get_result(stored.class_id)
    assert published.publication.mode is PublicationMode.AUTOMATIC
    assert (published.publication.result_version, published.publication.published_at) == (
        1,
        restarted_at,
    )
    assert store.get_job(stored.job_id).state is JobState.PUBLISHED
    records = [r for r in caplog.records if r.message == "results published automatically"]
    assert [record.count for record in records] == [1]

    # A second start, later, finds it published and publishes nothing.
    Maintenance(store, clock=lambda: restarted_at + timedelta(hours=1)).run(stop, 60)

    assert store.get_result(stored.class_id) == published


def test_publication_logs_count_without_contents_or_people(caplog):
    store = InMemoryJobStore()
    stored = finished_class(store)
    draft = load_fixture("valid/result-draft.json")
    metadata = load_fixture("valid/class-metadata.json")

    with caplog.at_level(logging.INFO, logger="app.maintenance"):
        Maintenance(store, clock=lambda: DUE).run_cycle()

    logged = "\n".join(JsonFormatter("maintenance").format(record) for record in caplog.records)
    assert "results published automatically" in logged
    assert stored.class_id not in logged
    assert draft["analysis"]["general_summary"] not in logged
    for segment in draft["transcript"]["segments"]:
        assert segment["text"] not in logged
    for participant in metadata["participants"]:
        assert participant["participant_id"] not in logged
        assert participant["display_name"] not in logged
