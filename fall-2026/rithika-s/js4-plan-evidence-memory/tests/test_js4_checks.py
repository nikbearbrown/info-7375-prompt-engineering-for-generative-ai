"""js4.checks: C1-C7, offline. C1 uses fake fetchers only."""

import json
import tempfile
import unittest
import urllib.error
from pathlib import Path

from agent.policy import PolicyRefusal
from js4.checks import (FAIL, NOT_CHECKED, PASS, numbers_in, run_checks,
                        write_evidence)
from js4.notes import make_entry
from tests.js4_fixtures import budget, job, postings_by_id, raw_bytes, trace

BODY = ("<p>Pay: $180,000 &mdash; $250,000 USD.</p>"
        "<p>We do not offer visa sponsorship for this role.</p>"
        "<p>R&amp;D team &amp; friends</p>")
URL = "https://boards-api.greenhouse.io/v1/boards/scaleai/jobs?content=true"


def claim(pid, type, value, text="t"):
    return {"posting_id": pid, "type": type, "value": value, "text": text}


class CheckCase(unittest.TestCase):

    def setUp(self):
        self.jobs = [job(1, body=BODY, location="New York, NY"), job(2)]
        self.ps = postings_by_id(self.jobs)
        self.memory = {"2": {"status": "listed"}}
        self.counts = {"new": 42, "still_listed": 1, "reappeared": 0,
                       "gone": 0}
        self.fetches = []

    def fetcher(self, ids):
        def fetch(url):
            self.fetches.append(url)
            return raw_bytes([job(i) for i in ids])
        return fetch

    def check(self, claims, mode="live", fetcher=None, b_entries=(),
              **budget_overrides):
        self.budget = budget(**budget_overrides)
        self.trace = trace()
        return run_checks(claims, run_id="R1", mode=mode, postings=self.ps,
                          memory_postings=self.memory, counts=self.counts,
                          b_entries=list(b_entries), budget=self.budget,
                          trace=self.trace, board_url=URL,
                          fetcher=fetcher or self.fetcher([1]))

    def results(self, evidence):
        return [c["result"] for c in evidence["claims"]]


class C1LiveTests(CheckCase):

    def test_present_passes_absent_fails_one_request(self):
        ev = self.check([claim(1, "live", True), claim(2, "live", True)])
        self.assertEqual(self.results(ev), [PASS, FAIL])
        self.assertEqual(len(self.fetches), 1)
        self.assertEqual(self.budget.used["requests"], 1)

    def test_seeded_is_not_checked_and_makes_no_request(self):
        ev = self.check([claim(1, "live", True)], mode="seeded")
        self.assertEqual(self.results(ev), [NOT_CHECKED])
        self.assertEqual((self.fetches, self.budget.used["requests"]), ([], 0))

    def test_network_errors_are_not_checked(self):
        errors = [urllib.error.HTTPError(URL, 429, "Too Many", {}, None),
                  urllib.error.URLError("timeout"), TimeoutError("t"),
                  OSError("HTTP 500")]
        for err in errors:
            def fetch(url, err=err):
                raise err
            with self.subTest(err=err):
                ev = self.check([claim(1, "live", True)], fetcher=fetch)
                self.assertEqual(self.results(ev), [NOT_CHECKED])
                self.assertEqual(self.budget.used["requests"], 1)

    def test_malformed_response_is_not_checked(self):
        ev = self.check([claim(1, "live", True)],
                        fetcher=lambda url: b"<html>")
        self.assertEqual(self.results(ev), [NOT_CHECKED])

    def test_exhausted_request_budget_is_not_checked(self):
        ev = self.check([claim(1, "live", True)], max_requests=0)
        self.assertEqual(self.results(ev), [NOT_CHECKED])
        self.assertEqual(self.fetches, [])

    def test_off_allowlist_url_is_refused_by_policy(self):
        self.budget = budget()
        ev = run_checks([claim(1, "live", True)], run_id="R1", mode="live",
                        postings=self.ps, memory_postings={}, counts={},
                        b_entries=[], budget=self.budget, trace=trace(),
                        board_url="https://evil.example/jobs",
                        fetcher=self.fetcher([1]))
        self.assertEqual(self.results(ev), [NOT_CHECKED])
        self.assertIn("policy refusal", ev["claims"][0]["detail"])
        self.assertEqual(self.fetches, [])


