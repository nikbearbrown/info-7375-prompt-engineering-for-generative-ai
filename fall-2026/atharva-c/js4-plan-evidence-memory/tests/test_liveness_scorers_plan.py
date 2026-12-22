"""Liveness classification, the two scorers, and plan_check.
Written AFTER agent/liveness.py, agent/scorers.py and agent/plan_check.py (not tests-first)."""

import json
import tempfile
import unittest
from pathlib import Path

from agent import liveness as L
from agent import plan_check as PC
from agent import scorers as S
from agent.loop import Response
from agent.policy import Policy, PolicyViolation


class Classify(unittest.TestCase):
    def test_404_is_gone(self):
        self.assertEqual(L.classify("1", 404, "{}")[0], "gone")

    def test_5xx_and_timeout_are_unknown_never_gone(self):
        self.assertEqual(L.classify("1", 503, "")[0], "unknown")
        self.assertEqual(L.classify("1", None, None)[0], "unknown")

    def test_200_needs_matching_id(self):
        self.assertEqual(L.classify("7", 200, json.dumps({"id": 7}))[0], "live")
        self.assertEqual(L.classify("7", 200, json.dumps({"id": 8}))[0], "unknown")
        self.assertEqual(L.classify("7", 200, "<html>")[0], "unknown")


class Check(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.policy = Policy(Path(self.tmp.name))

    def tearDown(self):
        self.tmp.cleanup()

    def test_urls_pass_the_allow_list(self):
        for ats, board in (("greenhouse", "affirm"), ("lever", "wealthfront")):
            self.policy.check_request("GET", L.posting_url(ats, board, "123"))

    def test_budget_stops_and_reports_the_rest(self):
        targets = [{"uid": f"affirm:{i}", "ats": "greenhouse", "board": "affirm", "id": str(i)} for i in range(5)]
        calls = []
        def fetch(url, timeout):
            calls.append(url)
            return Response(404, "{}")
        rows, rest = L.check(targets, fetch, self.policy, max_requests=3, pause=0, sleep=lambda s: None)
        self.assertEqual(len(calls), 3)
        self.assertEqual([r["uid"] for r in rest], ["affirm:3", "affirm:4"])

    def test_no_retry_on_failure(self):
        calls = []
        def fetch(url, timeout):
            calls.append(url)
            raise TimeoutError(url)
        rows, _ = L.check([{"uid": "affirm:1", "ats": "greenhouse", "board": "affirm", "id": "1"}],
                          fetch, self.policy, 5, 0, sleep=lambda s: None)
        self.assertEqual(len(calls), 1)
        self.assertEqual(rows[0]["result"], "unknown")


class Scorers(unittest.TestCase):
    SK = ["Python"]

    def test_b_never_reads_text(self):
        p = {"title": "Software Engineer I", "location": "Remote US", "text": "10+ years of experience"}
        q = dict(p, text="new grad, Python, 0 years of experience")
        self.assertEqual(S.score_b(p), S.score_b(q))
        self.assertTrue(S.score_b(p)["keep"])

    def test_b_rejects_level_ii(self):
        self.assertFalse(S.score_b({"title": "Software Engineer II", "location": "Remote US"})["keep"])

    def test_a_reads_text(self):
        p = {"uid": "x:1", "title": "Software Engineer", "location": "Remote US",
             "text": "We want 5+ years of experience with Python."}
        q = dict(p, text="New grad role. 0-2 years of experience with Python.")
        self.assertFalse(S.score_a(p, self.SK)["keep"])
        self.assertTrue(S.score_a(q, self.SK)["keep"])


class PlanCheck(unittest.TestCase):
    def step(self, i, needs, makes, perm=()):
        return {"id": i, "name": i, "needs": list(needs), "makes": list(makes), "perm": list(perm)}

    def test_cycle_found(self):
        steps = [self.step("A", ["b"], ["a"]), self.step("B", ["a"], ["b"])]
        self.assertEqual(sorted(PC.find_cycle(steps)), ["A", "B"])

    def test_acyclic_but_not_executable_in_listed_order(self):
        # B is listed before A but needs A's output: no cycle, still not runnable as listed.
        plan = {"on_disk": [], "granted": [], "steps": [self.step("B", ["a"], ["b"]), self.step("A", [], ["a"])]}
        self.assertIsNone(PC.find_cycle(plan["steps"]))
        self.assertTrue(PC.executable(plan, Path(".")))

    def test_missing_permission_is_not_executable(self):
        plan = {"on_disk": [], "granted": ["read"], "steps": [self.step("A", [], ["a"], ["write-state-cas"])]}
        self.assertIn("not granted", PC.executable(plan, Path("."))[0])

    def test_real_plan_passes(self):
        root = Path(__file__).resolve().parent.parent
        plan = json.loads((root / "plan.json").read_text())
        self.assertIsNone(PC.find_cycle(plan["steps"]))
        self.assertEqual(PC.executable(plan, root), [])


class PolicyJS4(unittest.TestCase):
    def test_state_and_notes_writable_plan_protected(self):
        with tempfile.TemporaryDirectory() as d:
            p = Policy(Path(d))
            p.check_write("state/seen.json")
            p.check_write("notes/notes.json")
            with self.assertRaises(PolicyViolation):
                p.check_write("PLAN.md")
            with self.assertRaises(PolicyViolation):
                p.check_write("state-evil/x.json")


if __name__ == "__main__":
    unittest.main()
