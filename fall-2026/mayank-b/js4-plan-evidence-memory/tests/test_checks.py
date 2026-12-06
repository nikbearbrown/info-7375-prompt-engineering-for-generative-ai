"""S7: checks against the source. The day-1 sentences (Anthropic hedge, Notion refusal, HubSpot false friend) are copied
verbatim from the saved 2026-11-25 responses; the postings around them are fixtures."""
import json
import unittest

from helpers import ANTHROPIC_HEDGE, HUBSPOT_FALSE_FRIEND, NOTION_NO, ROOT, ashby_job, gh_job

from js4 import checks, readings
from js4.textnorm import find_quote, norm

RULES = json.loads((ROOT / "config/claim-rules.json").read_text())


class Sponsorship(unittest.TestCase):
    def test_c1_hedged_boilerplate_does_not_support_sponsors(self):
        # Review C1: the quote IS in the text, and the claim is still wrong.
        c = {"value": "sponsors", "quote": "We do sponsor visas!"}
        r = checks.check_sponsorship(c, ANTHROPIC_HEDGE, RULES)
        self.assertGreaterEqual(r["evidence"]["quote_found_at"], 0)
        self.assertEqual(r["verdict"], "contradicted")
        self.assertEqual(r["evidence"]["rules_reading"], "case-by-case")

    def test_case_by_case_supported(self):
        c = {"value": "case-by-case", "quote": "we aren't able to successfully sponsor visas for every role"}
        self.assertEqual(checks.check_sponsorship(c, ANTHROPIC_HEDGE, RULES)["verdict"], "supported")

    def test_notion_does_not_sponsor(self):
        self.assertEqual(checks.check_sponsorship({"value": "does-not-sponsor", "quote": NOTION_NO}, NOTION_NO, RULES)["verdict"], "supported")
        self.assertEqual(checks.check_sponsorship({"value": "sponsors", "quote": NOTION_NO}, NOTION_NO, RULES)["verdict"], "contradicted")

    def test_executive_sponsors_is_not_a_sponsorship_statement(self):
        self.assertEqual(readings.sponsorship(HUBSPOT_FALSE_FRIEND, RULES)["value"], "none")
        r = checks.check_sponsorship({"value": "sponsors", "quote": "executive sponsors"}, HUBSPOT_FALSE_FRIEND, RULES)
        self.assertEqual(r["verdict"], "unverifiable")

    def test_invented_quote_not_found(self):
        r = checks.check_sponsorship({"value": "sponsors", "quote": "We sponsor H-1B for all roles"}, ANTHROPIC_HEDGE, RULES)
        self.assertEqual(r["verdict"], "not-found")

    def test_not_stated_when_text_states_it_is_contradicted(self):
        self.assertEqual(checks.check_sponsorship({"value": "not stated", "quote": ""}, NOTION_NO, RULES)["verdict"], "contradicted")
        self.assertEqual(checks.check_sponsorship({"value": "not stated", "quote": ""}, "Python and SQL.", RULES)["verdict"], "supported")

    def test_mixed_reading_goes_to_human(self):
        text = ANTHROPIC_HEDGE + " " + NOTION_NO
        self.assertEqual(readings.sponsorship(text, RULES)["value"], "mixed")
        self.assertEqual(checks.check_sponsorship({"value": "case-by-case", "quote": "sponsor visas for every role"}, text, RULES)["verdict"], "unverifiable")


class Normalization(unittest.TestCase):
    def test_dash_and_quote_variants_compare_equal(self):  # review C5
        text = "Annual Salary: $190,000 — $230,000 USD. We aren’t able"
        self.assertGreaterEqual(find_quote(text, "$190,000 - $230,000 USD"), 0)
        self.assertGreaterEqual(find_quote(text, "we aren't able"), 0)
        self.assertEqual(find_quote(text, ""), -1)
        self.assertEqual(norm("A&amp;mdash;B"), norm("A — B"))


class Pay(unittest.TestCase):
    T = "Annual Salary: $190,000 — $230,000 USD"

    def test_supported_and_planted_wrong_number(self):
        self.assertEqual(checks.check_pay({"min": 190000, "max": 230000, "quote": self.T}, self.T)["verdict"], "supported")
        self.assertEqual(checks.check_pay({"min": 190000, "max": 290000, "quote": self.T}, self.T)["verdict"], "contradicted")

    def test_structured_range_disagrees(self):
        r = checks.check_pay({"min": 190000, "max": 230000, "quote": self.T}, self.T, {"min": 200000, "max": 230000})
        self.assertEqual(r["verdict"], "contradicted")

    def test_missed_pay_is_contradicted(self):
        self.assertEqual(checks.check_pay({"min": None, "max": None, "quote": ""}, self.T)["verdict"], "contradicted")

    def test_k_amounts(self):
        self.assertEqual([a["amount"] for a in readings.money_amounts("pay $150k-$180k")], [150000, 180000])


class Remote(unittest.TestCase):
    def test_conflicting_structured_fields(self):  # review C10
        j = ashby_job("a1", "Engineer", remote=True, wt="Hybrid")
        self.assertEqual(checks.check_remote({"value": "remote", "quote": ""}, "ashby", j, "")["verdict"], "conflicting-source")

    def test_greenhouse_location_type(self):
        j = gh_job(1, "ML Engineer", location_type="On-Site")
        self.assertEqual(checks.check_remote({"value": "onsite", "quote": ""}, "greenhouse", j, "")["verdict"], "supported")
        self.assertEqual(checks.check_remote({"value": "remote", "quote": ""}, "greenhouse", j, "")["verdict"], "contradicted")


class Location(unittest.TestCase):
    def test_structured_places(self):
        j = gh_job(1, "ML Engineer", loc="San Francisco, CA | Seattle, WA")
        self.assertEqual(checks.check_location({"value": "San Francisco, CA | Seattle, WA", "quote": ""}, "greenhouse", j, "")["verdict"], "supported")
        self.assertEqual(checks.check_location({"value": "Boston, MA", "quote": ""}, "greenhouse", j, "")["verdict"], "contradicted")


if __name__ == "__main__":
    unittest.main()
