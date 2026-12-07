"""The tool evidence matrix (EVIDENCE.md): each check must say no to the failure it is named for.
Fixtures are CONSTRUCTED (short invented posting texts), except where a seed posting is named."""
import unittest

from js4 import checks

TEXT = ("We are hiring in Boston, MA. The base salary range for this role is $120,000 - $150,000 per year. "
        "Candidates must be authorized to work in the United States; we are unable to sponsor visas at this time.")


class CheckTests(unittest.TestCase):
    # C1
    def test_c1_live_needs_lookup_and_404_contradicts(self):
        ok = checks.check_live("ok", True, {"status": "live", "method": "lookup", "http_status": 200, "observed_utc": "t"})
        gone = checks.check_live("ok", True, {"status": "gone", "method": "lookup", "http_status": 404, "observed_utc": "t"})
        ashby = checks.check_live("ok", True, {"status": "unknown", "method": "none"})
        self.assertEqual((ok["result"], gone["result"], ashby["result"]), ("verified", "contradicted", "not_checkable"))

    # C2
    def test_c2_new_checked_against_employer_date(self):
        last = "2026-11-17T06:16:31Z"
        self.assertEqual(checks.check_new(True, last, True, "2026-11-20T10:00:00Z")["result"], "verified")
        r = checks.check_new(True, last, True, "2026-11-03T21:21:50Z")
        self.assertEqual(r["result"], "contradicted")  # new to memory, not new on the board
        self.assertEqual(checks.check_new(True, None, False, "2026-11-20T10:00:00Z")["result"], "not_checkable")
        self.assertEqual(checks.check_new(True, last, False, "2026-11-20T10:00:00Z")["result"], "not_checkable")

    def test_employer_published_three_ats(self):
        self.assertEqual(checks.employer_published("greenhouse", {"first_published": "2026-11-03T16:21:50-05:00"}),
                         "2026-11-03T21:21:50Z")
        self.assertEqual(checks.employer_published("lever", {"createdAt": 1763366400000}), "2025-11-17T08:00:00Z")
        self.assertIsNone(checks.employer_published("ashby", {}))

    # C3
    def test_c3_location_vs_structured_fields(self):
        gh = {"location": {"name": "Boston, MA"}, "offices": [{"location": "Boston, MA"}]}
        # v2: Greenhouse has no workplace field; "onsite" in Boston cannot be checked against a structured field
        self.assertEqual(checks.check_location({"cities": ["Boston"], "workplace": "onsite"}, "greenhouse", gh)["result"],
                         "not_checkable")
        self.assertEqual(checks.check_location({"cities": ["Boston"], "workplace": "not_stated"}, "greenhouse", gh)["result"],
                         "verified")
        self.assertEqual(checks.check_location({"cities": ["Denver"], "workplace": "not_stated"}, "greenhouse", gh)["result"],
                         "contradicted")
        self.assertEqual(checks.check_location({"cities": [], "workplace": "remote"}, "greenhouse", gh)["result"],
                         "contradicted")  # 'remote' with no remote in the structured location
        lever = {"categories": {"location": "New York"}, "workplaceType": "hybrid"}
        self.assertEqual(checks.check_location({"cities": ["New York"], "workplace": "remote"}, "lever", lever)["result"],
                         "contradicted")
        self.assertEqual(checks.check_location({"cities": ["New York"], "workplace": "hybrid"}, "lever", lever)["result"],
                         "verified")

    # C4
    def test_c4_sponsorship_quote_must_be_in_source_on_topic_and_same_polarity(self):
        q = "we are unable to sponsor visas at this time"
        self.assertEqual(checks.check_sponsorship({"value": "does_not_sponsor", "quote": q}, TEXT)["result"], "verified")
        self.assertEqual(checks.check_sponsorship({"value": "sponsors", "quote": q}, TEXT)["result"], "contradicted")
        fake = checks.check_sponsorship({"value": "sponsors", "quote": "We sponsor H-1B visas."}, TEXT)
        self.assertEqual(fake["result"], "contradicted")
        self.assertIn("not in the posting", fake["why"])
        off = checks.check_sponsorship({"value": "does_not_sponsor", "quote": "We are hiring in Boston, MA."}, TEXT)
        self.assertEqual(off["result"], "contradicted")

    def test_c4_not_stated_is_checked_by_searching_the_whole_text(self):
        self.assertEqual(checks.check_sponsorship({"value": "not_stated", "quote": ""}, TEXT)["result"], "contradicted")
        self.assertEqual(checks.check_sponsorship({"value": "not_stated", "quote": ""}, "We build software.")["result"],
                         "verified")

    def test_c4_quote_matching_ignores_html_and_curly_quotes(self):
        html = "<p>We&rsquo;re unable to&nbsp;<strong>sponsor</strong> visas.</p>"
        self.assertEqual(checks.check_sponsorship({"value": "does_not_sponsor", "quote": "We're unable to sponsor visas."},
                                                  html)["result"], "verified")

    # C5
    def test_c5_pay_numbers_recomputed(self):
        self.assertEqual(checks.check_pay({"min": 120000, "max": 150000, "quote": "x"}, TEXT)["result"], "verified")
        self.assertEqual(checks.check_pay({"min": 120000, "max": 105000, "quote": "x"}, TEXT)["result"], "contradicted")
        self.assertEqual(checks.check_pay({"not_stated": True}, TEXT)["result"], "contradicted")
        self.assertEqual(checks.check_pay({"not_stated": True}, "No numbers here.")["result"], "verified")
        self.assertEqual(checks.check_pay({"min": 140000, "max": 160000, "quote": "x"}, "pay range $140K-$160K")["result"],
                         "verified")

    def test_c5_v3_amounts_with_decimals_and_currency_after(self):
        """Regression: Spotify ced2c220 (day 2, 2026-11-28); v2 said 'not in the source'."""
        t = "The United States base range for this position is 132,948.00\u2013189,927.00 USD, plus equity."
        self.assertEqual(checks.check_pay({"min": 132948, "max": 189927, "quote": "x"}, t)["result"], "verified")
        self.assertEqual(checks.check_pay({"min": 132948, "max": 198927, "quote": "x"}, t)["result"], "contradicted")
        self.assertEqual(checks.check_pay({"not_stated": True}, "We have 1,200 employees in 30 offices.")["result"],
                         "verified")  # a thousands number with no pay word is not pay

    def test_c5_structured_pay_from_lookup(self):
        job = {"pay_input_ranges": [{"min_cents": 11000000, "max_cents": 13000000}]}
        self.assertEqual(checks.check_pay({"min": 110000, "max": 130000, "quote": "x"}, "no pay in text", job)["result"],
                         "verified")

    # C6 — the planted error: "42 in the trace, 99 in the claim"
    def test_c6_planted_number_is_caught(self):
        trace = {"postings_collected": 42, "kept": 3}
        good = {"sentences": ["The run collected 42 postings and kept 3."],
                "numbers_used": [{"label": "postings_collected", "value": 42}, {"label": "kept", "value": 3}]}
        self.assertEqual(checks.check_report_numbers(good, trace)["result"], "verified")
        planted_prose = {"sentences": ["The run collected 99 postings and kept 3."],
                         "numbers_used": [{"label": "postings_collected", "value": 42}, {"label": "kept", "value": 3}]}
        r = checks.check_report_numbers(planted_prose, trace)
        self.assertEqual(r["result"], "contradicted")
        self.assertIn("99", r["why"])
        planted_decl = {"sentences": ["The run collected 99 postings and kept 3."],
                        "numbers_used": [{"label": "postings_collected", "value": 99}, {"label": "kept", "value": 3}]}
        r2 = checks.check_report_numbers(planted_decl, trace)
        self.assertEqual(r2["result"], "contradicted")
        self.assertIn("claim 99 but trace 42", r2["why"])

    def test_c6_unknown_label_and_comma_numbers(self):
        trace = {"postings_collected": 1142}
        self.assertEqual(checks.check_report_numbers({"sentences": ["We saw 1,142 postings."],
                                                      "numbers_used": [{"label": "postings_collected", "value": 1142}]},
                                                     trace)["result"], "verified")
        self.assertEqual(checks.check_report_numbers({"sentences": ["We saw 5 boards."],
                                                      "numbers_used": [{"label": "boards_seen", "value": 5}]},
                                                     trace)["result"], "contradicted")


