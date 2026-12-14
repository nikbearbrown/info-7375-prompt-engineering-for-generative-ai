"""The approval gate: APPROVAL.md `## Predicate` and `## Outcomes` as one function.

decide() returns a Decision whose outcome is approve, refuse, defer or escalate, and a reason
that names the Predicate line that failed.
"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta

EXPIRY = timedelta(hours=72)
PENDING = "PENDING"


@dataclass(frozen=True)
class Approval:
    cleared_by: str
    approved_fingerprint: str
    approved_at: datetime | None
    actions: frozenset[str] = field(default_factory=frozenset)
    boards: frozenset[str] = field(default_factory=frozenset)


@dataclass(frozen=True)
class Decision:
    outcome: str
    reason: str


def decide(approval: Approval | None, current_fingerprint: str | None, now: datetime,
           action: str, boards: set[str]) -> Decision:
    if approval is None or current_fingerprint is None:
        return Decision("escalate", "approval or shortlist fingerprint could not be read")
    if approval.cleared_by.strip() in ("", PENDING) or approval.approved_fingerprint.strip() in ("", PENDING):
        return Decision("defer", "Cleared by or Approved fingerprint is still PENDING")
    if approval.approved_at is None:
        return Decision("escalate", "approval has no time; expiry cannot be checked")
    if current_fingerprint != approval.approved_fingerprint.strip().lower():
        return Decision("refuse", "predicate 2: shortlist fingerprint differs from the approved one")
    if now - approval.approved_at > EXPIRY:
        return Decision("refuse", "predicate 3: approval expired (older than 72 hours)")
    if action not in approval.actions or not set(boards) <= approval.boards:
        return Decision("refuse", "predicate 4: action or boards outside Scope")
    return Decision("approve", "every predicate line holds")
