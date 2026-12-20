"""Harness errors (CONTRACT.md sections 11 and 13), from the first controlled-failure run, runs/2026-12-17_193639_
controlled-failure. Written before the fix.

--dev-clean was given as a relative path. The tool server runs in an empty temporary folder, so every tool that reads
the table failed; the failures were missing from the trace, and the run stopped as "the planner's reply is unusable"
instead of as a harness error. Now:
  - every path in a tool configuration is absolute, whatever the command line was given;
  - a tool that fails unexpectedly is written to the trace (decision "error"), still counts, and the agent is told only
    that the tool failed;
  - a run whose agent hit a tool error stops as a harness error, never as anything else.
"""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))
from datasentry import exam, replay, run  # noqa: E402
from datasentry.tools import Tools  # noqa: E402
from test_exam import TestScorer, full_plan, table  # noqa: E402
from test_replay import make_recorded  # noqa: E402


def dt_table():
    return table().astype({"tpep_pickup_datetime": "datetime64[us]", "tpep_dropoff_datetime": "datetime64[us]"})


class TestEveryPathIsAbsolute(unittest.TestCase):
    def test_relative_paths_become_absolute_in_the_tool_configuration(self):
        here = os.getcwd()
        d = Path(tempfile.mkdtemp())
        (d / "data").mkdir()
        dt_table().to_parquet(d / "data" / "clean.parquet", index=False)
        try:
            os.chdir(d)
            cfg = run.tool_config("planner", "runs/r", "data/clean.parquet", "docs/chunks.json", 0)
        finally:
            os.chdir(here)
        for k in ("run_dir", "dev_clean", "docs_index", "trace", "exam_dir"):
            self.assertTrue(Path(cfg[k]).is_absolute(), (k, cfg[k]))
        self.assertEqual(Path(cfg["dev_clean"]).resolve(), (d / "data" / "clean.parquet").resolve())

    def test_the_tools_still_work_from_another_folder(self):
        here = os.getcwd()
        d, elsewhere = Path(tempfile.mkdtemp()), Path(tempfile.mkdtemp())
        (d / "data").mkdir()
        (d / "runs" / "r").mkdir(parents=True)
        dt_table().to_parquet(d / "data" / "clean.parquet", index=False)
        try:
            os.chdir(d)
            cfg = run.tool_config("planner", "runs/r", "data/clean.parquet", "none.json", 0)
            os.chdir(elsewhere)                       # where the tool server actually runs: an empty folder
            r = Tools(cfg).call("profile_column", {"name": "fare_amount"})
        finally:
            os.chdir(here)
        self.assertTrue(r["ok"], r)

    def test_a_live_run_given_a_relative_clean_copy_passes_absolute_paths_to_the_agents(self):
        here = os.getcwd()
        d = Path(tempfile.mkdtemp())
        (d / "data").mkdir()
        dt_table().to_parquet(d / "data" / "clean.parquet", index=False)
        seen = []

        def session(run_dir, role, prompt, rnd, dev_clean, docs_index, s, ablation, state):
            seen.append(Path(dev_clean))
            return "x", False

        try:
            os.chdir(d)
            run.live(dev_clean="data/clean.parquet", runs_dir=d / "runs", session_fn=session, heldout_dir=d / "none")
        finally:
            os.chdir(here)
        self.assertTrue(seen and all(p.is_absolute() for p in seen), seen)


class TestAToolErrorIsRecorded(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp())
        self.cfg = {"role": "planner", "run_dir": str(self.d), "dev_clean": str(self.d / "missing.parquet"),
                    "trace": str(self.d / "trace.jsonl"), "round": 0, "exam_dir": str(self.d / "exam")}
        self.r = Tools(self.cfg).call("profile_column", {"name": "fare_amount"})
        self.trace = [json.loads(l) for l in (self.d / "trace.jsonl").read_text().splitlines()]

    def test_it_is_in_the_trace_with_what_went_wrong(self):
        self.assertEqual(len(self.trace), 1)
        self.assertEqual(self.trace[0]["decision"], "error")
        self.assertIn("FileNotFoundError", self.trace[0]["reason"])

    def test_it_still_counts(self):
        self.assertEqual(json.loads((self.d / "usage-planner.json").read_text())["profile_column"], 1)

    def test_the_agent_is_told_only_that_the_tool_failed(self):
        self.assertFalse(self.r["ok"])
        self.assertIn("failed", self.r["error"])
        self.assertNotIn(str(self.d), json.dumps(self.r))
        self.assertNotIn("FileNotFoundError", json.dumps(self.r))


class TestARunWithAToolErrorStopsAsAHarnessError(unittest.TestCase):
    def _run(self, broken_role):
        d = Path(tempfile.mkdtemp())
        dt_table().to_parquet(d / "clean.parquet", index=False)
        (d / "held").mkdir()
        dt_table().to_parquet(d / "held" / "clean.parquet", index=False)
        exam.plant(dt_table(), full_plan(), 1026, d / "held" / "planted")
        inner = replay.session_from(make_recorded(d / "rec", full_plan(), TestScorer.CHECKS))

        def session(run_dir, role, prompt, rnd, dev_clean, docs_index, s, ablation, state):
            if role == broken_role:                   # one call to a tool that fails, as in the first run
                Tools(dict(run.tool_config(role, run_dir, d / "missing.parquet", docs_index, rnd))).call(
                    "profile_column", {"name": "fare_amount"})
            return inner(run_dir, role, prompt, rnd, dev_clean, docs_index, s, ablation, state)

        return run.live(dev_clean=d / "clean.parquet", runs_dir=d / "runs", session_fn=session, heldout_dir=d / "held",
                        version=1)      # a harness test, on a version 1 recording: version 2's rules aren't its subject

    def test_a_tool_error_in_the_planners_session(self):
        state = self._run("planner")
        self.assertTrue(state["stop_reason"].startswith("a harness error: "), state["stop_reason"])
        self.assertIn("profile_column", state["stop_reason"])
        self.assertEqual(state["rounds"], [])

    def test_a_tool_error_in_a_writer_round(self):
        state = self._run("writer")
        self.assertTrue(state["stop_reason"].startswith("a harness error: "), state["stop_reason"])
        self.assertNotIn("heldout_before_gate", state)          # never scored on the frozen set

    def test_no_tool_error_means_the_run_goes_on_as_before(self):
        self.assertEqual(self._run("nobody")["stop_reason"], "pass line met")


if __name__ == "__main__":
    unittest.main()
