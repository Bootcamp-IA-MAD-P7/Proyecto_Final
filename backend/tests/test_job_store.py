"""Behaviour shared by every JobStore: in memory and on PostgreSQL (ADR-0002)."""

from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest

from app.auth.principal import Principal, Role
from app.contract import (
    Analysis,
    ClassMetadata,
    JobError,
    JobErrorCode,
    JobStage,
    JobState,
    ParticipantRole,
    PublicationMode,
    PublicationStatus,
    Result,
    ReviewChanges,
    ReviewStatus,
    SpeakerAssignment,
    Transcript,
)
from app.jobs import (
    AudioAsset,
    Idempotency,
    IdempotencyKeyTakenError,
    InMemoryJobStore,
    InvalidJobTransitionError,
    InvalidReviewChangesError,
    JobNotFoundError,
    JobStore,
    PostgresJobStore,
    ResultAlreadyPublishedError,
    ResultNotReadyError,
    ResultVersionConflictError,
    Submission,
)
from tests.conftest import load_fixture


@pytest.fixture(params=["memory", "postgres"])
def store(request) -> JobStore:
    counter = iter(range(1, 1000))

    def new_id(prefix: str) -> str:
        return f"{prefix}-{next(counter):02d}"

    if request.param == "memory":
        return InMemoryJobStore(new_id=new_id)
    return PostgresJobStore(request.getfixturevalue("pg"), new_id=new_id)


@pytest.fixture
def metadata() -> ClassMetadata:
    return ClassMetadata.model_validate(load_fixture("valid/class-metadata.json"))


def result_for(class_id: str) -> Result:
    payload = load_fixture("valid/result-draft.json")
    return Result.model_validate({**payload, "class_id": class_id})


def error() -> JobError:
    return JobError(code=JobErrorCode.PROCESSING_FAILED, message="Fallo simulado", retryable=False)


def test_implements_the_interface(store):
    assert isinstance(store, JobStore)


def test_create_class_queues_its_job(store, metadata):
    stored = store.create_class(metadata, submitted_by="demo-teacher")

    assert store.get_class(stored.class_id) == stored
    assert stored.metadata == metadata
    assert stored.submitted_by == "demo-teacher"
    job = store.get_job(stored.job_id)
    assert job.class_id == stored.class_id
    assert (job.state, job.stage, job.attempt, job.error) == (JobState.QUEUED, None, 0, None)
    assert store.get_result(stored.class_id) is None


def test_unknown_ids_return_none(store):
    assert store.get_class("class-99") is None
    assert store.get_job("job-99") is None
    assert store.get_result("class-99") is None


def test_claim_next_takes_the_oldest_job_into_the_first_stage(store, metadata):
    first = store.create_class(metadata, "demo-teacher")
    second = store.create_class(metadata, "demo-teacher")

    claimed = store.claim_next()

    assert claimed.job_id == first.job_id
    assert (claimed.state, claimed.stage, claimed.attempt) == (
        JobState.NORMALIZING,
        JobStage.NORMALIZING,
        1,
    )
    assert store.claim_next().job_id == second.job_id
    assert store.claim_next() is None


def test_advance_moves_through_the_stages(store, metadata):
    job_id = store.create_class(metadata, "demo-teacher").job_id
    store.claim_next()

    assert store.advance(job_id, JobStage.NORMALIZING).stage is JobStage.NORMALIZING
    for stage in (JobStage.TRANSCRIBING, JobStage.DIARIZING, JobStage.ANALYZING):
        job = store.advance(job_id, stage)
        assert (job.state, job.stage) == (JobState(stage.value), stage)
    assert store.get_job(job_id).state is JobState.ANALYZING


def test_advance_cannot_go_back(store, metadata):
    job_id = store.create_class(metadata, "demo-teacher").job_id
    store.claim_next()
    store.advance(job_id, JobStage.DIARIZING)

    with pytest.raises(InvalidJobTransitionError):
        store.advance(job_id, JobStage.TRANSCRIBING)


def test_complete_saves_the_result_and_waits_for_review(store, metadata):
    stored = store.create_class(metadata, "demo-teacher")
    store.claim_next()
    store.advance(stored.job_id, JobStage.ANALYZING)
    result = result_for(stored.class_id)

    job = store.complete(stored.job_id, result)

    assert (job.state, job.stage, job.error) == (JobState.READY_FOR_REVIEW, None, None)
    assert store.get_result(stored.class_id) == result


