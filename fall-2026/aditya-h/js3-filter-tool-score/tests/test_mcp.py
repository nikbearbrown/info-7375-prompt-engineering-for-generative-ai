"""MCP tool server tests (FILTER.md section 4 of the README: score_posting), written before mcp_server.py.
Speaks JSON-RPC 2.0 over stdio to a real subprocess. Uses a constructed one-posting collection."""
import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

HERE = pathlib.Path(__file__).resolve().parents[1]


def gh_raw(*jobs):
    return json.dumps({"jobs": [{"id": i, "title": t, "location": {"name": "New York"}, "offices": [{"name": "US"}],
                                 "first_published": "2026-11-20T00:00:00Z", "absolute_url": f"https://x/{i}",
                                 "content": c} for i, t, c in jobs]}).encode()


class Server(unittest.TestCase):
    def setUp(self):
        (HERE / "runs").mkdir(exist_ok=True)
        self.tmp = tempfile.TemporaryDirectory(dir=HERE / "runs", prefix="_test-")  # inside the folder: the server refuses outside paths
        run = pathlib.Path(self.tmp.name) / "runs" / "r1"
        (run / "raw").mkdir(parents=True)
        (run / "raw" / "greenhouse__stripe.attempt1.json").write_bytes(
            gh_raw((7, "Product Manager, Billing", "You will own billing. 3+ years of experience.")))
        (run / "record.json").write_text(json.dumps({"exit": "finished", "boards": [
            {"key": "greenhouse/stripe", "ats": "greenhouse", "status": "ok", "fetched": 1,
             "raw_path": "raw/greenhouse__stripe.attempt1.json"}]}))
        self.transcript = pathlib.Path(self.tmp.name) / "transcript.jsonl"
        self.proc = subprocess.Popen([sys.executable, str(HERE / "mcp_server.py"), "--run", str(run),
                                      "--transcript", str(self.transcript)],
                                     stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        self.n = 0

    def tearDown(self):
        self.proc.stdin.close()
        self.proc.wait(5)
        self.proc.stdout.close()
        self.tmp.cleanup()

    def rpc(self, method, params=None, notify=False):
        msg = {"jsonrpc": "2.0", "method": method}
        if params is not None:
            msg["params"] = params
        if not notify:
            self.n += 1
            msg["id"] = self.n
        self.proc.stdin.write(json.dumps(msg) + "\n")
        self.proc.stdin.flush()
        return None if notify else json.loads(self.proc.stdout.readline())

    def init(self):
        r = self.rpc("initialize", {"protocolVersion": "2025-06-18", "capabilities": {},
                                    "clientInfo": {"name": "test", "version": "0"}})
        self.rpc("notifications/initialized", notify=True)
        return r

    def test_initialize_declares_tools_only(self):
        r = self.init()["result"]
        self.assertIn("protocolVersion", r)
        self.assertEqual(set(r["capabilities"]), {"tools"})
        self.assertEqual(r["serverInfo"]["name"], "jobscore")

    def test_lists_exactly_one_read_only_tool(self):
        self.init()
        tools = self.rpc("tools/list")["result"]["tools"]
        self.assertEqual([t["name"] for t in tools], ["score_posting"])
        self.assertTrue(tools[0]["annotations"]["readOnlyHint"])
        self.assertEqual(tools[0]["inputSchema"]["required"], ["posting_id"])

    def test_description_declares_persona_and_transcript_write(self):
        """Added after the Claude Code session (2026-11-30): Claude could not tell where the persona came from."""
        self.init()
        d = self.rpc("tools/list")["result"]["tools"][0]["description"]
        self.assertIn("fictional persona", d)
        self.assertIn("transcript", d)
        self.assertIn(json.loads(self.rpc("tools/call", {"name": "score_posting", "arguments": {
            "posting_id": "greenhouse/stripe:7"}})["result"]["content"][0]["text"])["filter_version"], d)

    def test_call_returns_score_and_claims(self):
        self.init()
        r = self.rpc("tools/call", {"name": "score_posting", "arguments": {"posting_id": "greenhouse/stripe:7"}})["result"]
        self.assertFalse(r["isError"])
        body = json.loads(r["content"][0]["text"])
        self.assertEqual(body["decision"], "keep")
        self.assertEqual(body["filter_version"], "filter-v1.2")
        self.assertTrue(any(c["id"] == "C4" and c["label"] == "supported" for c in body["claims"]))

    def test_unknown_posting_is_tool_error_not_invented(self):
        self.init()
        r = self.rpc("tools/call", {"name": "score_posting", "arguments": {"posting_id": "greenhouse/stripe:999"}})["result"]
        self.assertTrue(r["isError"])
        self.assertIn("not in the collection", r["content"][0]["text"])

    def test_path_like_ids_rejected(self):
        self.init()
        for bad in ("../../etc/passwd", "greenhouse/stripe:7/../../x", "", 7):
            with self.subTest(bad=bad):
                r = self.rpc("tools/call", {"name": "score_posting", "arguments": {"posting_id": bad}})["result"]
                self.assertTrue(r["isError"])

    def test_unknown_tool_and_method_are_protocol_errors(self):
        self.init()
        self.assertEqual(self.rpc("tools/call", {"name": "apply_to_job", "arguments": {}})["error"]["code"], -32602)
        self.assertEqual(self.rpc("resources/list")["error"]["code"], -32601)

    def test_call_before_initialize_refused(self):
        r = self.rpc("tools/list")
        self.assertIn("error", r)

    def test_transcript_records_both_directions(self):
        self.init()
        self.rpc("tools/list")
        lines = [json.loads(l) for l in self.transcript.read_text().splitlines()]
        dirs = [(l["dir"], l["msg"].get("method") or ("result" if "result" in l["msg"] else "error")) for l in lines]
        self.assertIn(("client->server", "initialize"), dirs)
        self.assertIn(("server->client", "result"), dirs)
        self.assertIn(("client->server", "tools/list"), dirs)


class StartupRefusesOutsidePaths(unittest.TestCase):
    def test_transcript_or_run_outside_folder_refused(self):
        with tempfile.TemporaryDirectory() as d:  # the OS temp dir: outside the assignment folder
            for args in (["--run", d, "--transcript", str(HERE / "runs" / "x.jsonl")],
                         ["--run", str(HERE / "runs"), "--transcript", str(pathlib.Path(d) / "t.jsonl")]):
                with self.subTest(args=args):
                    p = subprocess.run([sys.executable, str(HERE / "mcp_server.py"), *args], input="",
                                       capture_output=True, text=True, timeout=20)
                    self.assertNotEqual(p.returncode, 0)
                    self.assertIn("outside the assignment folder", p.stderr)
            self.assertFalse((pathlib.Path(d) / "t.jsonl").exists())


if __name__ == "__main__":
    unittest.main()
