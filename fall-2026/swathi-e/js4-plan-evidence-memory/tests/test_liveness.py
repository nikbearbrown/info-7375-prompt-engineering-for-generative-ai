# Written by Claude Code (Opus 5.5) on 2026-11-27 from PLAN.md v2.1, EVIDENCE-MATRIX.md and PREDICTIONS.md, before implementation.
# Updated by Claude Code (Opus 5.5) on 2026-11-27 to match PLAN.md v2.2 (decisions 1-18), before implementation.
# Updated by Claude Code (Opus 5.5) on 2026-11-28 to match PLAN.md v2.3 (second-round decisions 1-10), before implementation.
"""K1 Greenhouse liveness with positive control: PLAN.md section 4 (S3L control, S3L lookup),
sections 6, 8, 9, 10; EVIDENCE-MATRIX.md K1 / C1."""

import unittest

from _support import block_network, load_fixture, unblock_network
from agent import liveness, policy

setUpModule = block_network
tearDownModule = unblock_network

PHRASE_404 = ("Direct posting lookup returned HTTP 404 on 2026-11-28; "
              "this board's positive control returned 200 on the same day.")
PHRASE_200 = ("Not present in the latest complete board response; direct posting lookup "
              "returned HTTP 200 on 2026-11-28. It may be unlisted but reachable by direct link.")


class FakeFetch:
    """Answers from a fixture's "responses"; an unexpected request fails the test."""

    def __init__(self, responses, budget_after=None, refusal=policy.BudgetExceeded):
        self.responses, self.budget_after, self.refusal, self.urls = responses, budget_after, refusal, []

    def __call__(self, url):
        if self.budget_after is not None and len(self.urls) >= self.budget_after:
            raise self.refusal(url)
        self.urls.append(url)
        posting_id = url.rstrip("/").rsplit("/", 1)[-1]
        if posting_id not in self.responses:
            raise AssertionError(f"unexpected request: {url}")
        r = self.responses[posting_id]
        return r["status"], r["body"]


def run(fx, fetch):
    return liveness.run_board_liveness(fx["board"], fx["day1_ids"], fx["day2_listing"], fetch, fx["date"])


class SelectionTests(unittest.TestCase):
    def test_control_is_lowest_day2_id(self):
        self.assertEqual(liveness.choose_control([5000006, 5000004, 5000005]), 5000004)

    def test_control_on_empty_listing_is_refused(self):
        with self.assertRaises(liveness.LivenessError):
            liveness.choose_control([])

    def test_lookups_are_two_lowest_day1_only_ids(self):
        self.assertEqual(liveness.choose_lookups([5000003, 5000001, 5000002, 5000004], [5000004]),
                         [5000001, 5000002])

    def test_control_uses_numeric_not_string_order(self):
        # PLAN.md v2.2 decision 4: as strings, "1000" < "999".
        self.assertEqual(liveness.choose_control([1000, 999, 10000]), 999)

    def test_lookups_use_numeric_not_string_order(self):
        self.assertEqual(liveness.choose_lookups([10000, 1000, 999, 5], [5]), [999, 1000])

    def test_lookups_with_fewer_or_no_candidates(self):
        self.assertEqual(liveness.choose_lookups([5000001, 5000004], [5000004]), [5000001])
        self.assertEqual(liveness.choose_lookups([5000004], [5000004]), [])

    # PLAN.md v2.3 second-round decision 9: int or numeric string in, ints out; Ashby IDs never ordered.
    def test_selection_accepts_numeric_strings_and_returns_ints(self):
        control = liveness.choose_control(["1000", 999, "10000"])
        self.assertEqual(control, 999)
        self.assertIs(type(control), int)
        lookups = liveness.choose_lookups(["5000001", 5000002, "5000003"], [5000002, "5000003"])
        self.assertEqual(lookups, [5000001])
        self.assertTrue(all(type(i) is int for i in lookups))

    def test_ashby_ids_are_never_ordered(self):
        ashby = ["a0000000-0000-4000-8000-000000000002", "a0000000-0000-4000-8000-000000000001"]
        with self.assertRaises(ValueError):
            liveness.choose_control(ashby)
        with self.assertRaises(ValueError):
            liveness.choose_lookups(ashby, [])

    def test_job_url_accepts_numeric_string(self):
        self.assertEqual(liveness.job_url("example-board-a", "5000004"),
                         "https://boards-api.greenhouse.io/v1/boards/example-board-a/jobs/5000004")

    def test_job_url_has_no_query_parameters(self):
        url = liveness.job_url("example-board-a", 5000004)
        self.assertEqual(url, "https://boards-api.greenhouse.io/v1/boards/example-board-a/jobs/5000004")


