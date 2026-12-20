"""TC-59, TC-60: the read-only MCP server (CONTRACT §6, my D5)."""
import io
import json
import subprocess
import sys
import unittest
from unittest import mock

from sponsorscout import mcp_server, util
from tests.helpers import Env, company, gh_routes, known_gh, lca_row


def snapshot(root):
    return {p: p.stat().st_mtime_ns for p in root.rglob("*")}


class MCP(unittest.TestCase):
    def setUp(self):
        self.env = Env()
        self.addCleanup(self.env.__exit__)
        self.env.full([company("Alder Analytics")], [lca_row("Alder Analytics, Inc.")],
                      known_gh("Alder Analytics", "alder"), gh_routes("alder", "Alder", [{"title": "Data Analyst"}]))
        self.server = mcp_server.Server(self.env.out / "runs")

    def rpc(self, method, params=None, mid=1):
        return self.server.handle({"jsonrpc": "2.0", "id": mid, "method": method, "params": params or {}})

    def call(self, name, **args):
        return self.rpc("tools/call", {"name": name, "arguments": args})

    def test_TC59_four_read_only_tools_and_cards_byte_for_byte(self):
        before = snapshot(self.env.out)
        with mock.patch("urllib.request.urlopen", side_effect=AssertionError("network")), \
                mock.patch("subprocess.run", side_effect=AssertionError("LLM")):
            self.assertEqual(self.rpc("initialize", {"protocolVersion": "2025-06-18"})["result"]["serverInfo"]["name"],
                             "sponsorscout")
            tools = [t["name"] for t in self.rpc("tools/list")["result"]["tools"]]
            self.assertEqual(sorted(tools), ["get_evidence_card", "get_run_log", "list_runs", "list_verdicts"])
            card = self.call("get_evidence_card", run_id="t1", company="Alder Analytics")["result"]
            self.assertFalse(card["isError"])
            self.assertEqual(card["content"][0]["text"].encode("utf-8"),
                             self.env.run.read_bytes("cards/alder-analytics.json"))
            self.assertEqual(self.call("list_verdicts", run_id="t1")["result"]["content"][0]["text"].encode("utf-8"),
                             self.env.run.read_bytes("verdicts.json"))
            self.assertEqual(self.call("get_run_log", run_id="t1")["result"]["content"][0]["text"].encode("utf-8"),
                             self.env.run.read_bytes("run_log.jsonl"))
            runs = json.loads(self.call("list_runs")["result"]["content"][0]["text"])["runs"]
            self.assertEqual([r["run_id"] for r in runs], ["t1"])
            self.assertEqual([s["stage"] for s in runs[0]["stops"]], ["g0", "fetch", "decide", "verdict"])
        self.assertEqual(snapshot(self.env.out), before, "the MCP server wrote or changed a file")

    def test_TC60_traversal_and_unknown_tools_are_refused(self):
        r = self.call("get_evidence_card", run_id="t1", company="../../state/g1_decisions")["result"]
        self.assertTrue(r["isError"])
        self.assertNotIn("run_id", r["content"][0]["text"])          # nothing from g1_decisions.jsonl came back
        for bad in ("../state", "..", "t1/../../state", ""):
            self.assertTrue(self.call("get_run_log", run_id=bad)["result"]["isError"], bad)
        err = self.call("approve_board", run_id="t1", company="Alder Analytics")
        self.assertEqual(err["error"]["code"], -32602)
        self.assertIn("unknown tool", err["error"]["message"])
        self.assertTrue(self.call("get_evidence_card", run_id="t1", company="Alder", extra="x")["result"]["isError"])

    def test_raw_responses_are_never_returned(self):
        with self.assertRaises(mcp_server.Refused):
            self.server._read(self.env.run.path("raw/greenhouse/alder/jobs.body"))

    def test_over_stdio(self):
        msgs = [{"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
                {"jsonrpc": "2.0", "method": "notifications/initialized"},
                {"jsonrpc": "2.0", "id": 2, "method": "tools/list"}]
        out = io.StringIO()
        self.server.serve(io.StringIO("\n".join(json.dumps(m) for m in msgs) + "\n"), out)
        replies = [json.loads(l) for l in out.getvalue().splitlines()]
        self.assertEqual([r["id"] for r in replies], [1, 2])

    def test_starts_as_a_process(self):
        req = json.dumps({"jsonrpc": "2.0", "id": 7, "method": "tools/list"}) + "\n"
        r = subprocess.run([sys.executable, "-m", "sponsorscout.mcp_server", str(self.env.out / "runs")],
                           input=req, capture_output=True, text=True, cwd=util.ROOT, timeout=60)
        self.assertEqual(json.loads(r.stdout)["id"], 7)


if __name__ == "__main__":
    unittest.main()
