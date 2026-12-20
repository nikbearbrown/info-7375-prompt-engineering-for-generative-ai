"""TC-19 .. TC-30: the title, years, location and exclusion rules."""
import json
import unittest

from sponsorscout import rules
from tests.helpers import JACK

EXCLUDED = json.loads(JACK.read_text(encoding="utf-8"))["exclude_posting_location_patterns"]


class Titles(unittest.TestCase):
    def test_TC19_pass(self):
        for t in ["Data Engineer", "Junior Data Analyst", "Data Scientist I", "Data Integration Engineer",
                  "Business Intelligence Engineer", "Business Analyst", "DATA ANALYST"]:
            self.assertTrue(rules.title_rule(t)["ok"], t)

    def test_TC20_seniority_or_no_match_fails(self):
        for t in ["Senior Data Engineer", "Staff Data Scientist", "Lead Data Analyst", "Principal Data Engineer",
                  "Data Engineering Manager", "Director of Data Science", "Senior Business Analyst",
                  "Business Intelligence Manager"]:
            self.assertFalse(rules.title_rule(t)["ok"], t)

    def test_TC21_data_must_be_a_whole_word_with_a_role(self):
        for t in ["Analytics Engineer", "Software Engineer", "Data Administrator", "Database Analyst"]:
            self.assertFalse(rules.title_rule(t)["ok"], t)


class Years(unittest.TestCase):
    def test_TC22_minimums(self):
        ok = ["We are hiring.", "0-2 years of experience", "1+ years of experience", "2-4 years of experience"]
        bad = ["3+ years of experience", "a minimum of 5 years of experience"]
        for t in ok:
            self.assertTrue(rules.years_rule(t)["ok"], t)
        for t in bad:
            self.assertFalse(rules.years_rule(t)["ok"], t)

    def test_TC23_any_minimum_above_two_fails(self):
        r = rules.years_rule("You have 2+ years of SQL and 4+ years of Python.")
        self.assertFalse(r["ok"])
        self.assertEqual(r["min_years"], 4)

    def test_TC24_degree_length_is_not_experience(self):
        self.assertTrue(rules.years_rule("Bachelor's degree (4-year program) required; no prior experience needed")["ok"])


class YearsTC63(unittest.TestCase):
    FAIL = ["5-plus years of experience", "Experience: 5yrs", "a decade of experience"]
    COUNT = ["1-plus years of experience", "Experience: 2yrs", "a year of experience"]

    def test_TC63_new_wordings(self):
        for t in self.FAIL:
            r = rules.years_rule(t)
            self.assertFalse(r["ok"], t)
            self.assertGreater(r["min_years"], 2, t)
        for t in self.COUNT:
            r = rules.years_rule(t)
            self.assertTrue(r["ok"], t)
            self.assertLessEqual(r["min_years"], 2, t)

    def test_TC63_not_experience(self):
        for t in ["We meet twice a year.", "Founded a decade ago.", "Bachelor's degree (4-year program) required"]:
            self.assertTrue(rules.years_rule(t)["ok"], t)
            self.assertIsNone(rules.years_rule(t)["min_years"], t)


class Location(unittest.TestCase):
    def test_TC25_excluded_and_allowed(self):
        self.assertFalse(rules.location_rule("Bengaluru, Karnataka, India", EXCLUDED)["ok"])
        self.assertFalse(rules.location_rule("london, uk", EXCLUDED)["ok"])
        self.assertTrue(rules.location_rule("New York, NY", EXCLUDED)["ok"])
        self.assertTrue(rules.location_rule("Remote - US", EXCLUDED)["ok"])

    def test_TC26_substring_is_not_enough(self):
        self.assertTrue(rules.location_rule("New London, CT", EXCLUDED)["ok"])

    def test_TC27_known_limit_country_not_on_the_list(self):
        # CASES.md TC-27 named "Mumbai, India", but "india" IS on Jack's list (checked 2026-12-19), so that posting is
        # correctly excluded. The known limit needs a place the list does not name: "Paris, France".
        self.assertIn("india", EXCLUDED)
        self.assertFalse(rules.location_rule("Mumbai, India", EXCLUDED)["ok"])
        self.assertTrue(rules.location_rule("Paris, France", EXCLUDED)["ok"])   # qualifies wrongly: known limit


class Exclusion(unittest.TestCase):
    def test_TC28_denials_and_requirements_are_excluded(self):
        for t in ["We are unable to sponsor employment visas for this position.",
                  "Must be a U.S. citizen.",
                  "Must be authorized to work in the United States without the need for current or future visa sponsorship.",
                  "U.S. citizenship required due to security clearance."]:
            self.assertTrue(rules.exclusion_rule(t)["excluded"], t)

    def test_TC29_equal_opportunity_line_is_not_excluded(self):
        t = ("We consider all applicants without regard to race, color, religion, sex, national origin, "
             "citizenship status, or disability.")
        self.assertFalse(rules.exclusion_rule(t)["excluded"])

    def test_TC30_sponsorship_available_is_not_excluded(self):
        self.assertFalse(rules.exclusion_rule("Visa sponsorship is available for this role.")["excluded"])

    def test_js5_false_friend_business_sponsorship(self):
        self.assertFalse(rules.exclusion_rule("You will gain sponsorship for enterprise wide deployments.")["excluded"])


if __name__ == "__main__":
    unittest.main()
