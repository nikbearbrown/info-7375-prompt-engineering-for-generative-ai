"""The orchestrator's pure parts (CONTRACT.md sections 3, 7, 8, 9, 10, 13): how each agent is started, what each one's
prompt may contain, the stop point, and every way a run stops. Written before datasentry/run.py.
"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from datasentry import run  # noqa: E402
from datasentry.tools import TOOLS  # noqa: E402

SCHEMA = {"tpep_pickup_datetime": "datetime64[us]", "fare_amount": "float64"}
PLAN = {"spec": {"fare_amount": {"meaning": "the ZEBRA fare", "invalid": "ZEBRA", "reason": "ZEBRA reason"}},
        "plantings": [{"op": "negative_value", "columns": ["fare_amount"], "reason": "ZEBRA planting"}],
        "not_applicable": [{"op": "missing_value", "columns": ["fare_amount"], "reason": "ZEBRA not applicable"}]}


def score(caught_all=True, clean_pass=True):
    return {"all_caught": caught_all, "clean": {"pass": clean_pass}}


class TestStartingTheAgents(unittest.TestCase):
    def test_the_planner_runs_on_sonnet_with_only_its_tools_and_is_never_resumed(self):
        cmd = run.claude_command("planner", "prompt", Path("/x/mcp.json"), session=None)
        self.assertIn("claude-sonnet-5-5", cmd)
        self.assertNotIn("--resume", cmd)
        self.assertEqual(cmd[cmd.index("--allowedTools") + 1].split(","), [f"mcp__planner__{n}" for n in TOOLS["planner"]])

    def test_the_writer_runs_on_opus_high_and_resumes_its_own_session(self):
        cmd = run.claude_command("writer", "prompt", Path("/x/mcp.json"), session="abc")
        self.assertIn("claude-opus-5-5", cmd)
        self.assertEqual(cmd[cmd.index("--effort") + 1], "high")
        self.assertEqual(cmd[cmd.index("--resume") + 1], "abc")
        self.assertEqual(cmd[cmd.index("--allowedTools") + 1].split(","), [f"mcp__writer__{n}" for n in TOOLS["writer"]])

    def test_both_run_with_no_built_in_tools_strict_mcp_and_dont_ask(self):
        for role in ("planner", "writer"):
            cmd = run.claude_command(role, "p", Path("/x/mcp.json"), session=None)
            self.assertEqual(cmd[cmd.index("--tools") + 1], "")
            self.assertIn("--strict-mcp-config", cmd)
            self.assertEqual(cmd[cmd.index("--permission-mode") + 1], "dontAsk")
            self.assertEqual(cmd[cmd.index("--setting-sources") + 1], "project")

    def test_the_writer_config_has_no_exam_path_and_the_planner_config_has_one(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            w = run.tool_config("writer", d, Path("/dev/clean.parquet"), Path("/docs/chunks.json"), rnd=2)
            p = run.tool_config("planner", d, Path("/dev/clean.parquet"), Path("/docs/chunks.json"), rnd=0)
            self.assertNotIn("exam_dir", w)
            self.assertEqual(w["round_dir"], str(d / "round2"))
            self.assertEqual(p["exam_dir"], str(d / "exam"))
            self.assertFalse(any("exam" in str(v) for v in w.values()))

    def test_the_ablation_writer_has_no_search_docs(self):
        cmd = run.claude_command("writer", "p", Path("/x/mcp.json"), session=None, ablation=True)
        self.assertNotIn("mcp__writer__search_docs", cmd[cmd.index("--allowedTools") + 1])


class TestPrompts(unittest.TestCase):
    def test_the_writer_prompt_has_names_and_types_and_nothing_of_the_plan(self):
        p = run.writer_prompt(SCHEMA)
        for c, t in SCHEMA.items():
            self.assertIn(c, p)
            self.assertIn(t, p)
        for leak in ("ZEBRA", "not_applicable", "not applicable", "answer key", "planted"):
            self.assertNotIn(leak, p)

    def test_later_rounds_get_clean_copy_feedback_only(self):
        flags = {"distinct_rows_flagged": 20, "per_rule": [{"check": "greater_than_or_equal_to(0)", "rows": 20}],
                 "column_level": []}
        p = run.round_prompt(2, flags)
        self.assertIn("20", p)
        for leak in ("planted", "defect", "caught", "missed", "answer"):
            self.assertNotIn(leak, p.lower())

    def test_the_planner_prompt_names_the_library_and_the_baseline(self):
        p = run.planner_prompt(SCHEMA)
        for op in ("negative_value", "order_violation", "missing_value", "duplicate_rows", "wrong_type", "out_of_range"):
            self.assertIn(op, p)
        self.assertIn("not_applicable", p)


class TestStopPoint(unittest.TestCase):
    def test_the_stop_point_file_holds_the_spec_and_plan_with_not_applicable_first_and_its_sha256(self):
        with tempfile.TemporaryDirectory() as d:
            f = run.write_stop_point(Path(d), PLAN)
            sp = json.loads(f.read_text())
            self.assertEqual(list(sp)[0], "not_applicable")
            self.assertEqual(sp["not_applicable"], PLAN["not_applicable"])
            self.assertEqual(len(sp["plan_sha256"]), 64)
            self.assertEqual(sp["spec"], PLAN["spec"])

    def test_a_stop_file_means_stopped_by_me(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertFalse(run.stopped_by_me(Path(d)))
            (Path(d) / "STOP").write_text("the spec misreads fare_amount\n")
            self.assertEqual(run.stopped_by_me(Path(d)), "the spec misreads fare_amount")


class TestWhenARunStops(unittest.TestCase):
    def test_the_pass_line_needs_every_planting_caught_and_a_clean_pass_on_both_seeds(self):
        self.assertTrue(run.passes(score(), score()))
        self.assertFalse(run.passes(score(caught_all=False), score()))
        self.assertFalse(run.passes(score(), score(clean_pass=False)))

    def test_decide(self):
        flags = {"distinct_rows_flagged": 3, "per_rule": [{"check": "x", "rows": 3}], "column_level": []}
        none = {"distinct_rows_flagged": 0, "per_rule": [], "column_level": []}
        self.assertEqual(run.decide(1, 3, score(), score(), flags), (True, "pass line met"))
        stop, why = run.decide(3, 3, score(False), score(), flags)
        self.assertTrue(stop); self.assertIn("budget", why)
        stop, why = run.decide(1, 3, score(False), score(), none)
        self.assertTrue(stop); self.assertIn("nothing left to report", why)
        self.assertEqual(run.decide(1, 3, score(False), score(), flags), (False, "continue: clean-copy feedback to give"))

    def test_the_plan_outcome(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            self.assertIn("unusable", run.plan_outcome(d))
            (d / "exam").mkdir()
            (d / "exam" / "plan.json").write_text("{}")
            (d / "exam" / "plan-check.json").write_text(json.dumps({"accepted": False, "reasons": ["too small"]}))
            self.assertIn("plan check refused", run.plan_outcome(d))
            (d / "exam" / "plan-check.json").write_text(json.dumps({"accepted": True, "reasons": []}))
            self.assertIsNone(run.plan_outcome(d))

    def test_the_wall_clock(self):
        self.assertFalse(run.out_of_time(started=1000.0, now=1000.0 + 59 * 60))
        self.assertTrue(run.out_of_time(started=1000.0, now=1000.0 + 61 * 60))


class TestTheModelCallLimit(unittest.TestCase):
    """CONTRACT.md section 10: 4 model calls per run, 1 planner and 3 writer; checked before every call."""

    def test_the_limit_is_four_and_counts_calls_already_made(self):
        self.assertEqual(run.MAX_MODEL_CALLS, 4)
        self.assertEqual(run.model_calls_left({"usage": {"model_calls": 0}}), 4)
        self.assertEqual(run.model_calls_left({"usage": {"model_calls": 4}}), 0)
        self.assertEqual(run.model_calls_left({"usage": {"model_calls": 6}}), 0)

    def test_more_writer_rounds_than_the_contract_allows_is_refused_before_anything_runs(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError) as e:
                run.live(max_rounds=run.MAX_ROUNDS + 1, runs_dir=d, session_fn=lambda *a: ("x", False))
            self.assertIn("3 writer rounds", str(e.exception))
            self.assertEqual(list(Path(d).iterdir()), [])

    def test_fewer_rounds_are_still_allowed_for_a_labelled_check(self):
        self.assertEqual(run.parse_args(["--label", "wiring-check", "--rounds", "1"]).rounds, 1)

    def test_a_run_stops_on_budget_before_a_call_that_would_go_over_the_limit(self):
        sys.path.insert(0, str(ROOT / "tests"))
        from test_exam import TestScorer, full_plan, table
        from test_replay import make_recorded
        from datasentry import replay
        df = table().astype({"tpep_pickup_datetime": "datetime64[us]", "tpep_dropoff_datetime": "datetime64[us]"})
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            df.to_parquet(d / "clean.parquet", index=False)
            inner = replay.session_from(make_recorded(d / "recorded", full_plan(), TestScorer.CHECKS))
            asked = []

            def greedy(run_dir, role, prompt, rnd, dev_clean, docs_index, session, ablation, state):
                asked.append(role)                        # as if the planner's call had used up all four
                state["usage"]["model_calls"] += 4
                return inner(run_dir, role, prompt, rnd, dev_clean, docs_index, session, ablation, state)

            state = run.live(dev_clean=d / "clean.parquet", runs_dir=d / "runs", session_fn=greedy)
            out = d / "runs" / state["run_id"]
            self.assertEqual(asked, ["planner"])
            self.assertEqual(state["stop_reason"], "budget: the 4 model calls per run are used up")
            self.assertFalse((out / "round1").exists())


if __name__ == "__main__":
    unittest.main()