def test_complete_rejects_a_result_of_another_class(store, metadata):
    stored = store.create_class(metadata, "demo-teacher")
    store.claim_next()

    with pytest.raises(InvalidJobTransitionError):
        store.complete(stored.job_id, result_for("class-other"))
    assert store.get_result(stored.class_id) is None


def test_fail_keeps_the_stage_and_leaves_no_result(store, metadata):
    stored = store.create_class(metadata, "demo-teacher")
    store.claim_next()
    store.advance(stored.job_id, JobStage.TRANSCRIBING)

    job = store.fail(stored.job_id, error())

    assert (job.state, job.stage, job.error) == (JobState.FAILED, JobStage.TRANSCRIBING, error())
    assert store.get_result(stored.class_id) is None


@pytest.mark.parametrize("operation", ["advance", "complete", "fail"])
def test_operations_need_a_job_in_progress(store, metadata, operation):
    stored = store.create_class(metadata, "demo-teacher")
    arguments = {
        "advance": (JobStage.TRANSCRIBING,),
        "complete": (result_for(stored.class_id),),
        "fail": (error(),),
    }[operation]

    with pytest.raises(InvalidJobTransitionError):
        getattr(store, operation)(stored.job_id, *arguments)
    with pytest.raises(JobNotFoundError):
        getattr(store, operation)("job-99", *arguments)


def test_finished_jobs_cannot_change(store, metadata):
    stored = store.create_class(metadata, "demo-teacher")
    store.claim_next()
    store.complete(stored.job_id, result_for(stored.class_id))

    with pytest.raises(InvalidJobTransitionError):
        store.fail(stored.job_id, error())


def test_requeue_in_progress_returns_unfinished_jobs_to_the_queue(store, metadata):
    in_progress = store.create_class(metadata, "demo-teacher")
    finished = store.create_class(metadata, "demo-teacher")
    queued = store.create_class(metadata, "demo-teacher")
    store.claim_next()
    store.claim_next()
    store.advance(in_progress.job_id, JobStage.DIARIZING)
    store.complete(finished.job_id, result_for(finished.class_id))

    assert store.requeue_in_progress() == 1

    job = store.get_job(in_progress.job_id)
    assert (job.state, job.stage, job.attempt) == (JobState.QUEUED, None, 1)
    assert store.get_job(finished.job_id).state is JobState.READY_FOR_REVIEW
    assert store.claim_next().job_id == queued.job_id
    reclaimed = store.claim_next()
    assert (reclaimed.job_id, reclaimed.attempt) == (in_progress.job_id, 2)
    assert store.requeue_in_progress() == 2


# --- Audio and idempotency (add-class-reception) ---------------------------------------------


def audio_asset(audio_id: str = "audio-01") -> AudioAsset:
    received_at = datetime(2026, 11, 25, 12, 0, tzinfo=UTC)
    return AudioAsset(
        audio_id=audio_id,
        storage_key=audio_id,
        format="opus",
        size_bytes=123456,
        duration_seconds=1800.5,
        sha256="a" * 64,
        received_at=received_at,
        expires_at=received_at + timedelta(days=14),
    )


def test_create_class_saves_its_audio(store, metadata):
    stored = store.create_class(metadata, "demo-teacher", audio=audio_asset())

    assert store.get_audio(stored.class_id) == audio_asset()


def test_class_without_audio_has_none(store, metadata):
    stored = store.create_class(metadata, "demo-teacher")

    assert store.get_audio(stored.class_id) is None


def test_submission_is_found_by_its_submitter_and_key(store, metadata):
    stored = store.create_class(
        metadata, "demo-teacher", audio=audio_asset(), idempotency=Idempotency("key-1", "f" * 64)
    )

    found = store.find_submission("demo-teacher", "key-1")

    assert found == Submission(stored.class_id, stored.job_id, "f" * 64)
    assert store.find_submission("other-teacher", "key-1") is None
    assert store.find_submission("demo-teacher", "key-2") is None


