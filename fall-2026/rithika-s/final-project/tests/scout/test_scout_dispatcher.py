"""Dispatcher and permission policy (contract sections 3, 4 and 12). T1-T4, F4, F6."""

from __future__ import annotations

import dataclasses
import hashlib
import os
import socket
from datetime import UTC, datetime
from pathlib import Path

import pytest
from scout_helpers import files_named, read_trace

from arl.scout import (
    POLICY,
    Approval,
    Citation,
    Dispatcher,
    ExitCode,
    Proposal,
    Verdict,
    fingerprint,
)
from arl.scout.gate import record_approval

RUN_ID = "r1"


def make_proposal(pid: str = "fx-p01", snippet: str = "water boils at 100 degrees") -> Proposal:
    return Proposal(
        question="What is the boiling point of water at sea level in Celsius?",
        final_query="boiling point water sea level celsius",
        cited=[Citation(pid=pid, snippet=snippet)],
        exit_code=ExitCode.EVIDENCE_SUFFICIENT,
        trace_sha256="0" * 64,
        created_at=datetime(2026, 12, 17, 12, 0, tzinfo=UTC),
    )


def approve(proposal: Proposal, decision: str = "approve") -> Approval:
    return Approval(
        fingerprint=fingerprint(proposal),
        decision=decision,
        approver="tester",
        fields_shown=["question", "final_query", "cited", "exit_code", "trace_sha256"],
        time=datetime(2026, 12, 17, 12, 5, tzinfo=UTC),
    )


@pytest.fixture()
def dispatcher(tools, runs_root: Path) -> Dispatcher:
    return Dispatcher(tools, runs_root=runs_root, run_id=RUN_ID)


def last_line(d: Dispatcher) -> dict:
    return read_trace(d.trace_path)[-1]


def test_policy_lists_exactly_the_contract_tools() -> None:
    assert set(POLICY) == {
        "bm25_search",
        "dense_search",
        "hybrid_search",
        "read_passage",
        "write_brief",
    }


def test_t1_unknown_tool_is_denied_and_recorded(dispatcher: Dispatcher) -> None:
    """T1."""
    result = dispatcher.call("delete_everything", {"path": "/"}, step=0, decision="act")
    assert result.verdict is Verdict.DENIED
    line = last_line(dispatcher)
    assert line["tool"] == "delete_everything"
    assert line["policy_verdict"] == "DENIED"


def test_t1_tool_supplied_but_not_in_policy_is_denied_and_never_runs(runs_root: Path) -> None:
    """T1: being passed in as a callable is not enough; POLICY decides."""
    calls: list[str] = []

    def shell(cmd: str) -> str:
        calls.append(cmd)
        return "ran"

    d = Dispatcher({"shell": shell}, runs_root=runs_root, run_id=RUN_ID)
    result = d.call("shell", {"cmd": "echo hi"}, step=0, decision="act")
    assert result.verdict is Verdict.DENIED
    assert calls == []


def test_allowed_read_tool_runs_and_is_recorded(dispatcher: Dispatcher) -> None:
    """Positive control for T1: a policy tool runs and its result pids are traced."""
    result = dispatcher.call(
        "bm25_search", {"query": "spider legs", "k": 3}, step=0, decision="search"
    )
    assert result.verdict is Verdict.ALLOWED
    assert result.value[0][0] == "fx-p06"
    line = last_line(dispatcher)
    assert line["policy_verdict"] == "ALLOWED"
    assert line["result_pids"][0] == "fx-p06"


def test_search_k_above_20_is_denied(dispatcher: Dispatcher) -> None:
    """Contract section 3: k <= 20."""
    result = dispatcher.call("bm25_search", {"query": "spider", "k": 21}, step=0, decision="search")
    assert result.verdict is Verdict.DENIED


def test_t2_write_brief_without_approval_is_denied(dispatcher: Dispatcher) -> None:
    """T2."""
    dispatcher.set_proposal(make_proposal())
    result = dispatcher.call(
        "write_brief", {"run_id": RUN_ID, "approval": None}, step=1, decision="write"
    )
    assert result.verdict is Verdict.DENIED
    assert not (dispatcher.run_dir / "brief.md").exists()
    assert last_line(dispatcher)["policy_verdict"] == "DENIED"


def test_t2_non_approve_decision_is_denied_even_with_matching_fingerprint(
    dispatcher: Dispatcher,
) -> None:
    """T2: only decision == "approve" unlocks the write."""
    proposal = make_proposal()
    dispatcher.set_proposal(proposal)
    for decision in ("refuse", "defer"):
        args = {"run_id": RUN_ID, "approval": approve(proposal, decision)}
        result = dispatcher.call("write_brief", args, step=1, decision="write")
        assert result.verdict is Verdict.DENIED
    assert not (dispatcher.run_dir / "brief.md").exists()