class Day1RegressionTests(unittest.TestCase):
    """The three real postings (2026-11-17 seed) where checks v1 was wrong or the employer disagrees with itself.
    Found on day 1 (2026-11-28); see EVIDENCE.md §4 and PLAN.md §9."""

    @staticmethod
    def job(board, pid):
        import gzip
        import json
        import os
        from tests.helpers import SEED
        d = json.loads(gzip.open(os.path.join(SEED, board + ".json.gz")).read())
        return next(j for j in d["jobs"] if str(j["id"]) == pid)

    def test_toast_hybrid_from_boilerplate_is_contradicted_by_remote_us(self):
        from js3 import textutil as tu
        j = self.job("greenhouse-toast", "8334794")  # location "Remote US"
        claim = {"cities": [], "workplace": "hybrid",
                 "quote": "We embrace a hybrid work model that fosters in-person collaboration while valuing individual needs."}
        r = checks.check_location(claim, "greenhouse", j, tu.clean(j["content"]))
        self.assertEqual(r["result"], "contradicted")  # v1 said verified
        self.assertTrue(r["sources_disagree"])  # the quote IS in Toast's text (company boilerplate)

    def test_klaviyo_eeo_citizenship_is_not_a_sponsorship_statement(self):
        from js3 import textutil as tu
        j = self.job("greenhouse-klaviyo", "8041054003")
        r = checks.check_sponsorship({"value": "not_stated", "quote": ""}, tu.clean(j["content"]))
        self.assertEqual(r["result"], "verified")  # v1 said contradicted (hit: "citizenship" in the EEO sentence)

    def test_klaviyo_android_remote_title_vs_boston_field(self):
        from js3 import textutil as tu
        j = self.job("greenhouse-klaviyo", "7792539003")
        claim = {"cities": [], "workplace": "remote",
                 "quote": "This role is open to fully remote work from within The United States"}
        r = checks.check_location(claim, "greenhouse", j, tu.clean(j["content"]))
        self.assertEqual(r["result"], "contradicted")
        self.assertTrue(r["sources_disagree"])  # Klaviyo's text says remote; its location field says Boston


