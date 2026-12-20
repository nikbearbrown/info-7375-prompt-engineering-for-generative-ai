"""Step S0 (PLAN.md section 2): acyclic is not the same as runnable."""
import copy
import json
import re
import shutil
import tempfile
import unittest
from pathlib import Path

from agent4 import common, memory, plancheck
from tests.test_js4_memory import tmp_policy

PLAN = plancheck.load(common.ROOT / "plan.json")
BROKEN = plancheck.load(common.ROOT / "tests" / "fixtures" / "plan-broken.json")


def memory_with_one_version():
    root, pol = tmp_policy()
    memory.write_next(pol, root / "memory", 0, memory.empty_state("seed", "2026-12-05T00:00:00Z"), "seed")
    return root / "memory"


def config_copy(**changes):
    d = Path(tempfile.mkdtemp(prefix="js4-cfg-"))
    for p in common.CONFIG.glob("*.json"):
        shutil.copy(p, d / p.name)
    for name, fn in changes.items():
        data = json.loads((d / f"{name}.json").read_text())
        fn(data)
        (d / f"{name}.json").write_text(json.dumps(data))
    return d


class PlanCheck(unittest.TestCase):
    def setUp(self):
        self.mem = memory_with_one_version()

    def test_the_real_plan_passes(self):
        ok, lines = plancheck.check(PLAN, memory_dir=self.mem)
        self.assertTrue(ok, [l for l in lines if l.startswith("FAIL")])
        self.assertEqual(lines[-1], "pass")

    def test_broken_fixture_is_acyclic_but_refused(self):
        ok, lines = plancheck.check(BROKEN, memory_dir=self.mem)
        self.assertFalse(ok)
        self.assertTrue(any(l.startswith("ok    no cycle") for l in lines), "the fixture must still be acyclic")
        self.assertIn("FAIL  S5 needs host jobs.example.com, which is not on the allow-list (stop R2)", lines)
        self.assertEqual(lines[-1], "fail")

    def test_a_cycle_is_found(self):
        p = copy.deepcopy(PLAN)
        p["edges"].append(["S8", "S1"])
        ok, lines = plancheck.check(p, memory_dir=self.mem)
        self.assertFalse(ok)
        self.assertTrue(any("cycle among" in l for l in lines))

    def test_an_input_without_an_edge_fails(self):
        p = copy.deepcopy(PLAN)
        p["edges"].remove(["S7", "S8"])
        ok, lines = plancheck.check(p, memory_dir=self.mem)
        self.assertIn("FAIL  S8 needs S7 but there is no edge S7 -> S8", lines)

    def test_no_memory_means_run_i0_first(self):
        ok, lines = plancheck.check(PLAN, memory_dir=Path(tempfile.mkdtemp()) / "memory")
        self.assertIn("FAIL  memory has no version: run I0 (python3 -m agent4 seed) first", lines)

    def test_missing_budget_and_a_deadline_too_short_fail(self):
        cfg = config_copy(budgets=lambda b: (b.pop("lookup_timeout_seconds"), b.update(watcher_deadline_seconds=500)))
        ok, lines = plancheck.check(PLAN, config_dir=cfg, memory_dir=self.mem)
        self.assertFalse(ok)
        self.assertTrue(any("budget lookup_timeout_seconds is missing" in l for l in lines))
        cfg = config_copy(budgets=lambda b: b.update(watcher_deadline_seconds=500))
        ok, lines = plancheck.check(PLAN, config_dir=cfg, memory_dir=self.mem)
        self.assertIn("FAIL  worst case per watcher 976 s is past the 500 s deadline", lines)

    def test_too_many_claude_calls_fail(self):
        cfg = config_copy(claude=lambda c: c.update(calls_per_run=8))
        ok, lines = plancheck.check(PLAN, config_dir=cfg, memory_dir=self.mem)
        self.assertIn("FAIL  Claude calls planned 9 > 8 allowed per run", lines)

    def test_a_board_in_both_watchers_fails(self):
        cfg = config_copy(watchers=lambda w: w["B"].append("greenhouse:figma"))
        ok, lines = plancheck.check(PLAN, config_dir=cfg, memory_dir=self.mem)
        self.assertFalse(ok)


class DrawingMatchesData(unittest.TestCase):
    def test_plan_md_mermaid_edges_equal_plan_json(self):
        text = (common.ROOT / "PLAN.md").read_text(encoding="utf-8")
        block = text.split("```mermaid", 1)[1].split("```", 1)[0]
        drawn = set(re.findall(r"^\s*(\w+)\s*(?:-->|-\..*?\.->)\s*(\w+)\s*$", block, re.M))
        self.assertEqual(drawn, {tuple(e) for e in PLAN["edges"]})
        self.assertEqual(len(drawn), 26)

    def test_plan_json_steps_are_the_plan_md_steps(self):
        self.assertEqual([s["id"] for s in PLAN["steps"]], ["I0", "S0", "O"] + [f"S{i}" for i in range(1, 12)])


if __name__ == "__main__":
    unittest.main()