def test_a_taken_key_creates_nothing(store, metadata):
    first = store.create_class(metadata, "demo-teacher", idempotency=Idempotency("key-1", "1"))

    with pytest.raises(IdempotencyKeyTakenError):
        store.create_class(
            metadata,
            "demo-teacher",
            audio=audio_asset("audio-02"),
            idempotency=Idempotency("key-1", "2"),
        )

    assert store.claim_next().job_id == first.job_id
    assert store.claim_next() is None


def test_the_same_key_of_another_submitter_is_a_new_class(store, metadata):
    first = store.create_class(metadata, "demo-teacher", idempotency=Idempotency("key-1", "1"))
    second = store.create_class(metadata, "coteach-service", idempotency=Idempotency("key-1", "1"))

    assert first.class_id != second.class_id


def test_classes_without_a_key_never_collide(store, metadata):
    first = store.create_class(metadata, "demo-teacher")
    second = store.create_class(metadata, "demo-teacher")

    assert first.class_id != second.class_id


# --- Caducidad y purga (audio-retention) -----------------------------------------------------


NOW = datetime(2026, 11, 27, 12, tzinfo=UTC)


def expired_audio(audio_id: str = "audio-expired") -> AudioAsset:
    return replace(audio_asset(audio_id), expires_at=datetime(2026, 11, 26, 12, tzinfo=UTC))


def test_expiration_marks_unfinished_jobs_with_expired_audio(store, metadata):
    old = store.create_class(metadata, "demo-teacher", audio=expired_audio("audio-old"))
    recent = store.create_class(metadata, "coteach-service", audio=audio_asset("audio-recent"))
    assert store.claim_next().job_id == old.job_id

    assert store.expire_jobs(NOW) == 1
    assert store.get_job(old.job_id).state is JobState.EXPIRED
    assert store.get_job(old.job_id).error is None
    assert store.get_job(recent.job_id).state is JobState.QUEUED
    assert store.claim_next().job_id == recent.job_id


def test_an_expired_job_is_not_claimed(store, metadata):
    stored = store.create_class(metadata, "demo-teacher", audio=expired_audio())
    store.expire_jobs(NOW)

    assert store.claim_next() is None
    assert store.get_job(stored.job_id).state is JobState.EXPIRED


def test_complete_and_advance_reject_an_expired_job(store, metadata):
    stored = store.create_class(metadata, "demo-teacher", audio=audio_asset("audio-recent"))
    job = store.claim_next()
    store.expire_jobs(datetime(2027, 1, 1, tzinfo=UTC))

    with pytest.raises(InvalidJobTransitionError):
        store.advance(job.job_id, JobStage.TRANSCRIBING)
    with pytest.raises(InvalidJobTransitionError):
        store.complete(job.job_id, result_for(stored.class_id))

    assert store.get_result(stored.class_id) is None


def test_audios_to_purge_are_listed_and_marked(store, metadata):
    stored = store.create_class(metadata, "demo-teacher", audio=expired_audio())
    assert store.audios_to_purge(NOW) == [expired_audio()]
    assert store.stored_audio_keys() == {"audio-expired"}

    store.mark_audio_purged(expired_audio().audio_id, NOW)

    assert store.audios_to_purge(NOW) == []
    assert store.get_audio(stored.class_id).deleted_at == NOW
    assert store.stored_audio_keys() == {"audio-expired"}


def test_a_finished_job_keeps_its_result_when_its_audio_expires(store, metadata):
    stored = store.create_class(metadata, "demo-teacher", audio=expired_audio())
    job = store.claim_next()
    result = result_for(stored.class_id)
    store.complete(job.job_id, result)

    assert store.expire_jobs(NOW) == 0
    assert store.get_job(job.job_id).state is JobState.READY_FOR_REVIEW
    assert store.get_result(stored.class_id) == result
    assert store.audios_to_purge(NOW) == [expired_audio()]


# --- Retries (add-diarized-transcription) -----------------------------------------------------


def transient() -> JobError:
    return JobError(
        code=JobErrorCode.PROCESSING_UNAVAILABLE, message="Modelo no disponible", retryable=True
    )


