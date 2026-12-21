"""Regression tests for the evaluation harness (bugs found during the build, 2026-12-17)."""

import csv
import json
import tempfile
import unittest
from pathlib import Path

from productlens import evaluation


class Scoring(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.old = evaluation.EVAL
        evaluation.EVAL = self.tmp
        (self.tmp / "results").mkdir()
        (self.tmp / "blind").mkdir()
        (self.tmp / "blind" / ".key.json").write_text(json.dumps({"B1": {"approach": "A", "scenario": "S01"},
                                                                  "B2": {"approach": "C", "scenario": "S01"}}))

    def tearDown(self):
        evaluation.EVAL = self.old

    def write(self, rows):
        with open(self.tmp / "blind" / "grades.csv", "w", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["brief_id", "useful_supported_claims", "unsupported_presented_as_supported", "risk_relevance_1to5",
                        "actionability_1to5", "reference_facts_covered", "notes"])
            w.writerows(rows)

    def test_empty_sheet_is_refused(self):
        self.write([])
        with self.assertRaises(SystemExit):
            evaluation.score()

    def test_partial_sheet_is_refused(self):
        self.write([["B1", "3", "1", "4", "4", "3", ""]])
        with self.assertRaises(SystemExit):
            evaluation.score()

    def test_complete_sheet_scores_and_zero_baseline_is_undefined(self):
        self.write([["B1", "3", "0", "4", "4", "3", ""], ["B2", "3", "0", "4", "5", "3", ""]])
        out = evaluation.score()
        self.assertIsNone(out["unsupported_relative_reduction"])  # A had zero: undefined, not an improvement
        self.assertEqual(out["useful_retention_C_over_A"], 1.0)


if __name__ == "__main__":
    unittest.main()
