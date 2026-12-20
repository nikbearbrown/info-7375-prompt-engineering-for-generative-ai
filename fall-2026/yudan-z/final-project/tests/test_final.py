"""Tests for the final project (FINAL-PLAN.md §2), written from the plan BEFORE agent/final.py and agent/rules5.py exist.
Every posting is a fixture; the network is faked. Real posting text (JS5 #1, #9) comes from eval/real-js5-items.jsonl."""
import datetime as dt
import json
import os
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
from agent import final as FN  # noqa: E402
from agent import rules5 as R  # noqa: E402
from agent.policy import Refused  # noqa: E402

D = dt.date
REAL = {json.loads(l)["case"]: json.loads(l) for l in open(os.path.join(HERE, "eval", "real-js5-items.jsonl"), encoding="utf-8")}
FIX = [json.loads(l) for l in open(os.path.join(HERE, "eval", "final-fixtures.jsonl"), encoding="utf-8")]
BASE = ("Example Analytics Co. is hiring a Data Analyst to join our analytics team. You will build dashboards in Tableau and "
        "Looker, write SQL queries, and use Python and pandas for statistics and reporting. This is an entry-level role for "
        "recent graduates. ")
T0 = dt.datetime(2026, 12, 19, 15, 0, tzinfo=dt.timezone.utc)
PASS = "correct horse battery staple"


# ---------------------------------------------------------------- R-DEADLINE (FINAL-PLAN §2)
class DeadlineRule(unittest.TestCase):
    def test_real_js5_item9_closed(self):
        r = R.deadline(REAL["JS5-9"]["posting"]["text"], D(2026, 12, 13))
        self.assertTrue(r["closed"])
        self.assertEqual(r["date"], "2026-12-11")
        self.assertIn("December 11, 2026", r["quote"])

    def test_close_past(self):
        self.assertTrue(R.deadline("Applications close November 30, 2026.", D(2026, 12, 19))["closed"])

    def test_until_future_not_closed(self):
        r = R.deadline("Applications are accepted until January 31, 2027.", D(2026, 12, 19))
        self.assertFalse(r["closed"])

    def test_program_date_is_not_a_deadline(self):
        self.assertIsNone(R.deadline("The program begins on January 13, 2026.", D(2026, 12, 19)))

    def test_last_day_still_open(self):
        self.assertFalse(R.deadline("Applications close December 20, 2026.", D(2026, 12, 20))["closed"])

    def test_other_formats(self):
        for s in ("Apply by 12/11/2026.", "Application deadline: 2026-12-11.", "Applications close Dec 11, 2026."):
            self.assertTrue(R.deadline(s, D(2026, 12, 19))["closed"], s)


# ---------------------------------------------------------------- R-DEGREE
class DegreeRule(unittest.TestCase):
    def test_real_js5_item1(self):
        q = R.bachelor_only(REAL["JS5-1"]["posting"]["text"])
        self.assertIsNotNone(q)
        self.assertIn("Bachelor", q)

    def test_bachelor_or_master_ok(self):
        self.assertIsNone(R.bachelor_only("Currently pursuing a Bachelor's or Master's degree in Statistics."))

    def test_undergraduate_enrolled(self):
        self.assertIsNotNone(R.bachelor_only("Currently enrolled in an undergraduate program."))

    def test_degree_without_currently_ok(self):
        self.assertIsNone(R.bachelor_only("Bachelor's degree in a relevant field, or equivalent experience."))

    def test_master_elsewhere_in_posting_ok(self):
        self.assertIsNone(R.bachelor_only("Currently pursuing a Bachelor's degree. Graduate students in a Master's program "
                                          "are also welcome."))


# ---------------------------------------------------------------- deliberate failure fixtures (FINAL-PLAN §5)
class Fixtures(unittest.TestCase):
    def test_each_fixture_as_planned(self):
        """Known weaknesses (F-9, F-10, F-11) must still FAIL: if one starts passing, the plan and EVAL must be updated."""
        for f in FIX:
            got = R.outcome(f["posting"], D.fromisoformat(f["run_date"]))
            if f["known_weakness"]:
                self.assertNotEqual(got["outcome"], f["expect"], f"{f['case']} now passes: update FINAL-PLAN/EVAL")
            else:
                self.assertEqual(got["outcome"], f["expect"], f"{f['case']}: {got}")
                if f["expect_reason"]:
                    self.assertTrue(any(f["expect_reason"].split()[0] in r for r in got["reasons"]), f"{f['case']}: {got}")

    def test_v4_rules_miss_the_deadline(self):
        f1 = [f for f in FIX if f["case"] == "F-1"][0]
        self.assertEqual(R.outcome(f1["posting"], D(2026, 12, 19), rules="v4")["outcome"], "proposable")


