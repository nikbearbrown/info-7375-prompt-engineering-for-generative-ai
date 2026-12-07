"""S0 and S1: the plan as data, acyclic vs runnable, the gate, and PLAN.md agreeing with its machine copies."""
import json
import re
import unittest

from helpers import ROOT, make_root

from js4 import gate, plan, policy

PLAN_MD = (ROOT / "PLAN.md").read_text()
PLAN = json.loads((ROOT / "config/plan.json").read_text())
BUDGETS = json.loads((ROOT / "config/budgets.json").read_text())


def facts(**kw):
    f = {"files": {p["path"] for p in PLAN["preconditions"].values() if p["kind"] == "file"}, "claude_ok": True, "budgets": BUDGETS}
    f.update(kw)
    return f


class Order(unittest.TestCase):
    def test_real_plan_orders(self):
        self.assertEqual(plan.order(PLAN["steps"])[:2], ["S0", "S1"])
        self.assertEqual(plan.order(PLAN["steps"])[-1], "S11")

    def test_cycle_unknown_duplicate_refused(self):
        with self.assertRaises(ValueError):
            plan.order([{"id": "a", "after": ["b"]}, {"id": "b", "after": ["a"]}])
        with self.assertRaises(ValueError):
            plan.order([{"id": "a", "after": ["zzz"]}])
        with self.assertRaises(ValueError):
            plan.order([{"id": "a"}, {"id": "a"}])


class Runnable(unittest.TestCase):
    def test_real_plan_runnable_when_preconditions_hold(self):
        self.assertEqual(plan.runnable(PLAN, facts()), [])

    def test_acyclic_but_not_runnable(self):
        self.assertTrue(any("memory.json" in f for f in plan.runnable(PLAN, facts(files=set()))))
        self.assertTrue(any("claude CLI probe" in f for f in plan.runnable(PLAN, facts(claude_ok=False))))
        small = dict(BUDGETS, list_requests=4)
        self.assertTrue(any("worst case" in f for f in plan.runnable(PLAN, facts(budgets=small))))
        bad = json.loads(json.dumps(PLAN))
        bad["steps"][5]["hosts"] = ["jobs.ashbyhq.com"]          # review C9: the Ashby job page host
        self.assertTrue(any("allow-list" in f for f in plan.runnable(bad, facts())))

    def test_input_from_a_later_step_is_not_runnable(self):
        bad = json.loads(json.dumps(PLAN))
        s6 = next(s for s in bad["steps"] if s["id"] == "S6")
        s6["inputs"].append("checks")                             # produced by S7, which runs after S6
        self.assertTrue(any("S6" in f and "checks" in f for f in plan.runnable(bad, facts())))


class PlanMdAgrees(unittest.TestCase):
    def test_mermaid_edges_equal_plan_json(self):
        md = {(a, b) for a, b in re.findall(r"(S\d+)(?:\[[^\]]*\])? --> (S\d+)", PLAN_MD)}
        js = {(d, s["id"]) for s in PLAN["steps"] for d in s.get("after", [])}
        self.assertEqual(md, js)

    def test_every_budget_key_is_in_plan_md(self):
        for k in BUDGETS:
            if not k.startswith("_"):
                self.assertIn(f"`{k}`", PLAN_MD, k)


class Gate(unittest.TestCase):
    def test_refuses_without_approval_then_after_a_change(self):
        root = make_root()
        for f in ("plan.json", "budgets.json", "claim-rules.json"):
            pass
        self.assertFalse(gate.check(root)["ok"])
        (root / "config/plan-approval.json").write_text(json.dumps({"approved_by": "Test", "date": "2026-11-30", "sha256": gate.hashes(root)}))
        self.assertTrue(gate.check(root)["ok"])
        b = json.loads((root / "config/budgets.json").read_text()); b["detail_requests"] = 999
        (root / "config/budgets.json").write_text(json.dumps(b))
        r = gate.check(root)
        self.assertFalse(r["ok"])
        self.assertEqual(r["files"][0]["file"], "config/budgets.json")


class Policy(unittest.TestCase):
    def test_hosts_and_paths(self):
        self.assertRaises(policy.PolicyError, policy.check_url, "https://jobs.ashbyhq.com/notion/x")
        self.assertRaises(policy.PolicyError, policy.check_url, "https://boards-api.greenhouse.io.evil.com/x")
        self.assertRaises(policy.PolicyError, policy.check_url, "https://api.ashbyhq.com/x", "POST")
        policy.authorize(ROOT, "state/memory.json", "write")
        policy.authorize(ROOT, "runs/R/x.json", "write", run_id="R")
        self.assertRaises(policy.PolicyError, policy.authorize, ROOT, "config/budgets.json", "write", run_id="R")
        self.assertRaises(policy.PolicyError, policy.authorize, ROOT, "runs/OTHER/x.json", "write", run_id="R")
        self.assertRaises(policy.PolicyError, policy.authorize, ROOT, policy.REPLAY_ROOT + "/raw/x.json", "write", run_id="R")
        policy.authorize(ROOT, policy.REPLAY_ROOT + "/trace.jsonl", "read")
        self.assertRaises(policy.PolicyError, policy.authorize, ROOT, "../js3-filter-tool-score/persona/priya-nair.resume.json", "read")


if __name__ == "__main__":
    unittest.main()