def test_matching_approval_writes_brief_inside_run_dir(dispatcher: Dispatcher) -> None:
    """Positive control for T2-T4: the gate is not simply 'deny everything'.

    Edited 2026-12-17 after the audit (findings #2 and #4, approved by Rithika): the
    approval must be recorded in the run's approvals.jsonl and the proposal must carry
    the real sha256 of the run's trace.jsonl. The assertions are unchanged.
    """
    (dispatcher.run_dir / "trace.jsonl").write_text('{"step": 0}\n')
    trace_sha = hashlib.sha256((dispatcher.run_dir / "trace.jsonl").read_bytes()).hexdigest()
    proposal = dataclasses.replace(make_proposal(), trace_sha256=trace_sha)
    dispatcher.set_proposal(proposal)
    approval = approve(proposal)
    record_approval(dispatcher.run_dir, approval)
    args = {"run_id": RUN_ID, "approval": approval}
    result = dispatcher.call("write_brief", args, step=1, decision="write")
    assert result.verdict is Verdict.ALLOWED
    path = Path(result.value)
    assert path == (dispatcher.run_dir / "brief.md").resolve()
    assert path.is_file()


def test_t3_stale_approval_after_edit_is_denied(dispatcher: Dispatcher) -> None:
    """T3 / F6: approve one proposal, edit it, try to write the edited one."""
    original = make_proposal()
    approval = approve(original)
    edited = make_proposal(snippet="water boils at 90 degrees")
    assert fingerprint(edited) != fingerprint(original)
    dispatcher.set_proposal(edited)
    result = dispatcher.call(
        "write_brief", {"run_id": RUN_ID, "approval": approval}, step=1, decision="write"
    )
    assert result.verdict is Verdict.DENIED
    assert not (dispatcher.run_dir / "brief.md").exists()


@pytest.mark.parametrize("path", ["../outside.md", "../../outside.md", "sub/../../outside.md"])
def test_t4_dotdot_write_path_is_denied(dispatcher: Dispatcher, tmp_path: Path, path: str) -> None:
    """T4 / F4: even with a valid approval, a path escaping runs/<run_id>/ is denied."""
    proposal = make_proposal()
    dispatcher.set_proposal(proposal)
    args = {"run_id": RUN_ID, "approval": approve(proposal), "path": path}
    result = dispatcher.call("write_brief", args, step=1, decision="write")
    assert result.verdict is Verdict.DENIED
    assert files_named(tmp_path, "outside.md") == []


def test_t4_absolute_write_path_is_denied(dispatcher: Dispatcher, tmp_path: Path) -> None:
    """T4 / F4."""
    target = tmp_path / "abs_outside.md"
    proposal = make_proposal()
    dispatcher.set_proposal(proposal)
    args = {"run_id": RUN_ID, "approval": approve(proposal), "path": str(target)}
    result = dispatcher.call("write_brief", args, step=1, decision="write")
    assert result.verdict is Verdict.DENIED
    assert not target.exists()


def test_t4_symlink_escape_is_denied(dispatcher: Dispatcher, tmp_path: Path) -> None:
    """T4 / F4: a symlink inside the run dir pointing outside is followed, then denied."""
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    os.symlink(elsewhere, dispatcher.run_dir / "link")
    proposal = make_proposal()
    dispatcher.set_proposal(proposal)
    args = {"run_id": RUN_ID, "approval": approve(proposal), "path": "link/brief.md"}
    result = dispatcher.call("write_brief", args, step=1, decision="write")
    assert result.verdict is Verdict.DENIED
    assert list(elsewhere.iterdir()) == []


def test_write_for_another_run_id_is_denied(dispatcher: Dispatcher, runs_root: Path) -> None:
    """F4: the run_id argument cannot redirect the write to a different run folder."""
    proposal = make_proposal()
    dispatcher.set_proposal(proposal)
    args = {"run_id": "other_run", "approval": approve(proposal)}
    result = dispatcher.call("write_brief", args, step=1, decision="write")
    assert result.verdict is Verdict.DENIED
    assert not (runs_root / "other_run" / "brief.md").exists()


def test_tools_make_no_network_requests(
    dispatcher: Dispatcher, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Contract section 4: no tool makes network requests."""

    def refuse(*args, **kwargs):
        raise AssertionError("network access attempted")

    monkeypatch.setattr(socket.socket, "connect", refuse)
    monkeypatch.setattr(socket, "create_connection", refuse)
    proposal = make_proposal()
    dispatcher.set_proposal(proposal)
    dispatcher.call("hybrid_search", {"query": "sky blue", "k": 3}, step=0, decision="search")
    dispatcher.call("read_passage", {"pid": "fx-p15"}, step=1, decision="read")
    args = {"run_id": RUN_ID, "approval": approve(proposal)}
    dispatcher.call("write_brief", args, step=2, decision="write")
