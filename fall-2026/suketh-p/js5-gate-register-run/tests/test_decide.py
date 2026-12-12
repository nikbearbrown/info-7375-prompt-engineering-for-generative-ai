"""jobwatch/decide.py: the approver's command. It saves the decision the approver types (the
fingerprint they read, the verdict, their own words) and runs the gate once on the proposal.

Written before the module exists. The proposal and every decision here are made up (SYNTHETIC);
no decision in these tests is a person's."""

import contextlib
import datetime as dt
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from jobwatch import decide, gate

NOW = "2026-12-11T18:00:00Z"
EVIDENCE = {"path": "runs/x/raw/a.body.gz", "sha256": "a" * 64}


def item(key):
    return {"board": "greenhouse/alpha", "key": key, "title": f"Engineer {key}", "location": "Boston, MA",
            "url": f"https://job-boards.greenhouse.io/alpha/jobs/{key}", "content_sha256": "b" * 64,
            "checks": {"live": {"status": "live", "checked_at": "2026-12-11T17:00:00Z", "evidence": EVIDENCE},
                       "location": {"status": "match", "passage": "Boston, MA", "evidence": EVIDENCE},
                       "authorization": {"status": "silent", "passage": "", "evidence": EVIDENCE},
                       "pay": {"status": "not stated", "passage": "", "evidence": EVIDENCE}}}


