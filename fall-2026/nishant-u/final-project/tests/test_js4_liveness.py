"""P4 liveness check (PLAN.md v2 P4 and the P4 -> P7 edge; review #7, #10)."""
import unittest

from tests.js4_helpers import CONFIG, GH_JOB, RUN, FakeClient, key, mod, record


def gh(i, board="faire"):
    return key("greenhouse", board, i)


def url(i, board="faire"):
    return GH_JOB.format(board=board, id=i)


class Outcome(unittest.TestCase):
    def test_every_http_outcome_is_mapped(self):
        expected = {200: "absent_from_list", 404: "gone", 410: "gone",
                    301: "unconfirmed", 302: "unconfirmed", 307: "unconfirmed",
                    403: "unconfirmed", 429: "unconfirmed", 500: "retry", 503: "retry"}
        for status, out in expected.items():
            with self.subTest(status=status):
                self.assertEqual(mod("liveness").outcome(status), out)


class Candidates(unittest.TestCase):
    def setUp(self):
        stamps = [None, "2026-11-20", "2026-11-01", None, "2026-11-15", "2026-11-05", "2026-11-25", "2026-11-02"]
        self.postings = {gh(i): record(last_checked=s) for i, s in enumerate(stamps)}
        self.postings[key("ashby", "poshmark", "a-1")] = record(system="ashby", board="poshmark")
        self.snapshot = {"version": 3, "postings": self.postings}

    def test_least_recently_checked_first_never_checked_before_any(self):
        got = mod("liveness").candidates(sorted(self.postings), self.snapshot, limit=6)
        self.assertEqual(got[:2], sorted([gh(0), gh(3)]))
        self.assertEqual(got[2:], [gh(2), gh(7), gh(5), gh(4)])

    def test_at_most_six(self):
        self.assertEqual(len(mod("liveness").candidates(sorted(self.postings), self.snapshot, limit=6)), 6)

    def test_ashby_is_never_a_candidate(self):
        got = mod("liveness").candidates(sorted(self.postings), self.snapshot, limit=50)
        self.assertTrue(all(k.startswith("greenhouse:") for k in got))


class CheckAll(unittest.TestCase):
    def _run(self, keys, script):
        client = FakeClient(script)
        budget = mod("budget").Budget(CONFIG, clock=lambda: 0.0)
        checks = mod("liveness").check_all(keys, client, budget, RUN, worker="W-GH")
        return checks, client, budget

    def test_the_per_job_url_and_the_check_record(self):
        checks, client, _ = self._run([gh(123)], {url(123): [404]})
        self.assertEqual(client.calls, [url(123)])
        self.assertEqual(checks[0]["key"], gh(123))
        self.assertEqual(checks[0]["run_id"], RUN)
        self.assertEqual(checks[0]["http_status"], 404)
        self.assertEqual(checks[0]["outcome"], "gone")

    def test_5xx_gets_one_retry_and_it_is_counted(self):
        checks, client, budget = self._run([gh(1)], {url(1): [503, 200]})
        self.assertEqual(len(client.calls), 2)
        self.assertEqual(checks[0]["outcome"], "absent_from_list")
        self.assertEqual(budget.used_by["W-GH"], 2)

    def test_5xx_twice_is_unconfirmed(self):
        checks, client, _ = self._run([gh(1)], {url(1): [503, 503]})
        self.assertEqual(len(client.calls), 2)
        self.assertEqual(checks[0]["outcome"], "unconfirmed")

    def test_timeout_then_404_is_gone(self):
        checks, _, _ = self._run([gh(1)], {url(1): ["timeout", 404]})
        self.assertEqual(checks[0]["outcome"], "gone")

    def test_a_redirect_is_not_followed(self):
        checks, client, _ = self._run([gh(1)], {url(1): [302]})
        self.assertEqual(client.calls, [url(1)])
        self.assertEqual(checks[0]["outcome"], "unconfirmed")

    def test_403_and_429_are_not_retried(self):
        for status in (403, 429):
            with self.subTest(status=status):
                checks, client, _ = self._run([gh(1)], {url(1): [status]})
                self.assertEqual(len(client.calls), 1)
                self.assertEqual(checks[0]["outcome"], "unconfirmed")

    def test_a_second_retry_is_refused(self):
        checks, client, _ = self._run([gh(1), gh(2)], {url(1): [503, 200], url(2): [503]})
        self.assertEqual(client.calls, [url(1), url(1), url(2)])  # no retry left for gh(2)
        self.assertEqual(checks[1]["outcome"], "unconfirmed")


if __name__ == "__main__":
    unittest.main()
