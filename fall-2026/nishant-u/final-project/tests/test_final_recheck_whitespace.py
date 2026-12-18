"""The live re-check must not call a whitespace-only difference a change (found 2026-12-18 by the
controlled-failure dry run). Memory and proposals keep the board's raw title, for example
'Staff, Applied AI Scientist ' with a trailing space, while agent3.filter.make_posting strips it. Written
before the fix.
"""
import unittest

from agent5.recheck import _compare


class Whitespace(unittest.TestCase):
    def test_trailing_space_in_the_approved_title_is_the_same_title(self):
        changed, _ = _compare({"title": "Staff, Applied AI Scientist "}, {"title": "Staff, Applied AI Scientist", "text": "t"},
                              {"text": "t"})
        self.assertEqual(changed, [])

    def test_inner_runs_of_spaces_are_the_same_title(self):
        changed, _ = _compare({"title": "Staff Software Engineer,  Data Governance"},
                              {"title": "Staff Software Engineer, Data Governance", "text": "t"}, {"text": "t"})
        self.assertEqual(changed, [])

    def test_whitespace_in_location_is_the_same_location(self):
        changed, _ = _compare({"title": "A", "location": " Boston, MA "}, {"title": "A", "location": "Boston, MA", "text": "t"},
                              {"text": "t"})
        self.assertEqual(changed, [])

    def test_a_real_title_change_is_still_a_change(self):
        changed, _ = _compare({"title": "Data Analyst "}, {"title": "Senior Data Analyst", "text": "t"}, {"text": "t"})
        self.assertEqual(changed, ["title"])

    def test_a_case_change_is_still_a_change(self):
        changed, _ = _compare({"title": "data analyst"}, {"title": "Data Analyst", "text": "t"}, {"text": "t"})
        self.assertEqual(changed, ["title"])

    def test_a_missing_live_title_is_a_change(self):
        changed, _ = _compare({"title": "Data Analyst"}, {"title": "  ", "text": "t"}, {"text": "t"})
        self.assertEqual(changed, ["title"])


if __name__ == "__main__":
    unittest.main()
