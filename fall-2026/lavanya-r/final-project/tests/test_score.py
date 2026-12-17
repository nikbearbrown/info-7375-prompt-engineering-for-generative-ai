"""Scorer tests, written before checker/score.py exists. Claude wrote these.

What they encode: Lavanya R's targets (notes/2026-12-15-fixture-plan-v1.md, "Scoring and
sealing": held-out at least 4 correct defect detections and at most 1 false alarm), and two
rules the scorer needs that only she can set, so it refuses to score until she has:
which README line each broken fixture should be flagged at, and which verdicts on a working
fixture count as a false alarm.
Interpretation, not yet confirmed: a detection is "correct" only when the expected verdict
appears at the expected README line.
"""
import json
import os
import tempfile
import unittest

from checker.score import ScoreError, load_key, score_run


def key(false_alarm=("fail",), flag=6):
    return {"false_alarm_verdicts": list(false_alarm) if false_alarm is not None else None,
            "targets": {"heldout": {"min_detections": 4, "max_false_alarms": 1}},
            "fixtures": [
                {"row": 1, "name": "broken", "set": "heldout", "planted": "x", "expected": "fail", "flag_line": flag},
                {"row": 2, "name": "works", "set": "heldout", "planted": "none: works", "expected": "pass", "flag_line": None},
            ]}


def run_dir(results):
    """results: {fixture: [(readme_line, label_or_status), ...]} in the checker's receipt layout."""
    d = tempfile.mkdtemp()
    for name, rows in results.items():
        os.makedirs(os.path.join(d, name, "receipts"))
        for i, (line, label) in enumerate(rows, 1):
            rec = {"step": {"id": i, "readme_line": line}, "status": "not run" if label == "not run" else "ran",
                   "verdict": None if label == "not run" else {"label": label}}
            with open(os.path.join(d, name, "receipts", f"step-{i:02d}.json"), "w") as f:
                json.dump(rec, f)
    return d


class RefusesUntilHerRulesAreIn(unittest.TestCase):

    def test_missing_flag_line_refused(self):
        with self.assertRaises(ScoreError) as cm:
            load_key(key(flag=None))
        self.assertIn("broken", str(cm.exception))

    def test_missing_false_alarm_definition_refused(self):
        with self.assertRaises(ScoreError):
            load_key(key(false_alarm=None))


class Scoring(unittest.TestCase):

    def test_expected_verdict_at_expected_line_is_a_detection(self):
        s = score_run(load_key(key()), run_dir({"broken": [(5, "pass"), (6, "fail")], "works": [(3, "pass")]}))
        self.assertEqual(s["sets"]["heldout"]["detections"], 1)
        self.assertEqual(s["sets"]["heldout"]["false_alarms"], 0)

    def test_interpretation_right_verdict_wrong_line_is_a_miss(self):
        s = score_run(load_key(key()), run_dir({"broken": [(5, "fail"), (6, "not run")], "works": [(3, "pass")]}))
        self.assertEqual(s["sets"]["heldout"]["detections"], 0)

    def test_wrong_verdict_right_line_is_a_miss(self):
        s = score_run(load_key(key()), run_dir({"broken": [(6, "blocked")], "works": [(3, "pass")]}))
        self.assertEqual(s["sets"]["heldout"]["detections"], 0)

    def test_false_alarm_counts_only_her_listed_verdicts(self):
        d = run_dir({"broken": [(6, "fail")], "works": [(3, "warning")]})
        self.assertEqual(score_run(load_key(key(("fail",))), d)["sets"]["heldout"]["false_alarms"], 0)
        self.assertEqual(score_run(load_key(key(("fail", "warning"))), d)["sets"]["heldout"]["false_alarms"], 1)

    def test_missing_fixture_is_reported_not_passed(self):
        s = score_run(load_key(key()), run_dir({"broken": [(6, "fail")]}))
        self.assertEqual(s["sets"]["heldout"]["missing"], ["works"])
        self.assertFalse(s["sets"]["heldout"]["target_met"])

    def test_target_check_uses_her_numbers(self):
        s = score_run(load_key(key()), run_dir({"broken": [(6, "fail")], "works": [(3, "pass")]}))
        self.assertEqual(s["sets"]["heldout"]["broken"], 1)
        self.assertFalse(s["sets"]["heldout"]["target_met"])  # 1 detection is below the minimum of 4


if __name__ == "__main__":
    unittest.main()
