# Written by Claude Code (Opus 5.5) on 2026-11-27 from PLAN.md v2.1, EVIDENCE-MATRIX.md and PREDICTIONS.md, before implementation.
# Updated by Claude Code (Opus 5.5) on 2026-11-27 to match PLAN.md v2.2 (decisions 1-18), before implementation.
# Updated by Claude Code (Opus 5.5) on 2026-11-28 to match PLAN.md v2.3 (second-round decisions 1-10), before implementation.
"""K2 quote verification: PLAN.md section 4 (S2 -> S3, S3 quote), section 5 match rule,
section 8 (absent quote recorded, run continues); EVIDENCE-MATRIX.md C4-C6."""

import unittest

from _support import block_network, load_fixture, unblock_network
from agent.checks import quote

setUpModule = block_network
tearDownModule = unblock_network


class NormalizeTests(unittest.TestCase):
    def test_unescapes_entities(self):
        self.assertEqual(quote.normalize("Python &amp; SQL"), "Python & SQL")

    def test_unescapes_then_strips_escaped_tags(self):
        self.assertEqual(quote.normalize("&lt;p&gt;Hello there&lt;/p&gt;"), "Hello there")

    def test_collapses_whitespace_including_nbsp(self):
        self.assertEqual(quote.normalize("a  \n\t b"), "a b")

    def test_applies_nfkc(self):
        self.assertEqual(quote.normalize("ﬁne"), "fine")  # U+FB01 ligature

    def test_keeps_case(self):
        self.assertEqual(quote.normalize("Example CO"), "Example CO")

    # PLAN.md v2.2 decisions 1-3 (section 5 steps 1-6).
    def test_unescapes_greenhouse_double_escaped_ampersand(self):
        self.assertEqual(quote.normalize("Python &amp;amp; SQL"), "Python & SQL")

    def test_double_escaped_tags_are_replaced(self):
        self.assertEqual(quote.normalize("&amp;lt;p&amp;gt;Hello&amp;lt;/p&amp;gt;"), "Hello")

    def test_unescape_stops_after_three_passes_per_step(self):
        # Steps 1 and 3 each allow at most 3 passes: 6 levels resolve fully,
        # a 7th level leaves one escaped ampersand.
        self.assertEqual(quote.normalize("&" + "amp;" * 6), "&")
        self.assertEqual(quote.normalize("&" + "amp;" * 7), "&amp;")

    def test_each_tag_becomes_one_space_so_paragraphs_do_not_glue(self):
        self.assertEqual(quote.normalize("&lt;p&gt;one&lt;/p&gt;&lt;p&gt;two&lt;/p&gt;"), "one two")
        self.assertEqual(quote.normalize("line<br>break"), "line break")
        self.assertNotIn("onetwo", quote.normalize("<p>one</p><p>two</p>"))

    def test_trims_leading_and_trailing_whitespace(self):
        self.assertEqual(quote.normalize("  \n&lt;p&gt;Hello&lt;/p&gt;\n "), "Hello")
        self.assertEqual(quote.normalize("&nbsp;Hello&nbsp;"), "Hello")

    # PLAN.md v2.3 second-round decision 3: a tag is "<" followed by a letter or "/", up to the next ">".
    def test_comparison_text_is_not_a_tag(self):
        self.assertEqual(quote.normalize("a < b > c"), "a < b > c")
        self.assertEqual(quote.normalize("a &lt; b &gt; c"), "a < b > c")
        self.assertEqual(quote.normalize("1 <2 and 3> 0"), "1 <2 and 3> 0")

    def test_opening_and_closing_tags_are_tags(self):
        self.assertEqual(quote.normalize("<p>Hello</p>"), "Hello")
        self.assertEqual(quote.normalize("x</p>y"), "x y")
        self.assertEqual(quote.normalize("x<p>y"), "x y")

    def test_quote_with_comparison_text_matches_after_tag_removal(self):
        self.assertEqual(quote.verify_quote("a < b > c", "<p>a &lt; b &gt; c</p>"), "normalized")


class QuoteFixtureTests(unittest.TestCase):
    def setUp(self):
        self.fx = load_fixture("quote_cases.json")
        self.cases = {c["case"]: c for c in self.fx["cases"]}

    def check(self, name):
        case = self.cases[name]
        result = quote.check_claim(case["claim"], self.fx["postings"])
        self.assertEqual(result["outcome"], case["expected_outcome"], name)
        self.assertEqual(result["result"], case["expected_result"], name)

    def test_exact(self):
        self.check("exact")

    def test_normalized_via_entities(self):
        self.check("normalized_entities")

    def test_normalized_via_double_escaped_entities(self):
        self.check("normalized_double_escaped")

    def test_normalized_via_whitespace(self):
        self.check("normalized_whitespace")

    def test_normalized_across_stripped_tag(self):
        self.check("normalized_across_tag")

    def test_glued_words_across_tag_are_absent(self):
        self.check("absent_glued_words")

    def test_absent_paraphrase(self):
        self.check("absent_paraphrase")

    def test_absent_when_case_changed(self):
        self.check("absent_case_changed")

    def test_quote_from_wrong_posting_is_absent(self):
        self.check("wrong_posting")

    def test_claim_without_quote_is_insufficient_not_verified(self):
        self.check("no_quote")

    def test_each_quote_gets_exactly_one_known_outcome(self):
        source = self.fx["postings"]["6000001"]["content"]
        for case in self.fx["cases"]:
            q = case["claim"]["quote"]
            if q is not None:
                self.assertIn(quote.verify_quote(q, source), ("exact", "normalized", "absent"))


class ClaimShapeTests(unittest.TestCase):
    def test_claim_must_name_posting_source_and_rule(self):
        complete = {"posting_id": "6000001", "source_field": "content", "rule": "sponsorship", "quote": "x"}
        quote.validate_claim(complete)
        for missing in ("posting_id", "source_field", "rule"):
            claim = {k: v for k, v in complete.items() if k != missing}
            with self.assertRaises(quote.ClaimError, msg=missing):
                quote.validate_claim(claim)


if __name__ == "__main__":
    unittest.main()
