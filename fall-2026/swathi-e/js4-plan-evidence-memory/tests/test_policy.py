# Written by Claude Code (Opus 5.5) on 2026-11-27 from PLAN.md v2.1, EVIDENCE-MATRIX.md and PREDICTIONS.md, before implementation.
# Updated by Claude Code (Opus 5.5) on 2026-11-27 to match PLAN.md v2.2 (decisions 1-18), before implementation.
# Updated by Claude Code (Opus 5.5) on 2026-11-28 to match PLAN.md v2.3 (second-round decisions 1-10), before implementation.
"""Policy: PLAN.md section 4 (S0 -> S1 live), section 8 refusal paths, section 9 budget,
retries and timeout, section 13 hosts; PREDICTIONS.md P13."""

import hashlib
import json
import pathlib
import tempfile
import unittest

from _support import JS4_ROOT, block_network, unblock_network
from agent import policy

setUpModule = block_network
tearDownModule = unblock_network

BUDGET = {"boards-api.greenhouse.io": 8, "api.ashbyhq.com": 0, "total": 8}
TERMS = {
    "greenhouse": {"decision": "conditional go", "source": "Greenhouse Job Board API documentation",
                   "date": "2026-11-27", "note": "at most 8 read-only GET requests"},
    "ashby": {"decision": "no-go", "source": "Ashby posting API documentation",
              "date": "2026-11-27", "note": "no live requests in JS4"},
}
GH = "https://boards-api.greenhouse.io/v1/boards/example-board-a/jobs"
ASHBY = "https://api.ashbyhq.com/posting-api/job-board/example-board-c"


class Transport:
    def __init__(self, *responses):
        self.responses, self.calls = list(responses), []

    def __call__(self, url, timeout):
        self.calls.append((url, timeout))
        r = self.responses.pop(0)
        if isinstance(r, BaseException):
            raise r
        return r


class FakeClock:
    """Monotonic seconds that only move when a test advances them."""

    def __init__(self, start=1000.0):
        self.now = start

    def __call__(self):
        return self.now


def live(budget=BUDGET, terms=TERMS, clock=None):
    return policy.Policy("live", JS4_ROOT, dict(budget), terms, clock=clock)


