"""Routes of the contract under /v1.

They declare inputs, outputs and errors of the contract and answer from the JobStore. Access to
each class is resolved on the server (spec api-access). The audio of a class is validated and kept
in the private AudioStorage (add-class-reception). Review and approval save versions and publish
through the JobStore (add-review-and-publication), which also lists the classes each caller sees.
"""

from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime, timedelta
from typing import Annotated, Any

from fastapi import APIRouter, Depends, File, Form, Header, Path, Request, UploadFile, status
from fastapi.responses import JSONResponse
from pydantic import Json

from app.api.access import can_see, can_submit, teaches
from app.api.auth import CurrentPrincipal, get_principal
from app.api.errors import ApiError
from app.auth.principal import Principal
from app.contract import (
    ApprovalResponse,
    ApproveRequest,
    ClassAccepted,
    ClassDetail,
    ClassList,
    ClassMetadata,
    DependencyStatus,
    ErrorCode,
    ErrorResponse,
    Health,
    Identifier,
    Job,
    JobState,
    PublicationStatus,
    Readiness,
    Result,
    ReviewRequest,
)
from app.db import database_available
from app.jobs import (
    AudioAsset,
    ClassNotConfirmedError,
    Idempotency,
    IdempotencyKeyTakenError,
    InvalidReviewChangesError,
    JobStore,
    ResultAlreadyPublishedError,
    ResultNotReadyError,
    ResultVersionConflictError,
    StoredClass,
    Submission,
)
from app.jobs.store import new_id
from app.settings import Settings
from app.storage import (
    AudioLimits,
    AudioProbe,
    AudioStorage,
    AudioTooLargeError,
    InvalidAudioDurationError,
    ReceivedAudio,
    UnsupportedAudioError,
    receive_audio,
)


def get_store(request: Request) -> JobStore:
    store = request.app.state.store
    if store is None:
        raise ApiError(503, ErrorCode.SERVICE_UNAVAILABLE)
    return store


Store = Annotated[JobStore, Depends(get_store)]


def get_submitter(principal: CurrentPrincipal) -> Principal:
    """A teacher or the service credential. As a dependency, 403 comes before a 422 of the body."""
    if not can_submit(principal):
        raise ApiError(403, ErrorCode.FORBIDDEN)
    return principal


Submitter = Annotated[Principal, Depends(get_submitter)]

router = APIRouter(prefix="/v1", dependencies=[Depends(get_principal)])
operation_router = APIRouter(tags=["operation"])
"""Health and readiness: no credential and no class data (spec service-operation)."""

ClassId = Annotated[Identifier, Path(description="Unknown or malformed ids answer 404")]
JobId = Annotated[Identifier, Path(description="Unknown or malformed ids answer 404")]


def get_reviewer(class_id: ClassId, principal: CurrentPrincipal, store: Store) -> Principal:
    """A teacher who teaches the class. As a dependency, 404 and 403 come before a 422 of the body.

    Who cannot see the class gets 404, like an unknown class; a participant who does not teach it,
    such as a student, 403.
    """
    stored = _visible_class(store, principal, class_id)
    if not teaches(principal, stored):
        raise ApiError(403, ErrorCode.FORBIDDEN)
    return principal


def _errors(*statuses: int) -> dict[int | str, dict[str, Any]]:
    descriptions = {
        401: "Missing, expired or invalid credential (`unauthenticated`)",
        403: "Operation not allowed on a class the caller can see (`forbidden`)",
        404: "Unknown resource or one the caller cannot see (`resource_not_available`)",
        409: "Conflict with the current state",
        413: "Audio larger than allowed (`audio_too_large`)",
        415: "Audio format not supported (`unsupported_audio`)",
        422: "Invalid request",
        500: "Unexpected error (`internal_error`)",
        503: "Transient unavailability (`service_unavailable`, retryable)",
    }
    common = (401, 403, 404, 422, 500, 503)
    return {
        code: {"model": ErrorResponse, "description": descriptions[code]}
        for code in sorted({*common, *statuses})
    }


