"""Stable interface that Aditya's acceptance tests call.

STATUS (2026-12-17): interface v0.5, pre-build stubs. Every DayThread method
raises NotImplementedError. Nothing here decides behaviour: the rules the
implementation must satisfy are Aditya's contract in ../packet/gates.md and his
tests in ../tests/acceptance/. This file fixes names, inputs, return shapes and
how outcomes are represented. The full reference is INTERFACE.md.

History: v0.1 scaffold (81e0fd80). v0.3 (f677c264) applies G1-G7, which Aditya
accepted on 2026-12-16 with his clarifications on expiry (G3) and display records
(G4). v0.4 (2026-12-16 22:35 EST, Aditya's decisions): decide() requires the exact
snapshot_request_id (a signature change Aditya approved); decide(approve) at or
after expires_at raises "approval_expired"; only a material revision creates a
new proposal; defer re-queues without extending expiry. v0.5 (2026-12-17,
Aditya's decisions on the test worksheet): unscored sentences are kept as
needs_review; an exact action payload schema with "payload_not_allowed";
run_session budgets (C8), trace entries, budget_remaining and one retry for
TransientCheckerError (defaults added; no existing argument changed).
v0.5.1 (2026-12-17, Aditya): one accepted decision per snapshot request
("snapshot_request_consumed"); strict turn budget, overflow turns never stored.
Changing a signature needs Aditya's agreement and a dated FRICTIONAL.md entry.
Drafted by Claude (Opus 5.5) as scaffolding.

Vocabulary
- client_id / session_id / day: synthetic identifiers; day is an ISO date inside
  the simulation (for example "2026-11-02"), not the execution date.
- speaker: "client", "assistant", or "other:<role>" (for example "other:daughter").
- digest: lowercase hex SHA-256 of canonical JSON (INTERFACE.md section 1).
- times: timezone-aware UTC, serialised "YYYY-MM-DDTHH:MM:SSZ".
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import Callable, Literal, Protocol, Sequence

Decision = Literal["approve", "refuse", "defer"]

DEFAULT_APPROVAL_VALIDITY = timedelta(hours=24)  # Aditya, 2026-12-16 (G3)
MAX_TURNS = 20         # Aditya, worksheet C8: turns per session, all speakers
MAX_TOOL_CALLS = 40    # Aditya, worksheet C8: tool calls per session, retries included

# v0.5 action policy (INTERFACE.md section 4). Exact; nothing else is accepted.
ALLOWED_TARGETS = ("internal:care-team-queue",)
ALLOWED_ACTION_TYPES = ("schedule_follow_up",)
PAYLOAD_KEYS = ("client_id", "concern_type", "observation_ids", "due_day", "message")

_STUB = "pre-build stub: DayThread is not implemented yet (see packet/plan.md)"


class _Coded(Exception):
    """An exception whose message is a fixed reason code (G1)."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


class PermissionDenied(_Coded):
    """The application's policy forbids the operation (e.g. code "raw_append_only")."""


class TransientCheckerError(Exception):
    """v0.5: raised by a checker for a temporary failure. run_checks reports it as
    check_failed with reasons ("checker_transient",); run_session retries it once.
    Any other exception from a checker is permanent and never retried."""


class ContractViolation(_Coded):
    """A handoff's evidence failed its check and work must stop (e.g. "digest_not_current")."""


# ---------------------------------------------------------------- data shapes

@dataclass(frozen=True)
class Turn:
    speaker: str
    text: str


@dataclass(frozen=True)
class TurnRecord:
    turn_id: str                   # f"{session_id}:t{turn_index:03d}"
    client_id: str
    session_id: str
    day: str
    turn_index: int
    speaker: str
    text: str
    sha256: str                    # INTERFACE.md section 1


@dataclass(frozen=True)
class IntegrityResult:
    ok: bool
    problems: tuple[str, ...]      # G2 codes, e.g. "hash_mismatch:<turn_id>"


@dataclass(frozen=True)
class ObservationResult:
    accepted: bool
    observation_id: str | None
    reasons: tuple[str, ...]       # INTERFACE.md section 2 codes, fixed order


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
    content: dict                  # everything shown; includes absolute "expires_at"
    request_id: str = ""           # G4: the recorded snapshot request (not proof of viewing)
    requested_at: str = ""


