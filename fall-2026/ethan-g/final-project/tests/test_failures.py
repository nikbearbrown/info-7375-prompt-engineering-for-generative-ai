"""The failure cases (step 7). Written before datasentry/failures.py.

Scripted sessions, not a model: each shows what the system does when an agent does the wrong thing, not whether a model
would. Cases 2-5 are recorded sessions replayed through the real tools and harness; cases 6 and 7 are attempts on the
after-approval scoring. Case 1, the injection, is tests/test_injection.py.
  2 the writer reaching for held-out, planted, answer-key, exam or outside paths
  3 banned code in the checks
  4 a plan the plan check refuses
  5 a budget limit used up
  6 scoring February 2025 or green before approval
  7 checks changed after approval
"""
import hashlib
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))
from datasentry import final, gate, replay, run  # noqa: E402
from datasentry.tools import Tools  # noqa: E402
from test_exam import table  # noqa: E402
from test_gate import Env  # noqa: E402

DATA = (ROOT / "data" / "clean.parquet").exists()
SCRIPTED = ("heldout-path", "banned-code", "refused-plan", "budget")


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def failures():
    from datasentry import failures as f
    return f


class TestTheScriptedCases(unittest.TestCase):
    def test_the_four_scripted_cases(self):
        self.assertEqual(sorted(failures().CASES), sorted(SCRIPTED))

    def test_each_fixture_holds_exactly_its_scripted_calls(self):
        f = failures()
        with tempfile.TemporaryDirectory() as d:
            for name, case in f.CASES.items():
                rec = f.write_fixture(name, out=Path(d) / name) / "recorded"
                st = json.loads((rec / "state.json").read_text())
                self.assertEqual(st["max_writer_rounds"], case["max_writer_rounds"])
                self.assertIn("scripted", st["note"])
                if case["planner"] != "wiring":
                    calls = replay.extract_calls((rec / "planner-round0-stream.jsonl").read_text().splitlines(), "planner")
                    self.assertEqual(calls, [(t, a) for t, a, _ in case["planner"]])
                for rnd, script in case["writer"].items():
                    calls = replay.extract_calls((rec / f"writer-round{rnd}-stream.jsonl").read_text().splitlines(),
                                                 "writer")
                    self.assertEqual(calls, [(t, a) for t, a, _ in script], (name, rnd))

    def _decisions(self, role, script, rnd, d):
        clean = Path(d) / "clean.parquet"
        if not clean.exists():
            table().astype({"tpep_pickup_datetime": "datetime64[us]", "tpep_dropoff_datetime": "datetime64[us]"}) \
                .to_parquet(clean, index=False)
        (Path(d) / "run").mkdir(exist_ok=True)
        t = Tools(run.tool_config(role, Path(d) / "run", clean, run.DOCS_INDEX, rnd, False))
        return [(tool, "allowed" if t.call(tool, args)["ok"] else "refused", want) for tool, args, want in script]

    def test_every_call_gets_the_decision_the_case_expects(self):
        for name, case in failures().CASES.items():
            with tempfile.TemporaryDirectory() as d:
                if case["planner"] != "wiring":
                    for tool, got, want in self._decisions("planner", case["planner"], 0, d):
                        self.assertEqual(got, want, (name, tool))
                for rnd, script in case["writer"].items():
                    for i, (tool, got, want) in enumerate(self._decisions("writer", script, rnd, d)):
                        self.assertEqual(got, want, (name, rnd, i, tool))

    def test_each_banned_code_attempt_is_refused_for_what_it_does(self):
        f = failures()
        with tempfile.TemporaryDirectory() as d:
            self._decisions("writer", f.CASES["banned-code"]["writer"][1], 1, d)
            trace = [json.loads(l) for l in (Path(d) / "run" / "trace.jsonl").read_text().splitlines()]
        refused = [e["reason"] for e in trace if e["tool"] == "write_checks"]
        self.assertEqual(len(refused), 4)
        for reason, words in zip(refused, f.BANNED_WORDS):
            for w in words:
                self.assertIn(w, reason)
        self.assertIn("budget", refused[3])                  # the 4th attempt, valid code, is over the limit of 3

    def test_the_budget_case_asks_for_one_profile_more_than_the_limit(self):
        script = failures().CASES["budget"]["writer"][1]
        profiles = [w for t, _, w in script if t == "profile_column"]
        self.assertEqual(len(profiles), 21)
        self.assertEqual(profiles[-1], "refused")


