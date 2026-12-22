"""End-to-end runs on a tiny fake world (no network). Written after agent/run.py.

Covers the PLAN v1.1 counterexample end to end: Day 2, one board fails, and its
remembered postings stay listed (unobserved), not gone.
"""

import json
import shutil
import tempfile
import unittest
from pathlib import Path

from agent.loop import Response
from agent.run import Run

HERE = Path(__file__).resolve().parent.parent


def gh(jobs):
    return json.dumps({"jobs": [{"id": int(i), "title": t, "location": {"name": loc},
                                 "content": c, "absolute_url": f"https://x/{i}", "updated_at": "x"}
                                for i, t, loc, c in jobs]})


GOOD = "New grad role. 0-2 years of experience with Python. Pay: $100,000 - $120,000. We cannot sponsor visas."
AFFIRM_D1 = [("1", "Software Engineer I", "Remote US", GOOD), ("2", "Software Engineer", "Remote US", GOOD)]
ROBIN_D1 = [("9", "Software Engineer", "Menlo Park, CA", GOOD)]


class World(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        for f in ("plan.json", "examples/persona.example.json", "agent/policy.py"):
            (self.root / f).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(HERE / f, self.root / f)
        budget = json.loads((HERE / "budget.json").read_text())
        budget["liveness_pause_seconds"] = 0
        (self.root / "budget.json").write_text(json.dumps(budget))
        self.boards = [
            {"name": "affirm", "ats": "greenhouse", "url": "https://boards-api.greenhouse.io/v1/boards/affirm/jobs?content=true"},
            {"name": "robinhood", "ats": "greenhouse", "url": "https://boards-api.greenhouse.io/v1/boards/robinhood/jobs?content=true"},
        ]
        (self.root / "boards.json").write_text(json.dumps({"boards": self.boards}))
        seed = self.root / "seed" / "run-20261123-185425Z" / "raw"
        seed.mkdir(parents=True)
        for n, (b, jobs) in enumerate((("affirm", AFFIRM_D1), ("robinhood", ROBIN_D1)), 1):
            (seed / f"0{n}-{b}-a1.json").write_text(json.dumps(
                {"board": b, "url": self.boards[n - 1]["url"], "attempt": 1, "status": 200, "body": gh(jobs)}))

    def tearDown(self):
        self.tmp.cleanup()

    def day1(self):
        return Run(self.root, "seed/run-20261123-185425Z", None).go()

    def mem(self):
        return json.loads((self.root / "state" / "seen.json").read_text())

    def test_day1_seeded(self):
        m = self.day1()
        self.assertEqual(m["exit"], "finished")
        self.assertEqual(m["summary"], "verified")
        doc = self.mem()
        self.assertEqual(doc["version"], 1)
        f = doc["data"]["postings"]["affirm:1"]["listed"]
        self.assertEqual((f["value"], f["observed_at"], f.get("seeded")), (True, "2026-11-23T18:54:25Z", True))
        self.assertNotIn("live", doc["data"]["postings"]["affirm:1"])        # listed is not live

    def test_day2_failed_board_is_not_gone(self):
        self.day1()

        def boards(url, timeout):
            if "affirm" in url:
                return Response(503, "down")
            return Response(200, gh(ROBIN_D1))

        lv_calls = []
        def lv(url, timeout):
            lv_calls.append(url)
            return Response(200, json.dumps({"id": int(url.rsplit("/", 1)[1])}))

        m = Run(self.root, None, None, liveness_fetch=lv, board_fetch=boards).go()
        self.assertEqual(m["exit"], "incomplete")
        P = self.mem()["data"]["postings"]
        self.assertTrue(P["affirm:1"]["listed"]["value"])                     # still remembered as listed
        self.assertEqual(P["affirm:1"]["listed"]["observed_at"], "2026-11-23T18:54:25Z")
        diff = json.loads((self.root / "out" / m["run_id"] / "diff.json").read_text())
        self.assertEqual(diff["not_listed"], [])
        self.assertEqual(sorted(diff["unobserved"]), ["affirm:1", "affirm:2"])

    def test_day2_gone_posting_and_fresh_is_not_true(self):
        self.day1()

        def boards(url, timeout):
            if "affirm" in url:
                return Response(200, gh(AFFIRM_D1[:1] + [("3", "Software Engineer", "Remote US", GOOD)]))
            return Response(200, gh(ROBIN_D1))

        def lv(url, timeout):
            pid = url.rsplit("/", 1)[1]
            return Response(404, "{}") if pid == "2" else Response(200, json.dumps({"id": int(pid)}))

        m = Run(self.root, None, None, liveness_fetch=lv, board_fetch=boards).go()
        self.assertEqual(m["summary"], "verified", m)
        P = self.mem()["data"]["postings"]
        self.assertFalse(P["affirm:2"]["listed"]["value"])
        self.assertEqual(P["affirm:2"]["live"]["value"], "gone")
        self.assertIn("-> 404", P["affirm:2"]["live"]["source"])
        diff = json.loads((self.root / "out" / m["run_id"] / "diff.json").read_text())
        self.assertEqual(diff["new"], ["affirm:3"])

    def test_stale_write_rejected(self):
        self.day1()
        import time; time.sleep(1.1)   # run ids have 1 s resolution
        # memory is v1 now; a run that started from v0 must not overwrite it
        m = Run(self.root, "seed/run-20261123-185425Z", 0).go()
        self.assertEqual(m["exit"], "stale-write")
        self.assertEqual(self.mem()["version"], 1)
        rej = (self.root / "state" / "rejections.jsonl").read_text().splitlines()
        self.assertEqual(json.loads(rej[-1])["expected"], 0)


if __name__ == "__main__":
    unittest.main()
