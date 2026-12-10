"""PLAN.md S0 gate and the S1->S2->S3 edge checks. Constructed data only."""

import gzip
import hashlib
import json
import pathlib
import subprocess
import tempfile
import unittest
from unittest import mock

from agent import js4
from agent.policy import Policy

ROOT = pathlib.Path(__file__).resolve().parent.parent


class FakeProc:
    def __init__(self, rc=0, out=""):
        self.returncode, self.stdout = rc, out


def fake_git(dirty=False):
    def run(cmd, **kw):
        if cmd[:2] == ["git", "rev-parse"]:
            return FakeProc(0, "abc123\n")
        if cmd[0] == "git":
            return FakeProc(0, " M agent/memory.py\n" if dirty else "")
    return run


def probe_ok():
    return True, {"stdout": "PROBE-OK"}


def probe_fails():
    # CE1: the CLI is installed and `claude --version` works, but no call can
    return False, {"stdout": "Failed to authenticate"}


class TestGate(unittest.TestCase):
    def test_js4_budgets_match_plan(self):
        plan = (ROOT / "PLAN.md").read_text()
        limits = json.loads((ROOT / "config/budgets-js4.json").read_text())
        self.assertEqual(js4.js4_budget_mismatches(plan, limits), [])

    def test_budget_raised_in_config_only_is_caught(self):
        plan = (ROOT / "PLAN.md").read_text()
        self.assertTrue(js4.js4_budget_mismatches(
            plan, {"liveness_gets": 10, "claude_calls": 400}))

    def test_dirty_plan_refused(self):
        with mock.patch.object(js4, "MEM", pathlib.Path(tempfile.mkdtemp())):
            with self.assertRaisesRegex(js4.GateRefused, "uncommitted"):
                js4.gate(Policy(ROOT), live=False, git=fake_git(dirty=True))

    def test_live_without_memory_refused(self):
        with mock.patch.object(js4, "MEM", pathlib.Path(tempfile.mkdtemp())):
            with self.assertRaisesRegex(js4.GateRefused, "day 1"):
                js4.gate(Policy(ROOT), live=True, git=fake_git())

    def test_failed_probe_refused_when_claude_needed(self):
        with mock.patch.object(js4, "MEM", pathlib.Path(tempfile.mkdtemp())):
            with self.assertRaisesRegex(js4.GateRefused, "PROBE-OK"):
                js4.gate(Policy(ROOT), live=False, need_claude=True,
                         git=fake_git(), probe=probe_fails)
            # not needed -> not called
            js4.gate(Policy(ROOT), live=False, git=fake_git(),
                     probe=probe_fails)
            _, _, info = js4.gate(Policy(ROOT), live=False, need_claude=True,
                                  git=fake_git(), probe=probe_ok)
            self.assertEqual(info["git_head"], "abc123")

    def test_replay_refused_when_memory_exists(self):
        d = pathlib.Path(tempfile.mkdtemp())
        (d / "seen.json").write_text("{}")
        with mock.patch.object(js4, "MEM", d):
            with self.assertRaisesRegex(js4.GateRefused, "replay refused"):
                js4.gate(Policy(ROOT), live=False, git=fake_git())
            js4.gate(Policy(ROOT), live=True, git=fake_git())

    def test_stamp_to_iso(self):
        self.assertEqual(js4.stamp_to_iso("2026-11-24T220432Z"),
                         "2026-11-24T22:04:32Z")


class TestLookups(unittest.TestCase):
    def test_new_must_be_in_raw_and_gone_absent(self):
        diff = {"boards": {"greenhouse/acme": {"new": ["greenhouse/acme/9"],
                                                "gone": ["greenhouse/acme/1"]}}}
        ok = js4.lookup_problems(diff, {"greenhouse/acme": {"9"}},
                                 {"greenhouse/acme": {"status": "ok"}})
        self.assertEqual(ok, [])
        bad = js4.lookup_problems(diff, {"greenhouse/acme": {"1"}},
                                  {"greenhouse/acme": {"status": "ok"}})
        self.assertEqual(len(bad), 2)

    def test_raw_job_ids_per_ats(self):
        self.assertEqual(js4.raw_job_ids("lever", b'[{"id": "a"}]'), ["a"])
        self.assertEqual(js4.raw_job_ids("greenhouse",
                                         b'{"jobs": [{"id": 5}]}'), ["5"])


class TestEdgeChecks(unittest.TestCase):
    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp(dir=ROOT / "runs"))
        self.body = b'{"jobs": [{"id": 0}, {"id": 1}]}'
        self.raw = self.tmp / "greenhouse-acme-attempt1-http200.body.gz"
        self.raw.write_bytes(gzip.compress(self.body))
        self.rel = str(self.raw.relative_to(ROOT))
        self.sha = hashlib.sha256(self.body).hexdigest()
        self.report = {"boards": [
            {"ats": "greenhouse", "board": "acme", "status": "ok"},
            {"ats": "lever", "board": "beta", "status": "timeout"}],
            "boards_counted": ["greenhouse/acme"]}
        self.posts = [{"ats": "greenhouse", "board": "acme",
                       "key": f"greenhouse/acme/{i}", "title": "t"}
                      for i in range(2)]

    def tearDown(self):
        import shutil
        shutil.rmtree(self.tmp)

    def trace(self, sha=None, jobs=2):
        return [{"event": "request", "ats": "greenhouse", "board": "acme",
                 "raw": self.rel, "sha256": sha or self.sha, "jobs": jobs}]

    def test_clean(self):
        bad, boards = js4.edge_checks("r", self.report, self.trace(),
                                      self.posts)
        self.assertEqual(bad, [])
        self.assertEqual(len(boards["greenhouse/acme"]["postings"]), 2)
        self.assertEqual(boards["lever/beta"]["status"], "timeout")
        self.assertEqual(boards["lever/beta"]["postings"], [])

    def test_hash_mismatch_stops(self):
        bad, _ = js4.edge_checks("r", self.report, self.trace(sha="0" * 64),
                                 self.posts)
        self.assertTrue(any("sha256" in b for b in bad))

    def test_count_mismatch_stops(self):
        bad, _ = js4.edge_checks("r", self.report, self.trace(jobs=99),
                                 self.posts)
        self.assertTrue(any("parsed 2" in b and "99" in b for b in bad))


if __name__ == "__main__":
    unittest.main()
