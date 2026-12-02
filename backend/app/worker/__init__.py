"""Worker: takes queued jobs one by one and runs the InferencePipeline on them (ADR-0002).

A single worker. At start it returns the jobs left in progress to the queue, so that a restart
never leaves a job blocked; then it claims the oldest job ready to run, records each stage, and
either saves a contract result (`ready_for_review`) or handles the contract error: a transient one
leaves the job in `retry_wait` while it has attempts left, any other moves it to `failed`.
"""

from __future__ import annotations

import logging
import shutil
import threading
import time
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from pathlib import Path

from app.contract import (
    CONTRACT_VERSION,
    Job,
    JobError,
    JobErrorCode,
    JobStage,
    JobState,
    Publication,
    PublicationStatus,
    Result,
    Review,
    ReviewStatus,
)
from app.inference import InferencePipeline, PipelineError, PipelineInput, PipelineOutput
from app.jobs import JobStore, StoredClass
from app.jobs.store import FAILED_MESSAGE, InvalidJobTransitionError
from app.storage import AudioStorage

logger = logging.getLogger("app.worker")


class StoreError(Exception):
    """The JobStore failed while the pipeline was running: the job is not to blame."""


def _now() -> datetime:
    return datetime.now(UTC)


class Worker:
    def __init__(
        self,
        store: JobStore,
        pipeline: InferencePipeline,
        review_period: timedelta = timedelta(hours=24),
        clock: Callable[[], datetime] = _now,
        audio_storage: AudioStorage | None = None,
        work_dir: Path | None = None,
        max_attempts: int = 3,
        retry_delay: timedelta = timedelta(seconds=60),
        monotonic: Callable[[], float] = time.monotonic,
    ) -> None:
        self._store = store
        self._pipeline = pipeline
        self._review_period = review_period
        self._clock = clock
        self._audio_storage = audio_storage
        self._work_dir = work_dir
        self._max_attempts = max_attempts
        self._retry_delay = retry_delay
        self._monotonic = monotonic

    def start(self, limit_attempts: bool = True) -> int:
        """Expire jobs whose audio is past its date, then requeue those still in progress.

        A job left in progress after its last attempt moves to `failed` instead: it may be the
        one that killed the worker, and it must not block the queue. `limit_attempts` is false
        when the loop resumes after a store failure: the job is not to blame for it.

        Maintenance purges at startup too, but the worker must not resume an expired job even
        if it starts first (ADR-0004).
        """
        self._store.expire_jobs(self._clock())
        requeued = self._store.requeue_in_progress(self._max_attempts if limit_attempts else None)
        self._clean_work_dir()
        logger.info("worker ready", extra={"count": requeued})
        return requeued

    def _clean_work_dir(self) -> None:
        """Remove copies left by a worker that died mid-job, before claiming another one."""
        if self._work_dir is None or not self._work_dir.is_dir():
            return
        for entry in self._work_dir.iterdir():
            if entry.is_dir():
                shutil.rmtree(entry, ignore_errors=True)
            else:
                entry.unlink(missing_ok=True)

    @contextmanager
    def _attempt_dir(self, job_id: str) -> Iterator[Path | None]:
        """A private work directory for this attempt, removed on success or failure."""
        if self._work_dir is None:
            yield None
            return
        path = self._work_dir / job_id
        if path.exists():
            shutil.rmtree(path)
        path.mkdir(parents=True, exist_ok=True, mode=0o700)
        try:
            yield path
        finally:
            shutil.rmtree(path, ignore_errors=True)

    def _audio_path(self, job: Job, attempt_dir: Path | None) -> Path | None:
        """Resolve the saved audio to a private work copy for this attempt (ADR-0004)."""
        if self._audio_storage is None:
            return None
        audio = self._store.get_audio(job.class_id)
        if audio is None:
            return None
        source = self._audio_storage.path(audio.storage_key)
        if not source.is_file():
            raise PipelineError(JobErrorCode.PROCESSING_FAILED, FAILED_MESSAGE)
        if attempt_dir is None:
            return source
        target = attempt_dir / audio.storage_key
        shutil.copyfile(source, target)
        return target

    def run_once(self) -> Job | None:
        """Process the next queued job, if any, and return it in its final state."""
        job = self._store.claim_next(self._clock())
        if job is None:
            return None
        logger.info(
            "job claimed",
            extra={"job_id": job.job_id, "stage": job.stage, "attempt": job.attempt},
        )
        stored = self._store.get_class(job.class_id)
        with self._attempt_dir(job.job_id) as attempt_dir:
            try:
                if stored is None:
                    raise LookupError(f"Class of {job.job_id} not found")
                output = self._run_pipeline(job, stored, attempt_dir)
                result = self._result(job, output)
            except StoreError as error:
                if isinstance(error.__cause__, InvalidJobTransitionError):
                    discarded = self._discarded(job.job_id)
                    if discarded is not None:
                        return discarded
                # Not a failure of the class: run() retries and the job goes back to the queue.
                raise error.__cause__ from None
            except InvalidJobTransitionError:
                discarded = self._discarded(job.job_id)
                if discarded is not None:
                    return discarded
                raise
            except PipelineError as error:
                if error.error.retryable and job.attempt < self._max_attempts:
                    return self._retry_later(job, error.error, type(error).__name__)
                return self._fail(
                    job, error.error.model_copy(update={"retryable": False}), type(error).__name__
                )
            except Exception as error:
                # An invalid result or an unexpected error. Only its type is logged: the message
                # could carry data of the class.
                return self._fail(job, _processing_failed(), type(error).__name__)
            discarded = self._discarded(job.job_id)
            if discarded is not None:
                return discarded
            try:
                done = self._store.complete(job.job_id, result)
            except InvalidJobTransitionError:
                # Maintenance may have expired it between the check and the write (ADR-0002).
                discarded = self._discarded(job.job_id)
                if discarded is not None:
                    return discarded
                raise
            logger.info("job ready for review", extra={"job_id": job.job_id, "state": done.state})
            return done

    def _discarded(self, job_id: str) -> Job | None:
        """The job if maintenance expired it; the late result is never saved (ADR-0002)."""
        current = self._store.get_job(job_id)
        if current is not None and current.state is JobState.EXPIRED:
            logger.info("expired job result discarded", extra={"job_id": job_id})
            return current
        return None

    def run(self, stop: threading.Event, poll_seconds: float = 1) -> None:
        """Process jobs until `stop` is set.

        If the store fails, the worker waits and starts again: the job it was processing goes
        back to the queue, which is safe because there is a single worker (ADR-0002).
        """
        started = False
        cold = True
        while not stop.is_set():
            try:
                if not started:
                    self.start(limit_attempts=cold)
                    started, cold = True, False
                if self.run_once() is not None:
                    continue
            except Exception as error:
                # Usually the database is not available. It is not a failure of the job: it goes
                # back to the queue without checking its attempts (design, «Reintentos»).
                started = False
                logger.error("worker loop failed", extra={"error_type": type(error).__name__})
            stop.wait(poll_seconds)
        logger.info("worker stopped")

    def _run_pipeline(
        self, job: Job, stored: StoredClass, attempt_dir: Path | None
    ) -> PipelineOutput:
        running: list[tuple[JobStage, float]] = []

        def finish(outcome: str, error_code: JobErrorCode | None = None) -> None:
            """Log `job stage finished` for the stage in progress, if any."""
            if not running:
                return
            stage, started = running.pop()
            extra: dict[str, object] = {
                "job_id": job.job_id,
                "stage": stage,
                "attempt": job.attempt,
                "outcome": outcome,
                "duration_seconds": round(self._monotonic() - started, 3),
            }
            if error_code is not None:
                extra["error_code"] = error_code
            logger.info("job stage finished", extra=extra)

        def on_stage(stage: JobStage) -> None:
            finish("succeeded")
            try:
                self._store.advance(job.job_id, stage)
            except Exception as error:
                raise StoreError from error
            running.append((stage, self._monotonic()))
            logger.info("job stage", extra={"job_id": job.job_id, "stage": stage})

        audio_path = self._audio_path(job, attempt_dir)
        job_input = PipelineInput(
            class_id=job.class_id, metadata=stored.metadata, audio_path=audio_path
        )
        try:
            output = self._pipeline.run(job_input, on_stage)
        except PipelineError as error:
            finish("failed", error.error.code)
            raise
        except BaseException:
            # Only the contract code: the message of an unexpected error may carry class data.
            finish("failed", JobErrorCode.PROCESSING_FAILED)
            raise
        finish("succeeded")
        return output

    def _result(self, job: Job, output: PipelineOutput) -> Result:
        """First version of the result: pending review and unpublished. Validated by the model."""
        return Result.model_validate(
            {
                "schema_version": CONTRACT_VERSION,
                "class_id": job.class_id,
                "result_version": 1,
                "transcript": output.transcript,
                "analysis": output.analysis,
                "review": Review(
                    status=ReviewStatus.PENDING,
                    review_due_at=self._clock() + self._review_period,
                ),
                "publication": Publication(
                    status=PublicationStatus.UNPUBLISHED,
                    result_version=None,
                    published_at=None,
                    mode=None,
                ),
            }
        )

    def _retry_later(self, job: Job, error: JobError, error_type: str) -> Job:
        """Wait RETRY_DELAY_SECONDS * 2 ** (attempt - 1) before the next attempt (RNF-05)."""
        wait = self._retry_delay * 2 ** (job.attempt - 1)
        try:
            waiting = self._store.retry_later(job.job_id, error, self._clock() + wait)
        except InvalidJobTransitionError:
            discarded = self._discarded(job.job_id)
            if discarded is not None:
                return discarded
            raise
        logger.warning(
            "job will be retried",
            extra={
                "job_id": job.job_id,
                "stage": waiting.stage,
                "attempt": waiting.attempt,
                "error_code": error.code,
                "error_type": error_type,
                "wait_seconds": wait.total_seconds(),
            },
        )
        return waiting

    def _fail(self, job: Job, error: JobError, error_type: str) -> Job:
        try:
            failed = self._store.fail(job.job_id, error)
        except InvalidJobTransitionError:
            # Maintenance may have expired it while the pipeline was failing.
            discarded = self._discarded(job.job_id)
            if discarded is not None:
                return discarded
            raise
        logger.warning(
            "job failed",
            extra={
                "job_id": job.job_id,
                "stage": failed.stage,
                "attempt": failed.attempt,
                "error_code": error.code,
                "error_type": error_type,
            },
        )
        return failed


def _processing_failed() -> JobError:
    return JobError(code=JobErrorCode.PROCESSING_FAILED, message=FAILED_MESSAGE, retryable=False)
