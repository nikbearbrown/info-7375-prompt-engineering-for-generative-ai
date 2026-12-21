"""PLAN.md amendment 2026-11-29 (after R0–R4): four decisions by Nishant U, plus the replay rule
for per-job checks (a replay uses saved responses only). CONSTRUCTED fixtures throughout."""
import json
import shutil
import unittest

from tests.js4_helpers import (ASHBY_LIST, CONFIG, GH_JOB, GH_LIST, ROOT, RUN, ashby_body, gh_body, key, mod,
                               read_json, record, tmp, write_memory)


def gh(i, board="faire"):
    return key("greenhouse", board, i)


class ScriptedClient:
    """Lists answer with a body; per-job URLs answer with a status. Unknown URLs fail the test."""

    def __init__(self, bodies, statuses=None):
        self.bodies, self.statuses, self.calls = bodies, statuses or {}, []

    def __call__(self, url, timeout):
        self.calls.append(url)
        if url in self.bodies:
            return 200, self.bodies[url]
        return self.statuses[url], b"{}"


class ReplayLike(ScriptedClient):
    """A replay client: has() says whether a saved response exists for a URL."""

    def has(self, url):
        return url in self.bodies or url in self.statuses


# --- decision 1: unconfirmed postings are checked again ---------------------------------------
class UnconfirmedRechecked(unittest.TestCase):
    def _parse(self, ids):
        r = mod("diff").parse_board("greenhouse", "faire", 200, gh_body(ids))
        r.update(system="greenhouse", board="faire")
        return r

    def test_an_unconfirmed_posting_still_absent_is_in_gone_from_list(self):
        snap = {"version": 4, "postings": {gh(1): record(), gh(2): record(status="unconfirmed")}}
        d = mod("diff").diff([self._parse([1])], snap)
        self.assertIn(gh(2), d["gone_from_list"])

    def test_a_relisted_unconfirmed_posting_reappears_and_becomes_live(self):
        snap = {"version": 4, "postings": {gh(1): record(), gh(2): record(status="unconfirmed")}}
        d = mod("diff").diff([self._parse([1, 2])], snap)
        self.assertIn(gh(2), d["reappeared"])
        self.assertNotIn(gh(2), d["new"])
        changes = mod("revise").status_changes(d, [], RUN)
        self.assertEqual(next(c["record"]["status"] for c in changes if c["key"] == gh(2)), "live")

    def test_an_unconfirmed_posting_is_a_p4_candidate(self):
        snap = {"version": 4, "postings": {gh(2): record(status="unconfirmed")}}
        self.assertEqual(mod("liveness").candidates([gh(2)], snap, limit=6), [gh(2)])


# --- decision 2: unchecked candidates make the run incomplete ----------------------------------
class DeferredChecks(unittest.TestCase):
    OK = {"outcome": "parsed", "count": 5}

    def test_unchecked_candidates_make_the_exit_incomplete_with_the_count(self):
        run = mod("run")
        boards = [self.OK] * 3
        self.assertEqual(run.exit_status(boards, True, True, unchecked=31), "incomplete")
        self.assertEqual(run.exit_reason(boards, True, True, unchecked=31), "deferred checks: 31 unchecked")
        self.assertEqual(run.exit_status(boards, True, True, unchecked=0), "complete")
        self.assertIsNone(run.exit_reason(boards, True, True, unchecked=0))

    def test_a_run_beyond_six_candidates_reports_the_unchecked_count(self):
        root = tmp(self)
        postings = {gh(i): record() for i in range(1, 10)}           # faire 1..9 live
        postings[gh(50, "instacart")] = record(board="instacart")
        postings[key("ashby", "poshmark", "a-1")] = record(system="ashby", board="poshmark")
        write_memory(root, 2, postings)
        bodies = {GH_LIST.format(board="faire"): gh_body([1]),        # 2..9 absent: 8 candidates
                  GH_LIST.format(board="instacart"): gh_body([50]),
                  ASHBY_LIST: ashby_body(["a-1"])}
        statuses = {GH_JOB.format(board="faire", id=i): 404 for i in range(2, 10)}
        report = mod("run").run(root, RUN, client=ScriptedClient(bodies, statuses), clock=lambda: 0.0,
                                config=CONFIG, sleep=lambda s: None)
        self.assertEqual(report["exit"], "incomplete")
        self.assertEqual(report["exit_reason"], "deferred checks: 2 unchecked")
        self.assertEqual(read_json(root / "runs" / RUN / "report.json")["exit_reason"], "deferred checks: 2 unchecked")


