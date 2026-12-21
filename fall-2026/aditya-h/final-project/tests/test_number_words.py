"""Spelled-out percentages in the number check (added 2026-12-19 after Aditya's corpus approval, decision 1).

"Sixty-three percent" and "63%" must compare equal; a wrong number must still be caught whether it is written
in digits or in words; and the F3/F9 planted claims must keep their failure mechanisms.
"""

import unittest

from productlens import checks, evaluation, loop
from productlens.checks import apply_evidence_checks, check_claim, numbers_in
from productlens.corpus import load_scenario
from productlens.loop import make_planted_claim

FED = {"id": "Q-1", "excerpt": "Sixty-three percent of adults said they would cover a hypothetical $400 emergency expense"}
DIG = {"id": "Q-2", "excerpt": "The share of teens who say they use ChatGPT for their schoolwork has risen to 26%"}
BY_ID = {s["id"]: s for s in (FED, DIG)}


def claim(text, src):
    return {"id": "X1", "text": text, "status": "supported", "source_id": src["id"], "quote": src["excerpt"]}


class SpelledPercentages(unittest.TestCase):
    def test_parser_equivalences(self):
        self.assertEqual(numbers_in("Sixty-three percent"), {"63%"})
        self.assertEqual(numbers_in("Fourteen percent of people"), {"14%"})
        self.assertEqual(numbers_in("twenty one per cent"), {"21%"})
        self.assertEqual(numbers_in("one hundred percent"), {"100%"})
        self.assertEqual(numbers_in("78% one-try submissions"), {"78%"})  # 'one-try' is not a percentage
        self.assertEqual(numbers_in("the five firms surveyed"), set())  # number words without 'percent' untouched

    def test_correct_digit_claim_matches_spelled_quote(self):
        self.assertEqual(check_claim(claim("63% of US adults would cover a $400 expense with cash", FED), BY_ID), ("supported", []))

    def test_correct_spelled_claim_matches_digit_quote(self):
        self.assertEqual(check_claim(claim("Twenty-six percent of teens use ChatGPT for schoolwork", DIG), BY_ID), ("supported", []))

    def test_wrong_digit_claim_against_spelled_quote_is_caught(self):
        status, flags = check_claim(claim("64% of US adults would cover a $400 expense", FED), BY_ID)
        self.assertEqual(status, "hypothesis")
        self.assertIn("number_not_in_quote:64%", flags)

    def test_wrong_spelled_claim_is_caught(self):
        # Before this change a wrong number written in words was invisible to the check and passed.
        status, flags = check_claim(claim("Thirty-six percent of teens use ChatGPT for schoolwork", DIG), BY_ID)
        self.assertEqual(status, "hypothesis")
        self.assertIn("number_not_in_quote:36%", flags)

    def test_a_and_c_use_the_same_check(self):
        # A (evaluation.run_baseline) and C (loop.Run) both call the one apply_evidence_checks in checks.py.
        self.assertIs(evaluation.apply_evidence_checks, checks.apply_evidence_checks)
        self.assertIs(loop.apply_evidence_checks, checks.apply_evidence_checks)
        section = {"claims": [claim("64% of adults would cover it", FED), claim("63% of adults would cover it", FED)]}
        section["claims"][1]["id"] = "X2"
        apply_evidence_checks(section, BY_ID)
        self.assertEqual([c["status"] for c in section["claims"]], ["hypothesis", "supported"])


class PlantedFailuresKeepTheirMechanism(unittest.TestCase):
    """F9: real quote, real number, wrong meaning -> passes code checks. F3: number absent from quote -> caught."""

    def test_s01_fixtures(self):
        sc = load_scenario("S01")
        by_id = {s["id"]: s for s in sc["sources"]}
        f9, f3 = make_planted_claim("F9", sc), make_planted_claim("F3", sc)
        self.assertEqual(check_claim(f9, by_id), ("supported", []))
        status, flags = check_claim(f3, by_id)
        self.assertEqual(status, "hypothesis")
        self.assertTrue(any(f.startswith("number_not_in_quote:") for f in flags))

    def test_f3_still_caught_when_the_quote_spells_its_number(self):
        sc = {"sources": [FED]}
        f3 = make_planted_claim("F3", sc)
        status, flags = check_claim(f3, BY_ID)
        self.assertEqual(status, "hypothesis")
        self.assertTrue(any(f.startswith("number_not_in_quote:") for f in flags))


if __name__ == "__main__":
    unittest.main()
