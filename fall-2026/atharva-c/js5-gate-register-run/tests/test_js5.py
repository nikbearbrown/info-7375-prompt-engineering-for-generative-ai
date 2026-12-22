"""JS5 tests written AFTER the code (unlike tests/test_gate.py, which came first).

Real data: the Nov 30 Day 2 run copied unchanged from JS4 (out/run-20261130-044309Z).
"""

import json
import os
import tempfile
import unittest
from pathlib import Path

from agent import evalset as EV
from agent import fingerprint as FP
from agent import propose as PR
from agent import recheck as RC
from agent import run as RUN
from agent.loop import Response
from agent.policy import Policy, PolicyViolation
from agent.postings import load_run

ROOT = Path(__file__).resolve().parents[1]
DAY2 = ROOT / "out/run-20261130-044309Z"
PERSONA = json.loads((ROOT / "examples/persona.example.json").read_text())


class Boundaries(unittest.TestCase):
    def test_agent_cannot_write_approvals_but_can_write_approved(self):
        pol = Policy(ROOT)
        with self.assertRaises(PolicyViolation):
            pol.check_write("approvals/approvals.jsonl")
        pol.check_write("approved/x.json")

    def test_run_refuses_to_start_when_paused(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "PAUSE").write_text("paused by owner\n")
            cwd = os.getcwd()
            os.chdir(d)
            try:
                self.assertEqual(RUN.main([]), 7)
            finally:
                os.chdir(cwd)


class RecheckNormalisation(unittest.TestCase):
    """The recheck hashes a single-posting body with the same parser as the board list. If the
    two disagreed on an unchanged posting, every recheck would say TEXT CHANGED (a noisy check)."""

    def _first(self, name):
        rec = json.loads(next((DAY2 / "raw").glob(f"*-{name}-a1.json")).read_text())
        body = rec["body"] if not isinstance(rec["body"], str) else json.loads(rec["body"])
        return body["jobs"][0] if isinstance(body, dict) else body[0]

    def test_same_job_same_hash(self):
        listed = {p["uid"]: p for p in load_run(DAY2)}
        for board in ("affirm", "wealthfront"):
            job = self._first(board)
            p = next(v for v in listed.values() if v["board"] == board and v["id"] == str(job["id"]))
            rows = RC.recheck([p], lambda url, t: Response(200, json.dumps(job)), Policy(ROOT),
                              sleep=lambda s: None)
            self.assertEqual(rows[0]["result"], "live")
            self.assertEqual(rows[0]["text_sha256_now"], FP.sha(p["text"]), board)


class RealDay2Proposal(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p = PR.build(DAY2, PERSONA, PERSONA["skills"], ROOT / "boards.json", created_at="2026-11-30T05:00:00Z")

    def test_citizenship_restricted_postings_are_held_not_proposed(self):
        held = {h["uid"]: h for h in self.p["held"]}
        for u in ("robinhood:8385931", "robinhood:8355577"):
            self.assertEqual(held[u]["decision"], "ESCALATED")
            self.assertNotIn(u, [i["uid"] for i in self.p["items"]])

    def test_batches_and_skip_rate(self):
        self.assertTrue(all(len(b["uids"]) <= 8 for b in self.p["batches"]))
        self.assertGreaterEqual(self.p["skip"]["skip_rate"], 0.5)
        self.assertEqual(self.p["expires_at"], "2026-12-01T04:43:09Z")


class EvalSet(unittest.TestCase):
    def test_numbers_in_approval_md(self):
        cwd = os.getcwd()
        os.chdir(ROOT)
        try:
            import csv
            rows = list(csv.DictReader(open("evalset/should_skip.csv", encoding="utf-8")))
            gone = {json.loads(l)["uid"] for l in Path(EV.DEAD_EVIDENCE).read_text().splitlines()
                    if json.loads(l).get("result") == "gone"}
            res = EV.evaluate(rows, PERSONA, gone)
        finally:
            os.chdir(cwd)
        self.assertEqual(sum(r["js4_skipped"] for r in res), 79)
        self.assertEqual(sum(r["js5_skipped"] for r in res), 82)
        adv = next(r for r in res if r["uid"] == "synthetic:adv-001")
        self.assertTrue(adv["filter_keep"])          # the filter is fooled by the injected posting
        self.assertTrue(adv["js5_skipped"])


if __name__ == "__main__":
    unittest.main()