def test_retry_later_waits_with_its_stage_and_error(store, metadata):
    stored = store.create_class(metadata, "demo-teacher")
    store.claim_next(NOW)
    store.advance(stored.job_id, JobStage.TRANSCRIBING)

    job = store.retry_later(stored.job_id, transient(), NOW + timedelta(minutes=1))

    assert (job.state, job.stage, job.attempt, job.error) == (
        JobState.RETRY_WAIT,
        JobStage.TRANSCRIBING,
        1,
        transient(),
    )
    assert store.get_job(stored.job_id) == job
    assert store.get_result(stored.class_id) is None


def test_a_job_waiting_for_a_retry_is_claimed_once_due(store, metadata):
    stored = store.create_class(metadata, "demo-teacher")
    store.claim_next(NOW)
    store.retry_later(stored.job_id, transient(), NOW + timedelta(minutes=1))

    assert store.claim_next(NOW + timedelta(seconds=59)) is None
    claimed = store.claim_next(NOW + timedelta(minutes=1))

    assert (claimed.job_id, claimed.state, claimed.stage, claimed.attempt, claimed.error) == (
        stored.job_id,
        JobState.NORMALIZING,
        JobStage.NORMALIZING,
        2,
        None,
    )
    assert store.claim_next(NOW + timedelta(hours=1)) is None


def test_a_due_retry_keeps_its_place_in_the_queue(store, metadata):
    retried = store.create_class(metadata, "demo-teacher")
    store.claim_next(NOW)
    later = store.create_class(metadata, "demo-teacher")
    store.retry_later(retried.job_id, transient(), NOW + timedelta(minutes=1))

    assert store.claim_next(NOW).job_id == later.job_id  # the retry is not due yet
    store.fail(later.job_id, error())
    newest = store.create_class(metadata, "demo-teacher")

    assert store.claim_next(NOW + timedelta(minutes=1)).job_id == retried.job_id
    assert store.claim_next(NOW + timedelta(minutes=1)).job_id == newest.job_id


def test_retry_later_needs_a_job_in_progress(store, metadata):
    stored = store.create_class(metadata, "demo-teacher")

    with pytest.raises(InvalidJobTransitionError):
        store.retry_later(stored.job_id, transient(), NOW)
    with pytest.raises(JobNotFoundError):
        store.retry_later("job-99", transient(), NOW)


def test_requeue_fails_the_jobs_that_used_every_attempt(store, metadata):
    exhausted = store.create_class(metadata, "demo-teacher")
    with_attempts = store.create_class(metadata, "demo-teacher")
    waiting = store.create_class(metadata, "demo-teacher")
    store.claim_next(NOW)
    store.retry_later(exhausted.job_id, transient(), NOW)
    store.claim_next(NOW)  # exhausted, attempt 2
    store.claim_next(NOW)  # with_attempts, attempt 1
    store.claim_next(NOW)  # waiting, attempt 1
    store.retry_later(waiting.job_id, transient(), NOW + timedelta(hours=1))

    assert store.requeue_in_progress(max_attempts=2) == 1

    failed = store.get_job(exhausted.job_id)
    assert (failed.state, failed.attempt) == (JobState.FAILED, 2)
    assert failed.error.code is JobErrorCode.PROCESSING_FAILED
    assert failed.error.retryable is False
    assert store.get_job(with_attempts.job_id).state is JobState.QUEUED
    assert store.get_job(waiting.job_id).state is JobState.RETRY_WAIT


def test_a_job_waiting_for_a_retry_expires_with_its_audio(store, metadata):
    stored = store.create_class(metadata, "demo-teacher", audio=expired_audio())
    store.claim_next(NOW)
    store.retry_later(stored.job_id, transient(), NOW + timedelta(minutes=1))

    assert store.expire_jobs(NOW) == 1

    expired = store.get_job(stored.job_id)
    assert (expired.state, expired.stage, expired.error) == (JobState.EXPIRED, None, None)
    assert store.claim_next(NOW + timedelta(hours=1)) is None


# --- Versioned review and approval (add-review-and-publication) -------------------------------

AT = datetime(2026, 12, 10, 12, 0, tzinfo=UTC)


def finished(store, metadata) -> Result:
    stored = store.create_class(metadata, "demo-teacher")
    job = store.claim_next()
    result = result_for(stored.class_id)
    store.complete(job.job_id, result)
    return result


