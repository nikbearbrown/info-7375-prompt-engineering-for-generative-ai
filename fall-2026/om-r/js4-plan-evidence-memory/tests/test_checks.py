"""Tool Evidence Matrix checks (EVIDENCE.md). Offline; every posting here is a
CONSTRUCTED fixture unless a test says otherwise."""
import unittest

from js4 import checks


def gh(id_, content, title="AI Engineer", location="Remote, United States", board="gitlab"):
    return {"board": board, "id": id_, "title": title, "content": content, "url": None,
            "meta": {"location": location, "workplace": None}}


class Live(unittest.TestCase):
    """Check 1: memory's 'live' facts vs a LATER fetch (PLAN.md R1)."""

    def test_present_live_absent_gone_failed_board_cannot_verify(self):
        remembered = [("gitlab", 1), ("gitlab", 2), ("palantir", "x")]
        fetch = {"gitlab": {"status": "ok", "ids": {1}}, "palantir": {"status": "failed", "error": "HTTPError 503"}}
        rows = {(r["board"], r["id"]): r for r in checks.check_live(remembered, fetch, run="R")}
        self.assertEqual(rows[("gitlab", 1)]["result"], "live")
        self.assertEqual(rows[("gitlab", 2)]["result"], "gone")
        self.assertEqual(rows[("palantir", "x")]["result"], "cannot_verify")
        self.assertIn("503", rows[("palantir", "x")]["detail"])

    def test_board_missing_from_fetch_is_cannot_verify_not_gone(self):
        rows = checks.check_live([("stripe", 9)], {}, run="R")
        self.assertEqual(rows[0]["result"], "cannot_verify")

    def test_cannot_verify_is_never_live(self):
        for st in ("failed", "interrupted", "refused"):
            r = checks.check_live([("gitlab", 1)], {"gitlab": {"status": st, "ids": {1}}}, run="R")[0]
            self.assertEqual(r["result"], "cannot_verify", st)


class New(unittest.TestCase):
    """Check 2: JS2's repeat rule against memory v's seen ids, not JS2's own state."""

    def test_baseline_when_no_memory(self):
        r = checks.check_new("gitlab", 5, claimed_new=False, memory_seen=None)
        self.assertEqual(r["result"], "baseline")

    def test_agrees_and_disagrees(self):
        self.assertEqual(checks.check_new("gitlab", 5, True, {5})["result"], "contradicted")
        self.assertEqual(checks.check_new("gitlab", 5, False, set())["result"], "contradicted")
        self.assertEqual(checks.check_new("gitlab", 5, True, set())["result"], "supported")
        self.assertEqual(checks.check_new("gitlab", 5, False, {5})["result"], "supported")

    def test_identity_is_board_and_id_with_int_str_distinct(self):
        # JS2 identity: (board, id) exactly as the ATS returned it.
        self.assertEqual(checks.check_new("gitlab", 5, True, {"5"})["result"], "supported")


class Location(unittest.TestCase):
    def test_exact_substring_supported_otherwise_insufficient(self):
        p = gh(1, "<p>This role is Remote, United States based.</p>")
        self.assertEqual(checks.check_location(p, "Remote, United States")["result"], "supported")
        p2 = gh(2, "<p>Work from our Dublin office.</p>")
        r = checks.check_location(p2, "Remote, United States")
        self.assertEqual(r["result"], "insufficient")
        self.assertIsNone(r["quote_found"])

    def test_case_and_paraphrase_do_not_count(self):
        p = gh(1, "<p>remote, united states</p>")
        self.assertEqual(checks.check_location(p, "Remote, United States")["result"], "insufficient")

    def test_blank_claim_is_insufficient(self):
        self.assertEqual(checks.check_location(gh(1, "<p>x</p>"), "  ")["result"], "insufficient")


class WorkAuth(unittest.TestCase):
    def test_finds_authorization_sentences_as_exact_substrings(self):
        p = gh(1, "<p>Great team. We are unable to sponsor visas for this role. Apply now.</p>")
        r = checks.locate_work_authorization(p)
        self.assertEqual(r["result"], "mentioned")
        self.assertIn("We are unable to sponsor visas for this role.", [h["sentence"] for h in r["hits"]])
        self.assertTrue(r["interpretation"].startswith("blocked-on-key"))

    def test_business_sponsor_words_are_not_authorization(self):
        # Real false-positive shapes seen in run 20261130T091131Z (gitlab, stripe).
        p = gh(1, "<p>Share insights with customer sponsors and executives. Build executive sponsorship.</p>")
        self.assertEqual(checks.locate_work_authorization(p)["result"], "not_mentioned")

    def test_absence_claim(self):
        silent = gh(1, "<p>Python and RAG.</p>")
        loud = gh(2, "<p>Candidates must have the right to work in Singapore.</p>")
        self.assertEqual(checks.check_absence_claim(silent)["result"], "consistent")
        r = checks.check_absence_claim(loud)
        self.assertEqual(r["result"], "contradicted")
        self.assertIn("right to work in Singapore", r["hits"][0]["sentence"])


class Pay(unittest.TestCase):
    POSTING = gh(7, "<p>United States Salary Range $42,000 — $60,000 USD</p>")

    def test_matching_summary_supported(self):
        r = checks.check_pay(self.POSTING, "Pays $42,000 to $60,000.")
        self.assertEqual(r["result"], "supported")

    def test_planted_wrong_number_is_mismatch(self):
        r = checks.check_pay(self.POSTING, "Pays $99,000 to $60,000.")
        self.assertEqual(r["result"], "mismatch")
        self.assertEqual(r["unmatched_claim_values"], [99000])
        self.assertEqual(r["posting_values"], [42000, 60000])

    def test_off_by_one_digit_is_mismatch(self):
        self.assertEqual(checks.check_pay(self.POSTING, "$42,001")["result"], "mismatch")

    def test_k_form_is_compared_by_value(self):
        self.assertEqual(checks.check_pay(self.POSTING, "$42K-$60K")["result"], "supported")

    def test_no_number_in_posting_is_insufficient_not_supported(self):
        r = checks.check_pay(gh(8, "<p>Competitive pay.</p>"), "Pays $50,000")
        self.assertEqual(r["result"], "insufficient")

    def test_summary_with_no_number_is_no_claim(self):
        self.assertEqual(checks.check_pay(self.POSTING, "Competitive.")["result"], "no_pay_claim")

    def test_non_money_numbers_like_years_are_ignored(self):
        p = gh(9, "<p>Founded 2011. 5+ years. Salary $150,000</p>")
        self.assertEqual(checks.posting_pay_values(p), [150000])

    def test_lever_extra_is_read(self):
        p = {"board": "palantir", "id": "u", "title": "SWE", "content": "Build things.",
             "lever_extra": "<li>x</li>Salary range $135,000 - $200,000/year.", "meta": {}}
        self.assertEqual(checks.check_pay(p, "$135,000 - $200,000")["result"], "supported")
