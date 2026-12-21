"""Unit tests for step 7: held-out on a gate-approved pair whose base is a planted variant."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from readback.canon import canonical, sha256_hex
from readback.inputs import load_rubric

PROJECT = Path(__file__).resolve().parents[2]
DATA = PROJECT / "data" / "ami"
CASES = PROJECT / "eval" / "planted-cases.draft.json"


class HeldoutBaseRubric(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.out = Path(t.name) / "out"
        self.v0 = sha256_hex((DATA / "rubric-v0.md").read_bytes())

    def tearDown(self):
        self.assertEqual(sha256_hex((DATA / "rubric-v0.md").read_bytes()), self.v0)

    def cli(self, *args, expected=0):
        p = subprocess.run([sys.executable, "-m", "readback", *map(str, args)], cwd=PROJECT, text=True,
                           capture_output=True, timeout=120, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
        self.assertEqual(p.returncode, expected, p.stdout + p.stderr)
        return p

    def approved_variant(self):
        self.cli("eval", "planted", "--data", DATA, "--cases", CASES, "--split", "dev", "--provider", "fixture",
                 "--out-root", self.out)
        run = self.out / "planted-dev" / "vague-C4"
        card = json.loads(sorted((run / "cards").glob("*.json"))[-1].read_text())
        self.cli("gate", "--run", run, "--card", card["card_id"], "--sha", card["card_sha256"],
                 "--approve", "--answer", "A")
        return run

    def heldout(self, v0, v1, sha, expected=0):
        args = ["eval", "heldout", "--data", DATA, "--provider", "fixture", "--rubric-v1", v1,
                "--approve-sha", sha, "--out-root", self.out / "h"]
        if v0 is not None:
            args += ["--rubric-v0", v0]
        return self.cli(*args, expected=expected)

    def test_variant_base_scores_only_the_gated_clause(self):
        run = self.approved_variant()
        v0, v1 = run / "rubric-variant.md", run / "rubric-v1.md"
        man = {"split_sha256": sha256_hex((DATA / "split.json").read_bytes()),
               "rubric_v0_sha256": load_rubric(v0).sha256, "rubric_v1_sha256": load_rubric(v1).sha256}
        p = self.heldout(v0, v1, sha256_hex(canonical(man)))
        self.assertEqual(json.loads(p.stdout.splitlines()[1]), man)
        self.assertNotEqual(man["rubric_v0_sha256"], self.v0)
        result = json.loads((self.out / "h" / "heldout-eval" / "result.json").read_text())
        self.assertEqual(sorted(result["clauses"]), ["C4"])
        self.assertTrue(result["complete"])
        led = [json.loads(l) for l in (self.out / "h" / "heldout-eval" / "ledger.jsonl").read_text().splitlines()]
        calls = [e["payload"] for e in led if e["type"] == "judge.call"]
        self.assertEqual(len(calls), 24)  # 1 clause x 6 meetings x 2 judges x 2 versions
        self.assertEqual({c["item"] for c in calls}, set(result["items"]))
        self.assertEqual(len(result["items"]), 6)
        start = led[0]["payload"]
        self.assertEqual(start["rubric_v0"], str(v0.resolve()))  # outside the project, so kept absolute
        self.assertIn("seq", start["gate_approval"])

    def test_pair_the_gate_never_approved_is_refused_without_lock(self):
        run = self.approved_variant()
        v1 = run / "rubric-v1.md"
        # Real v0 with the variant's v1: never approved as a pair.
        man = {"split_sha256": sha256_hex((DATA / "split.json").read_bytes()),
               "rubric_v0_sha256": self.v0, "rubric_v1_sha256": load_rubric(v1).sha256}
        p = self.heldout(None, v1, sha256_hex(canonical(man)), expected=2)
        self.assertIn("records no gate approval", p.stdout)
        self.assertFalse((self.out / "h" / "heldout.lock").exists())
        # A v1 copied away from its ledger cannot show an approval either.
        loose = self.out / "loose" / "rubric-v1.md"
        loose.parent.mkdir(parents=True)
        loose.write_bytes(v1.read_bytes())
        p = self.heldout(run / "rubric-variant.md", loose, "0" * 64, expected=2)
        self.assertIn("no verifying ledger.jsonl", p.stdout)
        self.assertFalse((self.out / "h" / "heldout.lock").exists())


if __name__ == "__main__":
    unittest.main()