class HandCheckRegressionTests(unittest.TestCase):
    def test_c5_v5_range_merged_from_two_zones_is_contradicted(self):
        """Found by Omkar's blind hand check (cards 8 and 9, 2026-11-28): v4 verified $104k-$213k because both
        numbers appear, but they come from zone C and zone A. Real Toast text (seed, posting 8334794)."""
        import gzip
        import json
        import os
        from js3 import textutil as tu
        from tests.helpers import SEED
        j = next(x for x in json.loads(gzip.open(os.path.join(SEED, "greenhouse-toast.json.gz")).read())["jobs"]
                 if str(x["id"]) == "8334794")
        t = tu.clean(j["content"])
        self.assertEqual(checks.check_pay({"min": 104000, "max": 213000, "quote": "x"}, t)["result"], "contradicted")
        self.assertEqual(checks.check_pay({"min": 133000, "max": 213000, "quote": "x"}, t)["result"], "verified")
        self.assertEqual(checks.check_pay({"min": 104000, "max": 166000, "quote": "x"}, t)["result"], "verified")

    def test_c5_v5_ranges_in_every_real_format(self):
        for text, lo, hi in [("cash compensation range for this role is $174,000\u2014$245,000.", 174000, 245000),
                             ("base range for this position is $132,948 - $189,927 plus equity.", 132948, 189927),
                             ("$116,000 \u2014 $174,000 USD", 116000, 174000),
                             ("base range is 132,948.00\u2013189,927.00 USD, plus equity.", 132948, 189927),
                             ("pay range $140K-$160K", 140000, 160000)]:
            self.assertEqual(checks.check_pay({"min": lo, "max": hi, "quote": "x"}, text)["result"], "verified", text)


class Day2RegressionTests(unittest.TestCase):
    def test_toast_8164283_several_arrangements_is_not_checkable(self):
        """Checker error #4 (found by the TA-style review, 2026-11-28): the posting offers remote OR hybrid;
        v2/v3 called Claude's 'hybrid' contradicted."""
        import glob
        import gzip
        import json
        from js3 import textutil as tu
        import os
        here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        f = sorted(glob.glob(os.path.join(here, "runs", "*day2-live", "G", "raw", "greenhouse-toast.json.gz")))[-1]
        j = next(x for x in json.loads(gzip.open(f).read())["jobs"] if str(x["id"]) == "8164283")
        claim = {"cities": ["Boston", "New York"], "workplace": "hybrid",
                 "quote": "US (remote), Boston (hybrid), or New York (hybrid)"}
        r = checks.check_location(claim, "greenhouse", j, tu.clean(j["content"]))
        self.assertEqual(r["result"], "not_checkable")
        self.assertTrue(r["sources_disagree"])


if __name__ == "__main__":
    unittest.main()
