"""Fixture replay: a recorded run's tool calls replayed through the same tools, with no model, so a stranger can run the
system without a Claude login. Written before datasentry/replay.py and the replay support in datasentry/run.py.
"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))
from datasentry import exam, replay, run  # noqa: E402
from test_exam import TestScorer, full_plan, table  # noqa: E402

WIRING = ROOT / "runs" / "2026-12-17_065110_wiring-check"


def tool_use(role, tool, inp):
    return json.dumps({"type": "assistant", "message": {"content": [
        {"type": "tool_use", "id": f"t-{tool}", "name": f"mcp__{role}__{tool}", "input": inp}]}})


def make_recorded(d, plan, code):
    d = Path(d)
    d.mkdir(parents=True)
    (d / "planner-round0-stream.jsonl").write_text("\n".join([
        json.dumps({"type": "system", "subtype": "init", "tools": []}),
        tool_use("planner", "read_schema", {}),
        tool_use("planner", "profile_column", {"name": "fare_amount"}),
        tool_use("planner", "submit_plan", {"plan": plan}),
        json.dumps({"type": "result", "result": "done", "session_id": "p1"})]) + "\n")
    (d / "writer-round1-stream.jsonl").write_text("\n".join([
        tool_use("writer", "write_checks", {"code": code}),
        tool_use("writer", "run_dev_scorer", {}),
        tool_use("writer", "read_dev_report", {}),
        tool_use("writer", "submit_for_review", {}),
        json.dumps({"type": "result", "result": "done", "session_id": "w1"})]) + "\n")
    return d


class TestExtractCalls(unittest.TestCase):
    def test_tool_calls_in_order_with_full_inputs(self):
        lines = [json.dumps({"type": "system", "subtype": "init"}),
                 tool_use("writer", "write_checks", {"code": "x" * 5000}),
                 json.dumps({"type": "user", "message": {"content": [{"type": "tool_result", "content": "ok"}]}}),
                 tool_use("writer", "submit_for_review", {})]
        calls = replay.extract_calls(lines, "writer")
        self.assertEqual([c[0] for c in calls], ["write_checks", "submit_for_review"])
        self.assertEqual(len(calls[0][1]["code"]), 5000)

    def test_another_agents_or_a_built_in_tool_is_ignored(self):
        lines = [tool_use("planner", "submit_plan", {"plan": {}}),
                 json.dumps({"type": "assistant", "message": {"content": [
                     {"type": "tool_use", "id": "b", "name": "Bash", "input": {"command": "ls"}}]}})]
        self.assertEqual(replay.extract_calls(lines, "writer"), [])


class TestReplayRun(unittest.TestCase):
    def test_a_replay_runs_the_whole_flow_with_no_model_and_marks_itself(self):
        df = table().astype({"tpep_pickup_datetime": "datetime64[us]", "tpep_dropoff_datetime": "datetime64[us]"})
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            df.to_parquet(d / "clean.parquet", index=False)
            held = d / "heldout"
            df.to_parquet((held.mkdir() or held) / "clean.parquet", index=False)
            exam.plant(df, full_plan(), 1026, held / "planted")
            rec = make_recorded(d / "recorded", full_plan(), TestScorer.CHECKS)
            (rec / "state.json").write_text(json.dumps({"dev_clean_sha256": run._sha(d / "clean.parquet"),
                                                        "docs_index": None, "max_writer_rounds": 3, "ablation": False}))
            state = replay.replay(rec, dev_clean=d / "clean.parquet", runs_dir=d / "runs", heldout_dir=held)
            self.assertEqual(state["mode"], "fixture")
            self.assertEqual(state["usage"]["model_calls"], 0)
            self.assertEqual(state["replayed_from"], "recorded")
            out = d / "runs" / state["run_id"]
            self.assertEqual((out / "round1" / "checks.py").read_text(), TestScorer.CHECKS)
            self.assertEqual(state["stop_reason"], "pass line met")
            self.assertIn("heldout_before_gate", state)
            self.assertTrue((out / "prompts" / "writer-round1.md").exists())
            self.assertNotIn("not_applicable", (out / "prompts" / "writer-round1.md").read_text())

    def test_a_replay_refuses_different_development_data(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            table().to_parquet(d / "clean.parquet", index=False)
            rec = make_recorded(d / "recorded", full_plan(), TestScorer.CHECKS)
            (rec / "state.json").write_text(json.dumps({"dev_clean_sha256": "0" * 64, "docs_index": None,
                                                        "max_writer_rounds": 3, "ablation": False}))
            with self.assertRaises(SystemExit) as e:
                replay.replay(rec, dev_clean=d / "clean.parquet", runs_dir=d / "runs")
            self.assertIn("development data", str(e.exception))


@unittest.skipUnless(WIRING.exists() and (ROOT / "data" / "clean.parquet").exists(), "needs data/ and the wiring check")
class TestReplayOfTheWiringCheck(unittest.TestCase):
    def test_replaying_the_live_wiring_check_reproduces_its_checks_and_scores(self):
        rec = json.loads((WIRING / "state.json").read_text())
        with tempfile.TemporaryDirectory() as d:
            state = replay.replay(WIRING, runs_dir=Path(d))
            self.assertEqual(state["rounds"][0]["checks_sha256"], rec["rounds"][0]["checks_sha256"])
            self.assertEqual(state["rounds"][0]["caught"], rec["rounds"][0]["caught"])
            self.assertEqual(state["plan_sha256"], rec["plan_sha256"])
            self.assertEqual(state["stop_reason"], rec["stop_reason"])


if __name__ == "__main__":
    unittest.main()
