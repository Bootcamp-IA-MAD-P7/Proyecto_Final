"""Review of a result: the rules of a correction that depend on the class, shared by the stores.

Design of add-review-and-publication («Corrección versionada»): the sections sent replace the
current ones, the speaker assignments are applied afterwards on the resulting transcript, and the
result must keep the guarantees the contract gives about the one produced by the worker.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from app.contract import (
    Analysis,
    ClassMetadata,
    Publication,
    PublicationMode,
    PublicationStatus,
    Result,
    Review,
    ReviewChanges,
    ReviewStatus,
    Transcript,
)


class ResultNotReadyError(LookupError):
    """The class has no result yet: its job has not finished."""


class ResultAlreadyPublishedError(Exception):
    """The result is published, which closes it to corrections (PRD DEC-08)."""


class ResultVersionConflictError(Exception):
    """expected_result_version is not the current version of the result."""


class InvalidReviewChangesError(ValueError):
    """The changes are not valid for the class: nothing is saved."""


@dataclass(frozen=True)
class ResultVersion:
    """Immutable content of a version: version 1 comes from the ai, the next ones from teachers."""

    result_version: int
    transcript: Transcript
    analysis: Analysis
    origin: str
    """`ai` or `teacher`."""
    created_by: str | None
    """Subject of the teacher's token; None for the ai."""
    created_at: datetime


ORIGIN_AI = "ai"
ORIGIN_TEACHER = "teacher"


@dataclass(frozen=True)
class ResultHeader:
    """The row locked by corrections and publications: current version, review and publication."""

    class_id: str
    schema_version: str
    result_version: int
    review_status: ReviewStatus
    review_due_at: datetime
    published_version: int | None = None
    published_at: datetime | None = None
    publication_mode: PublicationMode | None = None

    @property
    def published(self) -> bool:
        return self.published_version is not None

    def publication(self) -> Publication:
        return Publication(
            status=PublicationStatus.PUBLISHED if self.published else PublicationStatus.UNPUBLISHED,
            result_version=self.published_version,
            published_at=self.published_at,
            mode=self.publication_mode,
        )


def header_of(result: Result) -> ResultHeader:
    """The header saved with the first version of a result."""
    return ResultHeader(
        class_id=result.class_id,
        schema_version=result.schema_version,
        result_version=result.result_version,
        review_status=result.review.status,
        review_due_at=result.review.review_due_at,
        published_version=result.publication.result_version,
        published_at=result.publication.published_at,
        publication_mode=result.publication.mode,
    )


def compose(header: ResultHeader, version: ResultVersion) -> Result:
    """The contract Result: the content of the current version with the state of the header."""
    return Result(
        schema_version=header.schema_version,
        class_id=header.class_id,
        result_version=version.result_version,
        transcript=version.transcript,
        analysis=version.analysis,
        review=Review(status=header.review_status, review_due_at=header.review_due_at),
        publication=header.publication(),
    )


def check_reviewable(header: ResultHeader | None, expected_version: int) -> ResultHeader:
    """Errors of a correction in the order of the contract, before its class rules."""
    if header is None:
        raise ResultNotReadyError
    if header.published:
        raise ResultAlreadyPublishedError
    if header.result_version != expected_version:
        raise ResultVersionConflictError
    return header


def check_approvable(header: ResultHeader | None, expected_version: int) -> bool:
    """Errors of an approval in the order of the contract. True when it is already published.

    Approving again the published version returns that publication unchanged.
    """
    if header is None:
        raise ResultNotReadyError
    if header.result_version != expected_version:
        raise ResultVersionConflictError
    return header.published


def apply_changes(
    current: ResultVersion, changes: ReviewChanges, metadata: ClassMetadata
) -> tuple[Transcript, Analysis]:
    """Transcript and analysis of the next version. Raises InvalidReviewChangesError."""
    transcript = changes.transcript or current.transcript
    analysis = changes.analysis or current.analysis
    if changes.speaker_assignments is not None:
        transcript = _assign(transcript, changes)
    _check_transcript(transcript, metadata)
    return transcript, analysis


def _assign(transcript: Transcript, changes: ReviewChanges) -> Transcript:
    assignments = changes.speaker_assignments or []
    speaker_ids = [assignment.speaker_id for assignment in assignments]
    if len(set(speaker_ids)) != len(speaker_ids):
        raise InvalidReviewChangesError("A speaker is assigned twice")
    known = {speaker.speaker_id for speaker in transcript.speakers}
    if any(speaker_id not in known for speaker_id in speaker_ids):
        raise InvalidReviewChangesError("A speaker is not in the transcript")
    assigned = {assignment.speaker_id: assignment.participant_id for assignment in assignments}
    speakers = [
        speaker.model_copy(update={"participant_id": assigned[speaker.speaker_id]})
        if speaker.speaker_id in assigned
        else speaker
        for speaker in transcript.speakers
    ]
    return transcript.model_copy(update={"speakers": speakers})


def _check_transcript(transcript: Transcript, metadata: ClassMetadata) -> None:
    participants = {participant.participant_id for participant in metadata.participants}
    if len(transcript.speakers) > metadata.participant_count:
        raise InvalidReviewChangesError("More speakers than participants")
    if any(
        speaker.participant_id is not None and speaker.participant_id not in participants
        for speaker in transcript.speakers
    ):
        raise InvalidReviewChangesError("A speaker is assigned to someone outside the class")
    previous_end = 0  # start_ms is never negative (contract)
    for segment in transcript.segments:
        if segment.start_ms < previous_end:
            raise InvalidReviewChangesError("Segments out of order or overlapping")
        previous_end = segment.end_ms
