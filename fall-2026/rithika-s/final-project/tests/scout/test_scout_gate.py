"""Human gate: proposal fingerprint and approve/refuse/defer (contract section 12). T12, T16.

Test-design choices (not spelled out in the contract text): every gate decision is
appended to runs/<run_id>/approvals.jsonl, and a deferred proposal is saved as
runs/<run_id>/pending_proposal.json.
"""

from __future__ import annotations

import dataclasses
import hashlib
import json
import re
from datetime import UTC, datetime
from pathlib import Path

import pytest
from scout_helpers import read_jsonl

from arl.scout import Approval, Citation, Dispatcher, ExitCode, Proposal, fingerprint, human_gate

RUN_ID = "gate"


def make_proposal(created_at: datetime, snippet: str = "spiders have eight legs") -> Proposal:
    return Proposal(
        question="How many legs does a spider have?",
        final_query="spider legs",
        cited=[Citation(pid="fx-p06", snippet=snippet)],
        exit_code=ExitCode.EVIDENCE_SUFFICIENT,
        trace_sha256="a" * 64,
        created_at=created_at,
    )


def decide(proposal: Proposal, decision: str) -> Approval:
    return Approval(
        fingerprint=fingerprint(proposal),
        decision=decision,
        approver="tester",
        fields_shown=["question", "final_query", "cited", "exit_code", "trace_sha256"],
        time=datetime(2026, 12, 17, 9, 0, tzinfo=UTC),
    )


@pytest.fixture()
def dispatcher(tools, runs_root: Path) -> Dispatcher:
    return Dispatcher(tools, runs_root=runs_root, run_id=RUN_ID)


def test_t12_fingerprint_ignores_timestamps() -> None:
    """T12: the same proposal built at two different times has one fingerprint."""
    a = make_proposal(datetime(2026, 12, 17, 9, 0, tzinfo=UTC))
    b = make_proposal(datetime(2027, 1, 1, 23, 59, tzinfo=UTC))
    assert fingerprint(a) == fingerprint(b)
    assert re.fullmatch(r"[0-9a-f]{64}", fingerprint(a))


def test_t12_fingerprint_changes_with_content() -> None:
    """T12 counterpart: any edit to what the human saw changes the fingerprint."""
    t = datetime(2026, 12, 17, 9, 0, tzinfo=UTC)
    assert fingerprint(make_proposal(t)) != fingerprint(make_proposal(t, snippet="six legs"))


def test_approve_writes_brief(dispatcher: Dispatcher) -> None:
    """Positive control for T16.

    Edited 2026-12-17 after the audit (finding #4, approved by Rithika): the proposal must
    carry the real sha256 of the run's trace.jsonl. The assertions are unchanged.
    """
    (dispatcher.run_dir / "trace.jsonl").write_text('{"step": 0}\n')
    trace_sha = hashlib.sha256((dispatcher.run_dir / "trace.jsonl").read_bytes()).hexdigest()
    proposal = dataclasses.replace(
        make_proposal(datetime(2026, 12, 17, 9, 0, tzinfo=UTC)), trace_sha256=trace_sha
    )
    dispatcher.set_proposal(proposal)
    outcome = human_gate(proposal, decide(proposal, "approve"), dispatcher)
    assert outcome.status == "written"
    assert outcome.brief_path == (dispatcher.run_dir / "brief.md").resolve()
    assert outcome.brief_path.is_file()


def test_t16_refuse_writes_nothing_but_is_recorded(dispatcher: Dispatcher) -> None:
    """T16: refuse -> no brief, decision recorded."""
    proposal = make_proposal(datetime(2026, 12, 17, 9, 0, tzinfo=UTC))
    dispatcher.set_proposal(proposal)
    outcome = human_gate(proposal, decide(proposal, "refuse"), dispatcher)
    assert outcome.status == "refused"
    assert outcome.brief_path is None
    assert not (dispatcher.run_dir / "brief.md").exists()
    records = read_jsonl(dispatcher.run_dir / "approvals.jsonl")
    assert records[-1]["decision"] == "refuse"
    assert records[-1]["fingerprint"] == fingerprint(proposal)


def test_t16_defer_writes_nothing_and_saves_pending(dispatcher: Dispatcher) -> None:
    """T16: defer -> no brief, proposal saved as pending."""
    proposal = make_proposal(datetime(2026, 12, 17, 9, 0, tzinfo=UTC))
    dispatcher.set_proposal(proposal)
    outcome = human_gate(proposal, decide(proposal, "defer"), dispatcher)
    assert outcome.status == "pending"
    assert outcome.brief_path is None
    assert not (dispatcher.run_dir / "brief.md").exists()
    pending = json.loads((dispatcher.run_dir / "pending_proposal.json").read_text())
    assert pending["question"] == proposal.question
    assert read_jsonl(dispatcher.run_dir / "approvals.jsonl")[-1]["decision"] == "defer"
