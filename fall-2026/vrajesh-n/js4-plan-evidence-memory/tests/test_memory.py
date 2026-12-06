"""Diff with drop guard, memory candidate rules, and the S5 liveness lookup (PLAN.md v2). Written before memdiff.py and liveness.py."""
import copy
import tempfile
import unittest

from fixtures import FakeNet, GH_ONE, make_root
from earlybird import boards as boardmod, gate, liveness, memdiff
from earlybird.policy import Policy
from earlybird.tools import Tools, Trace


def rec(pid, status="live", day="2026-11-01"):
    r = {"title": f"t{pid}", "url": f"https://x/{pid}", "status": status,
         "first_seen": {"day": day, "source": "seeded:test"}, "last_seen": {"day": day, "source": "seeded:test"}}
    if status == "gone":
        r["gone"] = {"day": day, "source": "lookup:u HTTP 404", "evidence": "lookup-404"}
    return r


def memory(**boards):
    def one(i):
        return (str(i[0]), rec(i[0], i[1])) if isinstance(i, tuple) else (str(i), rec(i))
    return {"boards": {k: {"postings": dict(one(i) for i in ids)} for k, ids in boards.items()}}


def state(ids, status="ok", raw="data/raw/D/f.json"):
    return {"status": status, "postings": [{"id": str(i), "title": f"t{i}", "url": f"https://x/{i}"} for i in ids],
            "raw_path": raw}


K = "greenhouse:acme"


class DiffTests(unittest.TestCase):
    def test_baseline_board_has_no_new(self):
        d = memdiff.diff({"boards": {}}, {K: state([1, 2, 3])})[K]
        self.assertEqual((d["baseline"], d["new"], d["missing"], d["count"]), (True, [], [], 3))

    def test_new_missing_still_live_reappeared_are_disjoint(self):
        mem = memory(**{K: [1, 2, 3, (4, "gone")]})
        d = memdiff.diff(mem, {K: state([2, 3, 4, 5])})[K]
        self.assertEqual((d["new"], d["still_live"], d["missing"], d["reappeared"]), (["5"], ["2", "3"], ["1"], ["4"]))
        parts = d["new"] + d["still_live"] + d["missing"] + d["reappeared"]
        self.assertEqual(len(parts), len(set(parts)))

    def test_empty_listing_is_suspect_not_everything_gone(self):  # review finding 4, the counterexample
        mem = memory(**{K: [1, 2]})
        d = memdiff.diff(mem, {K: state([])})[K]
        self.assertEqual(d["status"], "suspect")
        self.assertIn("0 postings", d["suspect_reason"])

    def test_big_drop_with_enough_history_is_suspect(self):
        mem = memory(**{K: list(range(12))})
        self.assertEqual(memdiff.diff(mem, {K: state(range(5))})[K]["status"], "suspect")   # 7 of 12 missing
        self.assertEqual(memdiff.diff(mem, {K: state(range(7))})[K]["status"], "ok")        # 5 of 12 missing

    def test_small_board_drop_is_not_flagged_by_the_percentage_rule(self):
        mem = memory(**{K: list(range(8))})
        self.assertEqual(memdiff.diff(mem, {K: state([0])})[K]["status"], "ok")             # fewer than 10 remembered

    def test_error_board_has_no_lists(self):
        d = memdiff.diff(memory(**{K: [1]}), {K: {"status": "error", "postings": None, "raw_path": None}})[K]
        self.assertEqual((d["status"], d["new"], d["missing"]), ("error", [], []))

    def test_lookup_200_keeps_posting_live_and_flags_board(self):
        mem = memory(**{K: [1, 2, 3]})
        d = memdiff.diff(mem, {K: state([2, 3])})
        ev = [{"board": K, "id": "1", "evidence": "lookup-200", "url": "u1", "source": "lookup:u1 HTTP 200", "http": 200}]
        d = memdiff.apply_lookups(d, ev)
        self.assertEqual((d[K]["status"], d[K]["missing"], d[K]["lookup_live"]), ("suspect", [], ["1"]))


