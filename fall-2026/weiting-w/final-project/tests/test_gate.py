"""CONTRACT.md section 8: decisions are bound to what the person saw."""
import json

import pytest

from stringwatch import gate
from stringwatch.errors import GateBlocked
from stringwatch.loop import Agent
from stringwatch.policy import Policy
from stringwatch.report import review
from tests.conftest import add_script


def checked(project, tmp_path, **kw):
    out = tmp_path / "out"
    state = Agent(project, out, **kw).run()
    return out, state, Policy(project, out)


def prefix(out, g):
    return json.loads(gate.request_path(out, g).read_text())["fingerprint"][:12]


def test_g2_approval_marks_the_report_reviewed(project, tmp_path):
    add_script(project, 'animator.SetTrigger("Jmup");')
    out, _, policy = checked(project, tmp_path)
    gate.decide(policy, out, "G2", "approve", "Weiting Wang", "checked each line",
                prefix(out, "G2"))
    assert review(project, out) == "approved"
    assert "**Reviewed** by Weiting Wang" in (out / "report.md").read_text()


def test_wrong_typed_fingerprint_is_refused(project, tmp_path):
    out, _, policy = checked(project, tmp_path)
    with pytest.raises(GateBlocked):
        gate.decide(policy, out, "G2", "approve", "W", "ok", "000000000000")


def test_short_typed_fingerprint_is_refused(project, tmp_path):
    out, _, policy = checked(project, tmp_path)
    with pytest.raises(GateBlocked):
        gate.decide(policy, out, "G2", "approve", "W", "ok", prefix(out, "G2")[:4])


def test_approval_goes_stale_when_findings_change(project, tmp_path):
    add_script(project, 'animator.SetTrigger("Jmup");')
    out, _, policy = checked(project, tmp_path)
    gate.decide(policy, out, "G2", "approve", "W", "ok", prefix(out, "G2"))
    report = json.loads((out / "report.json").read_text())
    report["findings"][0]["fix"] = "Hurt"          # the report changes after approval
    (out / "report.json").write_text(json.dumps(report))
    assert review(project, out) == "stale"
    assert "**Not reviewed** (G2 is stale)" in (out / "report.md").read_text()


@pytest.mark.parametrize("decision,state", [("refuse", "refused"), ("defer", "deferred")])
def test_refuse_and_defer_do_not_mark_reviewed(project, tmp_path, decision, state):
    out, _, policy = checked(project, tmp_path)
    gate.decide(policy, out, "G2", decision, "W", "not yet", prefix(out, "G2"),
                recheck_after="2026-12-21")
    assert review(project, out) == state


def test_defer_needs_a_recheck_date(project, tmp_path):
    out, _, policy = checked(project, tmp_path)
    with pytest.raises(GateBlocked):
        gate.decide(policy, out, "G2", "defer", "W", "later", prefix(out, "G2"))


def test_claude_mode_stops_at_g1_and_sends_nothing(project, tmp_path, monkeypatch):
    add_script(project, 'animator.SetTrigger("Jmup");')
    sent = []
    monkeypatch.setattr("stringwatch.claude.ask", lambda *a, **k: sent.append(a))
    out, state, _ = checked(project, tmp_path, suggester="claude")
    assert state.exit == "gate_pending" and sent == []
    req = json.loads((out / "g1-request.json").read_text())
    assert req["payload"]["items"][0]["name"] == "Jmup"


def test_claude_mode_sends_after_g1_approval(project, tmp_path, monkeypatch):
    add_script(project, 'animator.SetTrigger("Jmup");')
    monkeypatch.setattr("stringwatch.claude.ask", lambda *a, **k: ({0: "Jump"}, "raw"))
    out, _, policy = checked(project, tmp_path, suggester="claude")
    gate.decide(policy, out, "G1", "approve", "W", "only the one line", prefix(out, "G1"))
    _, state, _ = checked(project, tmp_path, suggester="claude")
    assert state.exit == "done" and state.findings[0]["fix"] == "Jump"


def test_g1_approval_does_not_cover_different_snippets(project, tmp_path, monkeypatch):
    script = add_script(project, 'animator.SetTrigger("Jmup");')
    sent = []
    monkeypatch.setattr("stringwatch.claude.ask", lambda *a, **k: sent.append(a) or ({}, ""))
    out, _, policy = checked(project, tmp_path, suggester="claude")
    gate.decide(policy, out, "G1", "approve", "W", "ok", prefix(out, "G1"))
    script.write_text(script.read_text().replace("Jmup", "Jmup_secret"))
    _, state, _ = checked(project, tmp_path, suggester="claude")
    assert state.exit == "gate_stale" and sent == []


def test_a_clean_approval_does_not_carry_over_to_a_partial_run(project, tmp_path):
    # review finding 1: an empty findings list used to have one fingerprint everywhere
    from stringwatch.loop import Budget
    out, _, policy = checked(project, tmp_path)
    gate.decide(policy, out, "G2", "approve", "W", "clean", prefix(out, "G2"))
    assert review(project, out) == "approved"
    for i in range(3):
        add_script(project, "int x = 1;", name=f"More{i}.cs")
    Agent(project, out, budget=Budget(tool_calls=200, scripts=1, model_calls=0,
                                      seconds=60)).run()
    assert review(project, out) == "stale"
