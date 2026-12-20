"""TC-52 .. TC-56, TC-62: the budget, upstream errors, the canary, held-out labels, and one stop per stage."""
import json
import shutil
import tempfile
import unittest
from collections import Counter
from pathlib import Path

from sponsorscout import util
from sponsorscout.budget import Budget, StopRun
from sponsorscout.http import Http
from tests.helpers import (CANARY, Env, FakeTransport, company, gh_jobs, gh_routes, known_gh, lca_row)


def three_companies():
    names = ["Alder Analytics", "Birch Works", "Cedar Labs"]
    known, routes = {}, {}
    for n in names:
        slug = n.split()[0].lower()
        known.update(known_gh(n, slug))
        routes.update(gh_routes(slug, n, [{"title": "Data Analyst"}]))
    return [company(n) for n in names], [lca_row(f"{n}, Inc.") for n in names], known, routes


class SlowTransport(FakeTransport):
    def __init__(self, clock, seconds, routes):
        super().__init__(routes)
        self.clock, self.seconds = clock, seconds

    def __call__(self, url, headers):
        self.clock.advance(self.seconds)
        return super().__call__(url, headers)


class Budgets(unittest.TestCase):
    def test_TC52_request_limit(self):
        env = Env()
        self.addCleanup(env.__exit__)
        companies, rows, known, routes = three_companies()
        env.g0()
        self.assertEqual(env.fetch(companies, rows, known, routes, budget={"max_requests": 10}), "budget-requests")
        props = env.run.read_json("proposals.json")
        self.assertTrue(props["not_reached"])
        env.decide()
        env.verdict()
        v = env.verdicts()
        for n in props["not_reached"]:
            self.assertEqual((v[n]["status"], v[n]["verdict"]), ("not reached", None))

    def test_TC52_llm_limit(self):
        env = Env()
        self.addCleanup(env.__exit__)
        companies, rows, known, routes = three_companies()
        env.g0()
        env.fetch(companies, rows, known, routes)
        env.decide()
        self.assertEqual(env.verdict(budget={"max_llm": 2}), "budget-llm")
        v = env.verdicts()
        self.assertEqual([v[c["company_name"]]["status"] for c in companies], ["decided", "decided", "not reached"])
        self.assertIsNone(v["Cedar Labs"]["verdict"])
        self.assertFalse(env.run.exists("cards/cedar-labs.json"))

    def test_TC53_stage_2_wait_is_free_machine_time_is_not(self):
        env = Env()
        self.addCleanup(env.__exit__)
        companies, rows, known, routes = three_companies()
        env.g0()
        env.fetch(companies, rows, known, routes)
        env.clock.advance(3 * 3600)                                   # I take three hours at G1
        env.decide()
        self.assertEqual(env.verdict(), "done")

        env2 = Env()
        self.addCleanup(env2.__exit__)
        env2.g0()
        env2.transport = SlowTransport(env2.clock, 40 * 60, env2.transport.routes)   # each response: 40 minutes
        self.assertEqual(env2.fetch(companies, rows, known, routes), "budget-time")

    def test_TC53_time_is_counted_across_stages_1_and_3(self):
        clock = util.FakeClock()
        b = Budget(clock)
        b.start_stage(); clock.advance(60 * 60); b.end_stage()        # stage 1: 60 min
        clock.advance(3 * 3600)                                        # stage 2: not counted
        b.start_stage(); clock.advance(29 * 60); b.check_time()       # stage 3: 89 min total, fine
        clock.advance(2 * 60)
        with self.assertRaises(StopRun) as cm:
            b.check_time()
        self.assertEqual(cm.exception.reason, "budget-time")


