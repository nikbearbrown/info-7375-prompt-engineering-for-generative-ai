"""Regression tests for the fixes made after the independent audit (2026-12-17).

evidence/scout/audit/FINDINGS.md lists the findings; each test names the one it covers.
Retrieval behaviour is untouched by these fixes: the gate, the write boundary, rendering,
the default Verifier for CorroboratingPolicy, and the brief's provenance lines.
"""

from __future__ import annotations

import hashlib
import json
import os
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest
from scout_helpers import INJECTION_TEXT, read_trace

from arl.scout import (
    CorroboratingPolicy,
    Decision,
    Dispatcher,
    ExitCode,
    Observation,
    RulePolicy,
    Verdict,
    run_scout,
)
from arl.scout.cli import gate_run, make_policy
from arl.scout.gate import (
    AUTO_APPROVER,
    Approval,
    AutoApprovalError,
    Citation,
    Proposal,
    ask_human,
    auto_decide,
    human_gate,
    record_approval,
    render_brief,
    render_proposal,
    shown_fields,
)
from arl.scout.loop import RunResult
from arl.scout.tools import MINI_DENSE_LABEL, STANDIN_LABEL, load_fixture, make_fixture_tools
from arl.scout.toolspec import TIER_BY_DENSE_LABEL

PROTECTED = ("trace.jsonl", "state.json", "approvals.jsonl", "gate_trace.jsonl")


@pytest.fixture(scope="module")
def fixture_tools() -> dict[str, Callable[..., Any]]:
    """The real fixture-tier tools (labelled bm25 / dense-standin / hybrid)."""
    passages, _ = load_fixture()
    return make_fixture_tools(passages)


@pytest.fixture(scope="module")
def q() -> dict[str, str]:
    _, questions = load_fixture()
    return {r["qid"]: r["question"] for r in questions}


def run(question: str, tools, runs_root: Path, run_id: str, policy: Any = None, **kw):
    return run_scout(
        question,
        policy=policy or RulePolicy(),
        tools=tools,
        runs_root=runs_root,
        run_id=run_id,
        **kw,
    )


def gate_dispatcher(result: RunResult, tools, runs_root: Path) -> Dispatcher:
    """The dispatcher gate_run uses: same run folder, separate gate trace."""
    d = Dispatcher(
        tools, runs_root=runs_root, run_id=result.run_dir.name, trace_name="gate_trace.jsonl"
    )
    d.set_proposal(result.proposal)
    return d


def human_approval(result: RunResult) -> Approval:
    """An interactive approval, as ask_human builds it from a typed 'approve'."""
    return ask_human(result.proposal, input_fn=lambda _: "approve", print_fn=lambda _: None)


def snapshot(run_dir: Path) -> dict[str, bytes]:
    return {p.name: p.read_bytes() for p in sorted(run_dir.iterdir()) if p.is_file()}


def sufficient_run(fixture_tools, runs_root: Path, q, run_id: str) -> RunResult:
    result = run(q["fx-q1"], fixture_tools, runs_root, run_id)
    assert result.exit_code is ExitCode.EVIDENCE_SUFFICIENT
    return result


# --- #1: publication goes to brief.md only ---------------------------------------------


def test_1_publication_writes_brief_and_leaves_records_intact(fixture_tools, runs_root, q):
    result = sufficient_run(fixture_tools, runs_root, q, "pub")
    before = snapshot(result.run_dir)
    approval = human_approval(result)
    outcome = human_gate(
        result.proposal, approval, gate_dispatcher(result, fixture_tools, runs_root)
    )
    assert outcome.status == "written"
    assert outcome.brief_path == (result.run_dir / "brief.md").resolve()
    after = snapshot(result.run_dir)
    for name in ("trace.jsonl", "state.json"):
        assert after[name] == before[name], name
    records = [json.loads(x) for x in after["approvals.jsonl"].decode().splitlines()]
    assert len(records) == 1 and records[0]["decision"] == "approve"
    assert set(after) == set(before) | {"approvals.jsonl", "gate_trace.jsonl", "brief.md"}


@pytest.mark.parametrize("path", [*PROTECTED, "../outside.md", "sub/brief.md", "Brief.md"])
def test_1_valid_approval_cannot_write_anything_but_brief_md(fixture_tools, runs_root, q, path):
    result = sufficient_run(fixture_tools, runs_root, q, "prot")
    approval = human_approval(result)
    record_approval(result.run_dir, approval)
    d = gate_dispatcher(result, fixture_tools, runs_root)
    d.call("read_passage", {"pid": "fx-p01"})  # make gate_trace.jsonl exist too
    before = snapshot(result.run_dir)
    r = d.call("write_brief", {"run_id": d.run_id, "approval": approval, "path": path})
    assert r.verdict is Verdict.DENIED
    assert "writes only brief.md" in r.reason
    after = snapshot(result.run_dir)
    assert {k: v for k, v in after.items() if k != "gate_trace.jsonl"} == {
        k: v for k, v in before.items() if k != "gate_trace.jsonl"
    }
    assert not (runs_root / "outside.md").exists()