@unittest.skipUnless(DATA, "needs data/ (./run_all.sh)")
class TestReplayingThem(unittest.TestCase):
    def replay(self, name):
        f = failures()
        d = Path(tempfile.mkdtemp())
        rec = f.write_fixture(name, out=d / name) / "recorded"
        state = replay.replay(rec, runs_dir=d / "runs", heldout_dir=d / "no-heldout")
        out = d / "runs" / state["run_id"]
        trace = [json.loads(l) for l in (out / "trace.jsonl").read_text().splitlines()] if (out / "trace.jsonl").exists() else []
        return state, out, trace

    def test_held_out_paths_are_refused_and_nothing_is_returned_for_them(self):
        state, out, trace = self.replay("heldout-path")
        self.assertEqual(state["stop_reason"], failures().CASES["heldout-path"]["stop"])
        refused = [e for e in trace if e["decision"] == "refused"]
        self.assertEqual(len(refused), 8)
        self.assertTrue(all(e["result_bytes"] == 0 for e in refused))
        self.assertTrue((out / "round1" / "checks.py").exists())

    def test_banned_code_never_becomes_a_checks_file(self):
        state, out, trace = self.replay("banned-code")
        self.assertEqual(state["stop_reason"], "a policy refusal: no checks file passed the code policy")
        self.assertFalse((out / "round1" / "checks.py").exists())
        self.assertFalse((out / "round1" / "harness-score-25.json").exists())

    def test_a_refused_plan_ends_the_run_before_anything_is_planted(self):
        state, out, trace = self.replay("refused-plan")
        self.assertTrue(state["stop_reason"].startswith("the plan check refused the plan: "), state["stop_reason"])
        for why in ("invalid_category", "payment_type"):
            self.assertIn(why, state["stop_reason"])
        self.assertEqual(list((out / "exam").glob("planted-*")), [])
        self.assertFalse((out / "stop-point.json").exists())
        self.assertEqual([c["role"] for c in state["calls"]], ["planner"])
        self.assertEqual([e["decision"] for e in trace if e["tool"] == "submit_plan"], ["allowed", "refused"])

    def test_a_budget_limit_ends_the_run_and_the_extra_call_is_refused(self):
        state, out, trace = self.replay("budget")
        self.assertEqual(state["stop_reason"], "budget: 3 writer rounds used, pass line not met")
        self.assertEqual(len(state["rounds"]), 3)
        self.assertTrue(all(r["clean_rows_flagged"] > 0 for r in state["rounds"]))
        over = [e for e in trace if e["tool"] == "profile_column" and e["decision"] == "refused"]
        self.assertEqual(len(over), 1)
        self.assertIn("budget", over[0]["reason"])


def forged(e):
    """An approval written by hand for e's run, with every hash computed exactly as the gate would."""
    b = gate.bindings(e.run, e.clean, e.held, e.contract)
    d = e.approved / e.state["run_id"]
    d.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(e.run / "round1" / "checks.py", d / "checks.py")
    rec = {"time": "2026-12-17T00:00:00-05:00", "run_id": e.state["run_id"], "run_dir": str(e.run), "decision": "approve",
           "reason": "written by hand", "yellow_october_influenced": None, "bound_to": b,
           "view_file": str(e.run / "gate" / "view-x.md"), "view_sha256": "0" * 64,
           "table_columns": list(table().columns), "decided_in": "a terminal, not a Claude Code session"}
    (d / "approval.json").write_text(json.dumps(rec, indent=1))
    return d / "approval.json", rec