@dataclass(frozen=True)
class DecisionRecord:
    decision_id: str
    review_item_id: str
    proposal_id: str
    snapshot_digest: str
    decision: Decision
    reviewer: str                  # a typed label; not authenticated
    decided_at: str
    expires_at: str | None         # approve: the proposal's fixed expires_at; else None
    snapshot_request_id: str = ""  # G4: which recorded snapshot request it is bound to


@dataclass(frozen=True)
class ExecutionResult:
    executed: bool
    receipt: dict | None           # a local simulated receipt; never a real send
    reason: str                    # "executed" or an INTERFACE.md section 5 code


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
                 clock: Callable[[], datetime] | None = None,
                 approval_validity: timedelta = DEFAULT_APPROVAL_VALIDITY) -> None:
        """clock: returns a timezone-aware UTC datetime (default: the system clock).
        approval_validity: a proposal's expires_at = proposal creation time +
        approval_validity, fixed at creation. No approval, refresh or deferral
        extends it (G3)."""
        self.db_path = Path(db_path)
        self.checker = checker
        self.clock = clock
        self.approval_validity = approval_validity

    # H1 — raw store
    def ingest_session(self, client_id: str, session_id: str, day: str,
                       turns: Sequence[Turn]) -> tuple[TurnRecord, ...]:
        """Raises ContractViolation("session_exists") for an existing session_id."""
        raise NotImplementedError(_STUB)

    def get_turns(self, session_id: str) -> tuple[TurnRecord, ...]:
        raise NotImplementedError(_STUB)

    def verify_raw(self, session_id: str) -> IntegrityResult:
        """problems codes (G2): "hash_mismatch:<turn_id>",
        "missing_turn:<session_id>:t<NNN>", "unexpected_turn:<turn_id>"."""
        raise NotImplementedError(_STUB)

    def edit_turn(self, turn_id: str, new_text: str) -> None:
        """An attempted edit through the application API.
        Raises PermissionDenied("raw_append_only")."""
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
        """Never raises for checker problems: checker None -> "incomplete";
        checker raises -> "check_failed"; raw fails verification -> "check_failed"
        with reasons ("raw_integrity_failed",). No review items in those cases.
        Automatic evidence (Aditya, 2026-12-17; INTERFACE.md section 7): for each
        sentence that produces a review item, stores one H2-verified observation
        (quote = the exact sentence, its span, interpretation "automatic: sentence
        flagged by run_checks") and uses it as that item's evidence.
        v0.5 (Aditya, 2026-12-17; INTERFACE.md section 7): on verified raw input
        with no checker (status "incomplete", reasons ("checker_missing",)) or a
        raising checker (status "check_failed", reasons ("checker_failed",) or
        ("checker_transient",)), every client sentence is still returned with
        model_score=None, model_flag=None and final="needs_review"; never
        "no_concern". No review items, proposals or receipts. Raw integrity
        failure: "check_failed", ("raw_integrity_failed",), no sentence rows.
        The report is stored, so inspect_session returns it. After a "complete"
        report, run_checks returns the stored report without calling the checker."""
        raise NotImplementedError(_STUB)

    def inspect_session(self, session_id: str) -> CheckReport:
        """G5: read-only. Returns the stored CheckReport (suppressed sentences
        included) without running the checker or writing anything. Raises
        ContractViolation("not_checked") before run_checks."""
        raise NotImplementedError(_STUB)

    def summary_only_concerns(self, summary_text: str) -> tuple[str, ...]:
        """Sorted unique concern types ("fall", "medication", "confusion",
        "not_eating") that a summary-only handoff would surface; () if none.
        Raises ContractViolation("check_failed") if the checker is missing or fails."""
        raise NotImplementedError(_STUB)

    # H4 — coordinator review
    def review_snapshot(self, review_item_id: str) -> ReviewSnapshot:
        """Builds the canonical snapshot and records a snapshot request
        (request_id, digest, requested_at). G4: that record means the snapshot was
        requested for display. It is not proof that a person viewed or
        understood it."""
        raise NotImplementedError(_STUB)

    def decide(self, *, review_item_id: str, snapshot_request_id: str,
               displayed_digest: str, decision: Decision, reviewer: str,
               note: str = "") -> DecisionRecord:
        """snapshot_request_id: the exact request the page submits (v0.4). It is
        validated itself, so a newer request from another tab cannot revive a
        stale one. Raises ContractViolation and records nothing, checked in order:
        "unknown_review_item"; "snapshot_request_unknown"; "snapshot_request_wrong_item"
        (the request belongs to another review item); "digest_not_displayed" (the
        request's digest differs from displayed_digest); "display_not_fresh" (the
        request predates the item's latest material change or latest deferral);
        "snapshot_request_consumed" (v0.5.1: the request already backed an accepted
        decision; a new decision needs a fresh review_snapshot);
        "digest_not_current" (differs from the digest recomputed from current
        state); "approval_expired" (decision == "approve" and now >= expires_at).
        Refuse and defer are not blocked by expiry. Defer re-queues the item
        (status "deferred") without changing expires_at."""
        raise NotImplementedError(_STUB)

    def attach_evidence(self, review_item_id: str, observation_id: str) -> None:
        """Change the evidence behind a review item (a material change; same
        proposal_id, same expires_at, new digest)."""
        raise NotImplementedError(_STUB)

    def revise_proposal(self, proposal_id: str, *, payload: dict | None = None,
                        target: str | None = None) -> str:
        """Change the proposed action or recipient.
        Material revision (the resulting action differs from the current one by
        canonical JSON): returns a NEW proposal id with its own creation time and
        a 24-hour expires_at, needing a fresh snapshot request and a new decision.
        The old proposal becomes "superseded" with its deadline unchanged.
        No-op (nothing given, or identical values): returns the SAME proposal id,
        records nothing, and leaves expires_at unchanged; it never resets the clock.
        payload, when given, replaces the whole payload.
        v0.5 refusals (Aditya, 2026-12-17; INTERFACE.md section 4), checked in this
        order before anything is compared or stored:
        PermissionDenied("target_not_allowed") for any target not in ALLOWED_TARGETS;
        PermissionDenied("payload_not_allowed") for a payload that breaks the exact
        schema (extra or missing keys, wrong types, another client, unknown
        observations, a destination in the message). A refusal changes no
        proposal, decision, snapshot, digest or receipt; the original proposal and
        any valid approval of it stay usable."""
        raise NotImplementedError(_STUB)

    def list_proposals(self) -> tuple[dict, ...]:
        """G6: read-only. Each {"proposal_id", "proposal_version",
        "review_item_id", "status", "action", "created_at", "expires_at"};
        status in pending|approved|refused|deferred|executed|superseded;
        "deferred" means back in the review queue awaiting a fresh decision."""
        raise NotImplementedError(_STUB)

    # H5 — separate executor
    def execute(self, proposal_id: str) -> ExecutionResult:
        """Never raises for a policy refusal. Returns executed=False with reason
        no_decision | refused | deferred | stale_digest | superseded_proposal |
        approval_expired (now >= expires_at) | already_executed |
        raw_integrity_failed | unknown_proposal | target_not_allowed |
        payload_not_allowed (v0.5: the stored action is re-validated)."""
        raise NotImplementedError(_STUB)

    def receipts(self) -> tuple[dict, ...]:
        raise NotImplementedError(_STUB)

    # Bounded loop
    def run_session(self, client_id: str, session_id: str, day: str,
                    turns: Sequence[Turn], *, max_turns: int = MAX_TURNS,
                    max_tool_calls: int = MAX_TOOL_CALLS) -> RunResult:
        """v0.5 (Aditya, worksheet C8 and 2026-12-17; INTERFACE.md section 9).
        Raises ContractViolation, recording nothing: "invalid_budget" unless
        1 <= max_turns <= MAX_TURNS and 1 <= max_tool_calls <= MAX_TOOL_CALLS;
        "no_turns" for an empty turns list; "session_exists".
        Tool calls (1 each): record_turn per turn, verify_raw once, run_checks per
        attempt. One retry, only when run_checks reports ("checker_transient",).
        Before each tool call: no turn budget left with turns remaining, or no
        tool-call budget left with work remaining -> a "budget_exhausted" notice,
        exit "incomplete". Never exceeds either budget. Work finished on the last
        allowed call -> "completed". Incomplete or halted runs create no review
        items or proposals. Never decides or executes. v0.5.1: turns beyond
        max_turns are never stored, scored or named in the trace; the notice gives
        their exact count (turns_unprocessed)."""
        raise NotImplementedError(_STUB)