class Upstream(unittest.TestCase):
    def http(self, statuses):
        url = "https://api.lever.co/v0/postings/x?mode=json"
        t = FakeTransport({url: [(s, b"{}") for s in statuses]})
        clock = util.FakeClock()
        return Http("fetch", t, Budget(clock), lambda *a, **k: None, clock), url, t

    def test_TC54_five_consecutive_503s_stop(self):
        h, url, t = self.http([503] * 10)
        for _ in range(4):
            h.get(url)
        with self.assertRaises(StopRun) as cm:
            h.get(url)
        self.assertEqual(cm.exception.reason, "upstream-errors")
        self.assertEqual(len(t.calls), 10)                            # each failure after one retry

    def test_TC54_four_then_a_200_continues(self):
        h, url, t = self.http([503] * 8 + [200])
        for _ in range(4):
            h.get(url)
        self.assertEqual(h.get(url).status, 200)
        self.assertEqual(h.errors["api.lever.co"], 0)


class Canary(unittest.TestCase):
    def fetch_with(self, overrides):
        env = Env()
        self.addCleanup(env.__exit__)
        env.g0()
        env.transport.routes.update(overrides)
        companies, rows, known, routes = three_companies()
        return env, env.fetch(companies, rows, known, routes)

    def test_TC55_empty_known_board_passes(self):
        env, reason = self.fetch_with({})
        self.assertEqual(reason, "done")

    def test_TC55_bad_shapes_and_live_fake_slug_fail(self):
        gh = f"https://boards-api.greenhouse.io/v1/boards/{CANARY['greenhouse']}/jobs?content=true"
        cases = {"HTML": {gh: (200, b"<html>maintenance</html>")},
                 "JSON without jobs": {gh: (200, json.dumps({"meta": {}}).encode())},
                 "fake slug answers 200": {f"https://api.lever.co/v0/postings/{CANARY['fake']}?mode=json": (200, b"[]")}}
        for label, override in cases.items():
            with self.subTest(label):
                env, reason = self.fetch_with(override)
                self.assertEqual(reason, "canary-failed")
                self.assertEqual(env.run.read_json("proposals.json")["proposals"], [])
                self.assertFalse(any(e.get("kind") == "observe" for e in util.read_jsonl(env.run.path("run_log.jsonl"))))


class HeldOutLabels(unittest.TestCase):
    def test_TC56_missing_or_changed_labels(self):
        tmp = Path(tempfile.mkdtemp(prefix="ss-eval-"))
        self.addCleanup(shutil.rmtree, tmp, True)
        for label in ("missing", "changed"):
            with self.subTest(label):
                env = Env()
                self.addCleanup(env.__exit__)
                companies, rows, known, routes = three_companies()
                env.g0()
                env.fetch(companies, rows, known, routes)
                env.decide()
                if label == "changed":
                    (tmp / "heldout_labels.json").write_text('{"labels": []}', encoding="utf-8")
                    (tmp / "heldout_labels.sha256").write_text("0" * 64, encoding="utf-8")
                self.assertEqual(env.verdict(heldout=True, eval_dir=tmp), "labels-missing")
                self.assertEqual(env.llm.calls, [])


class OneStopPerStage(unittest.TestCase):
    def test_TC62_exactly_one_stop_reason_per_stage(self):
        env = Env()
        self.addCleanup(env.__exit__)
        companies, rows, known, routes = three_companies()
        env.full(companies, rows, known, routes)
        counts = Counter(e["stage"] for e in env.run.stops())
        self.assertEqual(counts, Counter({"g0": 1, "fetch": 1, "decide": 1, "verdict": 1}))
        state = util.read_jsonl(env.out / "state" / "run_logs.jsonl")
        self.assertEqual(Counter(e["stage"] for e in state), counts)

    def test_TC62_stopped_stages_also_record_one_reason(self):
        env = Env()
        self.addCleanup(env.__exit__)
        companies, rows, known, routes = three_companies()
        env.g0()
        env.fetch(companies, rows, known, routes, budget={"max_requests": 5})
        env.decide(tty=False)
        counts = Counter(e["stage"] for e in env.run.stops())
        self.assertEqual(counts, Counter({"g0": 1, "fetch": 1, "decide": 1}))


if __name__ == "__main__":
    unittest.main()
