"""The evidence matrix checks, the diff's refusal path, and Siddi's liveness rule. Synthetic inputs only."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from js4 import checks, liveness, memory  # noqa: E402


def posting(text="We use Python and SQL.", loc="Seattle, WA", remote=None, wt=None, board="stripe", pid="1"):
    return {"board": board, "system": "greenhouse", "id": pid, "title": "Data Engineer",
            "location": {"name": loc, "country": None, "remote": remote, "workplace_type": wt, "other": []},
            "text_format": "plain", "text": text, "text_missing": None}


class Planted(unittest.TestCase):
    def test_summary_number_that_differs_from_the_recount_fails(self):
        rec = {"new_postings": 42, "not_listed": 7}
        ok = checks.check_summary({"new_postings": 42, "not_listed": 7}, rec)
        bad = checks.check_summary({"new_postings": 99, "not_listed": 7}, rec)
        self.assertTrue(all(c["result"] == "pass" for c in ok))
        self.assertEqual([c["claim"] for c in bad if c["result"] == "FAIL"], ["summary.new_postings"])


class QuoteChecks(unittest.TestCase):
    def test_invented_sponsorship_quote_fails(self):
        p = posting("Applicants must be authorized to work in the US. We do not sponsor visas.")
        good = checks.check_sponsorship({"value": "does not offer", "quote": "We do not sponsor visas."}, p)
        made_up = checks.check_sponsorship({"value": "offers", "quote": "We sponsor H-1B visas."}, p)
        self.assertEqual(good["result"], "pass")
        self.assertEqual(made_up["result"], "FAIL")

    def test_not_stated_sponsorship_fails_when_the_text_mentions_it(self):
        p = posting("Applicants must be authorized to work in the United States.")
        self.assertEqual(checks.check_sponsorship({"value": "not stated", "quote": ""}, p)["result"], "FAIL")

    def test_pay_numbers_must_be_in_the_quote(self):
        p = posting("The base salary range for this role is $120,000 - $150,000 per year.")
        q = "The base salary range for this role is $120,000 - $150,000 per year."
        self.assertEqual(checks.check_pay({"min": 120000, "max": 150000, "quote": q}, p)["result"], "pass")
        self.assertEqual(checks.check_pay({"min": 120000, "max": 190000, "quote": q}, p)["result"], "FAIL")

    def test_location_is_checked_against_the_structured_field(self):
        p = posting(loc="Seattle, WA")
        self.assertEqual(checks.check_location({"value": "Seattle", "quote": ""}, p)["result"], "pass")
        self.assertEqual(checks.check_location({"value": "Toronto", "quote": ""}, p)["result"], "FAIL")
        self.assertEqual(checks.check_remote({"value": "remote", "quote": ""}, p)["result"], "FAIL")


class LivenessRule(unittest.TestCase):
    def test_list_and_lookup_must_agree(self):
        self.assertEqual(liveness.verdict(True, "found")[0], "live")
        self.assertEqual(liveness.verdict(False, "not_found")[0], "gone")
        self.assertEqual(liveness.verdict(False, "found")[0], "conflicting")        # the Canva case
        self.assertEqual(liveness.verdict(True, "not_found")[0], "conflicting")
        self.assertEqual(liveness.verdict(True, None)[0], "unknown")                # Ashby: no lookup
        self.assertEqual(liveness.verdict(False, "error")[0], "unknown")            # v2: never 'gone'
        self.assertEqual(liveness.verdict(None, "not_found")[0], "unknown")         # incomplete list
        self.assertEqual(liveness.verdict(False, "found_inactive")[0], "gone")      # v3: Siddi, 2026-12-06
        self.assertEqual(liveness.verdict(True, "found_inactive")[0], "conflicting")  # a listing alone is not enough


class DiffRefusal(unittest.TestCase):
    def test_failed_board_is_not_diffed_and_nothing_is_called_gone(self):
        mem = {"postings": {"stripe:1": {"board": "stripe", "status": "listed"},
                            "notion:a": {"board": "notion", "status": "listed"}}}
        summary = {"run_id": "t", "boards": [{"board": "stripe", "status": "failed", "reason": "timeout"},
                                             {"board": "notion", "status": "ok"}]}
        d = memory.diff(mem, 1, summary, [posting(board="notion", pid="a"), posting(board="notion", pid="b")])
        self.assertEqual(d["boards"]["stripe"]["status"], "not_diffed")
        self.assertEqual(d["boards"]["stripe"]["remembered_undecided"], ["stripe:1"])
        self.assertEqual(d["boards"]["notion"]["new"], ["notion:b"])
        self.assertEqual(d["boards"]["notion"]["not_listed"], [])


if __name__ == "__main__":
    unittest.main()