class CandidateTests(unittest.TestCase):
    def build(self, mem, states, evidence=(), day="2026-12-05"):
        d = memdiff.apply_lookups(memdiff.diff(mem, states), list(evidence))
        return memdiff.build_candidate(mem, d, list(evidence), states, day, lambda key: f"listing:{states[key]['raw_path']}")

    def test_404_marks_gone_with_source(self):
        mem = memory(**{K: [1, 2]})
        ev = [{"board": K, "id": "1", "evidence": "lookup-404", "url": "u1", "source": "lookup:u1 HTTP 404", "http": 404}]
        out = self.build(mem, {K: state([2])}, ev)["boards"][K]["postings"]
        self.assertEqual(out["1"]["status"], "gone")
        self.assertEqual((out["1"]["gone"]["evidence"], out["1"]["gone"]["source"]), ("lookup-404", "lookup:u1 HTTP 404"))
        self.assertEqual(out["2"]["last_seen"]["source"], "listing:data/raw/D/f.json")

    def test_no_endpoint_is_gone_but_labelled_weaker(self):
        mem = memory(**{K: [1, 2]})
        ev = [{"board": K, "id": "1", "evidence": "no-endpoint", "url": None, "source": None, "http": None}]
        g = self.build(mem, {K: state([2])}, ev)["boards"][K]["postings"]["1"]["gone"]
        self.assertTrue(g["evidence"].startswith("listing-absent (weaker"))

    def test_suspect_board_memory_is_untouched(self):
        mem = memory(**{K: [1, 2]})
        out = self.build(mem, {K: state([])})
        self.assertEqual(out["boards"][K], mem["boards"][K])

    def test_200_lookup_stays_live_with_lookup_as_source(self):
        mem = memory(**{K: [1, 2, 3]})
        ev = [{"board": K, "id": "1", "evidence": "lookup-200", "url": "u1", "source": "lookup:u1 HTTP 200", "http": 200}]
        p = self.build(mem, {K: state([2, 3])}, ev)["boards"][K]["postings"]
        self.assertEqual((p["1"]["status"], p["1"]["last_seen"]["source"]), ("live", "lookup:u1 HTTP 200"))

    def test_new_baseline_and_reappeared(self):
        mem = memory(**{K: [1, (4, "gone")]})
        p = self.build(mem, {K: state([1, 4, 9])})["boards"][K]["postings"]
        self.assertEqual(p["9"]["first_seen"]["source"], "listing:data/raw/D/f.json")
        self.assertEqual(p["4"]["status"], "live")
        self.assertNotIn("gone", p["4"])
        base = self.build({"boards": {}}, {K: state([7])})["boards"][K]["postings"]
        self.assertEqual(base["7"]["status"], "live")

    def test_never_deletes_and_error_board_untouched(self):
        mem = memory(**{K: [1, 2]})
        before = copy.deepcopy(mem)
        out = self.build(mem, {K: {"status": "error", "postings": None, "raw_path": None}})
        self.assertEqual(out, before)
        self.assertEqual(mem, before)  # the input is not mutated


class LivenessTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = make_root(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def tools(self, net, requests=32, lookups=10):
        budget = gate.Budget(requests=requests, lookups=lookups)
        trace = Trace(budget)
        return Tools(Policy(self.root), budget, trace, "2026-12-05", replay=False, opener=net, sleep=lambda s: None), budget, trace

    def board_list(self):
        return boardmod.load('[{"key":"greenhouse:acme","platform":"greenhouse","name":"acme"},'
                             '{"key":"ashby:cinder","platform":"ashby","name":"cinder"},'
                             '{"key":"lever:beta","platform":"lever","name":"beta"}]')

    def test_urls(self):
        b = {x["key"]: x for x in self.board_list()}
        self.assertEqual(liveness.lookup_url(b["greenhouse:acme"], "7"), "https://boards-api.greenhouse.io/v1/boards/acme/jobs/7")
        self.assertEqual(liveness.lookup_url(b["lever:beta"], "abc"), "https://api.lever.co/v0/postings/beta/abc")
        self.assertIsNone(liveness.lookup_url(b["ashby:cinder"], "x"))

    def test_404_200_and_failure_are_told_apart(self):
        net = FakeNet({GH_ONE.format("acme", "1"): 404, GH_ONE.format("acme", "2"): b'{"id": 2}', GH_ONE.format("acme", "3"): 500})
        tools, budget, trace = self.tools(net)
        d = {"greenhouse:acme": {"status": "ok", "missing": ["1", "2", "3"], "new": [], "still_live": [], "reappeared": [],
                                 "count": 5, "baseline": False, "suspect_reason": None}}
        ev = {e["id"]: e for e in liveness.run(d, self.board_list(), tools, budget, trace)}
        self.assertEqual((ev["1"]["evidence"], ev["1"]["http"]), ("lookup-404", 404))
        self.assertEqual((ev["2"]["evidence"], ev["2"]["http"]), ("lookup-200", 200))
        self.assertEqual(ev["3"]["evidence"], "lookup-error")
        self.assertEqual(ev["1"]["source"], f"lookup:{GH_ONE.format('acme', '1')} HTTP 404")
        self.assertTrue((self.root / ev["2"]["raw_path"]).exists())

    def test_ashby_has_no_endpoint_and_spends_nothing(self):
        net = FakeNet({})
        tools, budget, trace = self.tools(net)
        d = {"ashby:cinder": {"status": "ok", "missing": ["u-1"], "new": [], "still_live": [], "reappeared": [], "count": 1,
                              "baseline": False, "suspect_reason": None}}
        ev = liveness.run(d, self.board_list(), tools, budget, trace)
        self.assertEqual((ev[0]["evidence"], net.calls, budget.used["lookups"]), ("no-endpoint", [], 0))

    def test_lookup_cap_and_budget_spent_label(self):
        net = FakeNet({})
        tools, budget, trace = self.tools(net)
        d = {"greenhouse:acme": {"status": "ok", "missing": [str(i) for i in range(25)], "new": [], "still_live": [],
                                 "reappeared": [], "count": 1, "baseline": False, "suspect_reason": None}}
        ev = liveness.run(d, self.board_list(), tools, budget, trace, max_lookups=10)
        self.assertEqual(len(net.calls), 10)
        self.assertEqual(sum(e["evidence"] == "budget-spent" for e in ev), 15)
        self.assertEqual(len(ev), 25)

    def test_suspect_boards_are_tried_first_and_at_most_three(self):
        d = {"greenhouse:acme": {"status": "suspect", "missing": [str(i) for i in range(9)], "new": [], "still_live": [],
                                 "reappeared": [], "count": 0, "baseline": False, "suspect_reason": "0 postings"},
             "lever:beta": {"status": "ok", "missing": ["a", "b"], "new": [], "still_live": [], "reappeared": [], "count": 1,
                            "baseline": False, "suspect_reason": None}}
        picked = liveness.choose(d, 10, per_suspect=3)
        self.assertEqual([p[0] for p in picked[:3]], ["greenhouse:acme"] * 3)
        self.assertEqual(len([p for p in picked if p[0] == "greenhouse:acme"]), 3)
        self.assertEqual(picked, liveness.choose(d, 10, per_suspect=3))  # deterministic

    def test_request_budget_still_applies_to_lookups(self):
        net = FakeNet({})
        tools, budget, trace = self.tools(net, requests=2, lookups=10)
        d = {"greenhouse:acme": {"status": "ok", "missing": ["1", "2", "3"], "new": [], "still_live": [], "reappeared": [],
                                 "count": 1, "baseline": False, "suspect_reason": None}}
        with self.assertRaises(gate.BudgetExhausted):
            liveness.run(d, self.board_list(), tools, budget, trace)


if __name__ == "__main__":
    unittest.main()