# --- decision 3: round-robin across Greenhouse boards ------------------------------------------
class RoundRobin(unittest.TestCase):
    def test_boards_alternate(self):
        postings = {gh(i): record() for i in range(1, 6)}
        postings.update({gh(i, "instacart"): record(board="instacart") for i in (7, 8, 9)})
        snap = {"version": 4, "postings": postings}
        got = mod("liveness").candidates(sorted(postings), snap, limit=6)
        self.assertEqual(got, [gh(1), gh(7, "instacart"), gh(2), gh(8, "instacart"), gh(3), gh(9, "instacart")])

    def test_least_recently_checked_first_within_each_board(self):
        postings = {gh(1): record(last_checked="2026-11-20"), gh(2): record(last_checked=None),
                    gh(7, "instacart"): record(board="instacart", last_checked="2026-11-01"),
                    gh(8, "instacart"): record(board="instacart", last_checked="2026-11-25")}
        snap = {"version": 4, "postings": postings}
        got = mod("liveness").candidates(sorted(postings), snap, limit=4)
        self.assertEqual(got, [gh(2), gh(7, "instacart"), gh(1), gh(8, "instacart")])

    def test_a_short_board_does_not_waste_checks(self):
        postings = {gh(i): record() for i in range(1, 6)}
        postings[gh(7, "instacart")] = record(board="instacart")
        snap = {"version": 4, "postings": postings}
        got = mod("liveness").candidates(sorted(postings), snap, limit=6)
        self.assertEqual(got, [gh(1), gh(7, "instacart"), gh(2), gh(3), gh(4), gh(5)])


# --- replay rule: per-job checks use saved responses only --------------------------------------
class ReplayChecks(unittest.TestCase):
    def test_a_candidate_without_a_saved_check_is_unchecked_and_costs_no_request(self):
        client = ReplayLike({}, {GH_JOB.format(board="faire", id=1): 404})
        budget = mod("budget").Budget(CONFIG, clock=lambda: 0.0)
        checks = mod("liveness").check_all([gh(1), gh(7, "instacart")], client, budget, RUN, worker="W-GH")
        self.assertEqual(checks[0]["outcome"], "gone")
        self.assertEqual(checks[1]["outcome"], "unchecked")
        self.assertEqual(checks[1]["reason"], "unchecked (replay has no live check)")
        self.assertEqual(client.calls, [GH_JOB.format(board="faire", id=1)])
        self.assertEqual(budget.used_by["W-GH"], 1)


# --- decision 4: constructed postings marked in memory and report.json --------------------------
class ConstructedMarked(unittest.TestCase):
    def test_constructed_flag_in_memory_record_and_report(self):
        root = tmp(self)
        (root / "data").mkdir()
        shutil.copy(ROOT / "data" / "resume.example.json", root / "data" / "resume.example.json")
        write_memory(root, 4, {gh(1): record(), gh(50, "instacart"): record(board="instacart")})
        cid = "constructed-1"
        bodies = {GH_LIST.format(board="faire"): gh_body([1, cid]), GH_LIST.format(board="instacart"): gh_body([50])}
        report = mod("run").run(root, RUN, client=ScriptedClient(bodies), clock=lambda: 0.0, config=CONFIG,
                                workers=("W-GH",), constructed=[gh(cid)], sleep=lambda s: None)
        mem = read_json(root / "memory" / "memory.json")["postings"]
        self.assertIs(mem[gh(cid)].get("constructed"), True)
        self.assertNotIn("constructed", mem[gh(1)])
        self.assertEqual(report["constructed_postings"], [gh(cid)])
        self.assertEqual(read_json(root / "runs" / RUN / "report.json")["constructed_postings"], [gh(cid)])


if __name__ == "__main__":
    unittest.main()