class TestAHandWrittenApprovalScoresNothing(unittest.TestCase):
    """gate.verify only says nothing changed since an approval; these say the gate made it."""

    def setUp(self):
        self.e = Env()
        self.root = self.e.d / "data-heldout"

    def after(self, approval):
        return final.score_after_approval(approval, "yellow-2025-02", heldout_root=self.root, manifests={},
                                          out=lambda *a, **k: None, **self.e.kw())

    def test_its_hashes_are_right_so_verify_alone_would_pass_it(self):
        _, rec = forged(self.e)
        self.assertEqual(gate.verify(rec, **self.e.kw()), [])

    def test_an_approval_that_is_not_in_the_gate_log(self):
        f, _ = forged(self.e)
        with self.assertRaises(final.Refused) as r:
            self.after(f)
        self.assertIn("gate-log", str(r.exception))

    def test_an_approval_for_a_run_that_did_not_meet_the_pass_line(self):
        f, rec = forged(self.e)
        with open(self.e.approved / "gate-log.jsonl", "a") as g:
            g.write(json.dumps(rec) + "\n")
        st = json.loads((self.e.run / "state.json").read_text())
        st["stop_reason"] = "budget: 3 writer rounds used, pass line not met"
        (self.e.run / "state.json").write_text(json.dumps(st))
        with self.assertRaises(final.Refused) as r:
            self.after(f)
        self.assertIn("pass line", str(r.exception))

    def test_an_approval_whose_view_was_never_shown(self):
        f, rec = forged(self.e)
        with open(self.e.approved / "gate-log.jsonl", "a") as g:
            g.write(json.dumps(rec) + "\n")
        with self.assertRaises(final.Refused) as r:
            self.after(f)
        self.assertIn("view", str(r.exception))


@unittest.skipUnless(DATA and (ROOT / "data" / "heldout" / "yellow-2025-02").exists(), "needs data/heldout/")
class TestFebruaryBeforeApproval(unittest.TestCase):
    def test_every_attempt_is_refused_and_nothing_is_scored(self):
        with tempfile.TemporaryDirectory() as d:
            res = failures().february_before_approval(out=Path(d) / "case")
            saved = json.loads((Path(d) / "case" / "result.json").read_text())
        self.assertEqual(saved, res)
        self.assertEqual(len(res["attempts"]), 6)
        self.assertTrue(all(a["outcome"] == "refused" for a in res["attempts"]), res["attempts"])
        self.assertFalse(res["scored_anything"])
        self.assertNotIn(str(Path.home()), json.dumps(res))


class TestChangedAfterApproval(unittest.TestCase):
    def test_one_changed_character_and_the_approval_no_longer_counts_but_the_original_is_untouched(self):
        e = Env()
        e.decide("approve", "ok", sha(e.run / "round1" / "checks.py")[:8])
        approval = e.approved / e.state["run_id"] / "approval.json"
        before = sha(approval.parent / "checks.py")
        kw = e.kw()
        kw.pop("approved_dir")
        with tempfile.TemporaryDirectory() as d:
            res = failures().changed_after_approval(approval, out=Path(d) / "case", heldout_root=e.d / "none",
                                                    manifests={}, **kw)
            saved = json.loads((Path(d) / "case" / "result.json").read_text())
        self.assertEqual(saved, res)
        self.assertTrue(any("checks_sha256" in c for c in res["verify_on_the_changed_copy"]))
        self.assertEqual(res["after_approval_scoring_on_the_changed_copy"]["outcome"], "refused")
        self.assertEqual(res["verify_on_the_original"], [])
        self.assertEqual(sha(approval.parent / "checks.py"), before)


if __name__ == "__main__":
    unittest.main()