class ControlTests(unittest.TestCase):
    def test_control_failure_fixture_runs_no_lookups(self):
        fx = load_fixture("liveness_control_failure.json")
        fetch = FakeFetch(fx["responses"])
        result = run(fx, fetch)
        self.assertEqual(result["control"]["result"], "failed")
        self.assertEqual(len(fetch.urls), 1)
        self.assertTrue(result["lookups"])
        for record in result["lookups"]:
            self.assertEqual(record["result"], "not run (control failed)")

    def test_control_200_with_mismatched_title_fails(self):
        fx = load_fixture("liveness_control_title_mismatch.json")
        fetch = FakeFetch(fx["responses"])
        result = run(fx, fetch)
        self.assertEqual(result["control"]["result"], "failed")
        self.assertEqual(result["control"]["http_status"], 200)
        self.assertEqual(len(fetch.urls), 1)
        for record in result["lookups"]:
            self.assertEqual(record["result"], "not run (control failed)")

    def test_interpret_control_requires_same_id(self):
        entry = {"id": 5000004, "title": "Example Role D"}
        bad = liveness.interpret_control(entry, 200, {"id": 5000005, "title": "Example Role D"})
        good = liveness.interpret_control(entry, 200, {"id": 5000004, "title": "Example Role D"})
        self.assertEqual(bad["result"], "failed")
        self.assertEqual(good["result"], "passed")

    def test_lookup_before_control_passed_is_refused_without_request(self):
        fetch = FakeFetch({})
        control = {"posting_id": 5000004, "result": "failed", "http_status": 404}
        with self.assertRaises(liveness.LivenessError):
            liveness.lookup("example-board-a", 5000001, control, fetch, "2026-11-28")
        self.assertEqual(fetch.urls, [])


class RefusedControlTests(unittest.TestCase):
    """PLAN.md v2.3 second-round decisions 5, 6 and 8: a refused control is recorded, not raised,
    and that board's lookups are "not run (control not run)"."""

    def test_control_refused_by_budget(self):
        fx = load_fixture("liveness_lookup_404.json")
        fetch = FakeFetch(fx["responses"], budget_after=0)
        result = run(fx, fetch)
        self.assertEqual(result["control"]["result"], "not run (budget)")
        self.assertEqual(fetch.urls, [])
        self.assertTrue(result["lookups"])
        for record in result["lookups"]:
            self.assertEqual(record["result"], "not run (control not run)")

    def test_control_refused_by_time_limit(self):
        fx = load_fixture("liveness_lookup_404.json")
        fetch = FakeFetch(fx["responses"], budget_after=0, refusal=policy.RunTimeExceeded)
        result = run(fx, fetch)
        self.assertEqual(result["control"]["result"], "not run (time limit)")
        self.assertEqual(fetch.urls, [])
        for record in result["lookups"]:
            self.assertEqual(record["result"], "not run (control not run)")


class LookupTests(unittest.TestCase):
    def test_404_after_passing_control_uses_exact_phrase(self):
        fx = load_fixture("liveness_lookup_404.json")
        fetch = FakeFetch(fx["responses"])
        result = run(fx, fetch)
        self.assertEqual(result["control"]["result"], "passed")
        self.assertEqual(result["control"]["posting_id"], fx["expected_control_id"])
        self.assertEqual([r["posting_id"] for r in result["lookups"]], fx["expected_lookup_ids"])
        self.assertEqual(len(fetch.urls), 3)  # control + 2 lookups; 5000003 is not looked up
        first, second = result["lookups"]
        self.assertEqual(first["http_status"], 404)
        self.assertEqual(first["date"], "2026-11-28")
        self.assertEqual(first["control_result"], "passed")
        self.assertEqual(first["phrase"], PHRASE_404)
        self.assertEqual(second["http_status"], 200)
        self.assertNotEqual(second.get("phrase"), PHRASE_404)
        # PLAN.md v2.2 decision 9: exact section 6 phrase for a 200 on a missing posting.
        self.assertEqual(second["phrase"], PHRASE_200)
        self.assertEqual(second["date"], "2026-11-28")

    def test_budget_exhaustion_records_not_run_budget(self):
        fx = load_fixture("liveness_lookup_404.json")
        fetch = FakeFetch(fx["responses"], budget_after=1)  # control only
        result = run(fx, fetch)
        self.assertEqual(result["control"]["result"], "passed")
        for record in result["lookups"]:
            self.assertEqual(record["result"], "not run (budget)")

    def test_time_limit_after_control_records_not_run_time_limit(self):
        fx = load_fixture("liveness_lookup_404.json")
        fetch = FakeFetch(fx["responses"], budget_after=1, refusal=policy.RunTimeExceeded)
        result = run(fx, fetch)
        self.assertEqual(result["control"]["result"], "passed")
        self.assertEqual(len(fetch.urls), 1)
        self.assertTrue(result["lookups"])
        for record in result["lookups"]:
            self.assertEqual(record["result"], "not run (time limit)")

    def test_string_ids_give_same_selection_and_int_records(self):
        # PLAN.md v2.3 second-round decision 9.
        fx = load_fixture("liveness_lookup_404.json")
        fx["day1_ids"] = [str(i) for i in fx["day1_ids"]]
        fx["day2_listing"] = [{**e, "id": str(e["id"])} for e in fx["day2_listing"]]
        result = run(fx, FakeFetch(fx["responses"]))
        self.assertEqual(result["control"]["posting_id"], fx["expected_control_id"])
        self.assertEqual([r["posting_id"] for r in result["lookups"]], fx["expected_lookup_ids"])


if __name__ == "__main__":
    unittest.main()
