"""JS4: network actions with JS2's retry rule, request counting and the deadline rule (PLAN.md sections 5 and 10),
the Day-2 collector (S2) and the liveness URL template. Written before jsagent/collect.py."""
import json
import tempfile
import unittest
from pathlib import Path

from jsagent import collect, providers, snapshot
from jsagent.net import Response

GH_BODY = json.dumps({"jobs": [{"id": 1, "title": "Data Engineer", "location": {"name": "Boston, MA"}, "content": "x",
                                "absolute_url": "u", "updated_at": "t", "first_published": "2026-12-01T00:00:00-05:00"}]}).encode()
LEVER_EMPTY = b"[]"
TIMEOUT = Response(None, None, error="timeout", kind="timeout")


class FakeClock:
    def __init__(self):
        self.t = 0.0
        self.slept = []

    def __call__(self):
        return self.t

    def sleep(self, s):
        self.slept.append(s)
        self.t += s


class Fetcher:
    """Answers each URL from a scripted list; every attempt advances the clock by `cost` seconds."""

    def __init__(self, script, clock, cost=1.0):
        self.script, self.clock, self.cost, self.calls = {u: list(r) for u, r in script.items()}, clock, cost, []

    def get(self, url, timeout):
        self.calls.append(url)
        self.clock.t += self.cost
        return self.script[url].pop(0)


def action(responses, max_requests=30, cost=1.0, max_seconds=420):
    clock = FakeClock()
    f = Fetcher({"u": responses}, clock, cost)
    counter = collect.Counter(max_requests)
    r = collect.get_with_retries(f, "u", 15, clock.sleep, counter)
    return r, counter, clock, f


class TestRetryRule(unittest.TestCase):
    def test_404_is_not_retried(self):
        r, c, clock, f = action([Response(404, b"{}")])
        self.assertEqual((r.response.status, c.used, clock.slept), (404, 1, []))

    def test_timeout_retried_twice_waiting_2_then_4(self):
        r, c, clock, _ = action([TIMEOUT, TIMEOUT, Response(200, b"[]")])
        self.assertEqual((r.response.status, c.used, clock.slept), (200, 3, [2, 4]))
        self.assertEqual([a["outcome"] for a in r.attempts], ["timeout", "timeout", "200"])

    def test_three_timeouts_give_up(self):
        r, c, _, _ = action([TIMEOUT, TIMEOUT, TIMEOUT])
        self.assertIsNone(r.response.status)
        self.assertEqual(c.used, 3)

    def test_500_retried_once(self):
        r, c, _, _ = action([Response(500, b""), Response(500, b"")])
        self.assertEqual((r.response.status, c.used), (500, 2))

    def test_429_retried_once_only_if_retry_after_is_short(self):
        r, c, clock, _ = action([Response(429, b"", retry_after=5), Response(200, b"[]")])
        self.assertEqual((r.response.status, clock.slept), (200, [5]))
        r, c, _, _ = action([Response(429, b"", retry_after=30)])
        self.assertEqual((r.response.status, c.used), (429, 1))

    def test_redirect_hops_count_against_the_budget(self):
        r, c, _, _ = action([Response(200, b"[]", hops=2)])
        self.assertEqual(c.used, 3)

    def test_budget_stops_retries(self):
        r, c, _, _ = action([TIMEOUT, TIMEOUT, TIMEOUT], max_requests=2)
        self.assertTrue(r.budget_exhausted)
        self.assertEqual(c.used, 2)


class TestDeadline(unittest.TestCase):
    def test_action_starts_only_if_worst_case_and_reserve_fit(self):
        clock = FakeClock()
        d = collect.Deadline(clock, max_seconds=420, worst_case_s=51, reserve_s=60)
        clock.t = 309
        self.assertTrue(d.can_start())          # 309 + 51 + 60 = 420
        clock.t = 310
        self.assertFalse(d.can_start())


