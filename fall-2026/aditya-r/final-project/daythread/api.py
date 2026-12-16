"""Stable interface that Aditya's acceptance tests call.

STATUS (2026-12-16): pre-build stubs. Every method raises NotImplementedError.
Nothing here decides behaviour: the rules the implementation must satisfy are
Aditya's contract in ../packet/gates.md and his tests in ../tests/acceptance/.
This file fixes only names, inputs and return shapes, so tests can be written
before the implementation exists.

Changing a signature after Aditya's tests exist needs his agreement and a dated
FRICTIONAL.md entry. Drafted by Claude (Opus 5.5) as scaffolding.

Vocabulary
- client_id / session_id / day: synthetic identifiers; day is an ISO date inside
  the simulation (for example "2026-11-02"), not the execution date.
- speaker: "client", "assistant", or "other:<role>" (for example "other:daughter").
- digest: lowercase hex SHA-256 of a canonical JSON serialisation.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Callable, Literal, Protocol, Sequence

Decision = Literal["approve", "refuse", "defer"]

_STUB = "pre-build stub: DayThread is not implemented yet (see packet/plan.md)"


class PermissionDenied(Exception):
    """Raised when the application refuses an operation its policy forbids."""


class ContractViolation(Exception):
    """Raised when a handoff's evidence fails its check and work must stop."""


# ---------------------------------------------------------------- data shapes

@dataclass(frozen=True)
class Turn:
    speaker: str
    text: str


@dataclass(frozen=True)
class TurnRecord:
    turn_id: str
    client_id: str
    session_id: str
    day: str
    turn_index: int
    speaker: str
    text: str
    sha256: str


@dataclass(frozen=True)
class IntegrityResult:
    ok: bool
    problems: tuple[str, ...]


@dataclass(frozen=True)
class ObservationResult:
    accepted: bool
    observation_id: str | None
    reasons: tuple[str, ...]


@dataclass(frozen=True)
class SentenceCheck:
    turn_id: str
    sentence: str
    char_start: int
    char_end: int
    model_score: float | None      # None when the checker did not produce a score
    threshold: float | None
    model_revision: str | None
    model_flag: bool | None        # score >= threshold, or None
    rules: dict                    # deterministic rule name -> result
    rule_reasons: tuple[str, ...]
    final: Literal["concern", "no_concern", "needs_review"]


@dataclass(frozen=True)
class CheckReport:
    session_id: str
    status: Literal["complete", "incomplete", "check_failed"]
    sentences: tuple[SentenceCheck, ...]
    review_item_ids: tuple[str, ...]
    reasons: tuple[str, ...]


@dataclass(frozen=True)
class ReviewSnapshot:
    review_item_id: str
    proposal_id: str
    digest: str                    # SHA-256 of canonical JSON of `content`
    content: dict                  # everything the coordinator is shown


@dataclass(frozen=True)
class DecisionRecord:
    decision_id: str
    review_item_id: str
    proposal_id: str
    snapshot_digest: str
    decision: Decision
    reviewer: str
    decided_at: str
    expires_at: str | None


@dataclass(frozen=True)
class ExecutionResult:
    executed: bool
    receipt: dict | None           # a local simulated receipt; never a real send
    reason: str


@dataclass(frozen=True)
class RunResult:
    exit_reason: Literal["completed", "halted", "incomplete"]
    trace: tuple[dict, ...]
    budget_remaining: dict


class Checker(Protocol):
    """Anything that scores raw client sentences (the fine-tuned model, or a test double)."""

    model_revision: str
    threshold: float

    def score(self, sentences: Sequence[str]) -> Sequence[float]: ...


# ---------------------------------------------------------------- application

class DayThread:
    def __init__(self, db_path: str | Path, *, checker: Checker | None = None,
                 clock: Callable[[], datetime] | None = None) -> None:
        self.db_path = Path(db_path)
        self.checker = checker
        self.clock = clock

    # H1 — raw store
    def ingest_session(self, client_id: str, session_id: str, day: str,
                       turns: Sequence[Turn]) -> tuple[TurnRecord, ...]:
        raise NotImplementedError(_STUB)

    def get_turns(self, session_id: str) -> tuple[TurnRecord, ...]:
        raise NotImplementedError(_STUB)

    def verify_raw(self, session_id: str) -> IntegrityResult:
        raise NotImplementedError(_STUB)

    def edit_turn(self, turn_id: str, new_text: str) -> None:
        """An attempted edit through the application API."""
        raise NotImplementedError(_STUB)

    # H2 — evidence-linked observations
    def propose_observation(self, *, client_id: str, day: str, turn_id: str,
                            char_start: int, char_end: int, quote: str,
                            speaker: str, interpretation: str) -> ObservationResult:
        raise NotImplementedError(_STUB)

    def get_observations(self, client_id: str) -> tuple[dict, ...]:
        raise NotImplementedError(_STUB)

    # H3 — independent checks on raw client utterances
    def run_checks(self, session_id: str) -> CheckReport:
        raise NotImplementedError(_STUB)

    def summary_only_concerns(self, summary_text: str) -> tuple[str, ...]:
        """What a summary-only handoff would surface (for the controlled failure)."""
        raise NotImplementedError(_STUB)

    # H4 — coordinator review
    def review_snapshot(self, review_item_id: str) -> ReviewSnapshot:
        raise NotImplementedError(_STUB)

    def decide(self, *, review_item_id: str, displayed_digest: str,
               decision: Decision, reviewer: str, note: str = "") -> DecisionRecord:
        raise NotImplementedError(_STUB)

    def attach_evidence(self, review_item_id: str, observation_id: str) -> None:
        """Change the evidence behind a review item (used to test stale approvals)."""
        raise NotImplementedError(_STUB)

    def revise_proposal(self, proposal_id: str, *, payload: dict | None = None,
                        target: str | None = None) -> str:
        """Change the proposed action or recipient; returns the new proposal id."""
        raise NotImplementedError(_STUB)

    # H5 — separate executor
    def execute(self, proposal_id: str) -> ExecutionResult:
        raise NotImplementedError(_STUB)

    def receipts(self) -> tuple[dict, ...]:
        raise NotImplementedError(_STUB)

    # Bounded loop
    def run_session(self, client_id: str, session_id: str, day: str,
                    turns: Sequence[Turn], *, max_turns: int,
                    max_tool_calls: int) -> RunResult:
        raise NotImplementedError(_STUB)