def analysis_changes(summary: str = "Resumen corregido") -> ReviewChanges:
    return ReviewChanges(analysis=Analysis(general_summary=summary, items=[]))


def transcript(*segments: tuple[int, int, str], speakers: int = 1) -> Transcript:
    return Transcript.model_validate(
        {
            "speakers": [
                {"speaker_id": f"speaker-{n:02d}", "participant_id": None}
                for n in range(1, speakers + 1)
            ],
            "segments": [
                {
                    "segment_id": f"segment-{n:02d}",
                    "start_ms": start,
                    "end_ms": end,
                    "speaker_id": speaker,
                    "text": "Texto",
                }
                for n, (start, end, speaker) in enumerate(segments, start=1)
            ],
        }
    )


def test_an_unreviewed_result_is_version_1_pending(store, metadata):
    draft = finished(store, metadata)

    result = store.get_result(draft.class_id)

    assert result == draft
    assert (result.result_version, result.review.status) == (1, ReviewStatus.PENDING)
    assert result.publication.status is PublicationStatus.UNPUBLISHED


def test_a_correction_replaces_a_section_into_the_next_version(store, metadata):
    draft = finished(store, metadata)

    reviewed = store.review(draft.class_id, 1, analysis_changes(), "demo-teacher", AT)

    assert reviewed.result_version == 2
    assert reviewed.analysis.general_summary == "Resumen corregido"
    assert reviewed.transcript == draft.transcript
    assert reviewed.review.status is ReviewStatus.IN_REVIEW
    assert reviewed.review.review_due_at == draft.review.review_due_at
    assert reviewed.publication.status is PublicationStatus.UNPUBLISHED
    assert store.get_result(draft.class_id) == reviewed


def test_a_stale_correction_keeps_the_saved_version(store, metadata):
    draft = finished(store, metadata)
    first = store.review(draft.class_id, 1, analysis_changes("Primera"), "demo-teacher", AT)

    with pytest.raises(ResultVersionConflictError):
        store.review(draft.class_id, 1, analysis_changes("Segunda"), "other-teacher", AT)

    assert store.get_result(draft.class_id) == first


@pytest.mark.parametrize(
    "changes",
    [
        pytest.param(
            ReviewChanges(transcript=transcript((0, 1000, "speaker-01"), speakers=3)),
            id="more-speakers-than-participants",
        ),
        pytest.param(
            ReviewChanges(
                transcript=transcript(
                    (2000, 3000, "speaker-01"), (0, 1000, "speaker-02"), speakers=2
                )
            ),
            id="unordered-segments",
        ),
        pytest.param(
            ReviewChanges(
                transcript=transcript(
                    (0, 2000, "speaker-01"), (1500, 3000, "speaker-02"), speakers=2
                )
            ),
            id="overlapping-segments",
        ),
        pytest.param(
            ReviewChanges(
                speaker_assignments=[
                    SpeakerAssignment(speaker_id="speaker-09", participant_id="demo-student")
                ]
            ),
            id="unknown-speaker",
        ),
        pytest.param(
            ReviewChanges(
                speaker_assignments=[
                    SpeakerAssignment(speaker_id="speaker-01", participant_id="someone-else")
                ]
            ),
            id="foreign-participant",
        ),
        pytest.param(
            ReviewChanges(
                speaker_assignments=[
                    SpeakerAssignment(speaker_id="speaker-01", participant_id="demo-student"),
                    SpeakerAssignment(speaker_id="speaker-01", participant_id=None),
                ]
            ),
            id="speaker-assigned-twice",
        ),
    ],
)
def test_invalid_changes_create_no_version(store, metadata, changes):
    draft = finished(store, metadata)

    with pytest.raises(InvalidReviewChangesError):
        store.review(draft.class_id, 1, changes, "demo-teacher", AT)

    assert store.get_result(draft.class_id) == draft


def test_a_class_without_result_is_not_ready(store, metadata):
    stored = store.create_class(metadata, "demo-teacher")

    with pytest.raises(ResultNotReadyError):
        store.review(stored.class_id, 1, analysis_changes(), "demo-teacher", AT)
    with pytest.raises(ResultNotReadyError):
        store.approve(stored.class_id, 1, AT)


