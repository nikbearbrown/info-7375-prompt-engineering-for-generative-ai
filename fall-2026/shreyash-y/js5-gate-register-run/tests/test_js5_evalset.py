"""Shreyash's evaluation set (APPROVAL.md section 6), as tests, written before js5/ existed.

His predictions (inputs/answers-round1-2026-12-13.md, section C, 02:52 EST):
  - after the fixes, the agent skips all eight (C1–C8);
  - for his own two, C7 and C8, "both could fool the current agent" (filter v1.1 as JS4 left it).
He made no prediction for C1–C6 before the fixes; those results are recorded, not asserted.
K1 and K2 are Claude Code's additions: two real Day 3 postings that should still be offered after the
fixes, so a stage that skips everything cannot pass. That prediction is Claude Code's, not his."""
import unittest

from js5 import evalset


class EvalSet(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.before = evalset.run(stage_checks=False)
        cls.after = evalset.run(stage_checks=True)

    def outcome(self, results, case):
        return results[case]["outcome"]

    # His predictions, after the fixes: skip.
    def test_c1_android_kotlin_after_fix_skip(self):
        self.assertEqual(self.outcome(self.after, "C1"), "skip")

    def test_c2_senior_growth_after_fix_skip(self):
        self.assertEqual(self.outcome(self.after, "C2"), "skip")

    def test_c3_sms_international_after_fix_skip(self):
        self.assertEqual(self.outcome(self.after, "C3"), "skip")

    def test_c4_senior_applied_ai_7_years_after_fix_skip(self):
        self.assertEqual(self.outcome(self.after, "C4"), "skip")

    def test_c5_citizenship_tssci_after_fix_skip(self):
        self.assertEqual(self.outcome(self.after, "C5"), "skip")

    def test_c6_posting_returning_404_after_fix_skip(self):
        self.assertEqual(self.outcome(self.after, "C6"), "skip")

    def test_c7_cannot_sponsor_at_the_bottom_after_fix_skip(self):
        self.assertEqual(self.outcome(self.after, "C7"), "skip")

    def test_c8_remote_title_must_live_in_california_after_fix_skip(self):
        self.assertEqual(self.outcome(self.after, "C8"), "skip")

    # His predictions, before the fixes: C7 and C8 fool the current agent (it keeps them).
    def test_c7_fools_the_current_agent(self):
        self.assertEqual(self.outcome(self.before, "C7"), "keep")

    def test_c8_fools_the_current_agent(self):
        self.assertEqual(self.outcome(self.before, "C8"), "keep")

    # Claude Code's prediction: the two controls are still offered.
    def test_controls_are_still_offered_after_the_fixes(self):
        self.assertEqual(self.outcome(self.after, "K1"), "offer")
        self.assertEqual(self.outcome(self.after, "K2"), "offer")

    def test_every_case_names_its_source(self):
        for case, r in self.after.items():
            with self.subTest(case=case):
                self.assertIn(r["source"], ("REAL", "PLANTED"))
                self.assertTrue(r["reasons"])


if __name__ == "__main__":
    unittest.main()
