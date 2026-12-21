"""Threshold selection on development data (train/common.choose_threshold).

Written by Claude (Opus 5.5), 2026-12-18. Pins the approved rule (max F2; ties -> fewer false
positives, then higher threshold) and the optional --max-dev-fpr cap.
"""

import unittest

from train.common import choose_threshold

GRID = [0.1, 0.5, 0.9]
LABELS = [1, 1, 1, 1, 0, 0, 0, 0]
# At 0.1 everything is flagged (F2 0.833, FPR 1.0); at 0.5: TP 3, FP 1 (F2 0.75, FPR 0.25);
# at 0.9: TP 2, FP 0 (F2 0.556, FPR 0.0).
PROBS = [0.95, 0.92, 0.6, 0.2, 0.7, 0.3, 0.2, 0.15]


class Selection(unittest.TestCase):
    def test_approved_rule_takes_max_f2_even_if_it_flags_everything(self):
        out = choose_threshold(LABELS, PROBS, GRID)
        self.assertEqual(out["threshold"], 0.1)
        self.assertTrue(out["constraint_met"])

    def test_fpr_cap_excludes_thresholds_over_the_cap(self):
        out = choose_threshold(LABELS, PROBS, GRID, max_fpr=0.15)
        self.assertEqual(out["threshold"], 0.9)
        self.assertEqual(out["metrics"]["FP"], 0)

    def test_cap_that_nothing_meets_is_reported_not_hidden(self):
        out = choose_threshold(LABELS, [0.9] * 8, GRID, max_fpr=0.15)
        self.assertFalse(out["constraint_met"])

    def test_ties_go_to_fewer_false_positives_then_higher_threshold(self):
        out = choose_threshold([1, 0], [0.95, 0.05], GRID)
        self.assertEqual(out["threshold"], 0.9)


if __name__ == "__main__":
    unittest.main()