class C2toC6Tests(CheckCase):

    def test_c2_new(self):
        ev = self.check([claim(1, "new", True), claim(2, "new", True),
                         claim(2, "new", False)])
        self.assertEqual(self.results(ev), [PASS, FAIL, PASS])

    def test_c3_location_exact(self):
        ev = self.check([claim(1, "location", "New York, NY"),
                         claim(1, "location", "new york, ny"),
                         claim(1, "location", "New York")])
        self.assertEqual(self.results(ev), [PASS, FAIL, FAIL])

    def test_c4_sponsorship_exact_substring_of_unescaped(self):
        ev = self.check([
            claim(1, "sponsorship", "We do not offer visa sponsorship"),
            claim(1, "sponsorship", "We offer visa sponsorship"),
            claim(1, "sponsorship", "R&amp;D team"),        # as unescaped once
            claim(1, "sponsorship", "R&D team"),            # tidied: fails
            claim(1, "sponsorship", "   "),
        ])
        self.assertEqual(self.results(ev), [PASS, FAIL, PASS, FAIL, FAIL])

    def test_second_unescape_is_noted_but_still_fails(self):
        entries = [make_entry("R1", "B", 1, status="judged", verdict="fit",
                              quoted_evidence=["R&D team & friends",
                                               "We offer visa sponsorship"])]
        ev = self.check([claim(1, "sponsorship", "R&D team"),
                         claim(1, "sponsorship", "invented text")],
                        b_entries=entries)
        self.assertEqual(self.results(ev), [FAIL, FAIL])
        self.assertIn("would match after second unescape",
                      ev["claims"][0]["detail"])
        self.assertNotIn("second unescape", ev["claims"][1]["detail"])
        quotes = ev["worker_b_quotes"]
        self.assertEqual([q["result"] for q in quotes], [FAIL, FAIL])
        self.assertIn("would match after second unescape", quotes[0]["detail"])
        self.assertNotIn("second unescape", quotes[1]["detail"])

    def test_c5_pay_numbers(self):
        ev = self.check([
            claim(1, "pay", "$180,000 - $250,000", "Pays $180,000-$250,000."),
            claim(1, "pay", "$180,000 - $260,000"),
            claim(1, "pay", "competitive"),
            claim(1, "pay", "$180000", "Posting 1 pays $180000"),
        ])
        self.assertEqual(self.results(ev), [PASS, FAIL, FAIL, PASS])

    def test_c6_count_planted_99_vs_42(self):
        ev = self.check([
            claim(None, "count", {"of": "new", "n": 42}),
            claim(None, "count", {"of": "new", "n": 99}),
            claim(None, "count", {"of": "invented", "n": 1}),
        ])
        self.assertEqual(self.results(ev), [PASS, FAIL, FAIL])
        self.assertIn("claim says 99, trace new = 42",
                      ev["claims"][1]["detail"])

    def test_unknown_posting_fails(self):
        ev = self.check([claim(77, "location", "x"), claim(77, "live", True)])
        self.assertEqual(self.results(ev), [FAIL, FAIL])
        self.assertEqual(self.fetches, [])

    def test_one_result_per_claim_and_totals(self):
        claims = [claim(1, "new", True), claim(2, "new", True),
                  claim(1, "live", True)]
        ev = self.check(claims, mode="seeded")
        self.assertEqual(len(ev["claims"]), 3)
        self.assertEqual(ev["totals"], {PASS: 1, FAIL: 1, NOT_CHECKED: 1})

    def test_numbers_in(self):
        self.assertEqual(numbers_in("$180,000, then 2.5 and 7,"),
                         {"180000", "2.5", "7"})


class C7Tests(CheckCase):

    def test_b_quotes(self):
        entries = [
            make_entry("R1", "B", 1, status="judged", verdict="fit",
                       quoted_evidence=["visa sponsorship", "made up"]),
            make_entry("R1", "B", 2, status="judged", verdict="fit",
                       quoted_evidence=["We train LLM models."]),
            make_entry("R1", "B", 77, status="judged", verdict="fit",
                       quoted_evidence=["anything"]),
            make_entry("R1", "B", 1, status="rejected", verdict=None,
                       quoted_evidence=[]),
        ]
        ev = self.check([], b_entries=entries)
        self.assertEqual([q["result"] for q in ev["worker_b_quotes"]],
                         [PASS, FAIL, PASS, FAIL])
        self.assertEqual([(e["posting_id"], e["result"])
                          for e in ev["worker_b_entries"]],
                         [(1, FAIL), (2, PASS), (77, FAIL)])


class WriteEvidenceTests(unittest.TestCase):

    def test_written_once_inside_out(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = write_evidence({"run_id": "R1"}, "out/runs/R1", root)
            self.assertEqual(json.loads(path.read_text())["run_id"], "R1")
            with self.assertRaises(PolicyRefusal):
                write_evidence({"run_id": "R1"}, "out/runs/R1", root)
            with self.assertRaises(PolicyRefusal):
                write_evidence({}, "evidence", root)


if __name__ == "__main__":
    unittest.main()
