"""Memory tests from PLAN.md v2 (written before memory.py / diff.py). Constructed postings only."""
import json
import pathlib
import tempfile
import threading
import unittest

import diff
import memory


def rec(status="live", seeded=False):
    return {"status": status, "first_seen": "2026-12-01T00:31:05Z", "last_seen": "2026-12-01T00:31:05Z",
            "last_checked_run": "day1", "seeded": seeded, "reappeared": False,
            "source": {"run": "day1", "file": "raw/x.json", "sha256": "ab"}}


def post(i, board="greenhouse/stripe", title="Product Manager", text="You will own payments."):
    return {"key": board, "id": f"{board}:{i}", "title": title, "text": text, "location_name": "New York",
            "us_office": True, "published": "2026-12-05T00:00:00Z", "url": f"https://x/{i}"}


class CompareAndSwap(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = pathlib.Path(self.tmp.name) / "state.json"
        memory.write_cas(self.path, {"postings": {}, "notes": []}, expected_version=0)

    def tearDown(self):
        self.tmp.cleanup()

    def test_versions_increment(self):
        s = memory.load(self.path)
        self.assertEqual(s["version"], 1)
        memory.write_cas(self.path, {**s, "notes": ["a"]}, expected_version=1)
        self.assertEqual(memory.load(self.path)["version"], 2)

    def test_stale_write_rejected_and_file_unchanged(self):
        s = memory.load(self.path)
        memory.write_cas(self.path, {**s, "notes": ["A"]}, expected_version=1)
        before = self.path.read_bytes()
        with self.assertRaises(memory.StaleWrite) as cm:
            memory.write_cas(self.path, {**s, "notes": ["B"]}, expected_version=1)
        self.assertEqual(cm.exception.found, 2)
        self.assertEqual(self.path.read_bytes(), before)

    def test_merge_after_stale_keeps_both_workers(self):
        base = memory.load(self.path)
        a = {"boards": ["greenhouse/stripe"], "postings": {"greenhouse/stripe:1": rec()}, "notes": [{"worker": "A"}]}
        b = {"boards": ["ashby/openai"], "postings": {"ashby/openai:x": rec()}, "notes": [{"worker": "B"}]}
        memory.write_cas(self.path, memory.apply(base, a), expected_version=1)
        result = memory.commit(self.path, base, b)  # stale on first try -> re-read, merge, write
        self.assertEqual(result["outcome"], "merged-after-stale")
        final = memory.load(self.path)
        self.assertEqual(set(final["postings"]), {"greenhouse/stripe:1", "ashby/openai:x"})
        self.assertEqual(final["version"], 3)
        self.assertEqual([n["worker"] for n in final["notes"]], ["A", "B"])

    def test_concurrent_commits_lose_nothing(self):
        base = memory.load(self.path)
        changes = [{"boards": [f"lever/b{i}"], "postings": {f"lever/b{i}:1": rec()}, "notes": [{"worker": i}]}
                   for i in range(2)]
        barrier = threading.Barrier(2)
        out = []

        def go(ch):
            barrier.wait()
            out.append(memory.commit(self.path, base, ch))

        ts = [threading.Thread(target=go, args=(c,)) for c in changes]
        [t.start() for t in ts]
        [t.join() for t in ts]
        final = memory.load(self.path)
        self.assertEqual(len(final["postings"]), 2)
        self.assertEqual(final["version"], 3)

    def test_naive_write_loses_an_update(self):
        """The premortem's failure, reproduced deterministically: both read v1, both write blindly."""
        base = memory.load(self.path)
        a = {"boards": ["lever/a"], "postings": {"lever/a:1": rec()}, "notes": []}
        b = {"boards": ["lever/b"], "postings": {"lever/b:1": rec()}, "notes": []}
        memory.write_naive(self.path, memory.apply(base, a))
        memory.write_naive(self.path, memory.apply(base, b))
        self.assertEqual(set(memory.load(self.path)["postings"]), {"lever/b:1"})  # A's update is gone

    def test_keys_must_be_board_namespaced_strings(self):
        s = memory.load(self.path)
        with self.assertRaises(ValueError):
            memory.write_cas(self.path, {**s, "postings": {"8172510": rec()}}, expected_version=1)


class Assess(unittest.TestCase):
    REM = {"greenhouse/stripe:1": rec(), "greenhouse/stripe:2": rec(), "greenhouse/stripe:3": rec("gone")}

    def test_live_gone_new_reappeared(self):
        today = [post(1), post(3), post(4)]
        r = diff.assess("greenhouse/stripe", self.REM, today, "day2", "raw/f.json", "sha")
        self.assertEqual(r["new"], ["greenhouse/stripe:4"])
        self.assertEqual(r["gone"], ["greenhouse/stripe:2"])
        self.assertEqual(r["reappeared"], ["greenhouse/stripe:3"])
        self.assertEqual(r["postings"]["greenhouse/stripe:2"]["status"], "gone")
        self.assertTrue(r["postings"]["greenhouse/stripe:3"]["reappeared"])
        self.assertEqual(r["postings"]["greenhouse/stripe:4"]["source"]["file"], "raw/f.json")

    def test_failed_board_marks_unknown_not_gone(self):
        r = diff.assess("greenhouse/stripe", self.REM, None, "day2", None, None, reason="HTTP 503")
        self.assertEqual({v["status"] for k, v in r["postings"].items() if k != "greenhouse/stripe:3"}, {"unknown"})
        self.assertEqual((r["new"], r["gone"]), ([], []))

    def test_suspect_board_marks_unknown(self):
        many = {f"greenhouse/stripe:{i}": rec() for i in range(10)}
        r = diff.assess("greenhouse/stripe", many, [post(1), post(2), post(3)], "day2", "raw/f.json", "sha")
        self.assertTrue(r["suspect"])
        self.assertEqual({v["status"] for v in r["postings"].values()}, {"unknown"})
        self.assertEqual(r["new"], [])

    def test_first_success_is_baseline(self):
        r = diff.assess("ashby/openai", {}, [post("a", "ashby/openai"), post("b", "ashby/openai")], "day2", "raw/f", "s")
        self.assertTrue(r["baseline"])
        self.assertEqual(r["new"], [])
        self.assertEqual(len(r["postings"]), 2)


class BudgetsMatchPlan(unittest.TestCase):
    def test_constant_matches_plan_table(self):
        import re
        import agent
        text = (pathlib.Path(__file__).resolve().parents[1] / "PLAN.md").read_text()
        self.assertIn(f"| Claude calls (S6) | {agent.BUDGETS['claude_calls']} per run", text)
        self.assertIn(f"| HTTP requests, both workers | {agent.BUDGETS['requests']} per run |", text)
        self.assertIn(f"| compare-and-swap attempts per worker | {agent.BUDGETS['cas_attempts']} |", text)


if __name__ == "__main__":
    unittest.main()
