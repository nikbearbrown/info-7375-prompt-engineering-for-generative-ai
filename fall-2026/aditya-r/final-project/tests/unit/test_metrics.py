"""Aditya's metric conventions (gates.md 5.4). Written by Claude (Opus 5.5), 2026-12-17."""

import unittest

from eval.metrics import d4_pass, metrics


class Metrics(unittest.TestCase):
    def test_f2_formula_and_counts(self):
        m = metrics([1, 1, 1, 0, 0], [1, 1, 0, 1, 0])
        self.assertEqual((m["TP"], m["FN"], m["FP"], m["TN"]), (2, 1, 1, 1))
        self.assertEqual((m["f2"]["num"], m["f2"]["den"]), (10, 15))      # 5TP / (5TP+4FN+FP)
        self.assertAlmostEqual(m["f2"]["value"], 10 / 15)

    def test_zero_tp_with_positive_denominator_is_zero(self):
        m = metrics([1, 0], [0, 1])
        self.assertEqual(m["f2"]["value"], 0.0)
        self.assertEqual(m["recall"]["value"], 0.0)

    def test_zero_denominator_is_na(self):
        m = metrics([0, 0], [0, 0])
        self.assertIsNone(m["precision"]["value"])
        self.assertIsNone(m["recall"]["value"])
        self.assertIsNone(m["f2"]["value"])
        self.assertEqual(m["fpr"]["value"], 0.0)

    def test_d4_requires_all_three_and_a_tie_is_not_a_win(self):
        labels = [1] * 20 + [0] * 20
        good = [1] * 17 + [0] * 3 + [1] * 3 + [0] * 17
        m = metrics(labels, good)
        self.assertTrue(d4_pass(m, metrics(labels, [0] * 40))["pass"])
        self.assertFalse(d4_pass(m, m)["pass"])                                     # tie
        worse = [1] * 16 + [0] * 4 + [0] * 20
        self.assertFalse(d4_pass(metrics(labels, worse), metrics(labels, [0] * 40))["recall_at_least_0.85"])
        noisy = [1] * 20 + [1] * 4 + [0] * 16
        self.assertFalse(d4_pass(metrics(labels, noisy), metrics(labels, [0] * 40))["fpr_at_most_0.15"])


if __name__ == "__main__":
    unittest.main()
