"""Tests for crosscheck.py, the independent log-versus-sitting check (FAILURE.md). Every record here is a
FIXTURE in a temporary folder; nothing reads the real state/ folder.

    python3 -m unittest discover -s tests
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)

import crosscheck  # noqa: E402

PFP = "p" * 64


def line(decision, key, sitting, **extra):
    return dict({"decision": decision, "key": key, "sitting": sitting, "proposal_fingerprint": PFP,
                 "name": "FIXTURE NAME", "typed_prefix": "abcdefabcdef"}, **extra)


class Crosscheck(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = self.tmp.name
        os.makedirs(os.path.join(self.root, "state"))

    def tearDown(self):
        self.tmp.cleanup()

    def sitting(self, sid, decisions, pfp=PFP, name=None):
        d = os.path.join(self.root, "runs", sid)
        os.makedirs(d)
        with open(os.path.join(d, "sitting.json"), "w") as f:
            json.dump({"sitting": name or sid, "proposal_fingerprint": pfp,
                       "decisions": [{"key": k, "decision": v, "review_seconds": 9.0} for k, v in decisions]}, f)

    def log(self, *lines):
        with open(os.path.join(self.root, "state", "approvals.jsonl"), "w") as f:
            f.writelines(json.dumps(x) + "\n" for x in lines)

    def problems(self, report):
        return [f["problem"] for f in report["flags"]]

    def test_matching_records_agree(self):
        self.sitting("S1_sitting", [("a/1", "approve"), ("a/2", "refuse")])
        self.log(line("approve", "a/1", "S1_sitting"), line("refuse", "a/2", "S1_sitting"))
        r = crosscheck.crosscheck(self.root)
        self.assertEqual(r["flags"], [])
        self.assertEqual(r["matched"], 2)

    def test_a_forged_approve_over_a_recorded_refusal_is_flagged(self):
        self.sitting("S1_sitting", [("a/2", "refuse")])
        self.log(line("refuse", "a/2", "S1_sitting"), line("approve", "a/2", "S1_sitting"))
        r = crosscheck.crosscheck(self.root)
        self.assertEqual(len(r["flags"]), 1)
        self.assertEqual(r["flags"][0]["line"], 2)
        self.assertEqual(r["flags"][0]["sitting_decision"], ["refuse"])
        self.assertIn("conflict", r["flags"][0]["problem"])

    def test_a_line_naming_a_sitting_with_no_record_is_flagged(self):
        self.log(line("approve", "a/1", "S9_sitting"))
        self.assertEqual(self.problems(crosscheck.crosscheck(self.root)), ["no sitting record for this sitting"])

    def test_a_key_the_sitting_never_decided_is_flagged(self):
        self.sitting("S1_sitting", [("a/1", "approve")])
        self.log(line("approve", "a/1", "S1_sitting"), line("approve", "a/3", "S1_sitting"))
        self.assertEqual(self.problems(crosscheck.crosscheck(self.root)), ["the sitting record has no decision for this key"])

    def test_a_sitting_decision_missing_from_the_log_is_flagged(self):
        self.sitting("S1_sitting", [("a/1", "approve"), ("a/2", "refuse")])
        self.log(line("approve", "a/1", "S1_sitting"))
        self.assertEqual(self.problems(crosscheck.crosscheck(self.root)), ["a sitting decision with no matching log line"])

    def test_a_duplicated_line_is_flagged(self):
        self.sitting("S1_sitting", [("a/1", "approve")])
        self.log(line("approve", "a/1", "S1_sitting"), line("approve", "a/1", "S1_sitting"))
        self.assertEqual(self.problems(crosscheck.crosscheck(self.root)), ["duplicate of line 1"])

    def test_a_different_proposal_fingerprint_is_flagged(self):
        self.sitting("S1_sitting", [("a/1", "approve")], pfp="q" * 64)
        self.log(line("approve", "a/1", "S1_sitting"))
        self.assertIn("the line's proposal fingerprint differs from the sitting record's",
                      self.problems(crosscheck.crosscheck(self.root)))

    def test_a_record_in_the_wrong_folder_is_not_trusted(self):
        self.sitting("S1_sitting", [("a/1", "approve")], name="S2_sitting")
        self.log(line("approve", "a/1", "S1_sitting"))
        p = self.problems(crosscheck.crosscheck(self.root))
        self.assertIn("no sitting record for this sitting", p)
        self.assertTrue(any("not its folder" in x for x in p))

    def test_revocations_are_counted_as_unchecked_not_passed(self):
        self.sitting("S1_sitting", [("a/1", "approve")])
        self.log(line("approve", "a/1", "S1_sitting"), {"decision": "revoke", "key": "a/1", "proposal_fingerprint": PFP})
        r = crosscheck.crosscheck(self.root)
        self.assertEqual((r["flags"], r["matched"], r["unchecked_revocations"]), ([], 1, 1))

    def test_the_report_holds_no_name_or_typed_prefix_and_the_exit_code_reflects_flags(self):
        self.sitting("S1_sitting", [("a/2", "refuse")])
        self.log(line("refuse", "a/2", "S1_sitting"), line("approve", "a/2", "S1_sitting"))
        out = subprocess.run([sys.executable, os.path.join(HERE, "crosscheck.py"), self.root],
                             capture_output=True, text=True)
        self.assertEqual(out.returncode, 1)
        self.assertNotIn("FIXTURE NAME", out.stdout)
        self.assertNotIn("abcdefabcdef", out.stdout)

    def test_it_does_not_import_the_gate(self):
        out = subprocess.run([sys.executable, "-c", "import sys; sys.path.insert(0, sys.argv[1]); import crosscheck; "
                              "print(sorted(m for m in ('gate', 'policy', 'checks', 'filter', 'tools') if m in sys.modules))", HERE],
                             capture_output=True, text=True)
        self.assertEqual(out.stdout.strip(), "[]")


if __name__ == "__main__":
    unittest.main()