def assign(store, class_id, version, *pairs) -> Result:
    changes = ReviewChanges(
        speaker_assignments=[
            SpeakerAssignment(speaker_id=speaker, participant_id=participant)
            for speaker, participant in pairs
        ]
    )
    return store.review(class_id, version, changes, "demo-teacher", AT)


def two_voices(store, metadata) -> Result:
    draft = finished(store, metadata)
    changes = ReviewChanges(
        transcript=transcript((0, 1000, "speaker-01"), (1000, 2000, "speaker-02"), speakers=2)
    )
    return store.review(draft.class_id, 1, changes, "demo-teacher", AT)


def test_a_voice_is_assigned_and_the_others_do_not_change(store, metadata):
    current = two_voices(store, metadata)

    assigned = assign(store, current.class_id, 2, ("speaker-01", "demo-student"))

    assert [speaker.participant_id for speaker in assigned.transcript.speakers] == [
        "demo-student",
        None,
    ]


def test_two_voices_go_to_the_same_participant(store, metadata):
    current = two_voices(store, metadata)

    assigned = assign(
        store, current.class_id, 2, ("speaker-01", "demo-student"), ("speaker-02", "demo-student")
    )

    assert {speaker.participant_id for speaker in assigned.transcript.speakers} == {"demo-student"}


def test_an_assignment_is_removed(store, metadata):
    draft = finished(store, metadata)
    assign(store, draft.class_id, 1, ("speaker-01", "demo-student"))

    removed = assign(store, draft.class_id, 2, ("speaker-01", None))

    assert removed.transcript.speakers[0].participant_id is None


def test_approval_publishes_the_current_version(store, metadata):
    draft = finished(store, metadata)
    reviewed = store.review(draft.class_id, 1, analysis_changes(), "demo-teacher", AT)

    publication = store.approve(draft.class_id, 2, AT)

    assert publication.status is PublicationStatus.PUBLISHED
    assert (publication.result_version, publication.published_at) == (2, AT)
    assert publication.mode is PublicationMode.TEACHER_APPROVED
    published = store.get_result(draft.class_id)
    assert published.analysis == reviewed.analysis
    assert published.review.status is ReviewStatus.APPROVED
    assert published.publication == publication
    job_id = store.get_class(draft.class_id).job_id
    assert store.get_job(job_id).state is JobState.PUBLISHED


def test_approval_of_a_stale_version_publishes_nothing(store, metadata):
    draft = finished(store, metadata)
    reviewed = store.review(draft.class_id, 1, analysis_changes(), "demo-teacher", AT)

    with pytest.raises(ResultVersionConflictError):
        store.approve(draft.class_id, 1, AT)

    assert store.get_result(draft.class_id) == reviewed


def test_repeated_approval_returns_the_same_publication(store, metadata):
    draft = finished(store, metadata)
    first = store.approve(draft.class_id, 1, AT)

    again = store.approve(draft.class_id, 1, AT + timedelta(hours=1))

    assert again == first


def test_a_published_result_rejects_corrections(store, metadata):
    draft = finished(store, metadata)
    store.approve(draft.class_id, 1, AT)
    published = store.get_result(draft.class_id)

    with pytest.raises(ResultAlreadyPublishedError):
        store.review(draft.class_id, 1, analysis_changes(), "demo-teacher", AT)

    assert store.get_result(draft.class_id) == published


def test_publication_moves_the_job_once(store, metadata):
    draft = finished(store, metadata)
    job_id = store.get_class(draft.class_id).job_id
    store.approve(draft.class_id, 1, AT)
    published = store.get_result(draft.class_id)
    assert store.get_job(job_id).state is JobState.PUBLISHED

    # A second publication of the same result is the idempotent approval, never a new transition.
    assert store.approve(draft.class_id, 1, AT + timedelta(hours=2)) == published.publication
    assert store.get_job(job_id).state is JobState.PUBLISHED


# --- Automatic publication at the review deadline (result-publication) ------------------------

DUE = datetime(2026, 12, 11, 10, 0, tzinfo=UTC)
"""Review deadline of the result-draft fixture."""


