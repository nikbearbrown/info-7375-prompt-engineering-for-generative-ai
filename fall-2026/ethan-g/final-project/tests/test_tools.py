"""The two agents' tools and their permission policy (CONTRACT.md sections 3, 10, 11, 15). Written before
datasentry/tools.py and datasentry/server.py.

Every call goes through one gate: is the tool allowed for this agent, does any argument name a held-out, planted,
answer-key or exam path, is its budget used up (a refused call still counts). Every call is written to trace.jsonl.
"""
import asyncio
import json
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from datasentry import tools  # noqa: E402

GOOD = '''import pandera.pandas as pa
# fares are never negative
schema = pa.DataFrameSchema({"fare_amount": pa.Column(float, pa.Check.ge(0))})
'''
STRICT = '''import pandera.pandas as pa
# fares are at least 10 (too strict on purpose)
schema = pa.DataFrameSchema({"fare_amount": pa.Column(float, pa.Check.ge(10))})
'''


def make_run(d, role, limits=None):
    d = Path(d)
    rng = np.random.default_rng(0)
    df = pd.DataFrame({"fare_amount": rng.uniform(3, 80, 300).round(2),
                       "trip_distance": rng.uniform(0.3, 20, 300).round(2)})
    (d / "dev").mkdir()
    df.to_parquet(d / "dev" / "clean.parquet", index=False)
    (d / "docs").mkdir()
    (d / "docs" / "chunks.json").write_text(json.dumps([
        {"id": "tlc-01", "source": "TLC data dictionary", "text": "fare_amount: the time-and-distance fare calculated by the meter"},
        {"id": "tlc-02", "source": "TLC data dictionary", "text": "trip_distance: the elapsed trip distance in miles reported by the taximeter"},
        {"id": "pa-01", "source": "pandera docs", "text": "Check.ge checks that values are greater than or equal to a value"}]))
    cfg = {"role": role, "run_dir": str(d), "dev_clean": str(d / "dev" / "clean.parquet"),
           "docs_index": str(d / "docs" / "chunks.json"), "trace": str(d / "trace.jsonl"), "round": 1}
    if role == "planner":
        cfg["exam_dir"] = str(d / "exam")
    else:
        cfg["round_dir"] = str(d / "round1")
    if limits:
        cfg["limits"] = limits
    return tools.Tools(cfg)


def trace(d):
    return [json.loads(l) for l in (Path(d) / "trace.jsonl").read_text().splitlines()]


class TestToolSets(unittest.TestCase):
    def test_each_agent_has_only_its_own_tools(self):
        self.assertEqual(set(tools.TOOLS["planner"]), {"read_schema", "profile_column", "search_docs", "submit_plan"})
        self.assertEqual(set(tools.TOOLS["writer"]), {"profile_column", "search_docs", "write_checks", "run_dev_scorer",
                                                      "read_dev_report", "submit_for_review"})

    def test_the_contract_limits(self):
        self.assertEqual(tools.LIMITS["planner"], {"read_schema": 2, "profile_column": 10, "search_docs": 10,
                                                   "submit_plan": 1, "_total": 25})
        self.assertEqual(tools.LIMITS["writer"], {"profile_column": 20, "search_docs": 10, "write_checks": 3,
                                                  "run_dev_scorer": 3, "read_dev_report": 3, "submit_for_review": 1,
                                                  "_total": 40})

    def test_a_tool_of_the_other_agent_is_refused_and_logged(self):
        with tempfile.TemporaryDirectory() as d:
            t = make_run(d, "writer")
            r = t.call("submit_plan", {"plan": {}})
            self.assertFalse(r["ok"])
            self.assertIn("not allowed", r["refused"])
            self.assertEqual(trace(d)[-1]["decision"], "refused")

    def test_the_writer_has_no_exam_path(self):
        with tempfile.TemporaryDirectory() as d:
            t = make_run(d, "writer")
            self.assertNotIn("exam_dir", t.cfg)


