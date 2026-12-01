"""Access to a class, resolved on the server from the token and the participants (ADR-0004).

The rules on a stored class live in app.jobs.classes, which the JobStore also uses for the class
list and detail.
"""

from __future__ import annotations

from app.auth.principal import Principal, Role
from app.jobs.classes import can_see, teaches

__all__ = ["can_see", "can_submit", "teaches"]

SUBMITTER_ROLES = frozenset({Role.TEACHER, Role.SERVICE})


def can_submit(principal: Principal) -> bool:
    return principal.role in SUBMITTER_ROLES
