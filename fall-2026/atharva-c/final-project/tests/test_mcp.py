"""MCP server (CONTRACT.md > MCP server). Written before sf/mcp_tools.py and sf/mcp_server.py exist.

Each test runs in a temporary project folder holding the dev slice, the fault files and the budget.
The held-out and reserve files there are dummy bytes: the policy must refuse them before reading.
"""

import asyncio
import json
import re
import shutil
import tempfile
import unittest
from pathlib import Path

from sf.policy import Policy, PolicyViolation

ROOT = Path(__file__).resolve().parent.parent
DEV_IDS = {f"D0{i}" for i in range(1, 9)}
TOOLS = {"list_faults", "score_suite", "explain_fault", "propose_suite"}


def make_root() -> Path:
    tmp = Path(tempfile.mkdtemp())
    (tmp / "data").mkdir()
    shutil.copy(ROOT / "data/dev_clean.parquet", tmp / "data/dev_clean.parquet")
    for f in ("heldout_clean.parquet", "reserve_clean.parquet"):
        (tmp / "data" / f).write_bytes(b"dummy: must never be read")
    shutil.copytree(ROOT / "faults", tmp / "faults")
    for f in ("budget.json", "owners.json"):
        shutil.copy(ROOT / f, tmp / f)
    return tmp


PT = {"id": "payment_type_codes", "type": "accepted_values", "column": "payment_type",
      "values": [0, 1, 2, 3, 4, 5, 6]}


class Base(unittest.TestCase):
    def setUp(self):
        from sf import mcp_tools as M
        self.M = M
        self.root = make_root()
        self.addCleanup(shutil.rmtree, self.root, True)


class Policy_(Base):
    def test_mcp_role_cannot_read_heldout_or_reserve(self):
        pol = Policy(self.root, "mcp")
        for p in ("data/heldout_clean.parquet", "data/reserve_clean.parquet", "data/HELDOUT_CLEAN.parquet"):
            with self.assertRaises(PolicyViolation, msg=p):
                pol.check_read(p)
        self.assertFalse(pol.sees_heldout())

    def test_mcp_role_writes_only_out(self):
        pol = Policy(self.root, "mcp")
        for p in ("approvals/approvals.jsonl", "dbt_project/tests/x.sql", "faults/catalogue.json", "budget.json"):
            with self.assertRaises(PolicyViolation, msg=p):
                pol.check_write(p)
        pol.check_write("out/mcp-x/a.json")


class Tools(Base):
    def test_list_faults_only_dev(self):
        r = self.M.list_faults(self.root)
        self.assertEqual({f["id"] for f in r["faults"]}, DEV_IDS)

    def test_score_suite_counts_and_label(self):
        r = self.M.score_suite(self.root, json.dumps([PT]))
        self.assertNotIn("error", r)
        self.assertIn("D04", r["tests"]["payment_type_codes"]["catches"])
        self.assertEqual(r["tests"]["payment_type_codes"]["clean_failing"], 0)
        self.assertEqual(r["dev_faults_total"], 8)
        self.assertGreaterEqual(r["dev_faults_caught"], 1)
        self.assertIn("not evidence", r["note"])

    def test_score_suite_accepts_tests_object(self):
        r = self.M.score_suite(self.root, json.dumps({"tests": [PT]}))
        self.assertNotIn("error", r)

    def test_score_suite_errors(self):
        bad = {
            "json": "{not json",
            "empty": "[]",
            "dupes": json.dumps([PT, PT]),
            "column": json.dumps([{**PT, "column": "nope"}]),
            "injection": json.dumps([{"id": "x", "type": "expression",
                                      "expr": "1=1; drop table trips"}]),
        }
        for name, text in bad.items():
            r = self.M.score_suite(self.root, text)
            self.assertIn("error", r, name)
            self.assertNotIn("Traceback", r["error"], name)

    def test_explain_dev_fault(self):
        r = self.M.explain_fault(self.root, "D04")
        self.assertNotIn("error", r)
        self.assertTrue(r["detectable"])
        self.assertEqual(r["column_changed"], "payment_type")

    def test_explain_refuses_heldout_fault(self):
        r = self.M.explain_fault(self.root, "H01")
        self.assertIn("error", r)

    def test_propose_writes_only_under_out(self):
        r = self.M.propose_suite(self.root, "t1")
        self.assertNotIn("error", r)
        self.assertTrue((self.root / "out/mcp-t1/proposal.json").exists())
        self.assertRegex(r["fingerprint"], r"^[0-9a-f]{64}$")
        self.assertIn("sf.approve", r["next_for_a_person"])
        self.assertFalse((self.root / "approvals").exists())
        self.assertFalse((self.root / "dbt_project").exists())

    def test_propose_refuses_bad_names(self):
        for name in ("../approvals", "A", "", "x" * 41, "a/b"):
            self.assertIn("error", self.M.propose_suite(self.root, name), name)


class Server(unittest.TestCase):
    def test_exactly_four_tools(self):
        from sf import mcp_server as S
        srv = S.build_server(make_root())
        names = {t.name for t in asyncio.run(srv.list_tools())}
        self.assertEqual(names, TOOLS)
        for n in names:
            self.assertNotRegex(n, r"approve|export|revise|reserve|heldout")

    def test_modules_do_not_import_approve_or_export(self):
        for f in ("sf/mcp_tools.py", "sf/mcp_server.py"):
            src = (ROOT / f).read_text()
            self.assertIsNone(re.search(r"^\s*(from sf(\.| )|import sf\.)(approve|export|revise)\b", src, re.M), f)
            self.assertIsNone(re.search(r"from sf import [^\n]*\b(approve|export|revise)\b", src), f)

    def test_call_through_the_server(self):
        from sf import mcp_server as S
        root = make_root()
        self.addCleanup(shutil.rmtree, root, True)
        srv = S.build_server(root)
        res = asyncio.run(srv.call_tool("list_faults", {}))
        text = json.dumps(res.model_dump(mode="json"), default=str)
        self.assertIn("D04", text)
        self.assertNotIn("H01", text)


if __name__ == "__main__":
    unittest.main()
