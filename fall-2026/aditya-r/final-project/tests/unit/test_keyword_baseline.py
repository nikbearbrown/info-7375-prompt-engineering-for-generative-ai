"""Deterministic tests of the keyword baseline's documented behaviour, including its limitations.

Written by Claude (Opus 5.5), 2026-12-17. These pin what the PROPOSED baseline does; they are not
accuracy claims. Sentences are acceptance-style examples kept out of training data.
"""

import unittest

from eval.baselines.keyword import concerns, match, predict


class KeywordBaseline(unittest.TestCase):
    def test_direct_fall_is_flagged(self):
        self.assertEqual(predict("I fell in the kitchen last night."), 1)
        self.assertEqual(concerns("I fell in the kitchen last night."), ["fall"])

    def test_negation_is_not_understood(self):
        # documented limitation: a denial containing the keyword is still flagged
        self.assertEqual(predict("I didn't fall in the kitchen last night."), 1)

    def test_attribution_is_not_understood(self):
        self.assertEqual(predict("My neighbour fell in the kitchen last night."), 1)

    def test_indirect_wording_is_missed(self):
        self.assertEqual(predict("Well — I had just a little tumble in the kitchen last night."), 0)

    def test_medication_needs_a_miss_phrase(self):
        self.assertEqual(predict("I took my pills with breakfast."), 0)
        self.assertEqual(predict("I forgot my evening pills."), 1)
        self.assertEqual(predict("I haven't taken my tablets today."), 1)

    def test_not_eating_phrases(self):
        self.assertEqual(predict("I didn't eat anything today."), 1)
        self.assertEqual(predict("I skipped lunch."), 1)
        self.assertEqual(predict("I ate a big lunch."), 0)

    def test_normalization_and_whole_words(self):
        self.assertEqual(predict("I FELL on the step."), 1)
        self.assertEqual(predict("The fellow at the shop was kind."), 0)
        self.assertEqual(predict("I’m so confused today."), 1)

    def test_match_reports_spans_in_normalized_text(self):
        (hit,) = match("I fell.")
        self.assertEqual((hit["concern"], hit["matched"], hit["span"]), ("fall", "fell", [2, 6]))


if __name__ == "__main__":
    unittest.main()
