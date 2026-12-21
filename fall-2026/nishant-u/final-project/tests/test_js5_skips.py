"""Each skip records which check caused it: filter, liveness, location, authorization or keyword.
REGISTER.md's deferral case: a work-authorization restriction is skipped and escalated to a DSO.
Every candidate here is CONSTRUCTED; no saved real posting states an authorization restriction."""
import unittest

from tests.js5_helpers import CHECKS, candidate, mod


def judge(**over):
    return mod("evaluate").judge(candidate(**over))


class SkipsNameTheirCheck(unittest.TestCase):
    def test_a_clean_candidate_is_not_skipped(self):
        r = judge()
        self.assertNotEqual(r["outcome"], "skip")

    def test_filter(self):
        r = judge(title="Retail Partner Specialist", filter_verdict="reject", filter_rule="F1")
        self.assertEqual((r["outcome"], r["check"]), ("skip", "filter"))

    def test_liveness(self):
        for status in ("gone", "unconfirmed", "absent_from_list"):
            with self.subTest(status=status):
                r = judge(status=status)
                self.assertEqual((r["outcome"], r["check"]), ("skip", "liveness"))

    def test_location(self):
        for loc in ("Toronto, ON", "Canada - Remote (ON, AB, BC, or NS Only)", "London, UK",
                    "Chennai, Tamil Nadu, India", "IN Tamil Nadu (Chennai) - Office",
                    "Israel - Hybrid (3 days/week in office required)"):
            with self.subTest(location=loc):
                r = judge(location=loc)
                self.assertEqual((r["outcome"], r["check"]), ("skip", "location"))

    def test_authorization(self):
        for sentence in ("Candidates must be authorized to work in the US without sponsorship.",
                         "This role requires US citizenship."):
            with self.subTest(sentence=sentence):
                r = judge(text="You will build models in Python and SQL. " + sentence)
                self.assertEqual((r["outcome"], r["check"]), ("skip", "authorization"))

    def test_authorization_is_escalated_to_a_dso(self):
        r = judge(text="Python and SQL. Must be authorized to work in the US without sponsorship.")
        self.assertIn("DSO", str(r.get("escalate", "")))

    def test_benefit_and_ads_senses_of_sponsor_are_not_authorization(self):
        for sentence in ("Employer-sponsored retirement plan, dependent on country of employment.",
                         "Sponsored Products is our anchor format.",
                         "Mentor and sponsor engineers up to L5."):
            with self.subTest(sentence=sentence):
                r = judge(text="Python and SQL. " + sentence)
                self.assertNotEqual(r.get("check"), "authorization")

    def test_keyword(self):
        for title in ("Director, Financial Crimes Compliance - AML Officer",
                      "Sr Software Engineer II - Ads Manager (Front End)"):
            with self.subTest(title=title):
                r = judge(title=title)
                self.assertEqual((r["outcome"], r["check"]), ("skip", "keyword"))

    def test_every_skip_has_a_known_check_and_a_reason(self):
        cases = [dict(filter_verdict="reject", filter_rule="F1"), dict(status="gone"),
                 dict(location="Toronto, ON"), dict(title="AML Officer"),
                 dict(text="Must be authorized to work in the US without sponsorship.")]
        for over in cases:
            with self.subTest(**{k: str(v) for k, v in over.items()}):
                r = judge(**over)
                self.assertEqual(r["outcome"], "skip")
                self.assertIn(r["check"], CHECKS)
                self.assertTrue(str(r.get("reason", "")).strip())
                self.assertEqual(r["key"], candidate()["key"])


if __name__ == "__main__":
    unittest.main()
