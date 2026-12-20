"""Unit tests for step 3: loop, resume, rounds, gate edges, held-out approval (fixture only)."""
import collections
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from readback.canon import canonical, sha256_hex

PROJECT = Path(__file__).resolve().parents[2]
DATA = PROJECT / "data" / "ami"


class CliCase(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.out = Path(t.name) / "out"
        self.run_dir = self.out / "u"
        self.v0 = sha256_hex((DATA / "rubric-v0.md").read_bytes())

    def tearDown(self):
        self.assertEqual(sha256_hex((DATA / "rubric-v0.md").read_bytes()), self.v0)

    def cli(self, *args, expected=0):
        p = subprocess.run([sys.executable, "-m", "readback", *map(str, args)], cwd=PROJECT, text=True,
                           capture_output=True, timeout=60, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
        self.assertEqual(p.returncode, expected, p.stdout + p.stderr)
        return p

    def run_fixture(self, *extra, expected=0, scenario="default", budget=150, split="dev"):
        return self.cli("run", "--data", DATA, "--split", split, "--provider", "fixture", "--fixture-scenario",
                        scenario, "--budget", budget, "--out-root", self.out, "--run-id", "u", *extra,
                        expected=expected)

    def events(self, kind=None):
        es = [json.loads(l) for l in (self.run_dir / "ledger.jsonl").read_text(encoding="utf-8").splitlines()]
        return [e for e in es if kind is None or e["type"] == kind]

    def active_card(self):
        cid = [e["payload"]["card_id"] for e in self.events("card.created")][-1]
        return json.loads((self.run_dir / "cards" / ("%s.json" % cid)).read_text(encoding="utf-8"))

    def approve(self, answer="A"):
        c = self.active_card()
        return self.cli("gate", "--run", self.run_dir, "--card", c["card_id"], "--sha", c["card_sha256"],
                        "--approve", "--answer", answer)


class LoopTests(CliCase):
    def test_resume_after_budget_stop_repeats_no_completed_dispatch(self):  # PREMORTEM P6
        self.run_fixture(budget=10)
        self.assertEqual(self.events("stop")[-1]["payload"]["reason"], "budget_exhausted")
        done_before = {(p["judge"], p["clause"], p["item"], p["purpose"], p["round"])
                       for p in (e["payload"] for e in self.events("judge.verdict"))}
        self.assertEqual(len(done_before), 10)
        self.run_fixture("--resume")
        calls = [(p["judge"], p["clause"], p["item"], p["purpose"], p["round"], p["attempt"])
                 for p in (e["payload"] for e in self.events("judge.call"))]
        self.assertEqual([k for k, n in collections.Counter(calls).items() if n > 1], [])
        self.assertEqual(len(calls), 42)  # 40 grades + 2 regrades, each dispatched once
        self.assertEqual(self.events("stop")[-1]["payload"]["reason"], "awaiting_human")
        self.assertEqual(self.events("stop")[-1]["payload"]["calls_used"], 43)

    def test_refusals(self):
        self.run_fixture(split="heldout", expected=2)
        self.assertFalse(self.out.exists() and any(self.out.iterdir()))
        self.cli("run", "--data", DATA, "--split", "dev", "--provider", "claude-cli", "--out-root", self.out,
                 "--run-id", "u", "--inject", "fabricate-quote:judge=B,clause=C2,item=ES2007a", expected=2)
        self.run_fixture("--inject", "fabricate-quote:everything", expected=2)
        self.cli("run", "--data", DATA, "--split", "dev", "--provider", "fixture", "--out-root", self.out,
                 "--run-id", "../escape", expected=2)
        self.run_fixture()
        self.run_fixture(expected=2)  # ledger exists, no --resume
        self.run_fixture("--resume", scenario="self-flip", expected=2)  # changed inputs

    def test_rounds_continue_after_approval_until_round_cap(self):
        self.run_fixture()
        for n in (1, 2, 3):
            self.approve()
            self.assertTrue((self.run_dir / ("rubric-v%d.md" % n)).exists())
            p = self.run_fixture("--resume")
            calls_this_round = [e for e in self.events("judge.call") if e["payload"]["round"] == n]
            # Only the revised clause C4 is re-dispatched; unchanged clauses are cache hits.
            self.assertEqual({e["payload"]["clause"] for e in calls_this_round}, {"C4"})
        self.assertEqual(self.events("stop")[-1]["payload"]["reason"], "round_cap")
        self.assertIn("stop: round_cap", p.stdout)
        self.assertFalse((self.run_dir / "rubric-v4.md").exists())
        self.run_fixture("--resume", expected=2)

    def test_resume_while_awaiting_shows_same_card(self):
        first = self.run_fixture()
        again = self.run_fixture("--resume")
        digest = self.active_card()["card_sha256"]
        self.assertIn(digest, first.stdout)
        self.assertIn(digest, again.stdout)
        self.assertEqual(len(self.events("card.created")), 1)


class GateTests(CliCase):
    def test_rewrite_outside_phrase_is_refused(self):  # PREMORTEM P3
        self.run_fixture()
        c = self.active_card()
        bad = c["old_text"].replace(c["phrase"], "left open", 1).replace("decisions", "choices", 1)
        p = self.cli("gate", "--run", self.run_dir, "--card", c["card_id"], "--sha", c["card_sha256"],
                     "--rewrite", bad, expected=2)
        self.assertIn("refused_edit_boundary", p.stdout)
        self.assertEqual(len(self.events("card.created")), 1)
        self.assertFalse(list(self.run_dir.glob("rubric-v*.md")))

    def test_defer_then_resume_refused_and_unknown_card(self):
        self.run_fixture()
        c = self.active_card()
        self.cli("gate", "--run", self.run_dir, "--card", "nope", "--sha", c["card_sha256"], "--defer", expected=2)
        self.cli("gate", "--run", self.run_dir, "--card", c["card_id"], "--sha", c["card_sha256"], "--defer")
        self.assertEqual(self.events("stop")[-1]["payload"]["reason"], "human_deferred")
        self.cli("gate", "--run", self.run_dir, "--card", c["card_id"], "--sha", c["card_sha256"],
                 "--approve", "--answer", "A", expected=2)
        self.assertFalse(list(self.run_dir.glob("rubric-v*.md")))
        self.run_fixture("--resume", expected=2)

    def test_tampered_card_file_is_refused(self):
        self.run_fixture()
        c = self.active_card()
        path = self.run_dir / "cards" / ("%s.json" % c["card_id"])
        tampered = dict(c, proposed_text=c["old_text"].replace(c["phrase"], "were argued about", 1))
        path.write_bytes(canonical(tampered) + b"\n")
        p = self.cli("gate", "--run", self.run_dir, "--card", c["card_id"], "--sha", c["card_sha256"],
                     "--approve", "--answer", "A", expected=2)
        self.assertIn("refused_hash_mismatch", p.stdout)
        self.assertFalse(list(self.run_dir.glob("rubric-v*.md")))


class HeldoutTests(CliCase):
    def test_wrong_approval_creates_no_lock_and_reports_agreement(self):
        self.run_fixture()
        self.approve()
        v1 = self.run_dir / "rubric-v1.md"
        args = ("eval", "heldout", "--data", DATA, "--provider", "fixture", "--rubric-v1", v1, "--out-root", self.out)
        p = self.cli(*args, "--approve-sha", "0" * 64, expected=2)
        self.assertFalse((self.out / "heldout.lock").exists())
        man = json.loads(p.stdout.splitlines()[1])
        good = sha256_hex(canonical(man))
        p = self.cli(*args, "--approve-sha", good)
        self.assertIn("C4  v0 1.00 (coverage 1.00)  ->  v1 1.00 (coverage 1.00)", p.stdout)
        result = json.loads((self.out / "heldout-eval" / "result.json").read_text())
        self.assertEqual((result["label"], result["complete"], result["items"][0]), ("FIXTURE", True, "ES2006d"))
        self.cli(*args, "--approve-sha", good, expected=2)


if __name__ == "__main__":
    unittest.main()
