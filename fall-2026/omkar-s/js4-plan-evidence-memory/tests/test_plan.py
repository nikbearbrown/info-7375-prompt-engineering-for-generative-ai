"""PLAN.md §3: acyclic AND executable; and the write boundary that §1 Scope promises."""
import json
import os
import shutil
import unittest

from js4 import plan, store

from tests.helpers import temp_base


def S(i, after=(), inputs=(), outputs=()):
    return {"id": i, "after": list(after), "inputs": list(inputs), "outputs": list(outputs), "permissions": []}


class OrderTests(unittest.TestCase):
    def test_three_failures_are_told_apart(self):
        with self.assertRaises(plan.DuplicateStep):
            plan.order([S("a"), S("a")])
        with self.assertRaises(plan.UnknownPrerequisite):
            plan.order([S("a", ["b"])])
        with self.assertRaises(plan.DependencyCycle):
            plan.order([S("a", ["b"]), S("b", ["a"])])

    def test_bare_string_after_is_named(self):
        bad = S("b")
        bad["after"] = "a"
        with self.assertRaises(plan.PlanError) as cm:
            plan.order([S("a"), bad])
        self.assertIn("must be a list", str(cm.exception))

    def test_order_respects_dependencies(self):
        o = plan.order([S("c", ["b"]), S("b", ["a"]), S("a")])
        self.assertEqual(o, ["a", "b", "c"])


class CheckTests(unittest.TestCase):
    def setUp(self):
        self.d = temp_base()

    def tearDown(self):
        shutil.rmtree(self.d, ignore_errors=True)

    def _plan(self):
        with open(os.path.join(self.d, "plan", "plan.json")) as f:
            return json.load(f)

    def _write(self, rel, obj):
        with open(os.path.join(self.d, rel), "w") as f:
            json.dump(obj, f)

    def test_real_plan_is_runnable(self):
        r = plan.check(base=self.d)
        self.assertTrue(r["plan_ok"], r["problems"])
        self.assertEqual(r["order"][0], "S1")
        self.assertEqual(r["order"][-2:], ["S9b", "S10"])
        self.assertLess(r["order"].index("S9.G"), r["order"].index("S9b"))
        self.assertLess(r["order"].index("S9.AL"), r["order"].index("S9b"))

    def test_acyclic_but_missing_input_is_not_runnable(self):
        p = self._plan()
        s10 = next(s for s in p["steps"] if s["id"] == "S10")
        s10["inputs"].append("trace_of_everything")
        self._write("plan/plan.json", p)
        r = plan.check(base=self.d)
        self.assertFalse(r["plan_ok"])
        self.assertIsNotNone(r["order"])  # it IS acyclic
        self.assertTrue(any("trace_of_everything" in x for x in r["problems"]))

    def test_input_from_a_step_that_is_not_upstream_is_not_runnable(self):
        p = self._plan()
        s3 = next(s for s in p["steps"] if s["id"] == "S3")
        s3["inputs"].append("checks")  # produced by S8, which runs AFTER S3
        self._write("plan/plan.json", p)
        r = plan.check(base=self.d)
        self.assertFalse(r["plan_ok"])

    def test_budget_too_small_is_not_runnable(self):
        with open(os.path.join(self.d, "config", "budgets.json")) as f:
            b = json.load(f)
        b["per_watcher"]["G"]["max_requests"] = 60  # v0's number: worst case is 70
        self._write("config/budgets.json", b)
        r = plan.check(base=self.d)
        self.assertFalse(r["plan_ok"])
        self.assertTrue(any("worst case 70" in x for x in r["problems"]))

    def test_watchers_sharing_a_board_is_not_runnable(self):
        p = self._plan()
        p["watchers"]["AL"]["ats"].append("greenhouse")
        self._write("plan/plan.json", p)
        r = plan.check(base=self.d)
        self.assertFalse(r["plan_ok"])
        self.assertTrue(any(x.startswith("parallel") for x in r["problems"]))

    def test_board_off_the_allow_list_is_not_runnable(self):
        with open(os.path.join(self.d, "config", "sources.json")) as f:
            s = json.load(f)
        s["sources"].append({"ats": "workday", "slug": "x", "company": "X"})
        self._write("config/sources.json", s)
        r = plan.check(base=self.d)
        self.assertFalse(r["plan_ok"])


class StoreTests(unittest.TestCase):
    def test_agent_cannot_write_config_plan_or_evidence(self):
        for rel in ("config/budgets.json", "plan/plan.json", "evidence/x.md", "filter/filter-v1.6.json", "PLAN.md",
                    "../outside.txt", "seed/x"):
            with self.assertRaises(store.WriteRefused, msg=rel):
                store.check(rel)

    def test_agent_can_write_runs_and_state(self):
        store.check("runs/x/y.json")
        store.check("state/seen-postings.json")


if __name__ == "__main__":
    unittest.main()