@router.post(
    "/classes",
    operation_id="submitClass",
    status_code=status.HTTP_202_ACCEPTED,
    response_model=ClassAccepted,
    summary="Submit the audio and metadata of a class",
    description=(
        "Creates the class and its processing job and answers without waiting for the "
        "processing. Allowed to a teacher or to the CoTeach service credential. 409 "
        "`idempotency_conflict` when the Idempotency-Key was used with other content; 413 "
        "`audio_too_large` above the configured size; 415 `unsupported_audio` when the content "
        "is not Opus, MP3 or AAC audio; 422 `invalid_participants`, `invalid_consent_reference` "
        "or `invalid_request` for the metadata, and `invalid_audio_duration` when the audio is "
        "shorter or longer than the configured limits."
    ),
    responses=_errors(403, 409, 413, 415),
)
def submit_class(
    audio: Annotated[UploadFile, File(description="Audio of the class")],
    metadata: Annotated[Json[ClassMetadata], Form(description="ClassMetadata serialized as JSON")],
    idempotency_key: Annotated[
        str | None,
        Header(
            alias="Idempotency-Key",
            min_length=1,
            max_length=128,
            description="Same key and content return the same class; same key, other content: 409",
        ),
    ] = None,
    *,
    principal: Submitter,
    store: Store,
    request: Request,
) -> ClassAccepted:
    # Order of the errors (contract): 401 and 403, 422 of the metadata (both before this body
    # runs), 413, 415, 422 invalid_audio_duration and, last, 409 idempotency_conflict.
    settings: Settings = request.app.state.settings
    storage: AudioStorage = request.app.state.storage
    received = _receive(audio, storage, request.app.state.probe, settings)
    idempotency = (
        Idempotency(idempotency_key, _fingerprint(received, metadata)) if idempotency_key else None
    )
    try:
        if idempotency is not None:
            previous = store.find_submission(principal.subject, idempotency.key)
            if previous is not None:
                return _same_submission(store, previous, idempotency)
        audio_id = new_id("audio")
        storage_key = storage.commit(received.temporary_key, audio_id)
    finally:
        # Still there only when nothing was committed: a replay, a conflict or an error.
        storage.delete(received.temporary_key)

    received_at = datetime.now(UTC)
    asset = AudioAsset(
        audio_id=audio_id,
        storage_key=storage_key,
        format=received.format,
        size_bytes=received.size_bytes,
        duration_seconds=received.duration_seconds,
        sha256=received.sha256,
        received_at=received_at,
        expires_at=received_at + timedelta(days=settings.audio_retention_days),
    )
    try:
        stored = store.create_class(metadata, principal.subject, asset, idempotency)
    except IdempotencyKeyTakenError:
        # An identical request with the same key won the race: answer as a replay of it.
        storage.delete(storage_key)
        previous = store.find_submission(principal.subject, idempotency.key)
        if previous is None:
            # The winning class disappeared in between: nothing to replay, a 500 is honest.
            raise
        return _same_submission(store, previous, idempotency)
    except ClassNotConfirmedError as error:
        # The audio stays: the class may exist. Repeating with the same key finds or creates it.
        raise ApiError(503, ErrorCode.SERVICE_UNAVAILABLE) from error
    except BaseException:
        storage.delete(storage_key)
        raise
    return ClassAccepted(class_id=stored.class_id, job_id=stored.job_id, state=JobState.QUEUED)


def _receive(
    audio: UploadFile, storage: AudioStorage, probe: AudioProbe, settings: Settings
) -> ReceivedAudio:
    limits = AudioLimits(
        max_bytes=settings.upload_max_bytes,
        min_seconds=settings.upload_min_seconds,
        max_seconds=settings.upload_max_seconds,
    )
    try:
        return receive_audio(audio.file, storage, probe, limits)
    except AudioTooLargeError as error:
        raise ApiError(413, ErrorCode.AUDIO_TOO_LARGE) from error
    except UnsupportedAudioError as error:
        raise ApiError(415, ErrorCode.UNSUPPORTED_AUDIO) from error
    except InvalidAudioDurationError as error:
        raise ApiError(422, ErrorCode.INVALID_AUDIO_DURATION) from error