def test_a_result_is_not_published_before_its_deadline(store, metadata):
    draft = finished(store, metadata)

    assert store.publish_due(DUE - timedelta(seconds=1)) == 0

    current = store.get_result(draft.class_id)
    assert current.publication.status is PublicationStatus.UNPUBLISHED
    assert store.get_job(store.get_class(draft.class_id).job_id).state is JobState.READY_FOR_REVIEW


@pytest.mark.parametrize("when", [DUE, DUE + timedelta(days=3)], ids=["at", "after"])
def test_an_unreviewed_result_publishes_at_its_deadline(store, metadata, when):
    draft = finished(store, metadata)

    assert store.publish_due(when) == 1

    published = store.get_result(draft.class_id)
    assert published.result_version == 1
    assert published.analysis == draft.analysis
    assert published.review.status is ReviewStatus.PENDING
    assert published.publication.status is PublicationStatus.PUBLISHED
    assert (published.publication.result_version, published.publication.published_at) == (1, when)
    assert published.publication.mode is PublicationMode.AUTOMATIC
    assert store.get_job(store.get_class(draft.class_id).job_id).state is JobState.PUBLISHED


def test_a_started_review_publishes_its_last_saved_version(store, metadata):
    draft = finished(store, metadata)
    store.review(draft.class_id, 1, analysis_changes("Primera"), "demo-teacher", AT)
    reviewed = store.review(draft.class_id, 2, analysis_changes("Segunda"), "demo-teacher", AT)

    assert store.publish_due(DUE) == 1

    published = store.get_result(draft.class_id)
    assert published.result_version == 3
    assert published.analysis == reviewed.analysis
    assert published.review.status is ReviewStatus.IN_REVIEW
    assert published.publication.result_version == 3
    assert published.publication.mode is PublicationMode.AUTOMATIC


def test_a_result_is_published_automatically_only_once(store, metadata):
    draft = finished(store, metadata)
    store.publish_due(DUE)
    published = store.get_result(draft.class_id)

    assert store.publish_due(DUE + timedelta(hours=1)) == 0

    assert store.get_result(draft.class_id) == published


def test_an_approved_result_is_not_published_again(store, metadata):
    draft = finished(store, metadata)
    approval = store.approve(draft.class_id, 1, AT)

    assert store.publish_due(DUE) == 0

    assert store.get_result(draft.class_id).publication == approval


def test_an_approval_after_the_automatic_publication_returns_it(store, metadata):
    draft = finished(store, metadata)
    store.publish_due(DUE)
    published = store.get_result(draft.class_id)

    assert store.approve(draft.class_id, 1, DUE + timedelta(minutes=1)) == published.publication


def test_only_the_results_past_their_deadline_publish(store, metadata):
    late = finished(store, metadata)
    stored = store.create_class(metadata, "demo-teacher")
    job = store.claim_next()
    on_time = result_for(stored.class_id).model_copy(deep=True)
    on_time.review.review_due_at = DUE + timedelta(days=1)
    store.complete(job.job_id, on_time)

    assert store.publish_due(DUE) == 1

    assert store.get_result(late.class_id).publication.status is PublicationStatus.PUBLISHED
    assert store.get_result(stored.class_id).publication.status is PublicationStatus.UNPUBLISHED


# --- Class list and detail (api-access) -------------------------------------------------------

TEACHER = Principal("demo-teacher", Role.TEACHER)
STUDENT = Principal("demo-student", Role.STUDENT)
STRANGER = Principal("other-teacher", Role.TEACHER)
SERVICE = Principal("coteach-service", Role.SERVICE)


def classes_seen(store, principal) -> list[str]:
    return [summary.class_id for summary in store.list_classes(principal)]


def three_classes(store, metadata) -> tuple[str, str, str]:
    """A published class, one ready for review and one still queued, in order of submission."""
    published = finished(store, metadata)
    store.approve(published.class_id, 1, AT)
    draft = finished(store, metadata)
    queued = store.create_class(metadata, "demo-teacher")
    return published.class_id, draft.class_id, queued.class_id


