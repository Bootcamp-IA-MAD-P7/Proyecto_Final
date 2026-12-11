"""JobStore on PostgreSQL (ADR-0002): short transactions and claims with FOR UPDATE SKIP LOCKED."""

from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import (
    Connection,
    Engine,
    Row,
    and_,
    exists,
    false,
    func,
    insert,
    or_,
    select,
    update,
)
from sqlalchemy.exc import IntegrityError

from app.auth.principal import Principal, Role
from app.contract import (
    Analysis,
    ClassDetail,
    ClassMetadata,
    ClassSummary,
    Job,
    JobError,
    JobStage,
    JobState,
    Participant,
    ParticipantRole,
    Publication,
    PublicationMode,
    Result,
    ReviewChanges,
    ReviewStatus,
    Transcript,
)
from app.db.tables import audio_assets, classes, jobs, participants, result_versions, results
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
    ClassNotConfirmedError,
    Idempotency,
    IdempotencyKeyTakenError,
    InvalidJobTransitionError,
    JobNotFoundError,
    StoredClass,
    Submission,
    new_id,
)

_IN_PROGRESS = [state.value for state in IN_PROGRESS_STATES]
_UNFINISHED = [state.value for state in UNFINISHED_STATES]


class PostgresJobStore:
    """JobStore shared by the api and the worker through PostgreSQL."""

    def __init__(self, engine: Engine, new_id: Callable[[str], str] = new_id) -> None:
        self._engine = engine
        self._new_id = new_id

    def create_class(
        self,
        metadata: ClassMetadata,
        submitted_by: str,
        audio: AudioAsset | None = None,
        idempotency: Idempotency | None = None,
    ) -> StoredClass:
        stored = StoredClass(
            class_id=self._new_id("class"),
            job_id=self._new_id("job"),
            metadata=metadata,
            submitted_by=submitted_by,
            submitted_at=datetime.now(UTC),
        )
        try:
            with self._engine.connect() as connection:
                self._insert_class(connection, stored, audio, idempotency)
                try:
                    connection.commit()
                except Exception as error:
                    # PostgreSQL may have applied it; an open connection would keep the transaction.
                    connection.invalidate()
                    raise ClassNotConfirmedError(stored.class_id) from error
        except IntegrityError as error:
            constraint = getattr(getattr(error.orig, "diag", None), "constraint_name", None)
            if idempotency is not None and constraint == "classes_idempotency_key":
                raise IdempotencyKeyTakenError(idempotency.key) from error
            raise
        return stored

    def _insert_class(
        self,
        connection: Connection,
        stored: StoredClass,
        audio: AudioAsset | None,
        idempotency: Idempotency | None,
    ) -> None:
        metadata = stored.metadata
        connection.execute(
            insert(classes).values(
                class_id=stored.class_id,
                external_class_id=metadata.external_class_id,
                participant_count=metadata.participant_count,
                consent_reference=metadata.consent_reference,
                submitted_by=stored.submitted_by,
                created_at=stored.submitted_at,
                idempotency_key=idempotency.key if idempotency else None,
                request_fingerprint=idempotency.fingerprint if idempotency else None,
            )
        )
        if audio is not None:
            connection.execute(
                insert(audio_assets).values(
                    audio_id=audio.audio_id,
                    class_id=stored.class_id,
                    storage_key=audio.storage_key,
                    format=audio.format,
                    size_bytes=audio.size_bytes,
                    duration_seconds=audio.duration_seconds,
                    sha256=audio.sha256,
                    received_at=audio.received_at,
                    expires_at=audio.expires_at,
                    deleted_at=audio.deleted_at,
                )
            )
        connection.execute(
            insert(participants),
            [
                {
                    "class_id": stored.class_id,
                    "participant_id": participant.participant_id,
                    "position": position,
                    "role": participant.role.value,
                    "display_name": participant.display_name,
                }
                for position, participant in enumerate(metadata.participants)
            ],
        )
        connection.execute(
            insert(jobs).values(
                job_id=stored.job_id,
                class_id=stored.class_id,
                state=JobState.QUEUED.value,
                attempt=0,
            )
        )

    def find_submission(self, submitted_by: str, idempotency_key: str) -> Submission | None:
        with self._engine.connect() as connection:
            row = connection.execute(
                select(classes.c.class_id, jobs.c.job_id, classes.c.request_fingerprint)
                .join(jobs, jobs.c.class_id == classes.c.class_id)
                .where(
                    classes.c.submitted_by == submitted_by,
                    classes.c.idempotency_key == idempotency_key,
                )
            ).first()
        return Submission(row.class_id, row.job_id, row.request_fingerprint) if row else None

    def get_audio(self, class_id: str) -> AudioAsset | None:
        with self._engine.connect() as connection:
            row = connection.execute(
                select(audio_assets).where(audio_assets.c.class_id == class_id)
            ).first()
        return _audio(row) if row is not None else None

    def get_class(self, class_id: str) -> StoredClass | None:
        with self._engine.connect() as connection:
            return self._class(connection, class_id)

    def _class(self, connection: Connection, class_id: str) -> StoredClass | None:
        row = connection.execute(
            select(classes, jobs.c.job_id)
            .join(jobs, jobs.c.class_id == classes.c.class_id)
            .where(classes.c.class_id == class_id)
        ).first()
        if row is None:
            return None
        people = connection.execute(
            select(participants)
            .where(participants.c.class_id == class_id)
            .order_by(participants.c.position)
        ).all()
        metadata = ClassMetadata(
            external_class_id=row.external_class_id,
            participant_count=row.participant_count,
            participants=[
                Participant(
                    participant_id=person.participant_id,
                    role=person.role,
                    display_name=person.display_name,
                )
                for person in people
            ],
            consent_reference=row.consent_reference,
        )
        return StoredClass(
            class_id=row.class_id,
            job_id=row.job_id,
            metadata=metadata,
            submitted_by=row.submitted_by,
            submitted_at=row.created_at,
        )

    def list_classes(self, principal: Principal) -> list[ClassSummary]:
        # One query (design): the rule of app.jobs.classes.lists_class, in SQL.
        published = results.c.published_version.is_not(None)
        any_state_entry = (
            participants.c.role == ParticipantRole.TEACHER.value
            if principal.role == Role.TEACHER
            else false()
        )
        takes_part = exists().where(
            participants.c.class_id == classes.c.class_id,
            participants.c.participant_id == principal.subject,
            or_(published, any_state_entry),
        )
        with self._engine.connect() as connection:
            rows = connection.execute(
                select(
                    classes.c.class_id,
                    classes.c.external_class_id,
                    classes.c.created_at.label("submitted_at"),
                    jobs.c.job_id,
                    jobs.c.state.label("job_state"),
                    *_HEADER_COLUMNS,
                )
                .join(jobs, jobs.c.class_id == classes.c.class_id)
                .outerjoin(results, results.c.class_id == classes.c.class_id)
                .where(or_(classes.c.submitted_by == principal.subject, takes_part))
                .order_by(classes.c.created_at.desc(), classes.c.class_id.desc())
            ).all()
        return [_summary(row) for row in rows]

    def get_class_detail(self, class_id: str, principal: Principal) -> ClassDetail | None:
        with self._engine.connect() as connection:
            stored = self._class(connection, class_id)
            if stored is None:
                return None
            header = self._header(connection, class_id)
            if not lists_class(principal, stored, header is not None and header.published):
                return None
            state = connection.execute(
                select(jobs.c.state).where(jobs.c.job_id == stored.job_id)
            ).scalar_one()
        summary = summarize(
            class_id=stored.class_id,
            job_id=stored.job_id,
            external_class_id=stored.metadata.external_class_id,
            submitted_at=stored.submitted_at,
            job_state=JobState(state),
            header=header,
        )
        return ClassDetail(**summary.model_dump(), participants=stored.metadata.participants)

    def get_job(self, job_id: str) -> Job | None:
        with self._engine.connect() as connection:
            row = connection.execute(select(jobs).where(jobs.c.job_id == job_id)).first()
        return _job(row) if row else None

    def get_result(self, class_id: str) -> Result | None:
        with self._engine.connect() as connection:
            header = self._header(connection, class_id)
            if header is None:
                return None
            return compose(header, self._version(connection, class_id, header.result_version))

    def review(
        self,
        class_id: str,
        expected_version: int,
        changes: ReviewChanges,
        reviewed_by: str,
        now: datetime,
    ) -> Result:
        # Short transaction (ADR-0002): lock the header, check, add the version, move the header.
        with self._engine.begin() as connection:
            header = check_reviewable(
                self._header(connection, class_id, lock=True), expected_version
            )
            current = self._version(connection, class_id, header.result_version)
            stored = self._class(connection, class_id)
            transcript, analysis = apply_changes(current, changes, stored.metadata)
            version = ResultVersion(
                result_version=header.result_version + 1,
                transcript=transcript,
                analysis=analysis,
                origin=ORIGIN_TEACHER,
                created_by=reviewed_by,
                created_at=now,
            )
            self._insert_version(connection, class_id, version)
            header = self._save_header(
                connection,
                class_id,
                result_version=version.result_version,
                review_status=ReviewStatus.IN_REVIEW.value,
            )
            return compose(header, version)

    def approve(self, class_id: str, expected_version: int, now: datetime) -> Publication:
        with self._engine.begin() as connection:
            header = self._header(connection, class_id, lock=True)
            if check_approvable(header, expected_version):
                return header.publication()
            return self._publish(
                connection, header, now, PublicationMode.TEACHER_APPROVED, ReviewStatus.APPROVED
            ).publication()

    def publish_due(self, now: datetime) -> int:
        # One short transaction per result (ADR-0002), so an approval waits at most for one.
        published = 0
        while True:
            with self._engine.begin() as connection:
                if not self._publish_next_due(connection, now):
                    return published
            published += 1

    def _publish_next_due(self, connection: Connection, now: datetime) -> bool:
        """Publish the oldest due result whose header no one holds. False when there is none."""
        row = connection.execute(
            select(results)
            .where(results.c.published_version.is_(None), results.c.review_due_at <= now)
            .order_by(results.c.review_due_at, results.c.class_id)
            .limit(1)
            .with_for_update(skip_locked=True)
        ).first()
        if row is None:
            return False
        header = _header(row)
        self._publish(connection, header, now, PublicationMode.AUTOMATIC, header.review_status)
        return True

    def _publish(
        self,
        connection: Connection,
        header: ResultHeader,
        now: datetime,
        mode: PublicationMode,
        review_status: ReviewStatus,
    ) -> ResultHeader:
        """The publication transition shared by the approval and maintenance, on a locked header."""
        published = self._save_header(
            connection,
            header.class_id,
            review_status=review_status.value,
            published_version=header.result_version,
            published_at=now,
            publication_mode=mode.value,
        )
        moved = connection.execute(
            update(jobs)
            .where(
                jobs.c.class_id == header.class_id,
                jobs.c.state == JobState.READY_FOR_REVIEW.value,
            )
            .values(state=JobState.PUBLISHED.value, updated_at=func.now())
        )
        if moved.rowcount != 1:
            # Raising rolls back the header too: the result and its job publish together or not.
            raise InvalidJobTransitionError(f"The job of {header.class_id} is not ready for review")
        return published

    def _header(
        self, connection: Connection, class_id: str, lock: bool = False
    ) -> ResultHeader | None:
        query = select(results).where(results.c.class_id == class_id)
        if lock:
            query = query.with_for_update()
        row = connection.execute(query).first()
        return _header(row) if row is not None else None

    def _save_header(self, connection: Connection, class_id: str, **changes: Any) -> ResultHeader:
        row = connection.execute(
            update(results)
            .where(results.c.class_id == class_id)
            .values(**changes)
            .returning(*results.c)
        ).one()
        return _header(row)

    def _version(self, connection: Connection, class_id: str, result_version: int) -> ResultVersion:
        row = connection.execute(
            select(result_versions).where(
                result_versions.c.class_id == class_id,
                result_versions.c.result_version == result_version,
            )
        ).one()
        return ResultVersion(
            result_version=row.result_version,
            transcript=Transcript.model_validate(row.transcript),
            analysis=Analysis.model_validate(row.analysis),
            origin=row.origin,
            created_by=row.created_by,
            created_at=row.created_at,
        )

    def _insert_version(
        self, connection: Connection, class_id: str, version: ResultVersion
    ) -> None:
        connection.execute(
            insert(result_versions).values(
                class_id=class_id,
                result_version=version.result_version,
                transcript=version.transcript.model_dump(mode="json"),
                analysis=version.analysis.model_dump(mode="json"),
                origin=version.origin,
                created_by=version.created_by,
                created_at=version.created_at,
            )
        )

    def claim_next(self, now: datetime | None = None) -> Job | None:
        first = STAGE_ORDER[0]
        due = func.now() if now is None else now
        with self._engine.begin() as connection:
            job_id = connection.execute(
                select(jobs.c.job_id)
                .where(
                    or_(
                        jobs.c.state == JobState.QUEUED.value,
                        and_(
                            jobs.c.state == JobState.RETRY_WAIT.value,
                            jobs.c.next_attempt_at <= due,
                        ),
                    )
                )
                .order_by(jobs.c.queued_at, jobs.c.job_id)
                .limit(1)
                .with_for_update(skip_locked=True)
            ).scalar_one_or_none()
            if job_id is None:
                return None
            return self._save(
                connection,
                job_id,
                state=first.value,
                stage=first.value,
                attempt=jobs.c.attempt + 1,
                next_attempt_at=None,
                **_no_error(),
            )

    def advance(self, job_id: str, stage: JobStage) -> Job:
        with self._engine.begin() as connection:
            job = self._in_progress(connection, job_id)
            if stage == job.stage:
                return job
            if STAGE_ORDER.index(stage) < STAGE_ORDER.index(job.stage):
                raise InvalidJobTransitionError(f"{job_id} is already past {stage}")
            return self._save(connection, job_id, state=stage.value, stage=stage.value)

    def complete(self, job_id: str, result: Result) -> Job:
        with self._engine.begin() as connection:
            job = self._in_progress(connection, job_id)
            if result.class_id != job.class_id:
                raise InvalidJobTransitionError(
                    f"The result belongs to another class than {job_id}"
                )
            # Version 1 of the ai, then the header that points to it.
            connection.execute(
                insert(result_versions).values(
                    class_id=job.class_id,
                    result_version=result.result_version,
                    transcript=result.transcript.model_dump(mode="json"),
                    analysis=result.analysis.model_dump(mode="json"),
                    origin=ORIGIN_AI,
                    created_by=None,
                )
            )
            header = header_of(result)
            connection.execute(
                insert(results).values(
                    class_id=header.class_id,
                    result_version=header.result_version,
                    schema_version=header.schema_version,
                    review_status=header.review_status.value,
                    review_due_at=header.review_due_at,
                    published_version=header.published_version,
                    published_at=header.published_at,
                    publication_mode=(
                        header.publication_mode.value if header.publication_mode else None
                    ),
                )
            )
            return self._save(connection, job_id, state=JobState.READY_FOR_REVIEW.value, stage=None)

    def fail(self, job_id: str, error: JobError) -> Job:
        with self._engine.begin() as connection:
            self._in_progress(connection, job_id)
            return self._save(connection, job_id, state=JobState.FAILED.value, **_error(error))

    def retry_later(self, job_id: str, error: JobError, next_attempt_at: datetime) -> Job:
        # queued_at does not change: once due, the job keeps its place in the queue.
        with self._engine.begin() as connection:
            self._in_progress(connection, job_id)
            return self._save(
                connection,
                job_id,
                state=JobState.RETRY_WAIT.value,
                next_attempt_at=next_attempt_at,
                **_error(error),
            )

    def requeue_in_progress(self, max_attempts: int | None = None) -> int:
        with self._engine.begin() as connection:
            if max_attempts is not None:
                connection.execute(
                    update(jobs)
                    .where(jobs.c.state.in_(_IN_PROGRESS), jobs.c.attempt >= max_attempts)
                    .values(
                        state=JobState.FAILED.value,
                        updated_at=func.now(),
                        **_error(EXHAUSTED_ERROR),
                    )
                )
            moved = connection.execute(
                update(jobs)
                .where(jobs.c.state.in_(_IN_PROGRESS))
                .values(
                    state=JobState.QUEUED.value,
                    stage=None,
                    queued_at=func.now(),
                    updated_at=func.now(),
                )
            )
            return moved.rowcount

    def expire_jobs(self, now: datetime) -> int:
        with self._engine.begin() as connection:
            expired = connection.execute(
                update(jobs)
                .where(jobs.c.state.in_(_UNFINISHED))
                .where(
                    jobs.c.class_id.in_(
                        select(audio_assets.c.class_id).where(audio_assets.c.expires_at <= now)
                    )
                )
                .values(
                    state=JobState.EXPIRED.value,
                    stage=None,
                    next_attempt_at=None,
                    updated_at=now,
                    **_no_error(),
                )
            )
            return expired.rowcount

    def audios_to_purge(self, now: datetime) -> list[AudioAsset]:
        with self._engine.connect() as connection:
            rows = connection.execute(
                select(audio_assets)
                .where(audio_assets.c.expires_at <= now, audio_assets.c.deleted_at.is_(None))
                .order_by(audio_assets.c.audio_id)
            ).all()
        return [_audio(row) for row in rows]

    def mark_audio_purged(self, audio_id: str, when: datetime) -> None:
        with self._engine.begin() as connection:
            connection.execute(
                update(audio_assets)
                .where(audio_assets.c.audio_id == audio_id, audio_assets.c.deleted_at.is_(None))
                .values(deleted_at=when)
            )

    def stored_audio_keys(self) -> set[str]:
        with self._engine.connect() as connection:
            return set(connection.execute(select(audio_assets.c.storage_key)).scalars())

    def _in_progress(self, connection: Connection, job_id: str) -> Job:
        row = connection.execute(
            select(jobs).where(jobs.c.job_id == job_id).with_for_update()
        ).first()
        if row is None:
            raise JobNotFoundError(job_id)
        job = _job(row)
        if job.state not in IN_PROGRESS_STATES:
            raise InvalidJobTransitionError(f"{job_id} is not in progress: {job.state}")
        return job

    def _save(self, connection: Connection, job_id: str, **changes: Any) -> Job:
        row = connection.execute(
            update(jobs)
            .where(jobs.c.job_id == job_id)
            .values(**changes, updated_at=func.now())
            .returning(*jobs.c)
        ).one()
        return _job(row)


