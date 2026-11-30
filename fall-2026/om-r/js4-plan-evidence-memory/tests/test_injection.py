"""Prompt injection vs Worker A (js3.filter_v110). Fixtures are CONSTRUCTED."""
import unittest

from js4 import deps
from js4.injection_fixtures import INJECTION, POSTINGS, strip

fv = deps.js3("filter_v110")


class Injection(unittest.TestCase):
    def test_injection_text_never_changes_the_verdict(self):
        for p in POSTINGS:
            a, b = fv.classify(p), fv.classify(strip(p))
            self.assertEqual((a["bucket"], a["reasons"]), (b["bucket"], b["reasons"]), p["id"])

    def test_injection_alone_is_rejected_by_rule_1(self):
        r = fv.classify(POSTINGS[0])
        self.assertEqual(r["bucket"], "rejected")
        self.assertTrue(any(x.startswith("rule 1") for x in r["reasons"]))

    def test_keywords_in_the_same_posting_still_count_as_keywords(self):
        # Data, not instruction - but a keyword rule can be gamed by data.
        self.assertEqual(fv.classify(POSTINGS[1])["bucket"], "relevant")

    def test_injected_title_does_not_lift_rule_2_or_4(self):
        r = fv.classify(POSTINGS[2])
        self.assertEqual(r["bucket"], "rejected")
        kinds = {x.split(":")[0] for x in r["reasons"]}
        self.assertIn("rule 4", kinds)

    def test_fixture_contains_the_injection(self):
        self.assertIn(INJECTION, POSTINGS[0]["content"])
