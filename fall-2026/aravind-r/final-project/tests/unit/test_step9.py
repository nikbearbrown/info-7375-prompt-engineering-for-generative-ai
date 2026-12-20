"""Unit tests for step 9: the report reads as plain English, and the start-here index (fixture only)."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from readback.canon import sha256_hex

PROJECT = Path(__file__).resolve().parents[2]
DATA = PROJECT / "data" / "ami"
CASES = PROJECT / "eval" / "planted-cases.draft.json"
COMMITTED_C2 = PROJECT / "out" / "planted-dev" / "vague-C2"


def copy_pre_gate_c2(dest):
    """Copy the committed vague-C2 run as it stood before any gate decision: the ledger prefix up
    to the first gate.decision (a prefix of a hash chain still verifies), only card r0-C2-1, and
    no rubric-v1.md. The committed run was later gated (r0-C2-4 approved), so tests that need the
    ungated r0-C2-1 must not copy the folder whole."""
    shutil.copytree(str(COMMITTED_C2), str(dest))
    lines = (dest / "ledger.jsonl").read_bytes().split(b"\n")[:-1]
    keep = []
    for line in lines:
        if json.loads(line.decode("utf-8"))["type"] == "gate.decision":
            break
        keep.append(line)
    (dest / "ledger.jsonl").write_bytes(b"\n".join(keep) + b"\n")
    for f in (dest / "cards").glob("*.json"):
        if f.name != "r0-C2-1.json":
            f.unlink()
    for f in dest.glob("rubric-v[0-9]*.md"):  # version files only, never rubric-variant.md
        f.unlink()


class Step9(unittest.TestCase):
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

    def run_fixture(self, run_id="u", *extra):
        self.cli("run", "--data", DATA, "--split", "dev", "--provider", "fixture", "--out-root", self.out,
                 "--run-id", run_id, *extra)
        return self.out / run_id

    def report(self, run):
        self.cli("report", "--run", run)
        return (run / "report.html").read_text(encoding="utf-8")

    def test_story_glossary_and_card_in_reading_order(self):
        run = self.run_fixture()
        card = json.loads((run / "cards" / "r0-C4-1.json").read_text())
        page = self.report(run)
        self.assertNotIn("<script", page.lower())
        self.assertIn("What happened in this run", page)
        self.assertIn("Both judges agreed on every clause except C4 on ES2010b.", page)
        self.assertIn("so Readback treated it as a wording problem and drafted card r0-C4-1", page)
        self.assertIn("The run is waiting for the PM&#x27;s decision on card r0-C4-1; nothing has been gated.", page)
        for term in ("WORDING", "EVIDENCE", "NOISE", "POLICY", "all_clauses_agree", "nothing_to_ask",
                     "awaiting_human", "human_refused", "human_deferred", "budget_exhausted", "round_cap",
                     "run_error"):
            self.assertIn("<dt>%s</dt>" % term, page)
        self.assertLess(page.index("Agreement heatmap"), page.index("<h3>Glossary</h3>"))
        order = ["Readback's question.", "Reading A · judge A", "Reading B · judge B",
                 "Which reading the proposal implements:</b> <b>Reading A.</b>", "<th>Before</th>",
                 "<th>After</th>", "Decide at the gate", "Exact display payload"]
        at = [page.index(s) for s in order]
        self.assertEqual(at, sorted(at))
        self.assertIn("<del>didn&#x27;t settle</del>", page)
        self.assertIn("<ins>didn&#x27;t settle (FIXTURE: per reading A)</ins>", page)
        cmd = "python3 -m readback gate --run %s --card r0-C4-1 --sha %s --approve --answer A" % (
            run.resolve(), card["card_sha256"])
        self.assertIn(cmd, page)

    def test_self_flip_is_told_as_judge_noise(self):
        run = self.run_fixture("u", "--fixture-scenario", "self-flip")
        page = self.report(run)
        self.assertIn("On a regrade of C4 on ES2010b, judge B changed its own verdict from fail to pass, so "
                      "Readback treated the split as judge noise and asked nothing.", page)
        self.assertIn("The run stopped with nothing to ask the PM.", page)
        self.assertIn("No card was created in this run.", page)

    def test_card_without_recorded_reading_offers_rewrite_not_approve(self):
        run = self.tmp / "planted-dev" / "vague-C2"
        copy_pre_gate_c2(run)
        before = sha256_hex((run / "ledger.jsonl").read_bytes())
        page = self.report(run)
        self.assertEqual(sha256_hex((run / "ledger.jsonl").read_bytes()), before)  # reports never write ledgers
        self.assertIn("class='label SEEDED'", page)
        self.assertIn("Which reading the proposal implements:</b> <b>Not recorded.</b>", page)
        gate = page[page.index("Decide at the gate"):page.index("Exact display payload")]
        self.assertIn("--rewrite", gate)
        self.assertIn("--answer A|B", gate)
        self.assertNotIn("--approve", gate)

    def test_human_rewrite_without_answer_is_shown_as_undeclared(self):
        run = self.run_fixture()
        card = json.loads((run / "cards" / "r0-C4-1.json").read_text())
        text = card["old_text"].replace(card["phrase"], "were left open", 1)
        self.cli("gate", "--run", run, "--card", "r0-C4-1", "--sha", card["card_sha256"], "--rewrite", text)
        page = self.report(run)
        self.assertIn("This card is no longer active: it was rewritten as card r0-C4-2.", page)
        self.assertIn("<b>Not declared.</b>", page)
        self.assertIn("--card r0-C4-2", page)
        self.assertIn("--approve --answer A|B", page)
        self.assertIn("The PM rewrote card r0-C4-1 in their own words, as card r0-C4-2.", page)

    def test_injected_run_is_labelled(self):
        run = self.run_fixture("u", "--inject", "fabricate-quote:judge=B,clause=C2,item=ES2007a")
        self.assertIn("class='label INJECTED'", self.report(run))

    @unittest.skipIf(shutil.which("git") is None, "git is not available")
    def test_index_lists_committed_runs_with_labels_and_planted_summary(self):
        self.run_fixture("kept")
        self.run_fixture("scratch")
        self.cli("eval", "planted", "--data", DATA, "--cases", CASES, "--split", "dev", "--provider", "fixture",
                 "--out-root", self.out)
        for d in [self.out / "kept"] + sorted((self.out / "planted-dev").iterdir()):
            if d.is_dir():
                self.cli("report", "--run", d)
        subprocess.run(["git", "init", "-q"], cwd=str(self.out), check=True)
        subprocess.run(["git", "add", "kept", "planted-dev"], cwd=str(self.out), check=True)
        p = self.cli("report", "--index", self.out)
        self.assertIn("1 uncommitted run folder not listed", p.stdout)
        page = (self.out / "index.html").read_text(encoding="utf-8")
        self.assertNotIn("<script", page.lower())
        self.assertIn("<a href='kept/report.html'>kept</a>", page)
        self.assertNotIn("scratch", page)
        self.assertIn("Not listed: 1 run folder on disk that is not committed.", page)
        self.assertIn("hits 5/5 · false flags 0/5 · pass bar: 5/5 hits and 0/5 false flags · complete set: yes · "
                      "PASSED", page)
        self.assertIn("<a href='planted-dev/vague-C4/report.html'>planted-dev/vague-C4</a>", page)
        self.assertIn("class='label BASELINE'", page)
        self.assertIn("class='label SEEDED'", page)
        self.assertIn("hit · C4 split on ES2010b → WORDING, card r0-C4-1", page)
        self.assertIn("clean · no split on C1", page)
        self.assertIn("Held-out evaluation</h2>\n<p class='small'>Not run yet.", page)
        # Planted rows follow result.json order: the baseline first, then vague cases, then controls.
        rows = [page.index("planted-dev/%s/report.html" % r) for r in ("v0", "vague-C1", "vague-C5", "control-C1")]
        self.assertEqual(rows, sorted(rows))
        # A report regenerated after the index links back to it.
        self.cli("report", "--run", self.out / "kept")
        self.assertIn("<a href='../index.html'>← Start here", (self.out / "kept" / "report.html").read_text())


if __name__ == "__main__":
    unittest.main()
