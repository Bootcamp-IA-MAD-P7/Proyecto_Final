"""Who sees a class and how it is summarized, resolved on the server (ADR-0004).

The one visibility rule of the class list and detail (design of add-review-and-publication): who
submitted the class and the teacher who teaches it see it in any state; the participants, only
once its result is published. PostgresJobStore applies the same rule in SQL for the list.
"""

from __future__ import annotations

from datetime import datetime

from app.auth.principal import Principal, Role
from app.contract import ClassSummary, JobState, ParticipantRole, Review
from app.jobs.review import ResultHeader
from app.jobs.store import StoredClass


def can_see(principal: Principal, stored: StoredClass) -> bool:
    """Who submitted the class, or a participant whose participant_id is the token subject."""
    return principal.subject == stored.submitted_by or any(
        participant.participant_id == principal.subject
        for participant in stored.metadata.participants
    )


def teaches(principal: Principal, stored: StoredClass) -> bool:
    """Sees the draft and may review and approve: a teacher who submitted or teaches the class.

    It needs the teacher role in the token: the role sent in the metadata never grants
    permissions on its own, and the CoTeach service credential only creates the class.
    """
    if principal.role != Role.TEACHER:
        return False
    return principal.subject == stored.submitted_by or any(
        participant.participant_id == principal.subject
        and participant.role == ParticipantRole.TEACHER
        for participant in stored.metadata.participants
    )


def lists_class(principal: Principal, stored: StoredClass, published: bool) -> bool:
    """Whether the class is in the caller's list and detail: in any state for who submitted or
    teaches it, and for the other participants only once it is published."""
    if principal.subject == stored.submitted_by or teaches(principal, stored):
        return True
    return published and can_see(principal, stored)


def summarize(
    *,
    class_id: str,
    job_id: str,
    external_class_id: str,
    submitted_at: datetime,
    job_state: JobState,
    header: ResultHeader | None,
) -> ClassSummary:
    """The contract summary of a class: its job and, if it has a result, its current version,
    review and publication."""
    return ClassSummary(
        class_id=class_id,
        job_id=job_id,
        external_class_id=external_class_id,
        submitted_at=submitted_at,
        job_state=job_state,
        result_version=header.result_version if header else None,
        review=Review(status=header.review_status, review_due_at=header.review_due_at)
        if header
        else None,
        publication=header.publication() if header else None,
    )