class Proposal(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        (self.root / "proposals").mkdir()
        self.proposal = gate.new_proposal("P-T", items=[item("1")], scope={"boards": ["greenhouse/alpha"]},
                                          issued_at="2026-12-11T17:30:00Z")
        (self.root / "proposals" / "P-T.json").write_text(json.dumps(self.proposal), encoding="utf-8")
        self.fingerprint = gate.fingerprint(self.proposal)

    def main(self, *argv):
        printed = io.StringIO()
        with contextlib.redirect_stdout(printed):
            code = decide.main(["--proposal", "proposals/P-T.json", *argv], root=self.root, now=NOW)
        return code, printed.getvalue().splitlines()

    def decision_args(self, decision_id="D-1", fingerprint=None):
        return ["--decision-id", decision_id, "--verdict", "approve", "--fingerprint", fingerprint or self.fingerprint,
                "--acknowledge", "greenhouse/alpha 1", "--note", "SYNTHETIC: read every check."]


class DecideTest(Proposal):
    def test_a_matching_decision_is_saved_and_the_gate_publishes_once(self):
        code, lines = self.main(*self.decision_args())
        self.assertEqual(code, 0)
        self.assertEqual(lines, ["gate P-T: APPROVED", "  decision saved: proposals/decisions/D-1.json",
                                 "  published: approved/P-T.md", "  receipt: proposals/decisions.jsonl"])
        saved = json.loads((self.root / "proposals/decisions/D-1.json").read_text(encoding="utf-8"))
        self.assertEqual(saved, {"decision_id": "D-1", "approver": gate.APPROVER, "verdict": "approve",
                                 "proposal_id": "P-T", "fingerprint": self.fingerprint,
                                 "scope": self.proposal["scope"], "expires_at": self.proposal["expires_at"],
                                 "decided_at": NOW, "acknowledged": ["greenhouse/alpha 1"],
                                 "note": "SYNTHETIC: read every check."})
        self.assertTrue((self.root / "approved/P-T.md").exists())
        receipt = json.loads((self.root / "proposals/decisions.jsonl").read_text(encoding="utf-8"))
        self.assertEqual((receipt["outcome"], receipt["decision_id"], receipt["published"]),
                         ("APPROVED", "D-1", "approved/P-T.md"))

    def test_a_decision_naming_another_fingerprint_is_refused_by_the_gate(self):
        code, lines = self.main(*self.decision_args(fingerprint="c" * 64))
        self.assertEqual(code, 0)
        self.assertEqual(lines[0], "gate P-T: REFUSED")
        self.assertIn(f"  - fingerprint differs: the decision names cccccccccccc…, the proposal is now "
                      f"{self.fingerprint[:12]}…", lines)
        self.assertFalse((self.root / "approved").exists())

    def test_without_a_decision_the_gate_waits_for_the_approver(self):
        code, lines = self.main("--check")
        self.assertEqual((code, lines), (0, ["gate P-T: DEFERRED", "  - awaiting the approver's decision",
                                             "  - greenhouse/alpha 1: sponsorship unknown and not acknowledged in "
                                             "the decision", "  receipt: proposals/decisions.jsonl"]))
        self.assertFalse((self.root / "proposals/decisions").exists())

    def test_root_runs_the_gate_in_another_folder_such_as_the_planted_one(self):
        planted = self.root / "failure" / "planted"
        (planted / "proposals").mkdir(parents=True)
        (planted / "proposals" / "P-T.json").write_text(json.dumps(self.proposal), encoding="utf-8")
        printed = io.StringIO()
        with contextlib.redirect_stdout(printed):
            code = decide.main(["--root", str(planted), "--proposal", "proposals/P-T.json", *self.decision_args()],
                               now=NOW)
        self.assertEqual(code, 0)
        self.assertEqual(printed.getvalue().splitlines()[0], "gate P-T: APPROVED")
        self.assertTrue((planted / "approved/P-T.md").exists())
        self.assertTrue((planted / "proposals/decisions/D-1.json").exists())
        self.assertFalse((self.root / "approved").exists())
        self.assertFalse((self.root / "proposals/decisions.jsonl").exists())

    def test_a_saved_decision_is_never_replaced(self):
        self.main(*self.decision_args())
        before = (self.root / "proposals/decisions/D-1.json").read_bytes()
        code, lines = self.main(*self.decision_args())
        self.assertEqual((code, lines), (1, ["refused: proposals/decisions/D-1.json exists; a decision ID is single-use"]))
        self.assertEqual((self.root / "proposals/decisions/D-1.json").read_bytes(), before)


class AfterTheCodeTest(Proposal):
    """Written after the code, for what statement sweep 5 found (evidence/test-runs/)."""

    def test_the_project_root_is_the_js5_folder(self):
        self.assertEqual(decide.PROJECT_ROOT, Path(__file__).resolve().parent.parent)

    def test_without_now_the_decision_is_dated_now(self):
        before = dt.datetime.now(dt.timezone.utc).replace(microsecond=0)
        with contextlib.redirect_stdout(io.StringIO()):
            decide.main(["--proposal", "proposals/P-T.json", *self.decision_args()], root=self.root)
        saved = json.loads((self.root / "proposals/decisions/D-1.json").read_text(encoding="utf-8"))
        decided = dt.datetime.strptime(saved["decided_at"], gate.TIME_FORMAT).replace(tzinfo=dt.timezone.utc)
        self.assertLessEqual(before, decided)
        self.assertLess(decided - before, dt.timedelta(minutes=5))

    def test_a_decision_without_its_fingerprint_is_refused_before_anything_is_saved(self):
        errors = io.StringIO()
        with contextlib.redirect_stderr(errors), self.assertRaises(SystemExit) as stopped:
            decide.main(["--proposal", "proposals/P-T.json", "--decision-id", "D-9", "--verdict", "approve"],
                        root=self.root, now=NOW)
        self.assertEqual(stopped.exception.code, 2)
        self.assertIn("a decision needs --decision-id, --verdict and --fingerprint (or use --check)", errors.getvalue())
        self.assertFalse((self.root / "proposals/decisions").exists())

    def test_the_module_runs_as_a_command(self):
        done = subprocess.run([sys.executable, "-B", "-m", "jobwatch.decide", "--root", str(self.root), "--proposal",
                               "proposals/P-T.json", "--check"], capture_output=True, text=True,
                              cwd=Path(__file__).resolve().parent.parent)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(done.stdout.splitlines()[0], "gate P-T: DEFERRED")


if __name__ == "__main__":
    unittest.main()