BOARDS = [{"provider": "greenhouse", "board": "samsara"}, {"provider": "lever", "board": "kraken"},
          {"provider": "greenhouse", "board": "samsara-does-not-exist"}]


class TestCollector(unittest.TestCase):
    def run_collect(self, script, max_requests=30, cost=1.0, out=None):
        clock = FakeClock()
        f = Fetcher(script, clock, cost)
        tmp = tempfile.mkdtemp()
        out = out or Path(tmp) / "snapshot" / "2026-12-06"
        m = collect.collect(BOARDS, out, f, timeout=15, sleep=clock.sleep, max_requests=max_requests,
                            deadline=collect.Deadline(clock, 420, 51, 60))
        return m, out, f

    def urls(self):
        return [providers.snapshot_url(b["provider"], b["board"]) for b in BOARDS]

    def test_outcomes_hashes_and_snapshot_load(self):
        u = self.urls()
        m, out, _ = self.run_collect({u[0]: [Response(200, GH_BODY)], u[1]: [Response(200, LEVER_EMPTY)],
                                      u[2]: [Response(404, b'{"status":404}')]})
        outcomes = {r["board"]: r["outcome"] for r in m["boards"]}
        self.assertEqual(outcomes, {"samsara": "observed", "kraken": "0 postings, needs review",
                                    "samsara-does-not-exist": "not observed"})
        self.assertEqual(m["requests"], 3)
        postings, _ = snapshot.load(out)          # JS3's loader checks every sha256
        self.assertEqual([p["id"] for p in postings], ["1"])

    def test_timeout_on_the_404_board_is_retried(self):
        u = self.urls()
        m, _, f = self.run_collect({u[0]: [Response(200, GH_BODY)], u[1]: [Response(200, LEVER_EMPTY)],
                                    u[2]: [TIMEOUT, Response(404, b"{}")]})
        self.assertEqual(f.calls.count(u[2]), 2)

    def test_budget_exhausted_boards_are_not_observed(self):
        u = self.urls()
        m, _, _ = self.run_collect({u[0]: [TIMEOUT, TIMEOUT, TIMEOUT], u[1]: [Response(200, LEVER_EMPTY)], u[2]: []},
                                   max_requests=3)
        self.assertEqual([r["outcome"] for r in m["boards"]][1:], ["not observed (budget)"] * 2)
        self.assertEqual(m["status"], "budget-exhausted")

    def test_boards_past_the_deadline_are_not_observed(self):
        u = self.urls()
        m, _, _ = self.run_collect({u[0]: [Response(200, GH_BODY)], u[1]: [], u[2]: []}, cost=320)
        self.assertEqual([r["outcome"] for r in m["boards"]][1:], ["not observed (time budget)"] * 2)

    def test_refuses_an_existing_folder(self):
        with tempfile.TemporaryDirectory() as t:
            out = Path(t) / "2026-12-06"
            out.mkdir()
            with self.assertRaises(FileExistsError):
                collect.collect(BOARDS, out, None, 15, None, 30, None)


class TestLivenessUrl(unittest.TestCase):
    def test_templates(self):
        self.assertEqual(collect.liveness_url("greenhouse", "samsara", "8141959"),
                         "https://boards-api.greenhouse.io/v1/boards/samsara/jobs/8141959")
        self.assertEqual(collect.liveness_url("lever", "zoox", "978e36ef-e8e9-4874-ade6-f33a80e46309"),
                         "https://api.lever.co/v0/postings/zoox/978e36ef-e8e9-4874-ade6-f33a80e46309")

    def test_ids_from_posting_text_are_refused(self):
        for bad in ("1/../../x", "abc?x=1", "../etc"):
            with self.assertRaises(ValueError):
                collect.liveness_url("lever", "zoox", bad)
        with self.assertRaises(ValueError):
            collect.liveness_url("greenhouse", "samsara", "12a")


if __name__ == "__main__":
    unittest.main()
