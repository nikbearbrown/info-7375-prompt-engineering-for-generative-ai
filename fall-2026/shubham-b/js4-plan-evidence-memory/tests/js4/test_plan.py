"""PLAN.md §2: acyclic graph, no hidden dependency, and the code runs it in order."""

from __future__ import annotations

import copy

from job_search_agent.js4 import plan as plan_mod
from tests.conftest import REPO_ROOT


def real() -> plan_mod.Plan:
    return plan_mod.load(REPO_ROOT / "PLAN.md")


def test_plan_md_is_executable() -> None:
    assert plan_mod.check(real()) == []


def test_cycle_is_found() -> None:
    p = copy.deepcopy(real())
    p.steps["W1"]["needs"] = ["W7"]
    assert any(x.startswith("cycle") for x in plan_mod.check(p))


def test_hidden_dependency_is_found_although_acyclic() -> None:
    p = copy.deepcopy(real())
    # W7 still reads gone_keys from W4, but neither W7 nor W6 depends on W4 any more
    p.steps["W7"]["needs"] = ["W1", "W5", "W6"]
    p.steps["W6"]["needs"] = ["W2", "W5"]
    p.steps["W6"]["inputs"] = ["raw_lists", "claims"]
    assert any(
        "hidden dependency: W7 reads" in x and "W4" in x for x in plan_mod.check(p)
    )


def test_unknown_input_and_step() -> None:
    p = copy.deepcopy(real())
    p.steps["O3"]["inputs"].append("vibes")
    p.steps["O4"]["needs"].append("Z9")
    assert plan_mod.check(p) == ["O4 needs unknown step Z9"]
    p.steps["O4"]["needs"].pop()
    assert plan_mod.check(p) == ["O3 reads vibes, which no step produces"]


def test_is_topological() -> None:
    p = real()
    good = ["W1", "W2", "W3", "W4", "W5", "W6", "W7", "O1", "O2", "O3", "O5", "O4"]
    assert plan_mod.is_topological(p, good)
    assert not plan_mod.is_topological(p, ["W2", "W1", "W4", "W3"] + good[4:])
