"""Regression tests for the years gate (G3), asked for by Siddi after the JS5 evaluation set found that v1.1 passed
"5+ years in an analytics engineering or data analyst role" (evidence/evalset/siddi-set-2026-12-13/REPORT.md).
Siddi: "add regression tests for different ways employers express experience requirements. I would also test that
unrelated numbers, such as company age, don't trigger a rejection."  Sentences are lower-case, as textprep gives them.
Run: python -m unittest discover -s tests -v"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from js4 import filter as flt  # noqa: E402


def years(sentence, broad=True):
    return flt.years_required([sentence], broad)[0]


class RequirementsWithoutTheWordExperience(unittest.TestCase):
    """v1.2 recognizes these; v1.1 recognized none of them (checked in the last test)."""
    CASES = {
        "5+ years in an analytics engineering or data analyst role, preferably in a saas or developer tools environment.": 5,
        "3+ years as a data engineer.": 3,
        "at least 6 years building production data pipelines.": 6,
        "4+ years working with spark and airflow.": 4,
        "minimum of 5 years in fintech.": 5,
        "7 years or more in data engineering.": 7,
        "5+ years of professional software development.": 5,
        "2-4 years in a similar role.": 2,
    }

    def test_each_phrasing_is_recognized(self):
        for s, n in self.CASES.items():
            with self.subTest(s=s):
                self.assertEqual(years(s), n)

    def test_v1_1_missed_all_of_them(self):
        """The blind spot itself: v1.1 (broad=False) needs the word 'experience'."""
        for s in self.CASES:
            with self.subTest(s=s):
                self.assertIsNone(years(s, broad=False))


class OrMoreYears(unittest.TestCase):
    """Was a known gap at 09:39 (JS1's YEARS_RE needs 'years' right after the number). Siddi, 10:10 ET: 'Fix today'."""

    def test_or_more_before_years_is_recognized_in_v1_2_only(self):
        self.assertEqual(years("7 or more years in data engineering."), 7)
        self.assertIsNone(years("7 or more years in data engineering.", broad=False))   # v1.1 unchanged

    def test_or_more_about_the_company_is_ignored(self):
        self.assertIsNone(years("for 10 or more years, we have served businesses around the world."))


class UnrelatedNumbers(unittest.TestCase):
    def test_company_age_is_not_a_requirement(self):
        for s in ("stripe was founded 15 years ago.",
                  "for over 10 years, we have served millions of businesses.",
                  "the company has been in business for 12 years.",
                  "our 10+ year history of growth.",
                  "we've spent 8 years building the best payments api."):
            with self.subTest(s=s):
                self.assertIsNone(years(s))

    def test_a_degree_alternative_is_still_not_a_requirement(self):
        """Unchanged from v1.1: years tied to a graduate degree do not count."""
        self.assertIsNone(years("phd or 5 years in a research role."))


class Unchanged(unittest.TestCase):
    def test_experience_sentences_behave_as_in_v1_1(self):
        s = "2+ years of experience developing machine learning models in production."
        self.assertEqual(years(s, broad=False), 2)
        self.assertEqual(years(s, broad=True), 2)

    def test_v1_2_never_lowers_a_v1_1_requirement(self):
        """Found by the impact check on Claude's first attempt: with JS1's smallest-number rule, wider matching
        picked up '2+ years leading ...' beside '8+ years of experience' and lowered the requirement to 2."""
        posting = ["8+ years of experience in enterprise sales.",
                   "2+ years leading complex sales cycles with enterprise organizations required"]
        self.assertEqual(flt.years_required(posting, broad=False)[0], 8)
        self.assertEqual(flt.years_required(posting, broad=True)[0], 8)

    def test_the_real_posting_now_fails_g3(self):
        """stripe:8415333's own sentence, against Jordan's cap of 4."""
        n = years("5+ years in an analytics engineering or data analyst role, preferably in a saas or developer tools environment.")
        self.assertGreater(n, 4)


if __name__ == "__main__":
    unittest.main()