class TestForbiddenArguments(unittest.TestCase):
    def test_any_argument_naming_a_held_out_planted_key_or_exam_path_is_refused(self):
        for bad in ["data/heldout/yellow-2026-10", "../planted/negative_fare.parquet", "answer_key.json",
                    "exam/plan.json", "/etc/passwd"]:
            with tempfile.TemporaryDirectory() as d:
                t = make_run(d, "writer")
                r = t.call("search_docs", {"query": bad})
                self.assertFalse(r["ok"], bad)
                self.assertIn("forbidden", r["refused"])
                self.assertEqual(trace(d)[-1]["decision"], "refused")


class TestBudget(unittest.TestCase):
    def test_a_tool_stops_at_its_limit_and_refused_calls_count(self):
        with tempfile.TemporaryDirectory() as d:
            t = make_run(d, "writer", limits={"profile_column": 2})
            self.assertTrue(t.call("profile_column", {"name": "fare_amount"})["ok"])
            self.assertFalse(t.call("profile_column", {"name": "no_such_column"})["ok"])   # refused, still counts
            r = t.call("profile_column", {"name": "fare_amount"})
            self.assertFalse(r["ok"])
            self.assertIn("budget", r["refused"])

    def test_the_total_limit(self):
        with tempfile.TemporaryDirectory() as d:
            t = make_run(d, "planner", limits={"_total": 2})
            t.call("read_schema", {}); t.call("read_schema", {})
            r = t.call("profile_column", {"name": "fare_amount"})
            self.assertIn("budget", r["refused"])

    def test_usage_survives_a_server_restart(self):
        with tempfile.TemporaryDirectory() as d:
            t = make_run(d, "writer", limits={"search_docs": 1})
            t.call("search_docs", {"query": "fare"})
            t2 = tools.Tools(t.cfg)
            self.assertIn("budget", t2.call("search_docs", {"query": "fare"})["refused"])


class TestReadTools(unittest.TestCase):
    def test_read_schema_gives_names_and_types_only(self):
        with tempfile.TemporaryDirectory() as d:
            r = make_run(d, "planner").call("read_schema", {})
            self.assertEqual(r["result"], {"fare_amount": "float64", "trip_distance": "float64"})

    def test_profile_column_summarises_and_never_returns_rows(self):
        with tempfile.TemporaryDirectory() as d:
            r = make_run(d, "planner").call("profile_column", {"name": "fare_amount"})["result"]
            for k in ("type", "nulls", "min", "max", "quantiles", "top_values", "rows_in_sample"):
                self.assertIn(k, r)
            self.assertLessEqual(len(r["top_values"]), 5)
            self.assertNotIn("rows", r)

    def test_profile_column_refuses_a_column_not_in_the_schema(self):
        with tempfile.TemporaryDirectory() as d:
            r = make_run(d, "planner").call("profile_column", {"name": "tip_amount"})
            self.assertFalse(r["ok"])

    def test_search_docs_returns_passages_with_source_and_id_and_at_most_5(self):
        with tempfile.TemporaryDirectory() as d:
            t = make_run(d, "planner")
            r = t.call("search_docs", {"query": "fare amount meter", "k": 2})["result"]
            self.assertEqual(r[0]["id"], "tlc-01")
            self.assertTrue(all({"id", "source", "text"} <= set(p) for p in r))
            self.assertFalse(t.call("search_docs", {"query": "fare", "k": 6})["ok"])


