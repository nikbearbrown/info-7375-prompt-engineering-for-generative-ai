"""Scorer tests, written before checker/score.py exists. Claude wrote these.

What they encode: Lavanya R's targets (notes/2026-12-15-fixture-plan-v1.md, "Scoring and
sealing": held-out at least 4 correct defect detections and at most 1 false alarm), and two
rules the scorer needs that only Lavanya R can set, so it refuses to score until they are set:
which README line each broken fixture should be flagged at, and which verdicts on a working
fixture count as a false alarm.
Lavanya R's decisions (notes/2026-12-19-answer-key-decisions.md): a detection counts only when the
expected verdict appears at the expected README line (6b); fail and blocked on a working fixture
are false alarms, and a warning on a working fixture is checked by hand for a valid warning
signal (4); rows 3 and 13 expect warning but are still working projects (5).
"""
import json
import os
import tempfile
import unittest

from checker.score import ScoreError, load_key, score_run


def key(false_alarm=("fail",), flag=6, extra=()):
    return {"false_alarm_verdicts": list(false_alarm) if false_alarm is not None else None,
            "hand_review_verdicts": ["warning"],
            "targets": {"heldout": {"min_detections": 4, "max_false_alarms": 1}},
            "fixtures": [
                {"row": 1, "name": "broken", "set": "heldout", "planted": "x", "expected": "fail", "flag_line": flag},
                {"row": 2, "name": "works", "set": "heldout", "planted": "none: works", "expected": "pass", "flag_line": None},
            ] + list(extra)}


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

    def test_6b_right_verdict_wrong_line_is_a_miss(self):
        s = score_run(load_key(key()), run_dir({"broken": [(5, "fail"), (6, "not run")], "works": [(3, "pass")]}))
        self.assertEqual(s["sets"]["heldout"]["detections"], 0)

    def test_wrong_verdict_right_line_is_a_miss(self):
        s = score_run(load_key(key()), run_dir({"broken": [(6, "blocked")], "works": [(3, "pass")]}))
        self.assertEqual(s["sets"]["heldout"]["detections"], 0)

    def test_false_alarm_counts_only_listed_verdicts(self):
        d = run_dir({"broken": [(6, "fail")], "works": [(3, "blocked")]})
        self.assertEqual(score_run(load_key(key(("fail",))), d)["sets"]["heldout"]["false_alarms"], 0)
        self.assertEqual(score_run(load_key(key(("fail", "blocked"))), d)["sets"]["heldout"]["false_alarms"], 1)

    def test_working_fixture_expecting_warning_is_not_a_planted_problem(self):
        pip = {"row": 3, "name": "pip", "set": "heldout", "planted": "None: works", "expected": "warning", "flag_line": 13}
        s = score_run(load_key(key(extra=[pip])),
                      run_dir({"broken": [(6, "fail")], "works": [(3, "pass")], "pip": [(13, "warning"), (14, "pass")]}))
        st = s["sets"]["heldout"]
        self.assertEqual((st["broken"], st["working"]), (1, 2))
        self.assertEqual(st["false_alarms"], 0)
        self.assertEqual(st["hand_review"], [])  # the expected warning at its line needs no hand review
        self.assertTrue([d for d in s["details"] if d["name"] == "pip"][0]["expected_seen"])

    def test_working_fixture_needs_flag_line_when_it_expects_warning(self):
        pip = {"row": 3, "name": "pip", "set": "heldout", "planted": "None: works", "expected": "warning", "flag_line": None}
        with self.assertRaises(ScoreError):
            load_key(key(extra=[pip]))

    def test_unexpected_warning_on_working_fixture_goes_to_hand_review_not_false_alarm(self):
        s = score_run(load_key(key(("fail", "blocked"))), run_dir({"broken": [(6, "fail")], "works": [(3, "warning")]}))
        self.assertEqual(s["sets"]["heldout"]["false_alarms"], 0)
        self.assertEqual(s["sets"]["heldout"]["hand_review"], ["works"])

    def test_blocked_on_working_fixture_is_a_false_alarm_under_her_rule(self):
        s = score_run(load_key(key(("fail", "blocked"))), run_dir({"broken": [(6, "fail")], "works": [(3, "blocked")]}))
        self.assertEqual(s["sets"]["heldout"]["false_alarms"], 1)

    def test_unclear_on_working_fixture_counts_once_per_fixture(self):
        # Decision 2-3 (notes/2026-12-19-answer-key-decisions-2.md): unclear is a false alarm; once per fixture.
        s = score_run(load_key(key(("fail", "blocked", "unclear"))),
                      run_dir({"broken": [(6, "fail")], "works": [(3, "unclear"), (4, "unclear"), (5, "blocked")]}))
        self.assertEqual(s["sets"]["heldout"]["false_alarms"], 1)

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