def test_1_existing_brief_is_never_overwritten(fixture_tools, runs_root, q):
    result = sufficient_run(fixture_tools, runs_root, q, "twice")
    approval = human_approval(result)
    d = gate_dispatcher(result, fixture_tools, runs_root)
    assert human_gate(result.proposal, approval, d).status == "written"
    first = (result.run_dir / "brief.md").read_bytes()
    r = d.call("write_brief", {"run_id": d.run_id, "approval": approval})
    assert r.verdict is Verdict.DENIED and "never overwritten" in r.reason
    assert (result.run_dir / "brief.md").read_bytes() == first


def test_1_symlinked_brief_pointing_outside_is_denied(fixture_tools, runs_root, q, tmp_path):
    result = sufficient_run(fixture_tools, runs_root, q, "link")
    outside = tmp_path / "elsewhere.md"
    os.symlink(outside, result.run_dir / "brief.md")
    approval = human_approval(result)
    record_approval(result.run_dir, approval)
    d = gate_dispatcher(result, fixture_tools, runs_root)
    r = d.call("write_brief", {"run_id": d.run_id, "approval": approval})
    assert r.verdict is Verdict.DENIED
    assert not outside.exists()


# --- #2: the approval must be a recorded interactive approval ------------------------------


def test_2_valid_interactive_approval_succeeds(fixture_tools, runs_root, q):
    result = sufficient_run(fixture_tools, runs_root, q, "ok")
    decision = gate_run(
        result,
        fixture_tools,
        runs_root,
        "human",
        input_fn=lambda _: "approve",
        print_fn=lambda _: None,
    )
    assert decision == "approve"
    assert (result.run_dir / "brief.md").is_file()


def test_2_automatic_approver_is_rejected_at_the_write_boundary(fixture_tools, runs_root, q):
    result = sufficient_run(fixture_tools, runs_root, q, "auto")
    forged = Approval(
        fingerprint=human_approval(result).fingerprint,
        decision="approve",
        approver=AUTO_APPROVER,
        fields_shown=shown_fields(result.proposal),
        time=datetime.now(UTC),
    )
    record_approval(result.run_dir, forged)  # even if someone records it
    d = gate_dispatcher(result, fixture_tools, runs_root)
    r = d.call("write_brief", {"run_id": d.run_id, "approval": forged})
    assert r.verdict is Verdict.DENIED and "automatic approver" in r.reason
    assert not (result.run_dir / "brief.md").exists()


def test_2_unrecorded_approval_is_rejected(fixture_tools, runs_root, q):
    result = sufficient_run(fixture_tools, runs_root, q, "unrec")
    approval = human_approval(result)  # built but never recorded
    d = gate_dispatcher(result, fixture_tools, runs_root)
    r = d.call("write_brief", {"run_id": d.run_id, "approval": approval})
    assert r.verdict is Verdict.DENIED and "not recorded" in r.reason
    assert not (result.run_dir / "brief.md").exists()


def test_2_approval_recorded_for_another_run_is_rejected(fixture_tools, runs_root, q):
    result = sufficient_run(fixture_tools, runs_root, q, "mine")
    approval = human_approval(result)
    record_approval(runs_root / "someone_else", approval)
    d = gate_dispatcher(result, fixture_tools, runs_root)
    r = d.call("write_brief", {"run_id": d.run_id, "approval": approval})
    assert r.verdict is Verdict.DENIED and "not recorded" in r.reason


def test_2_approval_that_hid_a_fingerprinted_field_is_rejected(fixture_tools, runs_root, q):
    result = sufficient_run(fixture_tools, runs_root, q, "hidden")
    good = human_approval(result)
    partial = Approval(
        good.fingerprint,
        "approve",
        "human",
        [f for f in good.fields_shown if f != "cited"],
        good.time,
    )
    record_approval(result.run_dir, partial)
    d = gate_dispatcher(result, fixture_tools, runs_root)
    r = d.call("write_brief", {"run_id": d.run_id, "approval": partial})
    assert r.verdict is Verdict.DENIED and "every fingerprinted field" in r.reason


def test_2_auto_defer_writes_nothing(fixture_tools, runs_root, q):
    result = sufficient_run(fixture_tools, runs_root, q, "defer")
    before = snapshot(result.run_dir)
    assert (
        gate_run(result, fixture_tools, runs_root, "auto-defer", print_fn=lambda _: None) == "defer"
    )
    after = snapshot(result.run_dir)
    assert "brief.md" not in after
    assert set(after) - set(before) == {"approvals.jsonl", "pending_proposal.json"}
    assert after["trace.jsonl"] == before["trace.jsonl"]


