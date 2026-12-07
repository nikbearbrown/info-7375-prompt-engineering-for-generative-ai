"""PLAN.md section 7, and the four amendments that section 7 produced."""

from __future__ import annotations

import copy

import pytest

from plan import conditions as condmod
from plan import shape

REG = condmod.REGISTRY


def test_the_real_plan_is_accepted(plan):
    order = shape.check(plan, REG)
    assert order[0] == "V1"
    assert order[-1] == "R1"
    assert order.index("H1") == len(order) - 2
    assert len(order) == len(plan["steps"])


# -- A1 --------------------------------------------------------------------

ORPHAN = {"id": "Z1", "title": "a step I wrote and forgot to wire up",
          "module": "plan.steps.z1_orphan", "inputs": [], "outputs": [],
          "permissions": {"read": [], "write": [], "spawn": []},
          "budget_seconds": 1, "stop": "R-NEVER"}


def test_a1_the_frozen_wording_was_vacuous(plan):
    """reports/p1-observed.txt, pinned. The orphan passes the old rule."""
    p = copy.deepcopy(plan)
    p["steps"].append(dict(ORPHAN))
    order = shape.check(p, REG, rule1_mode=shape.RULE1_FROZEN)
    assert "Z1" in order, "the point of A1 is that the frozen rule let it in"


def test_a1_declared_roots_catch_an_orphan(plan):
    p = copy.deepcopy(plan)
    p["steps"].append(dict(ORPHAN))
    with pytest.raises(shape.PlanRefused) as exc:
        shape.check(p, REG, rule1_mode=shape.RULE1_DECLARED)
    assert exc.value.code == "R-UNREACHABLE"
    assert "Z1" in exc.value.message


def test_a1_did_not_change_the_order(plan):
    """reports/a1-predicted-effect.txt prediction 2."""
    frozen = shape.check(plan, REG, rule1_mode=shape.RULE1_FROZEN)
    declared = shape.check(plan, REG, rule1_mode=shape.RULE1_DECLARED)
    assert frozen == declared


def test_a1_roots_are_declared_and_real(plan):
    assert plan["roots"] == ["V1", "V2"]
    has_incoming = {e["to"] for e in plan["edges"]}
    for r in plan["roots"]:
        assert r not in has_incoming


# -- A2 --------------------------------------------------------------------

def test_a2_human_given_satisfies_rule2(plan):
    human = [g for g in plan["givens"] if g["kind"] == "human"]
    assert [g["path"] for g in human] == ["SIGNOFF.md"]
    shape.check(plan, REG)          # does not raise


def test_a2_human_given_is_not_hash_checked(plan):
    for g in plan["givens"]:
        if g["kind"] == "human":
            assert not g.get("sha256"), "PLAN.md 2.4: no hash could be honest"


def test_a2_a_human_given_with_a_hash_is_refused(plan):
    p = copy.deepcopy(plan)
    for g in p["givens"]:
        if g["kind"] == "human":
            g["sha256"] = "0" * 64
    with pytest.raises(shape.PlanRefused) as exc:
        shape.check(p, REG)
    assert exc.value.code == "R-BADGIVEN"


def test_a2_an_input_nobody_produces_is_still_refused(plan):
    p = copy.deepcopy(plan)
    for s in p["steps"]:
        if s["id"] == "E1":
            s["inputs"].append("evidence/nobody-makes-this.json")
    with pytest.raises(shape.PlanRefused) as exc:
        shape.check(p, REG)
    assert exc.value.code == "R-NOPRODUCER"


# -- A3 --------------------------------------------------------------------

def test_a3_appends_do_not_collide(plan):
    m1 = next(s for s in plan["steps"] if s["id"] == "M1")
    m2 = next(s for s in plan["steps"] if s["id"] == "M2")
    assert "memory/facts.jsonl" in m1["outputs"]
    assert "memory/facts.jsonl" in m2["appends"]
    shape.check(plan, REG)          # does not raise


def test_a3_outputs_still_collide(plan):
    p = copy.deepcopy(plan)
    for s in p["steps"]:
        if s["id"] == "M2":
            s["outputs"].append("memory/facts.jsonl")
    with pytest.raises(shape.PlanRefused) as exc:
        shape.check(p, REG)
    assert exc.value.code == "R-COLLISION"


def test_a3_the_frozen_rule3_forbade_the_memory_store(plan):
    """reports/first-shape-check.txt refusal 2, pinned.

    Rebuilds the pre-A3 plan by moving the appends back into outputs, which
    is what the frozen plan said, and asserts it is refused.
    """
    p = copy.deepcopy(plan)
    for s in p["steps"]:
        if s.get("appends"):
            s["outputs"] += s.pop("appends")
    with pytest.raises(shape.PlanRefused) as exc:
        shape.check(p, REG)
    assert exc.value.code == "R-COLLISION"


# -- A4 --------------------------------------------------------------------

FIXTURE = "evidence/fixtures/handwritten-42-99.json"


def test_a4_fixture_is_a_given_with_a_hash(plan):
    g = next(g for g in plan["givens"] if g["path"] == FIXTURE)
    assert g["kind"] == "record"
    assert len(g["sha256"]) == 64


def test_a4_fixture_is_verified_before_it_is_used(plan):
    """V2 hashes it, and V2 is ordered before E1 reads it."""
    order = shape.check(plan, REG)
    assert order.index("V2") < order.index("E1")
    v2 = next(s for s in plan["steps"] if s["id"] == "V2")
    assert FIXTURE in v2["inputs"]
    assert {"from": "V2", "to": "E1",
            "condition": "given_matches_recorded_hash"} in plan["edges"]


def test_a4_every_path_a_step_writes_is_declared(plan):
    """The four notes files, and everything else the steps write.

    This is a weak test and PLAN.md 15's A4 entry says so: it checks that the
    paths named in the step modules appear in the step's declarations, not
    that the step wrote nothing else.
    """
    import re
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    for s in plan["steps"]:
        if not s.get("module"):
            continue
        src = (root / (s["module"].replace(".", "/") + ".py")).read_text()
        declared = set(s.get("outputs", [])) | set(s.get("appends", []))
        for m in re.finditer(r'caps\.write_(?:text|json)\(\s*"([^"]+)"', src):
            assert m.group(1) in declared, (
                f"{s['id']} writes {m.group(1)} and does not declare it")


# -- the refusal codes -----------------------------------------------------

def test_r_cycle(plan):
    p = copy.deepcopy(plan)
    p["edges"].append({"from": "R1", "to": "V1", "condition": "nothing"})
    with pytest.raises(shape.PlanRefused) as exc:
        shape.check(p, REG)
    assert exc.value.code == "R-CYCLE"


def test_r_nocond(plan):
    p = copy.deepcopy(plan)
    p["edges"][0] = dict(p["edges"][0], condition="no_such_condition")
    with pytest.raises(shape.PlanRefused) as exc:
        shape.check(p, REG)
    assert exc.value.code == "R-NOCOND"


def test_r_nocond_on_a_missing_condition_key(plan):
    p = copy.deepcopy(plan)
    p["edges"][0] = {k: v for k, v in p["edges"][0].items() if k != "condition"}
    with pytest.raises(shape.PlanRefused) as exc:
        shape.check(p, REG)
    assert exc.value.code == "R-NOCOND"


def test_every_condition_in_the_registry_is_used(plan):
    used = {e["condition"] for e in plan["edges"]}
    unused = set(REG) - used
    assert not unused, f"conditions defined and never wired up: {sorted(unused)}"