def _fingerprint(received: ReceivedAudio, metadata: ClassMetadata) -> str:
    """sha256 of the audio and of the normalized metadata: what makes two submissions equal."""
    content = {"audio_sha256": received.sha256, "metadata": metadata.model_dump(mode="json")}
    normalized = json.dumps(content, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def _same_submission(
    store: JobStore, previous: Submission, idempotency: Idempotency
) -> ClassAccepted:
    if previous.fingerprint != idempotency.fingerprint:
        raise ApiError(409, ErrorCode.IDEMPOTENCY_CONFLICT)
    job = store.get_job(previous.job_id)
    state = job.state if job is not None else JobState.QUEUED
    return ClassAccepted(class_id=previous.class_id, job_id=previous.job_id, state=state)


@router.get(
    "/classes",
    operation_id="listClasses",
    response_model=ClassList,
    summary="Classes visible to the caller, most recent first",
    description=(
        "Who submitted a class and the teacher who teaches it see it in any state; student "
        "participants only once its result is published. Not paginated."
    ),
    responses=_errors(),
)
def list_classes(principal: CurrentPrincipal, store: Store) -> ClassList:
    return ClassList(classes=store.list_classes(principal))


@router.get(
    "/classes/{class_id}",
    operation_id="getClass",
    response_model=ClassDetail,
    summary="A class visible to the caller, with its participants",
    description="Classes the caller cannot see answer 404, like unknown ones.",
    responses=_errors(),
)
def get_class(class_id: ClassId, principal: CurrentPrincipal, store: Store) -> ClassDetail:
    detail = store.get_class_detail(class_id, principal)
    if detail is None:
        raise _not_available()
    return detail


@router.get(
    "/jobs/{job_id}",
    operation_id="getJob",
    response_model=Job,
    summary="State and stage of a processing job",
    responses=_errors(),
)
def get_job(job_id: JobId, principal: CurrentPrincipal, store: Store) -> Job:
    job = store.get_job(job_id)
    if job is None:
        raise _not_available()
    _visible_class(store, principal, job.class_id)
    return job


@router.get(
    "/classes/{class_id}/result",
    operation_id="getClassResult",
    response_model=Result,
    summary="Result of a class visible to the caller",
    description=(
        "Teachers of the class see the draft; students only the published version. 409 "
        "`result_not_ready` while the job has not finished."
    ),
    responses=_errors(409),
)
def get_class_result(class_id: ClassId, principal: CurrentPrincipal, store: Store) -> Result:
    stored = _visible_class(store, principal, class_id)
    result = store.get_result(class_id)
    if not teaches(principal, stored):
        # Students only see the published version; a draft does not exist for them.
        if result is None or result.publication.status != PublicationStatus.PUBLISHED:
            raise _not_available()
        return result
    if result is None:
        raise ApiError(409, ErrorCode.RESULT_NOT_READY)
    return result


@router.patch(
    "/classes/{class_id}/review",
    operation_id="reviewClassResult",
    response_model=Result,
    summary="Correct the result and create a new version",
    description=(
        "Each section sent replaces that whole section; absent ones are kept. 409 "
        "`result_already_published` when the result is published, which closes it to "
        "corrections; 409 `result_version_conflict` when expected_result_version is stale; 422 "
        "`invalid_review_changes` for an invalid change or reference."
    ),
    responses=_errors(403, 409),
)
def review_class_result(
    class_id: ClassId,
    request: ReviewRequest,
    principal: Annotated[Principal, Depends(get_reviewer)],
    store: Store,
) -> Result:
    try:
        return store.review(
            class_id,
            request.expected_result_version,
            request.changes,
            reviewed_by=principal.subject,
            now=datetime.now(UTC),
        )
    except ResultNotReadyError as error:
        raise ApiError(409, ErrorCode.RESULT_NOT_READY) from error
    except ResultAlreadyPublishedError as error:
        raise ApiError(409, ErrorCode.RESULT_ALREADY_PUBLISHED) from error
    except ResultVersionConflictError as error:
        raise ApiError(409, ErrorCode.RESULT_VERSION_CONFLICT) from error
    except InvalidReviewChangesError as error:
        raise ApiError(422, ErrorCode.INVALID_REVIEW_CHANGES) from error


@router.post(
    "/classes/{class_id}/approve",
    operation_id="approveClassResult",
    response_model=ApprovalResponse,
    summary="Approve and publish a version of the result",
    description="409 `result_version_conflict` when expected_result_version is stale.",
    responses=_errors(403, 409),
)
def approve_class_result(
    class_id: ClassId,
    request: ApproveRequest,
    principal: Annotated[Principal, Depends(get_reviewer)],
    store: Store,
) -> ApprovalResponse:
    try:
        publication = store.approve(class_id, request.expected_result_version, datetime.now(UTC))
    except ResultNotReadyError as error:
        raise ApiError(409, ErrorCode.RESULT_NOT_READY) from error
    except ResultVersionConflictError as error:
        raise ApiError(409, ErrorCode.RESULT_VERSION_CONFLICT) from error
    return ApprovalResponse(class_id=class_id, publication=publication)


@operation_router.get(
    "/health",
    operation_id="getHealth",
    response_model=Health,
    summary="The api process is alive",
    description="Answers 200 while the process runs, even if a dependency is down.",
)
def get_health() -> Health:
    return Health(status="ok")


@operation_router.get(
    "/ready",
    operation_id="getReadiness",
    response_model=Readiness,
    summary="The dependencies of the api are available",
    description=(
        "503 with the same body when a dependency, such as the database, is not available. "
        "Never includes credentials or connection strings."
    ),
    responses={503: {"model": Readiness, "description": "A dependency is not available"}},
)
def get_readiness(request: Request) -> JSONResponse:
    ok = database_available(request.app.state.engine)
    body = Readiness(
        status="ready" if ok else "unavailable",
        dependencies={"database": DependencyStatus.OK if ok else DependencyStatus.UNAVAILABLE},
    )
    return JSONResponse(body.model_dump(mode="json"), status_code=200 if ok else 503)


def _not_available() -> ApiError:
    return ApiError(404, ErrorCode.RESOURCE_NOT_AVAILABLE)


def _visible_class(store: JobStore, principal: Principal, class_id: str) -> StoredClass:
    """The class if the caller can see it; unknown and foreign classes answer the same 404."""
    stored = store.get_class(class_id)
    if stored is None or not can_see(principal, stored):
        raise _not_available()
    return stored