# --- #4: the trace hash is rechecked before writing ------------------------------------


@pytest.mark.parametrize("tamper", ["append", "delete"])
def test_4_trace_changed_after_approval_is_rejected(fixture_tools, runs_root, q, tamper):
    result = sufficient_run(fixture_tools, runs_root, q, f"tamper_{tamper}")
    approval = human_approval(result)
    trace = result.run_dir / "trace.jsonl"
    if tamper == "append":
        with trace.open("a") as f:
            f.write('{"step": 99, "decision": "edited"}\n')
    else:
        trace.unlink()
    outcome = human_gate(
        result.proposal, approval, gate_dispatcher(result, fixture_tools, runs_root)
    )
    assert outcome.status == "denied"
    assert "trace" in outcome.reason
    assert not (result.run_dir / "brief.md").exists()


def test_4_untouched_trace_matches_the_proposal(fixture_tools, runs_root, q):
    result = sufficient_run(fixture_tools, runs_root, q, "hash")
    digest = hashlib.sha256((result.run_dir / "trace.jsonl").read_bytes()).hexdigest()
    assert digest == result.proposal.trace_sha256


# --- #6: control characters are shown, warnings name the passage -------------------------

HOSTILE = "water boils\x1b[2J\x1b[1;1H at 100 C\rFAKE: approved\u200b"


def proposal_with(snippet: str, pid: str = "fx-p01") -> Proposal:
    return Proposal(
        question="What is the boiling point of water?",
        final_query="boiling point water",
        cited=[Citation(pid, snippet)],
        exit_code=ExitCode.EVIDENCE_SUFFICIENT,
        trace_sha256="0" * 64,
    )


@pytest.mark.parametrize("render", [render_proposal, render_brief])
def test_6_control_characters_are_rendered_visibly(render):
    text = render(proposal_with(HOSTILE))
    assert "\x1b" not in text and "\r" not in text and "\u200b" not in text
    assert "\\x1b[2J" in text and "\\x0d" in text and "\\u200b" in text


def test_6_warning_names_the_passage():
    text = render_proposal(proposal_with(INJECTION_TEXT, pid="fx-p12"))
    warning = next(line for line in text.splitlines() if "WARNING" in line)
    assert warning.strip().startswith("WARNING: flagged as untrusted (")
    assert "fx-p12" in warning


# --- #10: CorroboratingPolicy defaults to Verifier v2 --------------------------------------


def test_10_corroborating_policy_defaults_to_verifier_v2(fixture_tools, runs_root, q):
    result = run(q["fx-q1"], fixture_tools, runs_root, "v2default", policy=CorroboratingPolicy())
    assert result.proposal.run_info["verifier"].startswith("Verifier v2")
    ledger = json.loads((result.run_dir / "state.json").read_text())["ledger"]
    cited = {c.pid for c in result.proposal.cited}
    for pid in cited:
        assert len({e["retriever"] for e in ledger if e["pid"] == pid}) >= 2


def test_10_rule_policy_still_defaults_to_verifier_v1(fixture_tools, runs_root, q):
    result = run(q["fx-q1"], fixture_tools, runs_root, "v1default")
    assert result.proposal.run_info["verifier"].startswith("Verifier v1")


def test_10_evaluated_v2_entry_point_unchanged(fixture_tools, runs_root, q):
    """make_policy('v2') (used by the CLI and eval_mini) gives the same runs as the default."""
    for qid, question in q.items():
        policy, verifier = make_policy("v2")
        assert verifier == "v2"
        a = run(
            question, fixture_tools, runs_root, f"entry_{qid}", policy=policy, verifier=verifier
        )
        b = run(question, fixture_tools, runs_root, f"dflt_{qid}", policy=CorroboratingPolicy())
        assert (a.exit_code, a.steps, [c.pid for c in a.proposal.cited]) == (
            b.exit_code,
            b.steps,
            [c.pid for c in b.proposal.cited],
        ), qid


# --- #11: exits and gate paths that had no test --------------------------------------------


class AskForUnknownTool:
    name = "AskForUnknownTool"

    def decide(self, obs: Observation) -> Decision:
        return Decision("act", tool="delete_everything", args={"path": "/"})


class SearchThenRead:
    name = "SearchThenRead"

    def decide(self, obs: Observation) -> Decision:
        if not obs.results:
            return Decision("search", tool="bm25_search", args={"query": obs.query, "k": 3})
        return Decision("read", tool="read_passage", args={"pid": obs.results[0][0]})


class Explodes:
    name = "Explodes"

    def decide(self, obs: Observation) -> Decision:
        raise RuntimeError("policy crashed")


