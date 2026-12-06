"""Tests for agent/checks.py (EVIDENCE.md). Fixtures are written by hand; nothing here reads the network."""
import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from agent import checks as C  # noqa: E402


class CheckTests(unittest.TestCase):
    def test_ids_greenhouse_with_total(self):
        raw = json.dumps({"jobs": [{"id": 1}, {"id": 2}], "meta": {"total": 2}}).encode()
        self.assertEqual(C.ids_in_raw("greenhouse", raw), (["1", "2"], 2))

    def test_ids_ashby_skips_unlisted(self):
        raw = json.dumps({"jobs": [{"id": "a"}, {"id": "b", "isListed": False}]}).encode()
        self.assertEqual(C.ids_in_raw("ashby", raw), (["a"], None))

    def test_location(self):
        self.assertEqual(C.location_check("New York, NY (HQ), NY, US"), "us")
        self.assertEqual(C.location_check("Mountain View, California"), "us")
        self.assertEqual(C.location_check("Remote - Illinois"), "us")
        self.assertEqual(C.location_check("London, UK, United Kingdom"), "not-us")
        self.assertEqual(C.location_check("Remote"), "insufficient")
        self.assertEqual(C.location_check(""), "insufficient")
        self.assertEqual(C.location_check("New York or London"), "partly")
        self.assertEqual(C.location_check("San Francisco, CA, US; Remote, US"), "us")
        # the two errors the first day-1 run exposed in this checker
        self.assertEqual(C.location_check("Toronto, ON, CA"), "not-us")
        self.assertEqual(C.location_check("Remote - Washington D.C."), "us")

    def test_normalise_greenhouse_double_escaped(self):
        raw = "&amp;lt;p&amp;gt;We sponsor &amp;amp; support visas.&amp;lt;/p&amp;gt;"
        self.assertEqual(C.normalise(raw), "We sponsor & support visas.")
        self.assertTrue(C.quote_exists("We sponsor & support visas.", raw))

    def test_quote_exists_catches_an_altered_quote(self):
        raw = "<p>Visa sponsorship is not available for this role.</p>"
        self.assertTrue(C.quote_exists("Visa sponsorship is not available for this role.", raw))
        self.assertFalse(C.quote_exists("Visa sponsorship is available for this role.", raw))

    def test_negation_check_independent_of_the_filter(self):
        self.assertEqual(C.rules_out_sponsorship("We are unable to sponsor visas for this role."), "yes")
        self.assertEqual(C.rules_out_sponsorship("Visa sponsorship is available."), "no")
        self.assertEqual(C.rules_out_sponsorship("We value teamwork."), "insufficient")

    def test_pay_claim_and_check(self):
        plain = "The salary range is $135,000 - $200,000/year."
        claim = C.pay_claim(plain)
        self.assertEqual(claim, "$135,000 - $200,000")
        self.assertEqual(C.pay_check(claim, "<p>The salary range is $135,000 - $200,000/year.</p>"), "pass")
        self.assertEqual(C.pay_check("$135,000 - $250,000", "<p>The salary range is $135,000 - $200,000/year.</p>"), "fail")
        self.assertEqual(C.pay_check(None, "x"), "not-applicable")

    def test_draw_is_reproducible(self):
        self.assertEqual(C.draw(["c", "a", "b"], 2, 7), C.draw(["b", "c", "a"], 2, 7))

    def test_summary_planted_error_is_caught(self):
        """The '42 in the trace, 99 in the claim' case."""
        template = "New postings: {{new}}. Gone: {{gone}}."
        values = {"new": 42, "gone": 3}
        good = C.render(template, values)
        self.assertEqual(C.check_summary(good, template, values), [])
        planted = good.replace("42", "99")
        problems = C.check_summary(planted, template, values)
        self.assertEqual(len(problems), 1)
        self.assertIn("42", problems[0]["recomputed"])
        self.assertIn("99", problems[0]["claimed"])

    def test_number_outside_placeholder_fails(self):
        self.assertTrue(C.check_summary("x 5", "x 5", {}))


if __name__ == "__main__":
    unittest.main()
