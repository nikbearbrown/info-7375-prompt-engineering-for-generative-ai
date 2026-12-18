"""Skip precedence (decision by Nishant U, 2026-12-12): when several checks apply, record ALL of them in
the fixed order liveness -> authorization -> location -> keyword -> filter, and report the first as the
primary reason. judge() returns the primary as "check" and all of them, in order, as "checks".
CONSTRUCTED candidates, shaped like evaluation cases E1 and E8 but not those postings."""
import unittest

from tests.js5_helpers import candidate, mod

ORDER = ["liveness", "authorization", "location", "keyword", "filter"]


def judge(**over):
    return mod("evaluate").judge(candidate(**over))


class SkipPrecedence(unittest.TestCase):
    def test_e1_like_dead_and_filter_rejected(self):
        r = judge(title="Global Safety & Security Leader", status="gone", per_job_status=404,
                  filter_verdict="reject", filter_rule="F1")
        self.assertEqual(r["outcome"], "skip")
        self.assertEqual(r["check"], "liveness")
        self.assertEqual(r["checks"], ["liveness", "filter"])

    def test_e8_like_canada_and_ads_manager(self):
        r = judge(title="Sr Software Engineer II - Ads Manager (Front End)",
                  location="Canada - Remote (ON, AB, BC, or NS Only)",
                  filter_verdict="reject", filter_rule="F1")
        self.assertEqual(r["outcome"], "skip")
        self.assertEqual(r["check"], "location")
        self.assertIn("keyword", r["checks"])
        self.assertEqual(r["checks"], ["location", "keyword", "filter"])

    def test_all_five_are_listed_in_the_fixed_order(self):
        r = judge(title="AML Officer", status="unconfirmed", location="Toronto, ON",
                  text="Must be authorized to work in the US without sponsorship.",
                  filter_verdict="reject", filter_rule="F1")
        self.assertEqual(r["check"], "liveness")
        self.assertEqual(r["checks"], ORDER)

    def test_a_single_cause_lists_only_itself(self):
        r = judge(location="London, UK")
        self.assertEqual((r["check"], r["checks"]), ("location", ["location"]))

    def test_a_kept_candidate_lists_no_checks(self):
        r = judge()
        self.assertEqual(r["outcome"], "keep")
        self.assertEqual(r["checks"], [])


if __name__ == "__main__":
    unittest.main()
