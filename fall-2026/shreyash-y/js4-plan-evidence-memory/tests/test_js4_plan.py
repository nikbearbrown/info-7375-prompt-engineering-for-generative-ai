"""P0 check-plan (PLAN.md section 4 and E1): acyclic is not the same as executable. Includes the
review's counterexample F1 as a test on the frozen v1. Written by Claude Code before js4/plan.py."""
import copy
import hashlib
import json
import pathlib
import shutil
import tempfile
import unittest

HERE = pathlib.Path(__file__).resolve().parent.parent


class Executable(unittest.TestCase):
    def setUp(self):
        from js4 import plan
        self.plan = plan

    def test_F1_v1_is_acyclic_but_a_seeded_day_cannot_run(self):
        v1 = self.plan.parse((HERE / "plan" / "PLAN-v1.md").read_text())
        live = self.plan.check_order(v1, "LIVE")
        seeded = self.plan.check_order(v1, "SEEDED")
        self.assertTrue(live["acyclic"])
        self.assertTrue(live["executable"])
        self.assertTrue(seeded["acyclic"])
        self.assertFalse(seeded["executable"])
        stuck = " ".join(seeded["problems"])
        for step in ("A.verify", "A.write-notes", "B.verify", "B.write-notes", "report"):
            self.assertIn(step, stuck)

    def test_v2_runs_in_both_modes(self):
        v2 = self.plan.parse((HERE / "PLAN.md").read_text())
        for mode in ("LIVE", "SEEDED"):
            r = self.plan.check_order(v2, mode)
            self.assertTrue(r["acyclic"] and r["executable"], (mode, r["problems"]))
        order = self.plan.check_order(v2, "LIVE")["order"]
        self.assertLess(order.index("A.collect"), order.index("A.read-notes"), "v2: P1 runs after P2 (F9)")
        self.assertEqual(order[-2:], ["report", "check-report"])

    def test_a_cycle_is_found(self):
        v2 = self.plan.parse((HERE / "PLAN.md").read_text())
        bad = copy.deepcopy(v2)
        next(s for s in bad["steps"] if s["id"] == "collect")["needs"].append("verify")
        r = self.plan.check_order(bad, "LIVE")
        self.assertFalse(r["acyclic"])
        self.assertFalse(r["executable"])

    def test_an_unknown_need_is_a_problem(self):
        v2 = self.plan.parse((HERE / "PLAN.md").read_text())
        bad = copy.deepcopy(v2)
        next(s for s in bad["steps"] if s["id"] == "diff")["needs"].append("no-such-step")
        self.assertTrue(any("no-such-step" in p for p in self.plan.check_order(bad, "LIVE")["problems"]))

    def test_every_edge_is_a_declared_need(self):
        v2 = self.plan.parse((HERE / "PLAN.md").read_text())
        self.assertEqual(self.plan.check_edges(v2), [])
        bad = copy.deepcopy(v2)
        bad["edges"]["E5"]["to"] = ["report-x"]
        self.assertNotEqual(self.plan.check_edges(bad), [])


class Approval(unittest.TestCase):
    def setUp(self):
        from js4 import plan
        self.plan = plan
        self.text = (HERE / "PLAN.md").read_text()
        self.approved = json.loads((HERE / "plan" / "APPROVED.json").read_text())

    def test_the_plan_on_disk_is_the_approved_plan(self):
        self.assertEqual(self.plan.check_approval(self.text, self.approved), [])

    def test_a_budget_row_added_after_approval_is_refused(self):
        row = "| 2026-12-01 | 6 | 99 | 120 | 99 | 9 | the agent |\n"
        marker = "| 2026-11-30 | 6 | 12 |"
        i = self.text.index(marker)
        j = self.text.index("\n", i) + 1
        changed = self.text[:j] + row + self.text[j:]
        self.assertTrue(any("budget table" in p for p in self.plan.check_approval(changed, self.approved)))

    def test_a_changed_appendix_is_refused(self):
        changed = self.text.replace('"max_lookups": 12', '"max_lookups": 20', 1)
        self.assertTrue(any("Appendix A" in p for p in self.plan.check_approval(changed, self.approved)))


class Budgets(unittest.TestCase):
    def setUp(self):
        from js4 import plan
        self.plan = plan
        self.text = (HERE / "PLAN.md").read_text()
        self.p = plan.parse(self.text)

    def test_the_split_fits_the_latest_row(self):
        self.assertEqual(self.plan.check_budgets(self.p, self.plan.budget_rows(self.text)), [])

    def test_a_split_above_the_latest_row_is_refused(self):
        bad = copy.deepcopy(self.p)
        bad["watchers"]["A"]["budget"]["max_lookups"] = 20
        self.assertTrue(any("lookups" in p for p in self.plan.check_budgets(bad, self.plan.budget_rows(self.text))))
        bad = copy.deepcopy(self.p)
        bad["watchers"]["B"]["budget"]["max_requests"] = 9
        self.assertTrue(any("list requests" in p for p in self.plan.check_budgets(bad, self.plan.budget_rows(self.text))))
        bad = copy.deepcopy(self.p)
        bad["watchers"]["B"]["budget"]["max_watcher_seconds"] = 301
        self.assertTrue(any("seconds" in p for p in self.plan.check_budgets(bad, self.plan.budget_rows(self.text))))


class ReplayMap(unittest.TestCase):
    """F8: the saved 2026-11-25 bytes must still be the bytes that day's trace recorded."""

    def setUp(self):
        from js4 import plan
        self.plan = plan

    def test_the_real_map_matches_the_original_trace(self):
        self.assertEqual(self.plan.check_replay_map(HERE / "seed" / "replay-map-20261125.json", HERE), [])

    def test_an_edited_saved_file_is_refused(self):
        tmp = pathlib.Path(tempfile.mkdtemp(dir=HERE / "runs"))
        try:
            src = HERE / "runs" / "20261125T220655Z" / "raw" / "lever-whoop-attempt1.json"
            edited = tmp / "lever-whoop-attempt1.json"
            edited.write_bytes(src.read_bytes().replace(b"[]", b"[ ]"))
            # The map is JS2's replay format ({url: {"status", "file"}}, files relative to the map), so
            # jsagent/transport.Replay reads it unchanged; keys starting with "_" are notes, not URLs.
            m = json.loads((HERE / "seed" / "replay-map-20261125.json").read_text())
            url = next(u for u, e in m.items() if not u.startswith("_") and e["file"].endswith("lever-whoop-attempt1.json"))
            m[url]["file"] = edited.name
            mp = tmp / "map.json"
            mp.write_text(json.dumps(m))
            problems = self.plan.check_replay_map(mp, HERE)
            self.assertTrue(any("sha256" in p for p in problems), problems)
        finally:
            shutil.rmtree(tmp)


if __name__ == "__main__":
    unittest.main()
