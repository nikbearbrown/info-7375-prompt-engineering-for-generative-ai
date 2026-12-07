"""Card 5 (greenhouse:klaviyo:8199437003, location): the one hand-check card
where Omkar and the checker differed. See evidence/CARD5-omkar.md.

The expected result is Omkar's decision (2026-12-06, FRICTIONAL Part 1):
a workplace claim backed only by the employer's own prose stays
`not_checkable`, because the board gives no workplace field.
"""
import unittest

from js4 import checks


class Card5(unittest.TestCase):
    def test_onsite_quote_but_no_workplace_field(self):
        claim = {"cities": ["Boston"], "workplace": "onsite",
                 "quote": "Onsite in Boston, MA 5 days a week"}
        raw = {"location": {"name": "Boston, MA | Boston, Massachusetts, United States"}}
        text = ("software engineer ii - flows onsite in boston, ma 5 days a week "
                "flows is how tens of thousands")
        r = checks.check_location(claim, "greenhouse", raw, text)
        self.assertEqual(r["result"], "not_checkable")  # Omkar's decision, step 2


if __name__ == "__main__":
    unittest.main()
