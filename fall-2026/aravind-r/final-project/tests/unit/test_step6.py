"""Unit tests for step 6: project-relative data paths, SEEDED planted cards, gating a planted card."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from readback.canon import sha256_hex
from readback.inputs import load_rubric

PROJECT = Path(__file__).resolve().parents[2]
DATA = PROJECT / "data" / "ami"
CASES = PROJECT / "eval" / "planted-cases.draft.json"


class Step6(unittest.TestCase):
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

    @staticmethod
    def events(path):
        return [json.loads(l) for l in Path(path).read_text(encoding="utf-8").splitlines()]

    def test_run_records_project_relative_data_path_and_gate_resolves_it(self):
        self.cli("run", "--data", DATA, "--split", "dev", "--provider", "fixture", "--out-root", self.out,
                 "--run-id", "u")
        led = self.out / "u" / "ledger.jsonl"
        start = self.events(led)[0]["payload"]
        self.assertEqual(start["data_root"], "data/ami")
        self.assertNotIn(str(PROJECT), led.read_text(encoding="utf-8"))
        card = json.loads((self.out / "u" / "cards" / "r0-C4-1.json").read_text())
        self.assertNotIn("label", card)  # a run on the real rubric is not SEEDED
        p = self.cli("gate", "--run", self.out / "u", "--card", "r0-C4-1", "--sha", card["card_sha256"],
                     "--defer")
        self.assertEqual(p.stdout.splitlines()[0], "deferred_by_pm")

    def planted(self):
        return self.cli("eval", "planted", "--data", DATA, "--cases", CASES, "--split", "dev", "--provider",
                        "fixture", "--out-root", self.out)

    def test_planted_cards_are_seeded_listed_and_gateable_on_the_variant(self):
        p = self.planted()
        self.assertIn("Cards on variants are SEEDED", p.stdout)
        r = json.loads((self.out / "planted-dev" / "result.json").read_text())
        vague = [c for c in r["cases"] if c["kind"] == "vague"]
        self.assertTrue(all(c["cards"] and all(k["label"] == "SEEDED" for k in c["cards"]) for c in vague))
        row = next(c for c in vague if c["clause"] == "C4")
        listed = row["cards"][-1]
        self.assertIn("card %-12s SEEDED %s %s" % ("vague-C4", listed["card_id"], listed["path"]), p.stdout)
        run = self.out / "planted-dev" / "vague-C4"
        card_path = run / "cards" / ("%s.json" % listed["card_id"])
        card = json.loads(card_path.read_text())
        self.assertEqual((card["label"], card["card_sha256"]), ("SEEDED", listed["card_sha256"]))
        created = [e for e in self.events(run / "ledger.jsonl") if e["type"] == "card.created"]
        self.assertTrue(all(e["payload"]["label"] == "SEEDED" for e in created))
        start = self.events(run / "ledger.jsonl")[0]["payload"]
        self.assertEqual((start["data_root"], start["seeded"]), ("data/ami", True))

        self.cli("report", "--run", run)
        self.assertIn("label SEEDED", (run / "report.html").read_text(encoding="utf-8"))

        variant = load_rubric(run / "rubric-variant.md")
        self.assertEqual(card["rubric_sha256"], variant.sha256)
        p = self.cli("gate", "--run", run, "--card", card["card_id"], "--sha", card["card_sha256"],
                     "--approve", "--answer", "A")
        self.assertEqual(p.stdout.splitlines()[0], "SEEDED · applied")
        v1 = load_rubric(run / "rubric-v1.md")
        changed = [c for c in variant.ids if variant.clause(c).text != v1.clause(c).text]
        self.assertEqual(changed, [card["clause_id"]])
        self.assertEqual(v1.clause(card["clause_id"]).text, card["proposed_text"])

    def test_edited_variant_file_is_refused_at_the_gate(self):
        self.planted()
        run = self.out / "planted-dev" / "vague-C4"
        card = sorted((run / "cards").glob("*.json"))[-1]
        sha = json.loads(card.read_text())["card_sha256"]
        path = run / "rubric-variant.md"
        path.write_bytes(path.read_bytes() + b"\n")
        p = self.cli("gate", "--run", run, "--card", card.stem, "--sha", sha, "--approve", "--answer", "A",
                     expected=1)
        self.assertIn("does not match the rubric_sha256", p.stdout)
        self.assertFalse((run / "rubric-v1.md").exists())


if __name__ == "__main__":
    unittest.main()