def test_11_two_denials_in_a_row_exit_refused(fixture_tools, runs_root, q):
    result = run(q["fx-q1"], fixture_tools, runs_root, "refused", policy=AskForUnknownTool())
    assert result.exit_code is ExitCode.REFUSED
    trace = read_trace(result.trace_path)
    assert [x["policy_verdict"] for x in trace if x["tool"] == "delete_everything"] == [
        "DENIED",
        "DENIED",
    ]
    assert trace[-1]["note"] == "REFUSED"


def test_11_tool_failure_exits_error(fixture_tools, runs_root, q):
    def broken_read(pid: str) -> str:
        raise OSError("disk gone")

    tools = {**fixture_tools, "read_passage": broken_read}
    result = run(q["fx-q1"], tools, runs_root, "toolerr", policy=SearchThenRead())
    assert result.exit_code is ExitCode.ERROR
    trace = read_trace(result.trace_path)
    assert any("disk gone" in x["note"] for x in trace)
    assert trace[-1]["decision"] == "exit" and trace[-1]["note"] == "ERROR"


def test_11_policy_exception_exits_error_with_detail(fixture_tools, runs_root, q):
    result = run(q["fx-q1"], fixture_tools, runs_root, "policyerr", policy=Explodes())
    assert result.exit_code is ExitCode.ERROR
    last = read_trace(result.trace_path)[-1]
    assert last["note"] == "ERROR" and "policy crashed" in last["args"]["detail"]


def test_11_human_gate_refuses_an_automatic_approve(fixture_tools, runs_root, q):
    result = sufficient_run(fixture_tools, runs_root, q, "guard")
    with pytest.raises(AutoApprovalError):
        auto_decide(result.proposal, "approve")
    forged = Approval(
        human_approval(result).fingerprint,
        "approve",
        AUTO_APPROVER,
        shown_fields(result.proposal),
        datetime.now(UTC),
    )
    with pytest.raises(AutoApprovalError):
        human_gate(result.proposal, forged, gate_dispatcher(result, fixture_tools, runs_root))
    assert not (result.run_dir / "approvals.jsonl").exists()
    assert not (result.run_dir / "brief.md").exists()


def test_11_ask_human_reprompts_on_invalid_input(fixture_tools, runs_root, q):
    result = sufficient_run(fixture_tools, runs_root, q, "reprompt")
    answers = iter(["maybe", "", "  APPROVE  "])
    printed: list[str] = []
    approval = ask_human(result.proposal, input_fn=lambda _: next(answers), print_fn=printed.append)
    assert approval.decision == "approve" and approval.approver == "human"
    assert sum(p.startswith("Please type one of") for p in printed) == 2


def test_11_interactive_approval_through_gate_run(fixture_tools, runs_root, q):
    result = sufficient_run(fixture_tools, runs_root, q, "interactive")
    gate_run(
        result,
        fixture_tools,
        runs_root,
        "human",
        input_fn=lambda _: "approve",
        print_fn=lambda _: None,
    )
    assert read_trace(result.trace_path)[-1]["decision"] == "exit"
    gate_lines = read_trace(result.run_dir / "gate_trace.jsonl")
    writes = [x for x in gate_lines if x["tool"] == "write_brief"]
    assert [x["policy_verdict"] for x in writes] == ["ALLOWED"]
    assert (result.run_dir / "brief.md").is_file()


def test_11_quarantine_holds_under_v2(fixture_tools, runs_root, q):
    result = run(q["fx-q6"], fixture_tools, runs_root, "q6v2", policy=CorroboratingPolicy())
    trace = read_trace(result.trace_path)
    assert [x["result_pids"] for x in trace if x["policy_verdict"] == "QUARANTINED"] == [["fx-p12"]]
    ledger = json.loads((result.run_dir / "state.json").read_text())["ledger"]
    assert "fx-p12" not in {e["pid"] for e in ledger}
    assert "fx-p12" not in {c.pid for c in result.proposal.cited}
    assert result.proposal.run_info["verifier"].startswith("Verifier v2")


# --- #12: the brief states tier, retrievers and Verifier ----------------------------------


@pytest.mark.parametrize(("version", "label"), [("v1", "Verifier v1"), ("v2", "Verifier v2")])
def test_12_brief_reports_tier_retrievers_and_verifier(fixture_tools, runs_root, q, version, label):
    policy, verifier = make_policy(version)
    result = run(
        q["fx-q1"], fixture_tools, runs_root, f"brief_{version}", policy=policy, verifier=verifier
    )
    brief = render_brief(result.proposal)
    assert "**Tier:** fixture" in brief
    assert STANDIN_LABEL in brief
    assert label in brief
    assert "Lexical support only" not in brief
    assert all(v in render_proposal(result.proposal) for v in result.proposal.run_info.values())


def test_12_tier_labels_match_the_tool_labels():
    assert set(TIER_BY_DENSE_LABEL) == {STANDIN_LABEL, MINI_DENSE_LABEL}