def _error(error: JobError) -> dict[str, Any]:
    return {
        "error_code": error.code.value,
        "error_message": error.message,
        "error_retryable": error.retryable,
    }


def _no_error() -> dict[str, None]:
    return {"error_code": None, "error_message": None, "error_retryable": None}


def _audio(row: Row) -> AudioAsset:
    return AudioAsset(
        audio_id=row.audio_id,
        storage_key=row.storage_key,
        format=row.format,
        size_bytes=row.size_bytes,
        duration_seconds=row.duration_seconds,
        sha256=row.sha256,
        received_at=row.received_at,
        expires_at=row.expires_at,
        deleted_at=row.deleted_at,
    )


_HEADER_COLUMNS = (
    results.c.result_version,
    results.c.schema_version,
    results.c.review_status,
    results.c.review_due_at,
    results.c.published_version,
    results.c.published_at,
    results.c.publication_mode,
)
"""Columns of the result header that a class summary needs; NULL for a class without result."""


def _summary(row: Row) -> ClassSummary:
    return summarize(
        class_id=row.class_id,
        job_id=row.job_id,
        external_class_id=row.external_class_id,
        submitted_at=row.submitted_at,
        job_state=JobState(row.job_state),
        header=_header(row) if row.result_version is not None else None,
    )


def _header(row: Row) -> ResultHeader:
    return ResultHeader(
        class_id=row.class_id,
        schema_version=row.schema_version,
        result_version=row.result_version,
        review_status=ReviewStatus(row.review_status),
        review_due_at=row.review_due_at,
        published_version=row.published_version,
        published_at=row.published_at,
        publication_mode=PublicationMode(row.publication_mode) if row.publication_mode else None,
    )


def _job(row: Row) -> Job:
    error = (
        JobError(code=row.error_code, message=row.error_message, retryable=row.error_retryable)
        if row.error_code
        else None
    )
    return Job(
        job_id=row.job_id,
        class_id=row.class_id,
        state=row.state,
        stage=row.stage,
        attempt=row.attempt,
        error=error,
    )
