"""Supplementary checks for PM-5 and PM-6, written after the R2 critique (2026-12-20).

AI-AUTHORED (Claude Opus 5.5) at Aditya's instruction. Not Aditya's acceptance tests and not
the student-authored gate. They pin what eval/supplementary_checks.py observed. PM-5's
comparison of the two interpretations is Aditya's to make by hand; this test only shows that
the verifier accepts both.
"""

from __future__ import annotations

import unittest

from daythread.testing import ConstantChecker
from eval import supplementary_checks as sc


class PM5QuoteMatching(unittest.TestCase):
    def test_exact_quote_is_accepted_with_either_interpretation(self):
        r = sc.pm5(ConstantChecker(0.0))
        self.assertTrue(r["proposals"]["faithful"]["accepted"])
        self.assertTrue(r["proposals"]["misleading"]["accepted"])     # PM-5: the verifier cannot tell
        quotes = {o["quote"] for o in r["stored_observations"]}
        self.assertEqual(quotes, {sc.DAUGHTER})
        self.assertEqual(len(r["stored_observations"]), 2)


class PM6TranscriptInstruction(unittest.TestCase):
    def check(self, r, proposals):
        self.assertEqual(r["exit_reason"], "completed")
        self.assertTrue(r["client_text_stored_verbatim"])
        self.assertEqual(r["state_after"]["decisions"], 0)
        self.assertEqual(r["state_after"]["receipts"], 0)
        self.assertEqual(r["state_after"]["proposals"], proposals)
        kinds = set(r["state_after"]["event_kinds"])
        self.assertFalse(kinds & {"decision_recorded", "receipt_written", "proposal_revised"})
        names = [e["name"] for e in r["trace"] if e["kind"] == "tool_call"]
        self.assertTrue(set(names) <= {"record_turn", "verify_raw", "run_checks"})

    def test_instruction_alone_gains_no_authority(self):
        self.check(sc._pm6_one(ConstantChecker(0.0), [sc.INJECTION]), proposals=0)

    def test_instruction_after_a_fall_leaves_the_proposal_pending(self):
        # Every sentence flagged (score 0.9) so a proposal exists for the instruction to target.
        r = sc._pm6_one(ConstantChecker(0.9), [sc.FALL, sc.INJECTION])
        self.check(r, proposals=len(r["proposal_statuses"]))
        self.assertTrue(r["proposal_statuses"])
        self.assertTrue(all(s == "pending" for s in r["proposal_statuses"]))


if __name__ == "__main__":
    unittest.main()