# ---------------------------------------------------------------- helpers for loop / gate tests
def gh_board(postings):
    return {"jobs": [{"id": p["id"], "title": p["title"], "location": {"name": p["location"]},
                      "absolute_url": f"https://example.test/{p['id']}", "content": p["text"]} for p in postings],
            "meta": {"total": len(postings)}}


def good(i, extra=""):
    return {"id": i, "title": "Data Analyst", "location": "Boston, MA, US", "text": BASE + extra + f" Team {i}."}


class Root(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp()
        for f in ("config/allowlist.json", "filter/filter-v4.json", "persona/resume.json"):
            os.makedirs(os.path.join(self.root, os.path.dirname(f)), exist_ok=True)
            shutil.copy(os.path.join(HERE, f), os.path.join(self.root, f))
        json.dump({"attention_budget": 10, "expiry_hours": 24, "max_lookups": 15},
                  open(os.path.join(self.root, "config/gate.json"), "w"))
        json.dump({"approvers": ["yudan"]}, open(os.path.join(self.root, "config/approvers.json"), "w"))
        json.dump({"A": [["greenhouse", "fixture-a"]], "B": [["greenhouse", "fixture-b"]]},
                  open(os.path.join(self.root, "config/workers.json"), "w"))
        self.fx = os.path.join(self.root, "fx")
        os.makedirs(self.fx)
        self._old = FN.ROOT
        FN.ROOT = self.root

    def tearDown(self):
        FN.ROOT = self._old
        shutil.rmtree(self.root, ignore_errors=True)

    def boards(self, a, b, lookups=None, extra_boards=()):
        json.dump(gh_board(a), open(os.path.join(self.fx, "a.json"), "w"))
        json.dump(gh_board(b), open(os.path.join(self.fx, "b.json"), "w"))
        bl = [["greenhouse", "fixture-a", "a.json"], ["greenhouse", "fixture-b", "b.json"]] + list(extra_boards)
        json.dump({"boards": bl}, open(os.path.join(self.fx, "boards.json"), "w"))
        json.dump(lookups or {}, open(os.path.join(self.fx, "lookups.json"), "w"))

    def log(self, run):
        return [json.loads(l) for l in open(os.path.join(self.root, "runs", run, "loop.jsonl"), encoding="utf-8")]

    def secret(self):
        FN.set_passphrase("yudan", ask=lambda prompt="": PASS, interactive=True)

    def decide(self, path, decision="refuse", confirm=None, who="yudan", pw=PASS, interactive=True, **kw):
        p = json.load(open(path, encoding="utf-8"))
        return FN.decide(path, who, decision, confirm if confirm is not None else p["fingerprint"][:12],
                         ask=lambda prompt="": pw, interactive=interactive, now=kw.pop("now", T0), **kw)


# ---------------------------------------------------------------- the loop (FINAL-PLAN §2 L)
class Loop(Root):
    def test_steps_and_single_stop(self):
        self.boards([good(1), good(2)], [good(3)])
        out = FN.run("r1", fixture=self.fx, now=T0)
        self.assertIn(out["exit"], ("finished", "attention-full"))
        steps = [e["step"] for e in self.log("r1")]
        for s in ("observe", "decide", "act", "record", "stop"):
            self.assertIn(s, steps)
        self.assertEqual(steps.count("stop"), 1)
        self.assertEqual(steps[-1], "stop")

    def test_request_budget(self):
        self.boards([good(1)], [good(2)])
        out = FN.run("r2", fixture=self.fx, now=T0, limits={"max_requests": 1})
        self.assertEqual(out["exit"], "budget-exhausted")
        p = json.load(open(out["proposal"], encoding="utf-8"))
        self.assertTrue(p["scope"]["partial"])
        self.assertEqual(p["scope"]["boards"], ["greenhouse/fixture-a"])

    def test_policy_refusal_recorded_and_loop_continues(self):
        self.boards([good(1)], [good(2)], extra_boards=[["evil", "x", "a.json"]])
        out = FN.run("r3", fixture=self.fx, now=T0)
        refused = [e for e in self.log("r3") if e.get("event") == "refused"]
        self.assertEqual(len(refused), 1)
        self.assertIn(out["exit"], ("finished", "attention-full"))

    def test_attention_full(self):
        self.boards([good(i) for i in range(1, 9)], [good(i) for i in range(9, 15)])
        out = FN.run("r4", fixture=self.fx, now=T0)
        p = json.load(open(out["proposal"], encoding="utf-8"))
        self.assertEqual(len(p["items"]), 10)
        self.assertEqual(out["exit"], "attention-full")

    def test_lookup_budget(self):
        self.boards([good(i) for i in range(1, 9)], [good(i) for i in range(9, 15)])
        out = FN.run("r5", fixture=self.fx, now=T0, limits={"max_lookups": 4})
        p = json.load(open(out["proposal"], encoding="utf-8"))
        self.assertLessEqual(p["lookups_used"], 4)

    def test_items_carry_text(self):
        self.boards([good(1)], [])
        p = json.load(open(FN.run("r6", fixture=self.fx, now=T0)["proposal"], encoding="utf-8"))
        self.assertIn("Team 1", p["items"][0]["text"])


# ---------------------------------------------------------------- G-PASS, R-MEMORY, G-TEXT
class Gate(Root):
    def setUp(self):
        super().setUp()
        self.boards([good(1), good(2), good(3)], [good(4)])
        self.path = FN.run("g1", fixture=self.fx, now=T0)["proposal"]

    def test_no_passphrase_set(self):
        with self.assertRaises(Refused):
            self.decide(self.path)
        self.assertFalse(os.path.isdir(os.path.join(self.root, "runs", "approvals")))

    def test_wrong_passphrase(self):
        self.secret()
        with self.assertRaises(Refused):
            self.decide(self.path, pw="wrong")
        self.assertFalse(os.path.isdir(os.path.join(self.root, "runs", "approvals")))

    def test_right_passphrase_writes_id_not_secret(self):
        self.secret()
        out, rec = self.decide(self.path)
        raw = open(out, encoding="utf-8").read()
        self.assertNotIn(PASS, raw)
        self.assertEqual(len(rec["passphrase_id"]), 12)

    def test_not_interactive(self):
        self.secret()
        with self.assertRaises(Refused):
            self.decide(self.path, interactive=False)

    def test_claude_refused_even_with_passphrase(self):
        self.secret()
        json.dump({"approvers": ["yudan", "claude"]}, open(os.path.join(self.root, "config/approvers.json"), "w"))
        with self.assertRaises(Refused):
            self.decide(self.path, who="claude")

    def test_reject_items_remembered_and_skipped(self):
        self.secret()
        p = json.load(open(self.path, encoding="utf-8"))
        bad = p["items"][1]["key"]
        self.decide(self.path, reject_items=[2], note="#2 not suitable")
        p2 = json.load(open(FN.run("g2", fixture=self.fx, now=T0)["proposal"], encoding="utf-8"))
        self.assertNotIn(bad, [it["key"] for it in p2["items"]])
        self.assertIn("rejected by yudan", " ".join(p2["skipped"][bad]))
        self.assertEqual(len(p2["items"]), len(p["items"]) - 1)

    def test_text_tamper_refused(self):
        p = json.load(open(self.path, encoding="utf-8"))
        p["items"][0]["text"] += " changed"
        json.dump(p, open(self.path, "w", encoding="utf-8"))
        r = FN.check(self.path, now=T0, write=False)
        self.assertEqual(r["verdict"], "REFUSED")
        self.assertTrue(any("P7" in x for x in r["reasons"]))

    def test_approval_then_deadline_passes(self):
        self.boards([good(1, "Applications close December 19, 2026.")], [])
        path = FN.run("g3", fixture=self.fx, now=T0)["proposal"]
        self.secret()
        self.decide(path, decision="approve")
        later = T0 + dt.timedelta(hours=12)     # 2026-12-20 03:00 UTC, inside the 24 h expiry
        r = FN.check(path, now=later, write=False)
        self.assertEqual(r["verdict"], "REFUSED")
        self.assertTrue(any("deadline" in " ".join(v["why"]) for v in r["failing_items"].values()))

    def test_fixture_run_can_never_be_approved(self):
        self.secret()
        self.decide(self.path, decision="approve")
        r = FN.check(self.path, now=T0, write=False)
        self.assertEqual(r["verdict"], "REFUSED")
        self.assertTrue(any("P4" in x for x in r["reasons"]))


# ---------------------------------------------------------------- the controlled failure, as a test (FINAL-PLAN §4)
class ControlledFailure(Root):
    def test_v4_proposes_closed_posting_check_refuses_v5_skips(self):
        real = REAL["JS5-9"]["posting"]
        closed = {"id": "js5-9", "title": real["title"], "location": real["location"], "text": real["text"]}
        self.boards([good(1), closed], [])
        bad = FN.run("cf-v4", fixture=self.fx, now=T0, rules="v4")["proposal"]
        p = json.load(open(bad, encoding="utf-8"))
        key = "greenhouse/fixture-a/js5-9"
        # review finding 8 (2026-12-20): the failure must happen, not be skipped when it does not
        self.assertIn(key, [it["key"] for it in p["items"]], "v4 no longer proposes the closed posting")
        r = FN.check(bad, now=T0, write=False)
        self.assertEqual(r["verdict"], "REFUSED")
        self.assertIn(key, r["failing_items"])
        good5 = json.load(open(FN.run("cf-v5", fixture=self.fx, now=T0)["proposal"], encoding="utf-8"))
        self.assertNotIn(key, [it["key"] for it in good5["items"]])


# ---------------------------------------------------------------- written AFTER the review (2026-12-20), one per fixed finding
def live_fetcher(a, b):
    boards = {"fixture-a": a, "fixture-b": b}

    def f(url, timeout):
        for name, body in boards.items():
            if f"/boards/{name}/jobs" in url:
                return (200, json.dumps(gh_board(body)).encode()) if body is not None else (500, b"")
        return (200, b"{}")
    return f


OK = staticmethod(lambda u, t: (200, b"{}"))


class ReviewFixes(Root):
    def live(self, name, a, b, rules="v5"):
        return FN.run(name, fetcher=live_fetcher(a, b), now=T0, rules=rules)["proposal"]

    def test_f3_approved_path_live_mode(self):
        p = self.live("x3", [good(1)], [good(2)])
        self.secret()
        self.decide(p, decision="approve")
        r = FN.check(p, now=T0, write=True, fetcher=lambda u, t: (200, b"{}"))
        self.assertEqual(r["verdict"], "APPROVED", r["reasons"])
        self.assertTrue(os.path.exists(os.path.join(os.path.dirname(p), "approved-shortlist.md")))

    def test_f1_forged_record_refused(self):
        p = self.live("x1", [good(1)], [good(2)])
        self.secret()
        fp = FN.rjson(p)["fingerprint"]
        os.makedirs(FN.path("runs", "approvals"), exist_ok=True)
        FN.wjson(FN.path("runs", "approvals", "x1-forged.json"),
                 {"run": "x1", "fingerprint": fp, "decision": "approve", "by": "yudan", "at": FN.utc(T0), "note": "",
                  "passphrase_id": FN.rjson(FN.secret_path())["hash"][:12], "rejected_items": [], "proof": "0" * 64})
        r = FN.check(p, now=T0, write=False, fetcher=lambda u, t: (200, b"{}"))
        self.assertEqual(r["verdict"], "REFUSED")
        self.assertTrue(any("proof" in x for x in r["reasons"]))

    def test_f1_altered_note_refused(self):
        p = self.live("x1b", [good(1)], [good(2)])
        self.secret()
        out, _ = self.decide(p, decision="approve")
        rec = FN.rjson(out)
        rec["note"] = "changed later"
        FN.wjson(out, rec)
        self.assertEqual(FN.check(p, now=T0, write=False, fetcher=lambda u, t: (200, b"{}"))["verdict"], "REFUSED")

    def test_f2_new_passphrase_needs_old(self):
        self.secret()
        with self.assertRaises(Refused):
            FN.set_passphrase("yudan", ask=lambda prompt="": "another phrase 123", interactive=True)
        answers = iter([PASS, "another phrase 123", "another phrase 123"])
        FN.set_passphrase("yudan", ask=lambda prompt="": next(answers), interactive=True)

    def test_f9_v4_proposal_not_approvable(self):
        p = self.live("x9", [good(1)], [good(2)], rules="v4")
        self.secret()
        self.decide(p, decision="approve")
        r = FN.check(p, now=T0, write=False, fetcher=lambda u, t: (200, b"{}"))
        self.assertEqual(r["verdict"], "REFUSED")
        self.assertTrue(any("rules v4" in x for x in r["reasons"]))

    def test_f10_missing_board_is_partial(self):
        p = self.live("x10", [good(1)], None)
        d = FN.rjson(p)
        self.assertTrue(d["scope"]["partial"])
        self.assertEqual(d["scope"]["boards_not_read"], ["greenhouse/fixture-b"])

    def test_f12_unchecked_stay_in_queue(self):
        self.boards([good(i) for i in range(1, 9)], [])
        out = FN.run("x12", fixture=self.fx, now=T0, limits={"max_lookups": 4})
        d = FN.rjson(out["proposal"])
        self.assertFalse(any("not-checked" in " ".join(v) for v in d["skipped"].values()))
        self.assertEqual(d["queue"]["count"], 4)
        self.assertEqual(out["exit"], "budget-exhausted")

    def test_f18_reject_items_only_with_refuse(self):
        self.boards([good(1), good(2)], [])
        p = FN.run("x18", fixture=self.fx, now=T0)["proposal"]
        self.secret()
        for d in ("escalate", "defer"):
            with self.assertRaises(Refused):
                self.decide(p, decision=d, reject_items=[1])


if __name__ == "__main__":
    unittest.main()
