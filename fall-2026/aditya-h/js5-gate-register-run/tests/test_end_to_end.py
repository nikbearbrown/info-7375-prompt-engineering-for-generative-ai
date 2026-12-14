"""Offline end-to-end and regression tests (added 2026-12-13 after three bugs of mine in the live session:
an oversized commit, a shell-array mis-recording, and a relative-path crash in act). Written before the fixes.
The whole chain collect-listing -> propose -> record -> act -> verify runs on fixture data, no network."""
import datetime as dt
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest

import agent5
import gate

HERE = pathlib.Path(__file__).resolve().parents[1]


def gh(*jobs):
    return json.dumps({"jobs": [{"id": i, "title": t, "location": {"name": "New York"}, "offices": [{"name": "US"}],
                                 "first_published": "2026-12-12T00:00:00Z", "absolute_url": f"https://x/{i}",
                                 "content": c} for i, t, c in jobs]}).encode()


def make_run(root, name, jobs):
    run = root / name
    (run / "raw").mkdir(parents=True)
    body = gh(*jobs)
    (run / "raw" / "greenhouse__stripe.json").write_bytes(body)
    (run / "listing.json").write_text(json.dumps({"fetched_at": "2026-12-13T00:00:00Z", "boards": {
        "greenhouse/stripe": {"ok": True, "raw": "raw/greenhouse__stripe.json", "sha256": "x", "count": len(jobs),
                              "ids": [f"greenhouse/stripe:{j[0]}" for j in jobs]}}}))
    return run


JOBS = [(1, "Product Manager, Billing", "You will own billing and payments. We do sponsor visas."),
        (2, "Product Manager, Payments", "You will own payments. We are unable to sponsor visas."),
        (3, "Product Manager, Checkout", "You will own checkout and payments analytics."),
        (4, "Software Engineer", "You will build APIs.")]


class EndToEnd(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self.tmp.name)
        self.mem = self.root / "mem.json"
        self.mem.write_text(json.dumps({"postings": {}}))
        self.appr = self.root / "approvals"

    def tearDown(self):
        self.tmp.cleanup()

    def test_whole_chain_offline(self):
        run = make_run(self.root, "day", JOBS)
        paths, s = agent5.propose(run, memory=self.mem)
        self.assertEqual((s["evaluated"], s["proposed"], s["skipped"]), (4, 2, 2))   # #2 no-sponsor, #4 no role word
        p = json.loads(paths[0].read_text())
        # #3 (payments + analytics, score 5) ranks above #1 (payments only, score 4)
        self.assertEqual([(i["id"], i["checks"]["triage"]) for i in p["items"]],
                         [("greenhouse/stripe:3", "escalate"), ("greenhouse/stripe:1", "propose")])
        gate.record(paths[0], "1 refuse\n2 approve", gate.by_number(p, {1: "refuse", 2: "approve"}), approvals_dir=self.appr)
        fresh = make_run(self.root, "fresh", JOBS)
        rel = os.path.relpath(paths[0])                     # regression: act must accept a relative path
        r = agent5.act(rel, fresh_run=fresh, approvals_dir=self.appr)
        self.assertEqual(r["answer"], "approve")
        self.assertEqual(r["approved_items"], ["greenhouse/stripe:1"])
        acted = json.loads((paths[0].parent / "acted.json").read_text())
        self.assertFalse(acted["sent_anywhere"])

    def test_dead_by_act_time_refuses(self):
        run = make_run(self.root, "day", JOBS)
        paths, _ = agent5.propose(run, memory=self.mem)
        p = json.loads(paths[0].read_text())
        gate.record(paths[0], "2 approve", gate.by_number(p, {2: "approve"}), approvals_dir=self.appr)  # stripe:1
        fresh = make_run(self.root, "fresh", [j for j in JOBS if j[0] != 1])                            # ...then it dies
        r = agent5.act(paths[0], fresh_run=fresh, approvals_dir=self.appr)
        self.assertEqual(r["answer"], "refuse")
        self.assertFalse((paths[0].parent / "acted.json").exists())


class RecordByNumber(unittest.TestCase):
    """Regression: decisions are given by the numbers Aditya sees (1..n), never by shell-array indexing."""

    def test_by_number_maps_and_rejects_bad_input(self):
        p = {"items": [{"id": "a"}, {"id": "b"}]}
        self.assertEqual(gate.by_number(p, {1: "approve", 2: "defer"}), {"a": "approve", "b": "defer"})
        for bad in ({3: "approve"}, {1: "yes"}, {0: "approve"}):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                gate.by_number(p, bad)

    def test_cli_by_number(self):
        with tempfile.TemporaryDirectory() as d:
            run = make_run(pathlib.Path(d), "day", JOBS)
            mem = pathlib.Path(d) / "m.json"
            mem.write_text(json.dumps({"postings": {}}))
            paths, _ = agent5.propose(run, memory=mem)
            out = subprocess.run([sys.executable, str(HERE / "gate.py"), "record", str(paths[0]), "--verbatim", "1 approve",
                                  "--number", "1=approve", "2=defer", "--approvals-dir", str(pathlib.Path(d) / "ap")],
                                 capture_output=True, text=True)
            self.assertEqual(out.returncode, 0, out.stderr)
            a = json.loads(pathlib.Path(out.stdout.strip()).read_text())
            self.assertEqual(sorted(a["items"].values()), ["approve", "defer"])


class LivenessFetchKeepsNoRaw(unittest.TestCase):
    """Regression for the 120 MB commit: a liveness-only fetch must not leave raw files behind."""

    def test_act_uses_keep_raw_false(self):
        import inspect
        self.assertIn("collect(keep_raw=False)", inspect.getsource(agent5.act))


if __name__ == "__main__":
    unittest.main()
