"""Regression tests from reading the day-2 Claude replies (logs/claims_run_day2.txt), written BEFORE the fix (logs/04).
1. Claude wrote "pay": null instead of {"value": null, "quote": null}; the parser threw away the whole reply.
2. "€57.500" (European thousands separator) was read as 57.5, so a correct number looked unsupported.
3. The real error in that claim was the currency: EUR reported where the prompt asks for USD per year."""
import unittest
from js4 import claims, verify as v


class TestDay2Regressions(unittest.TestCase):
    def test_bare_null_pay_parses(self):
        c = claims.parse('{"location": {"value": "not_stated", "quote": null}, "remote": {"value": "not_stated", "quote": null}, '
                         '"work_authorization": {"value": "not_stated", "quote": null}, "pay": null}')
        self.assertIsNotNone(c)
        self.assertEqual(c["pay"], {"value": None, "quote": None})

    def test_european_thousands(self):
        self.assertIn(57500, v.numbers("€57.500—€57.500 EUR"))
        self.assertIn(57.5, v.numbers("a rate of 57.5 percent"))          # a real decimal stays a decimal

    def test_currency_mismatch_is_contradicted(self):
        r = v.check_pay({"value": {"min": 57500, "max": 57500}, "quote": "€57.500—€57.500 EUR"}, "Pay: €57.500—€57.500 EUR per year")
        self.assertEqual(r["verdict"], "contradicted")
        self.assertIn("currency", r["reason"])

    def test_usd_still_supported(self):
        r = v.check_pay({"value": {"min": 161637, "max": 238700}, "quote": "Salary: $161,637 - $238,700/yr."}, "Salary: $161,637 - $238,700/yr.")
        self.assertEqual(r["verdict"], "supported")


if __name__ == "__main__": unittest.main()