class SetupGateTests(unittest.TestCase):
    def test_terms_record_requires_source_date_and_note(self):
        policy.check_terms_record(TERMS["greenhouse"])
        for field in ("source", "date", "note"):
            record = {k: v for k, v in TERMS["greenhouse"].items() if k != field}
            with self.assertRaises(policy.PolicyError, msg=field):
                policy.check_terms_record(record)

    def test_budget_file_loaded_with_sha256(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "budget.json"
            path.write_text(json.dumps(BUDGET), encoding="utf-8")
            budget, digest = policy.load_budget(path)
            self.assertEqual(budget, BUDGET)
            self.assertEqual(digest, hashlib.sha256(path.read_bytes()).hexdigest())

    def test_live_without_terms_record_is_refused(self):
        p = live(terms={"ashby": TERMS["ashby"]})
        transport = Transport((200, {}))
        with self.assertRaises(policy.PolicyError):
            p.fetch(GH, transport)
        self.assertEqual(transport.calls, [])


class RequestRefusalTests(unittest.TestCase):
    def assert_refused(self, p, url, method="GET"):
        before = p.requests_made()
        with self.assertRaises(policy.PolicyError):
            p.authorize_request(url, method)
        self.assertEqual(p.requests_made(), before)

    def test_ashby_live_is_refused(self):
        self.assert_refused(live(), ASHBY)

    def test_ashby_live_refused_even_with_go_record_and_budget(self):
        terms = {**TERMS, "ashby": {**TERMS["ashby"], "decision": "go"}}
        budget = {**BUDGET, "api.ashbyhq.com": 2, "total": 10}
        self.assert_refused(live(budget, terms), ASHBY)

    def test_unlisted_and_lookalike_hosts_are_refused(self):
        p = live()
        for url in ("https://example.com/jobs",
                    "https://boards-api.greenhouse.io.example.com/v1/boards/x/jobs",
                    "https://api.greenhouse.io/v1/boards/x/jobs"):
            self.assert_refused(p, url)

    def test_non_https_and_non_get_are_refused(self):
        p = live()
        self.assert_refused(p, GH.replace("https://", "http://"))
        self.assert_refused(p, GH, method="POST")

    def test_questions_and_pay_transparency_parameters_are_refused(self):
        p = live()
        self.assert_refused(p, GH + "/5000001?questions=true")
        self.assert_refused(p, GH + "/5000001?pay_transparency=true")

    def test_questions_and_pay_transparency_refused_whatever_the_value(self):
        # PLAN.md v2.2 decision 11: refused whenever present.
        p = live()
        for query in ("questions=false", "pay_transparency=false", "questions=", "pay_transparency",
                      "content=true&questions=false", "pay_transparency=0&content=true"):
            self.assert_refused(p, GH + "/5000001?" + query)

    def test_replay_mode_makes_no_requests(self):
        p = policy.Policy("replay", JS4_ROOT, dict(BUDGET), TERMS)
        with self.assertRaises(policy.PolicyError):
            p.authorize_request(GH)

    def test_ninth_greenhouse_request_is_refused_before_sending(self):
        p = live()
        transport = Transport(*[(200, {"jobs": []})] * 9)
        for _ in range(8):
            p.fetch(GH, transport)
        with self.assertRaises(policy.BudgetExceeded):
            p.fetch(GH, transport)
        self.assertEqual(len(transport.calls), 8)
        self.assertEqual(p.requests_made()["total"], 8)
        self.assertEqual(p.requests_made().get("api.ashbyhq.com", 0), 0)


class RetryTests(unittest.TestCase):
    def test_transient_5xx_retried_once_and_counted(self):
        p = live()
        transport = Transport((503, None), (200, {"jobs": []}))
        self.assertEqual(p.fetch(GH, transport), (200, {"jobs": []}))
        self.assertEqual(len(transport.calls), 2)
        self.assertEqual(p.requests_made()["total"], 2)

    def test_timeout_retried_once(self):
        p = live()
        transport = Transport(TimeoutError(), (200, {"jobs": []}))
        self.assertEqual(p.fetch(GH, transport)[0], 200)
        self.assertEqual(len(transport.calls), 2)

    def test_second_transient_failure_is_not_retried_again(self):
        p = live()
        transport = Transport((503, None), (502, None), (200, {}))
        self.assertEqual(p.fetch(GH, transport)[0], 502)
        self.assertEqual(len(transport.calls), 2)

    def test_4xx_is_never_retried(self):
        p = live()
        transport = Transport((404, None), (200, {}))
        self.assertEqual(p.fetch(GH + "/5000001", transport)[0], 404)
        self.assertEqual(len(transport.calls), 1)

    def test_transient_error_on_last_budgeted_request_is_not_retried(self):
        # PLAN.md v2.2 decision 10: the retry is refused, noted, and the original failure stands.
        p = live()
        transport = Transport(*[(200, {"jobs": []})] * 7, (503, None), (200, {"jobs": []}))
        for _ in range(7):
            p.fetch(GH, transport)
        self.assertEqual(p.fetch(GH, transport), (503, None))
        self.assertEqual(len(transport.calls), 8)
        self.assertEqual(p.requests_made()["total"], 8)
        self.assertEqual(p.retry_notes(), [{"url": GH, "note": "not retried (budget)", "original_status": 503}])

    def test_timeout_on_last_budgeted_request_is_returned_not_raised(self):
        # PLAN.md v2.3 second-round decision 7: returned as a failure result, like a 5xx.
        p = live()
        transport = Transport(*[(200, {"jobs": []})] * 7, TimeoutError(), (200, {"jobs": []}))
        for _ in range(7):
            p.fetch(GH, transport)
        self.assertEqual(p.fetch(GH, transport), (None, None))
        self.assertEqual(len(transport.calls), 8)
        self.assertEqual(p.requests_made()["total"], 8)
        self.assertEqual(p.retry_notes(),
                         [{"url": GH, "note": "not retried (budget)", "original_status": "TimeoutError"}])

    def test_timeout_is_fifteen_seconds(self):
        p = live()
        transport = Transport((200, {}))
        p.fetch(GH, transport)
        self.assertEqual(transport.calls, [(GH, 15)])


class PriorityTests(unittest.TestCase):
    """PLAN.md v2.2 decision 17 (section 9): listings, then controls, then lookups.

    PLAN.md v2.3 second-round decision 8: a skipped control is "not run (budget)" and that
    board's lookups are "not run (control not run)"."""

    REQUESTS = [{"kind": "lookup", "url": "K1", "board": "a"}, {"kind": "control", "url": "C1", "board": "a"},
                {"kind": "listing", "url": "L1", "board": "a"}, {"kind": "lookup", "url": "K2", "board": "b"},
                {"kind": "control", "url": "C2", "board": "b"}, {"kind": "listing", "url": "L2", "board": "b"}]

    def urls(self, requests):
        return [r["url"] for r in requests]

    def results(self, skipped):
        return {r["url"]: r["result"] for r in skipped}

    def test_full_budget_runs_everything_in_priority_order(self):
        to_run, skipped = policy.prioritize(self.REQUESTS, 8)
        self.assertEqual(self.urls(to_run), ["L1", "L2", "C1", "C2", "K1", "K2"])
        self.assertEqual(skipped, [])

    def test_short_budget_drops_lookups_first(self):
        to_run, skipped = policy.prioritize(self.REQUESTS, 5)
        self.assertEqual(self.urls(to_run), ["L1", "L2", "C1", "C2", "K1"])
        self.assertEqual(self.urls(skipped), ["K2"])
        self.assertEqual(self.results(skipped), {"K2": "not run (budget)"})

    def test_shorter_budget_drops_controls_before_listings(self):
        to_run, skipped = policy.prioritize(self.REQUESTS, 3)
        self.assertEqual(self.urls(to_run), ["L1", "L2", "C1"])
        self.assertEqual(self.urls(skipped), ["C2", "K1", "K2"])
        self.assertEqual(self.results(skipped), {"C2": "not run (budget)", "K1": "not run (budget)",
                                                 "K2": "not run (control not run)"})

    def test_zero_budget_runs_nothing(self):
        to_run, skipped = policy.prioritize(self.REQUESTS, 0)
        self.assertEqual(to_run, [])
        self.assertEqual(len(skipped), 6)
        self.assertEqual(self.results(skipped), {"L1": "not run (budget)", "L2": "not run (budget)",
                                                 "C1": "not run (budget)", "C2": "not run (budget)",
                                                 "K1": "not run (control not run)",
                                                 "K2": "not run (control not run)"})


class RetrySlotTests(unittest.TestCase):
    """PLAN.md v2.3 second-round decision 8: a retry takes the lowest-priority unused slot,
    a lookup first, then a control."""

    PLAN = [{"kind": "listing", "url": "L1", "board": "a"}, {"kind": "listing", "url": "L2", "board": "b"},
            {"kind": "control", "url": "C1", "board": "a"}, {"kind": "control", "url": "C2", "board": "b"},
            {"kind": "lookup", "url": "Ka1", "board": "a"}, {"kind": "lookup", "url": "Ka2", "board": "a"},
            {"kind": "lookup", "url": "Kb1", "board": "b"}, {"kind": "lookup", "url": "Kb2", "board": "b"}]

    def test_listing_retry_takes_the_last_lookup_slot(self):
        p = live()
        transport = Transport((503, None), (200, {"jobs": []}))
        p.fetch(GH, transport)  # L1 and its retry use 2 of 8
        remaining = BUDGET["total"] - p.requests_made()["total"]
        to_run, skipped = policy.prioritize(self.PLAN[1:], remaining)
        self.assertEqual([r["url"] for r in to_run], ["L2", "C1", "C2", "Ka1", "Ka2", "Kb1"])
        self.assertEqual({r["url"]: r["result"] for r in skipped}, {"Kb2": "not run (budget)"})

    def test_retries_beyond_lookups_take_a_control_slot(self):
        # Listings sent and retries already used 7 of 8 slots: one is left for controls and lookups.
        to_run, skipped = policy.prioritize(self.PLAN[2:], 1)
        self.assertEqual([r["url"] for r in to_run], ["C1"])
        self.assertEqual({r["url"]: r["result"] for r in skipped},
                         {"C2": "not run (budget)", "Ka1": "not run (budget)", "Ka2": "not run (budget)",
                          "Kb1": "not run (control not run)", "Kb2": "not run (control not run)"})


class RunLimitTests(unittest.TestCase):
    """PLAN.md v2.2 decision 17 (section 9): overall live run of 120 seconds, fake clock.

    PLAN.md v2.3 second-round decision 6: allowed while elapsed <= 120.0 s; each request's
    timeout is min(15, time remaining)."""

    def test_request_within_limit_is_sent(self):
        clock = FakeClock()
        p = live(clock=clock)
        clock.now += 119
        transport = Transport((200, {"jobs": []}))
        self.assertEqual(p.fetch(GH, transport)[0], 200)

    def test_request_after_limit_is_refused_before_sending(self):
        clock = FakeClock()
        p = live(clock=clock)
        transport = Transport((200, {"jobs": []}), (200, {"jobs": []}))
        p.fetch(GH, transport)
        clock.now += 121
        with self.assertRaises(policy.RunTimeExceeded):
            p.fetch(GH, transport)
        self.assertEqual(len(transport.calls), 1)
        self.assertEqual(p.requests_made()["total"], 1)


    def test_request_at_exactly_120_seconds_is_sent(self):
        clock = FakeClock()
        p = live(clock=clock)
        clock.now += 120.0
        transport = Transport((200, {"jobs": []}))
        self.assertEqual(p.fetch(GH, transport)[0], 200)
        self.assertEqual(len(transport.calls), 1)

    def test_request_just_above_120_seconds_is_refused(self):
        clock = FakeClock()
        p = live(clock=clock)
        clock.now += 120.001
        transport = Transport((200, {"jobs": []}))
        with self.assertRaises(policy.RunTimeExceeded):
            p.fetch(GH, transport)
        self.assertEqual(transport.calls, [])
        self.assertEqual(p.requests_made()["total"], 0)

    def test_timeout_is_smaller_of_fifteen_and_time_remaining(self):
        for elapsed, expected in ((0, 15), (105, 15), (110, 10), (119.5, 0.5)):
            clock = FakeClock()
            p = live(clock=clock)
            clock.now += elapsed
            transport = Transport((200, {"jobs": []}))
            p.fetch(GH, transport)
            self.assertEqual(transport.calls, [(GH, expected)], elapsed)


class WriteLocationTests(unittest.TestCase):
    def test_writes_allowed_only_under_state_notes_evidence(self):
        p = live()
        for rel in ("state/memory.json", "notes/notes.jsonl", "evidence/test-runs/run.txt"):
            p.check_write(JS4_ROOT / rel)
        for target in (JS4_ROOT / "agent" / "x.py", JS4_ROOT / "state" / ".." / "agent" / "x.py",
                       JS4_ROOT / "stateX" / "x.json", JS4_ROOT.parent / "js3-filter-tool-score" / "x.json",
                       pathlib.Path(tempfile.gettempdir()) / "x.json"):
            with self.assertRaises(policy.PolicyError, msg=str(target)):
                p.check_write(target)


if __name__ == "__main__":
    unittest.main()