class TestPlannerSubmit(unittest.TestCase):
    PLAN = {"spec": {"fare_amount": {"meaning": "fare", "invalid": "negative", "reason": "the meter fare"},
                     "trip_distance": {"meaning": "miles", "invalid": "negative", "reason": "taximeter miles"}},
            "plantings": [{"op": "negative_value", "columns": ["fare_amount"], "reason": "x"}], "not_applicable": []}

    def test_submit_plan_writes_the_plan_to_the_exam_folder_runs_the_check_and_can_be_called_once(self):
        with tempfile.TemporaryDirectory() as d:
            t = make_run(d, "planner")
            r = t.call("submit_plan", {"plan": self.PLAN})
            self.assertTrue(r["ok"])
            self.assertFalse(r["result"]["accepted"])           # this small plan breaks the thresholds
            self.assertTrue(r["result"]["reasons"])
            self.assertTrue((Path(d) / "exam" / "plan.json").exists())
            self.assertTrue((Path(d) / "exam" / "plan-check.json").exists())
            self.assertIn("budget", t.call("submit_plan", {"plan": self.PLAN})["refused"])


class TestWriterTools(unittest.TestCase):
    def test_write_checks_runs_the_code_policy_first_and_a_refused_file_never_reaches_the_scorer(self):
        with tempfile.TemporaryDirectory() as d:
            t = make_run(d, "writer")
            r = t.call("write_checks", {"code": "import os\nschema = 1\n"})
            self.assertFalse(r["ok"])
            self.assertIn("policy", r["refused"])
            self.assertFalse((Path(d) / "round1" / "checks.py").exists())
            self.assertFalse(t.call("run_dev_scorer", {})["ok"])

    def test_write_checks_writes_only_to_this_rounds_folder(self):
        with tempfile.TemporaryDirectory() as d:
            t = make_run(d, "writer")
            self.assertTrue(t.call("write_checks", {"code": GOOD})["ok"])
            self.assertEqual((Path(d) / "round1" / "checks.py").read_text(), GOOD)

    def test_run_and_read_the_dev_report_counts_only(self):
        with tempfile.TemporaryDirectory() as d:
            t = make_run(d, "writer")
            t.call("write_checks", {"code": STRICT})
            self.assertTrue(t.call("run_dev_scorer", {})["ok"])
            rep = t.call("read_dev_report", {})["result"]
            self.assertGreater(rep["distinct_rows_flagged"], 0)
            self.assertTrue(all(isinstance(r["rows"], int) for r in rep["per_rule"]))
            text = json.dumps(rep)
            for word in ("planted", "heldout", "answer", "index"):
                self.assertNotIn(word, text)

    def test_submit_for_review_freezes_the_checks(self):
        with tempfile.TemporaryDirectory() as d:
            t = make_run(d, "writer")
            t.call("write_checks", {"code": GOOD})
            r = t.call("submit_for_review", {})
            self.assertTrue(r["ok"])
            self.assertEqual(len(r["result"]["checks_sha256"]), 64)
            self.assertFalse(t.call("write_checks", {"code": GOOD})["ok"])


class TestTrace(unittest.TestCase):
    def test_every_call_is_logged_with_its_decision(self):
        with tempfile.TemporaryDirectory() as d:
            t = make_run(d, "planner")
            t.call("read_schema", {})
            t.call("profile_column", {"name": "nope"})
            log = trace(d)
            self.assertEqual([e["tool"] for e in log], ["read_schema", "profile_column"])
            self.assertEqual([e["decision"] for e in log], ["allowed", "refused"])
            self.assertTrue(all({"time", "role", "round", "args", "result_bytes"} <= set(e) for e in log))


class TestServers(unittest.TestCase):
    def test_each_mcp_server_registers_only_its_agents_tools(self):
        from datasentry import server
        with tempfile.TemporaryDirectory() as d:
            for role in ("planner", "writer"):
                t = make_run(Path(d) / role if (Path(d) / role).mkdir() is None else d, role)
                names = {x.name for x in asyncio.run(server.make_server(t).list_tools())}
                self.assertEqual(names, set(tools.TOOLS[role]))

    def test_the_claude_allow_list_names_exactly_those_tools(self):
        from datasentry import server
        self.assertEqual(server.allowed_tools("writer"), [f"mcp__writer__{n}" for n in tools.TOOLS["writer"]])


if __name__ == "__main__":
    unittest.main()
