"""PLAN.md section 13: the gate is a step, not a sentence."""

from __future__ import annotations

from pathlib import Path

from plan import conditions as condmod

ROOT = Path(__file__).resolve().parents[1]


class Stub:
    """A Caps-shaped stub so the condition can be tested without SIGNOFF.md."""

    def __init__(self, files: dict[str, str]):
        self.files = files

    def exists(self, rel): return rel in self.files
    def read_text(self, rel): return self.files[rel]
    def read_bytes(self, rel): return self.files[rel].encode()
    def read_json(self, rel): raise AssertionError("not needed")


def condition(files: dict[str, str]):
    ctx = condmod.Ctx(plan={}, caps=Stub(files))
    return condmod.signoff_names_this_commit(ctx)


def test_h1_is_a_node_in_the_graph_with_no_module(plan):
    h1 = next(s for s in plan["steps"] if s["id"] == "H1")
    assert h1["human_gate"] is True
    assert h1["module"] is None
    assert h1["permissions"] == {"read": [], "write": [], "spawn": []}


def test_every_edge_into_h1_is_deliberately_unguarded(plan):
    into = [e for e in plan["edges"] if e["to"] == "H1"]
    assert len(into) >= 4
    assert all(e["condition"] == "nothing" for e in into), \
        "a machine deciding whether the human needs to look is the failure " \
        "the gate exists to prevent"
    # every step that produces something a human must read feeds the gate
    feeders = {e["from"] for e in into}
    assert {"E1", "M3", "S3", "W2", "I1"} <= feeders, feeders


def test_h1_is_the_second_to_last_step(plan):
    from plan import shape
    order = shape.check(plan, condmod.REGISTRY)
    assert order[-2:] == ["H1", "R1"]


def test_the_run_halted_at_the_gate(run_log):
    assert run_log["halted_at_human_gate"] is True
    assert run_log["stopped"]["code"] == "HALTED AT HUMAN GATE"
    ran = {s["id"] for s in run_log["steps"]}
    assert "R1" not in ran, "R1 ran without a human coming back"


def test_r1_refuses_without_a_signoff():
    r = condition({})
    assert r.ok is False
    assert "does not exist" in str(r.observed)


def test_r1_refuses_a_signoff_that_names_no_commit():
    r = condition({"SIGNOFF.md": "I had a look and it seemed fine.\n"})
    assert r.ok is False


def test_r1_accepts_a_signoff_that_names_a_commit():
    r = condition({"SIGNOFF.md": "I sign commit `d85c9391` after reading it.\n"})
    assert r.ok is True
    assert r.observed == "d85c9391"


def test_the_condition_does_not_check_that_the_hash_is_current():
    """Deliberate. Only a human knows which commit they actually read."""
    r = condition({"SIGNOFF.md": "commit deadbeef\n"})
    assert r.ok is True
    assert "only a human knows" in r.note


def test_the_checklist_the_gate_prints_names_all_five_checks():
    from plan.runner import HUMAN_GATE_CHECKLIST
    for n in range(1, 6):
        assert f"  {n}. " in HUMAN_GATE_CHECKLIST
    assert "--after-signoff" in HUMAN_GATE_CHECKLIST