def test_the_teacher_lists_the_classes_in_any_state_most_recent_first(store, metadata):
    published, draft, queued = three_classes(store, metadata)

    summaries = store.list_classes(TEACHER)

    assert [summary.class_id for summary in summaries] == [queued, draft, published]
    states = [summary.job_state for summary in summaries]
    assert states == [JobState.QUEUED, JobState.READY_FOR_REVIEW, JobState.PUBLISHED]
    first = summaries[0]
    assert (first.result_version, first.review, first.publication) == (None, None, None)
    assert first.job_id == store.get_class(queued).job_id
    assert first.external_class_id == metadata.external_class_id
    assert first.submitted_at == store.get_class(queued).submitted_at


def test_each_summary_carries_the_review_and_publication_of_its_result(store, metadata):
    published, draft, _ = three_classes(store, metadata)
    store.review(draft, 1, analysis_changes(), "demo-teacher", AT)

    by_id = {summary.class_id: summary for summary in store.list_classes(TEACHER)}

    reviewed = store.get_result(draft)
    assert by_id[draft].result_version == 2
    assert by_id[draft].review == reviewed.review
    assert by_id[draft].review.status is ReviewStatus.IN_REVIEW
    assert by_id[draft].publication.status is PublicationStatus.UNPUBLISHED
    assert by_id[published].publication == store.get_result(published).publication
    assert by_id[published].publication.mode is PublicationMode.TEACHER_APPROVED


def test_a_student_lists_only_the_published_classes_they_take_part_in(store, metadata):
    foreign = metadata.model_copy(
        update={
            "participants": [
                p.model_copy(update={"participant_id": "other-student"})
                if p.role == "student"
                else p
                for p in metadata.participants
            ]
        }
    )
    other = finished(store, foreign)
    store.approve(other.class_id, 1, AT)
    published, _, _ = three_classes(store, metadata)

    assert classes_seen(store, STUDENT) == [published]


def test_a_student_without_published_classes_lists_none(store, metadata):
    finished(store, metadata)

    assert classes_seen(store, STUDENT) == []


def test_strangers_list_no_class_and_get_no_detail(store, metadata):
    published, draft, _ = three_classes(store, metadata)

    assert classes_seen(store, STRANGER) == []
    assert store.get_class_detail(published, STRANGER) is None
    assert store.get_class_detail(draft, STRANGER) is None


def test_the_teacher_who_teaches_a_class_submitted_by_the_service_sees_it(store, metadata):
    stored = store.create_class(metadata, submitted_by="coteach-service")

    assert classes_seen(store, TEACHER) == [stored.class_id]
    assert classes_seen(store, SERVICE) == [stored.class_id]
    assert classes_seen(store, Principal("coteach-service-2", Role.SERVICE)) == []


def test_metadata_roles_do_not_grant_access_to_unpublished_classes(store, metadata):
    # A student token listed as a teacher of the class, and a teacher token listed as a student.
    swapped = metadata.model_copy(
        update={
            "participants": [
                p.model_copy(
                    update={
                        "role": ParticipantRole.STUDENT
                        if p.role is ParticipantRole.TEACHER
                        else ParticipantRole.TEACHER
                    }
                )
                for p in metadata.participants
            ]
        }
    )
    stored = store.create_class(swapped, submitted_by="coteach-service")

    assert classes_seen(store, Principal("demo-student", Role.STUDENT)) == []
    assert classes_seen(store, Principal("demo-teacher", Role.TEACHER)) == []
    assert classes_seen(store, Principal("demo-teacher", Role.STUDENT)) == []
    assert store.get_class_detail(stored.class_id, TEACHER) is None


def test_the_detail_adds_the_participants_to_the_summary(store, metadata):
    _, draft, _ = three_classes(store, metadata)

    detail = store.get_class_detail(draft, TEACHER)

    summary = next(s for s in store.list_classes(TEACHER) if s.class_id == draft)
    assert detail.participants == metadata.participants
    assert detail.model_dump(exclude={"participants"}) == summary.model_dump()


def test_a_student_gets_the_detail_only_once_published(store, metadata):
    draft = finished(store, metadata)

    assert store.get_class_detail(draft.class_id, STUDENT) is None
    store.approve(draft.class_id, 1, AT)
    detail = store.get_class_detail(draft.class_id, STUDENT)
    assert detail.publication.status is PublicationStatus.PUBLISHED
    assert detail.participants == metadata.participants


def test_an_unknown_class_has_no_detail(store):
    assert store.get_class_detail("class-99", TEACHER) is None
