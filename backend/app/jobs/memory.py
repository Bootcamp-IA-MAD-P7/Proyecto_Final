"""In-memory JobStore, for tests and for working without a database."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace
from datetime import UTC, datetime
from itertools import count
from threading import Lock

from app.auth.principal import Principal
from app.contract import (
    ClassDetail,
    ClassMetadata,
    ClassSummary,
    Job,
    JobError,
    JobStage,
    JobState,
    Publication,
    PublicationMode,
    Result,
    ReviewChanges,
    ReviewStatus,
)
from app.jobs.classes import lists_class, summarize
from app.jobs.review import (
    ORIGIN_AI,
    ORIGIN_TEACHER,
    ResultHeader,
    ResultVersion,
    apply_changes,
    check_approvable,
    check_reviewable,
    compose,
    header_of,
)
from app.jobs.store import (
    EXHAUSTED_ERROR,
    IN_PROGRESS_STATES,
    STAGE_ORDER,
    UNFINISHED_STATES,
    AudioAsset,
    Idempotency,
    IdempotencyKeyTakenError,
    InvalidJobTransitionError,
    JobNotFoundError,
    StoredClass,
    Submission,
    new_id,
)


class InMemoryJobStore:
    """JobStore kept in a process. Safe to share between threads; nothing survives a restart."""

    def __init__(self, new_id: Callable[[str], str] = new_id) -> None:
        self._new_id = new_id
        self._lock = Lock()
        self._classes: dict[str, StoredClass] = {}
        self._jobs: dict[str, Job] = {}
        self._arrivals = count()
        self._arrival: dict[str, int] = {}
        """Order of arrival to the queue of the jobs that may still be claimed."""
        self._claimed_arrival: dict[str, int] = {}
        """Place in the queue of each claimed job, which a retry keeps."""
        self._next_attempt_at: dict[str, datetime] = {}
        self._headers: dict[str, ResultHeader] = {}
        self._versions: dict[str, dict[int, ResultVersion]] = {}
        self._audio: dict[str, AudioAsset] = {}
        self._submissions: dict[tuple[str, str], Submission] = {}

    def create_class(
        self,
        metadata: ClassMetadata,
        submitted_by: str,
        audio: AudioAsset | None = None,
        idempotency: Idempotency | None = None,
    ) -> StoredClass:
        with self._lock:
            if idempotency and (submitted_by, idempotency.key) in self._submissions:
                raise IdempotencyKeyTakenError(idempotency.key)
            stored = StoredClass(
                class_id=self._new_id("class"),
                job_id=self._new_id("job"),
                metadata=metadata,
                submitted_by=submitted_by,
                submitted_at=datetime.now(UTC),
            )
            self._classes[stored.class_id] = stored
            self._jobs[stored.job_id] = Job(
                job_id=stored.job_id,
                class_id=stored.class_id,
                state=JobState.QUEUED,
                stage=None,
                attempt=0,
                error=None,
            )
            self._arrival[stored.job_id] = next(self._arrivals)
            if audio is not None:
                self._audio[stored.class_id] = audio
            if idempotency is not None:
                self._submissions[(submitted_by, idempotency.key)] = Submission(
                    stored.class_id, stored.job_id, idempotency.fingerprint
                )
            return stored

    def find_submission(self, submitted_by: str, idempotency_key: str) -> Submission | None:
        with self._lock:
            return self._submissions.get((submitted_by, idempotency_key))

    def get_audio(self, class_id: str) -> AudioAsset | None:
        with self._lock:
            return self._audio.get(class_id)

    def get_class(self, class_id: str) -> StoredClass | None:
        with self._lock:
            return self._classes.get(class_id)

    def list_classes(self, principal: Principal) -> list[ClassSummary]:
        with self._lock:
            # Newest submissions first. A tie on submitted_at is unlikely and its order unspecified.
            newest_first = sorted(
                reversed(self._classes.values()),
                key=lambda stored: stored.submitted_at,
                reverse=True,
            )
            return [
                self._summary(stored)
                for stored in newest_first
                if lists_class(principal, stored, self._published(stored.class_id))
            ]

    def get_class_detail(self, class_id: str, principal: Principal) -> ClassDetail | None:
        with self._lock:
            stored = self._classes.get(class_id)
            if stored is None or not lists_class(principal, stored, self._published(class_id)):
                return None
            return ClassDetail(
                **self._summary(stored).model_dump(), participants=stored.metadata.participants
            )

    def _published(self, class_id: str) -> bool:
        header = self._headers.get(class_id)
        return header is not None and header.published

    def _summary(self, stored: StoredClass) -> ClassSummary:
        return summarize(
            class_id=stored.class_id,
            job_id=stored.job_id,
            external_class_id=stored.metadata.external_class_id,
            submitted_at=stored.submitted_at,
            job_state=self._jobs[stored.job_id].state,
            header=self._headers.get(stored.class_id),
        )

    def get_job(self, job_id: str) -> Job | None:
        with self._lock:
            return self._jobs.get(job_id)

    def get_result(self, class_id: str) -> Result | None:
        with self._lock:
            header = self._headers.get(class_id)
            if header is None:
                return None
            return compose(header, self._versions[class_id][header.result_version])

    def review(
        self,
        class_id: str,
        expected_version: int,
        changes: ReviewChanges,
        reviewed_by: str,
        now: datetime,
    ) -> Result:
        with self._lock:
            header = check_reviewable(self._headers.get(class_id), expected_version)
            current = self._versions[class_id][header.result_version]
            transcript, analysis = apply_changes(current, changes, self._classes[class_id].metadata)
            version = ResultVersion(
                result_version=header.result_version + 1,
                transcript=transcript,
                analysis=analysis,
                origin=ORIGIN_TEACHER,
                created_by=reviewed_by,
                created_at=now,
            )
            self._versions[class_id][version.result_version] = version
            header = replace(
                header, result_version=version.result_version, review_status=ReviewStatus.IN_REVIEW
            )
            self._headers[class_id] = header
            return compose(header, version)

    def approve(self, class_id: str, expected_version: int, now: datetime) -> Publication:
        with self._lock:
            header = self._headers.get(class_id)
            if check_approvable(header, expected_version):
                return header.publication()
            return self._publish(
                header, now, PublicationMode.TEACHER_APPROVED, ReviewStatus.APPROVED
            ).publication()

    def publish_due(self, now: datetime) -> int:
        with self._lock:
            due = [
                header
                for header in self._headers.values()
                if not header.published and header.review_due_at <= now
            ]
            for header in due:
                self._publish(header, now, PublicationMode.AUTOMATIC, header.review_status)
            return len(due)

    def _publish(
        self,
        header: ResultHeader,
        now: datetime,
        mode: PublicationMode,
        review_status: ReviewStatus,
    ) -> ResultHeader:
        """The publication transition shared by the approval and maintenance (design)."""
        header = replace(
            header,
            review_status=review_status,
            published_version=header.result_version,
            published_at=now,
            publication_mode=mode,
        )
        job = self._jobs[self._classes[header.class_id].job_id]
        if job.state is not JobState.READY_FOR_REVIEW:
            raise InvalidJobTransitionError(f"{job.job_id} is not ready for review: {job.state}")
        self._headers[header.class_id] = header
        self._save(job, state=JobState.PUBLISHED)
        return header

    def claim_next(self, now: datetime | None = None) -> Job | None:
        now = now or datetime.now(UTC)
        with self._lock:
            ready = [
                job_id
                for job_id in self._arrival
                if self._jobs[job_id].state is JobState.QUEUED
                or (
                    self._jobs[job_id].state is JobState.RETRY_WAIT
                    and self._next_attempt_at[job_id] <= now
                )
            ]
            if not ready:
                return None
            job_id = min(ready, key=self._arrival.__getitem__)
            self._claimed_arrival[job_id] = self._arrival.pop(job_id)
            self._next_attempt_at.pop(job_id, None)
            job = self._jobs[job_id]
            first = STAGE_ORDER[0]
            return self._save(
                job,
                state=JobState(first.value),
                stage=first,
                attempt=job.attempt + 1,
                error=None,
            )

    def advance(self, job_id: str, stage: JobStage) -> Job:
        with self._lock:
            job = self._in_progress(job_id)
            if stage == job.stage:
                return job
            if STAGE_ORDER.index(stage) < STAGE_ORDER.index(job.stage):
                raise InvalidJobTransitionError(f"{job_id} is already past {stage}")
            return self._save(job, state=JobState(stage.value), stage=stage)

    def complete(self, job_id: str, result: Result) -> Job:
        with self._lock:
            job = self._in_progress(job_id)
            if result.class_id != job.class_id:
                raise InvalidJobTransitionError(
                    f"The result belongs to another class than {job_id}"
                )
            self._versions[job.class_id] = {
                result.result_version: ResultVersion(
                    result_version=result.result_version,
                    transcript=result.transcript,
                    analysis=result.analysis,
                    origin=ORIGIN_AI,
                    created_by=None,
                    created_at=datetime.now(UTC),
                )
            }
            self._headers[job.class_id] = header_of(result)
            return self._save(job, state=JobState.READY_FOR_REVIEW, stage=None)

    def fail(self, job_id: str, error: JobError) -> Job:
        with self._lock:
            job = self._in_progress(job_id)
            return self._save(job, state=JobState.FAILED, error=error)

    def retry_later(self, job_id: str, error: JobError, next_attempt_at: datetime) -> Job:
        with self._lock:
            job = self._in_progress(job_id)
            # Keeps its original place in the queue, like queued_at on PostgreSQL.
            self._arrival[job_id] = self._claimed_arrival[job_id]
            self._next_attempt_at[job_id] = next_attempt_at
            return self._save(job, state=JobState.RETRY_WAIT, error=error)

    def requeue_in_progress(self, max_attempts: int | None = None) -> int:
        with self._lock:
            jobs = [job for job in self._jobs.values() if job.state in IN_PROGRESS_STATES]
            requeued = 0
            for job in jobs:
                if max_attempts is not None and job.attempt >= max_attempts:
                    self._save(job, state=JobState.FAILED, error=EXHAUSTED_ERROR)
                    continue
                self._save(job, state=JobState.QUEUED, stage=None)
                self._arrival[job.job_id] = next(self._arrivals)
                requeued += 1
            return requeued

    def expire_jobs(self, now: datetime) -> int:
        with self._lock:
            expired = 0
            for job in self._jobs.values():
                audio = self._audio.get(job.class_id)
                if job.state not in UNFINISHED_STATES or audio is None or audio.expires_at > now:
                    continue
                self._save(job, state=JobState.EXPIRED, stage=None, error=None)
                self._arrival.pop(job.job_id, None)
                self._next_attempt_at.pop(job.job_id, None)
                expired += 1
            return expired

    def audios_to_purge(self, now: datetime) -> list[AudioAsset]:
        with self._lock:
            pending = (
                audio
                for audio in self._audio.values()
                if audio.expires_at <= now and audio.deleted_at is None
            )
            return sorted(pending, key=lambda audio: audio.audio_id)

    def mark_audio_purged(self, audio_id: str, when: datetime) -> None:
        with self._lock:
            for class_id, audio in self._audio.items():
                if audio.audio_id == audio_id:
                    self._audio[class_id] = replace(audio, deleted_at=when)
                    return

    def stored_audio_keys(self) -> set[str]:
        with self._lock:
            return {audio.storage_key for audio in self._audio.values()}

    def _in_progress(self, job_id: str) -> Job:
        job = self._jobs.get(job_id)
        if job is None:
            raise JobNotFoundError(job_id)
        if job.state not in IN_PROGRESS_STATES:
            raise InvalidJobTransitionError(f"{job_id} is not in progress: {job.state}")
        return job

    def _save(self, job: Job, **changes: object) -> Job:
        updated = job.model_copy(update=changes)
        self._jobs[job.job_id] = updated
        return updated
