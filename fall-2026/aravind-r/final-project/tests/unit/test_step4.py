"""Unit tests for step 4: planted evaluation (fixture) and the static HTML report."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[2]
DATA = PROJECT / "data" / "ami"
CASES = PROJECT / "eval" / "planted-cases.draft.json"


class Step4(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.tmp = Path(t.name)
        self.out = self.tmp / "out"

    def cli(self, *args, expected=0):
        p = subprocess.run([sys.executable, "-m", "readback", *map(str, args)], cwd=PROJECT, text=True,
                           capture_output=True, timeout=120, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
        self.assertEqual(p.returncode, expected, p.stdout + p.stderr)
        return p

    def planted(self, cases=CASES, provider="fixture", split="dev", expected=0, *extra):
        return self.cli("eval", "planted", "--data", DATA, "--cases", cases, "--split", split, "--provider",
                        provider, "--out-root", self.out, *extra, expected=expected)

    def test_fixture_planted_scores_hits_and_controls(self):
        p = self.planted()
        self.assertIn("hits 5/5 · false flags 0/5 · complete set: yes · PASS (FIXTURE)", p.stdout)
        r = json.loads((self.out / "planted-dev" / "result.json").read_text())
        self.assertEqual((r["label"], r["hits"], r["false_flags"], r["pass"]), ("FIXTURE", 5, 0, True))
        self.assertEqual([c["result"] for c in r["cases"]], ["hit"] * 5 + ["clean"] * 5)
        self.planted(expected=2)  # the output folder already exists

    def test_budget_shortfall_leaves_controls_incomplete_and_fails(self):
        p = self.planted(CASES, "fixture", "dev", 0, "--budget", "100")
        r = json.loads((self.out / "planted-dev" / "result.json").read_text())
        self.assertEqual([c["result"] for c in r["cases"][:5]], ["hit"] * 5)
        self.assertIn("incomplete", [c["result"] for c in r["cases"][5:]])
        self.assertFalse(r["pass"])
        self.assertIn("FAIL (FIXTURE)", p.stdout)

    def test_refusals(self):
        self.planted(split="heldout", expected=2)
        self.planted(provider="claude-cli", expected=2)  # DRAFT cases: refused before any call
        self.assertFalse(self.out.exists() and any(self.out.iterdir()))
        spec = json.loads(CASES.read_text())
        spec["pass_bar"] = {"hits": 4, "false_flags": 1, "of": 5}
        bad = self.tmp / "bad.json"
        bad.write_text(json.dumps(spec))
        self.planted(cases=bad, expected=2)
        spec = json.loads(CASES.read_text())
        spec["cases"] = spec["cases"][:9]
        bad.write_text(json.dumps(spec))
        self.planted(cases=bad, expected=2)

    def test_report_is_static_and_links_evidence(self):
        self.cli("run", "--data", DATA, "--split", "dev", "--provider", "fixture", "--out-root", self.out,
                 "--run-id", "r", "--inject", "fabricate-quote:judge=B,clause=C2,item=ES2007a")
        self.cli("report", "--run", self.out / "r")
        page = (self.out / "r" / "report.html").read_text(encoding="utf-8")
        card = json.loads(next((self.out / "r" / "cards").glob("*.json")).read_text(encoding="utf-8"))
        self.assertNotIn("<script", page.lower())
        self.assertNotIn("javascript:", page.lower())
        self.assertIn(card["card_sha256"], page)
        self.assertIn("How to use Readback", page)
        self.assertIn("class='label FIXTURE'", page)
        self.assertIn("<span class='bad'>INJECTED</span>", page)
        for anchor in ("ev-0-C4-ES2010b", "ev-0-C2-ES2007a"):
            self.assertIn("href='#%s'" % anchor, page)
            self.assertIn("id='%s'" % anchor, page)
        self.assertIn("<span class='ok'>verifies</span>", page)
        # A tampered ledger is reported as failing verification.
        led = self.out / "r" / "ledger.jsonl"
        lines = led.read_text(encoding="utf-8").splitlines()
        lines[3] = lines[3].replace('"pass"', '"fail"', 1)
        led.write_text("\n".join(lines) + "\n", encoding="utf-8")
        self.cli("report", "--run", self.out / "r", "--out", self.out / "r" / "tampered.html")
        self.assertIn("FAILS VERIFICATION", (self.out / "r" / "tampered.html").read_text(encoding="utf-8"))
        self.cli("report", "--run", self.out / "r", "--out", self.tmp / "outside.html", expected=2)
        self.assertFalse((self.tmp / "outside.html").exists())


if __name__ == "__main__":
    unittest.main()
