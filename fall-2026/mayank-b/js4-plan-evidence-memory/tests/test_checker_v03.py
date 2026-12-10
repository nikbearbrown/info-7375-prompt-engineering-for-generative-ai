"""PLAN v0.3 (§10, decision E1): the two checker gaps found on day 1, written as tests BEFORE the fix.

The sentences are copied verbatim from the saved day-1 responses (Anthropic Fellows 5183051008, HubSpot DACH 5986425).
"""
import json
import unittest

from helpers import ANTHROPIC_HEDGE, ROOT

from js4 import checks, readings

RULES = json.loads((ROOT / "config/claim-rules.json").read_text())
FELLOWS = "Visa Sponsorship: We are not currently able to sponsor visas for fellows. To participate in the Fellows program, you need to have or independently obtain full-time work authorization in the UK, the US, or Canada."
STIPEND = "The expected base stipend for this role is 4,615 USD / 3,440 GBP / 6,470 CAD / 4,110 EUR per week"
DACH = "Annual Cash Compensation Range: €110.896 — €129.724 EUR"


class V03Sponsorship(unittest.TestCase):
    def test_not_currently_able_to_sponsor_reads_does_not_sponsor(self):
        self.assertEqual(readings.sponsorship(FELLOWS, RULES)["value"], "does-not-sponsor")

    def test_the_boilerplate_still_reads_case_by_case(self):
        self.assertEqual(readings.sponsorship(ANTHROPIC_HEDGE, RULES)["value"], "case-by-case")

    def test_fellows_posting_with_both_sentences_is_mixed_for_a_human(self):
        r = checks.check_sponsorship({"value": "does-not-sponsor", "quote": FELLOWS[:80]}, FELLOWS + " " + ANTHROPIC_HEDGE, RULES)
        self.assertEqual(r["verdict"], "unverifiable")


class V03Pay(unittest.TestCase):
    def test_currency_after_the_number(self):
        self.assertIn(4615, [a["amount"] for a in readings.money_amounts(STIPEND)])
        self.assertEqual(checks.check_pay({"min": 4615, "max": 4615, "quote": STIPEND}, STIPEND)["verdict"], "supported")

    def test_european_thousands_separator(self):
        self.assertEqual([a["amount"] for a in readings.money_amounts(DACH)][:2], [110896, 129724])
        self.assertEqual(checks.check_pay({"min": 110896, "max": 129724, "quote": DACH}, DACH)["verdict"], "supported")

    def test_us_formats_unchanged(self):
        t = "Annual Salary: $190,000 — $230,000 USD; bonus $4.5k"
        self.assertEqual([a["amount"] for a in readings.money_amounts(t)], [190000, 230000, 4500])


if __name__ == "__main__":
    unittest.main()
