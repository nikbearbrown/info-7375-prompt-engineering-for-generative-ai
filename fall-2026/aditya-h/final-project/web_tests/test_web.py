"""Integration tests for the web interface (productlens_web). Offline, mock model only.

Each test class copies the unchanged backend (productlens/ and corpus/) into a
temporary folder, starts the web server on a free port with that folder as its
root, and drives it over HTTP. Runs and exports land in the temporary folder,
never in the repository's runs/ or out/.

Run:  python3 -m unittest discover -s web_tests -t .
These are separate from the 67 backend tests in tests/, which they do not replace.
"""

import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
from pathlib import Path

from productlens_web.__main__ import main as web_main
from productlens_web.backend import Backend
from productlens_web.server import serve

REPO = Path(__file__).resolve().parent.parent
IGNORE = shutil.ignore_patterns("__pycache__", "*.pyc")


def make_root():
    tmp = Path(tempfile.mkdtemp(prefix="pl-web-"))
    shutil.copytree(REPO / "productlens", tmp / "productlens", ignore=IGNORE)
    shutil.copytree(REPO / "corpus", tmp / "corpus", ignore=IGNORE)
    return tmp


class Server:
    def __init__(self, root, **kw):
        self.httpd, self.backend = serve("127.0.0.1", 0, root=root, **kw)
        self.port = self.httpd.server_address[1]
        self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)
        self.thread.start()

    def close(self):
        self.httpd.shutdown()
        self.httpd.server_close()

    def req(self, method, path, body=None, headers=None, raw=False):
        data = None
        h = dict(headers or {})
        if body is not None:
            data = body if isinstance(body, bytes) else json.dumps(body).encode()
            h.setdefault("Content-Type", "application/json")
        r = urllib.request.Request(f"http://127.0.0.1:{self.port}{path}", data=data, method=method, headers=h)
        try:
            with urllib.request.urlopen(r, timeout=60) as resp:
                payload = resp.read()
                return resp.status, (payload if raw else json.loads(payload)), dict(resp.headers)
        except urllib.error.HTTPError as e:
            payload = e.read()
            try:
                payload = json.loads(payload)
            except ValueError:
                pass
            return e.code, payload, dict(e.headers)

    def get(self, path, **kw):
        return self.req("GET", path, **kw)

    def post(self, path, body, **kw):
        return self.req("POST", path, body, **kw)

    def view(self, rid):
        return self.get(f"/api/runs/{rid}")[1]

    def wait(self, rid, timeout=60):
        """Poll like the browser does, until no background CLI job is running."""
        end = time.time() + timeout
        while time.time() < end:
            v = self.view(rid)
            if not (v["job"] and v["job"]["running"]) and v["state"]["status"] != "running":
                return v
            time.sleep(0.1)
        raise AssertionError("run did not settle")

    def start(self, sid="S01", plant=None):
        code, body, _ = self.post("/api/runs", {"scenario": sid, "mode": "mock", "plant": plant})
        assert code == 201, body
        return body["run_id"]

    def decide(self, rid, gate, decision, seen=None, operator="web test", reason=""):
        v = self.view(rid)
        seen = seen or v["gate_screen"]["sha256"]
        code, body, _ = self.post(f"/api/runs/{rid}/gate", {"gate": gate, "decision": decision, "operator": operator,
                                                             "seen": seen, "reason": reason})
        assert code == 202, body
        return self.wait(rid)


class WebFlowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = make_root()
        cls.s = Server(cls.root)

    @classmethod
    def tearDownClass(cls):
        cls.s.close()
        shutil.rmtree(cls.root, ignore_errors=True)

    def test_W01_config_is_mock_only_and_reads_backend_constants(self):
        code, c, _ = self.s.get("/api/config")
        self.assertEqual(code, 200)
        self.assertFalse(c["allow_live"])
        self.assertFalse(c["public"])
        self.assertEqual(c["limits"]["max_calls"], 12)
        self.assertEqual(set(c["questions"]), {"market", "customer", "risk"})

    def test_W02_scenarios_come_from_the_corpus(self):
        code, scen, _ = self.s.get("/api/scenarios")
        self.assertEqual(code, 200)
        self.assertEqual([x["id"] for x in scen], [f"S{i:02d}" for i in range(1, 11)])
        self.assertEqual(sum(len(x["sources"]) for x in scen), 44)
        s01 = json.loads((self.root / "corpus/S01/sources.json").read_text())
        self.assertEqual(scen[0]["feature"], s01["feature"])

    def test_W03_full_mock_run_through_both_gates(self):
        rid = self.s.start()
        v = self.s.view(rid)
        self.assertEqual(v["state"]["status"], "paused_gate1")
        self.assertEqual(v["state"]["budget"]["usage"]["calls"], 0, "no model call before Gate 1")
        gs = v["gate_screen"]
        self.assertEqual(gs["gate"], 1)
        self.assertEqual(hashlib.sha256(gs["text"].encode()).hexdigest(), gs["sha256"], "hash covers the text shown")
        v = self.s.decide(rid, 1, "approve")
        self.assertEqual(v["state"]["status"], "paused_gate2")
        self.assertEqual(v["gate_screen"]["gate"], 2)
        self.assertGreater(v["state"]["budget"]["usage"]["calls"], 0)
        v = self.s.decide(rid, 2, "approve")
        self.assertEqual(v["state"]["status"], "succeeded")
        self.assertEqual(sorted(v["exports"]), ["brief.html", "brief.md"])
        self.assertTrue(v["verify"]["ok"], v["verify"])
        self.assertIn("export matches the Gate 2 approval", v["verify"]["output"])
        code, md, headers = self.s.get(f"/api/runs/{rid}/export/brief.md", raw=True)
        self.assertEqual(code, 200)
        self.assertEqual(md, (self.root / "out" / rid / "brief.md").read_bytes())
        self.assertIn("attachment", headers["Content-Disposition"])
        self.assertIn(b"MOCK: not a model output", md)

    def test_W04_gate_decisions_go_through_the_cli(self):
        rid = self.s.start()
        self.s.decide(rid, 1, "approve")
        decisions = [e for e in self.s.view(rid)["events"] if e["event"] == "gate_decision"]
        self.assertEqual([e.get("via") for e in decisions], ["cli"])
        status = subprocess.run([sys.executable, "-m", "productlens", "status", rid], cwd=self.root,
                                capture_output=True, text=True)
        self.assertEqual(status.returncode, 0, status.stderr)
        self.assertIn('"status": "paused_gate2"', status.stdout)

    def test_W05_wrong_hash_is_refused_by_the_backend(self):
        rid = self.s.start()
        v = self.s.decide(rid, 1, "approve", seen="0" * 64)
        self.assertEqual(v["state"]["status"], "paused_gate1")
        self.assertNotEqual(v["job"]["result"]["rc"], 0)
        self.assertIn("hash mismatch", v["job"]["result"]["stderr"])
        self.assertEqual(v["state"]["budget"]["usage"]["calls"], 0)
        self.assertIsNone(v["gates"]["gate1"], "no decision recorded")

    def test_W06_refuse_needs_a_reason_and_stops_without_export(self):
        rid = self.s.start()
        v = self.s.decide(rid, 1, "refuse")
        self.assertEqual(v["state"]["status"], "paused_gate1")
        self.assertIn("reason", v["job"]["result"]["stderr"])
        v = self.s.decide(rid, 1, "refuse", reason="sources too thin")
        self.assertEqual(v["state"]["status"], "refused_gate1")
        self.assertEqual(v["exports"], [])
        self.assertFalse((self.root / "out" / rid).exists())

    def test_W07_defer_keeps_the_run_paused(self):
        rid = self.s.start()
        v = self.s.decide(rid, 1, "defer")
        self.assertEqual(v["state"]["status"], "paused_gate1")
        self.assertEqual(v["gate_history"][-1]["decision"], "defer")
        v = self.s.decide(rid, 1, "approve")
        self.assertEqual(v["state"]["status"], "paused_gate2")

    def test_W08_refuse_at_gate2_exports_nothing(self):
        rid = self.s.start()
        self.s.decide(rid, 1, "approve")
        v = self.s.decide(rid, 2, "refuse", reason="not convinced")
        self.assertEqual(v["state"]["status"], "refused_gate2")
        self.assertEqual(v["exports"], [])
        code, _, _ = self.s.get(f"/api/runs/{rid}/export/brief.html", raw=True)
        self.assertEqual(code, 404)

    def test_W09_seeded_F3_is_downgraded_by_code(self):
        rid = self.s.start(plant="F3")
        v = self.s.decide(rid, 1, "approve")
        st = v["state"]
        self.assertEqual(st["plant"], "F3")
        k9 = [c for c in st["sections"]["risk"]["claims"] if c["id"] == "K9"][0]
        self.assertNotEqual(k9["status"], "supported")
        self.assertTrue(any(f.startswith("number_not_in_quote") for f in k9["flags"]))
        self.assertIn("SEEDED RUN", v["gate_screen"]["text"])

    def test_W10_run_list_shows_runs_and_mode(self):
        rid = self.s.start("S03")
        code, runs, _ = self.s.get("/api/runs")
        self.assertEqual(code, 200)
        row = [r for r in runs if r["run_id"] == rid][0]
        self.assertEqual((row["scenario_id"], row["mode"], row["status"]), ("S03", "mock", "paused_gate1"))

    def test_W11_partial_findings_are_shown_as_not_approved(self):
        rid = self.s.start()
        d = self.root / "runs" / rid
        st = json.loads((d / "state.json").read_text())
        st["status"], st["stop_reason"] = "partial", "budget exhausted: test"
        (d / "state.json").write_text(json.dumps(st))  # simulated stop, written by the test, not by the web layer
        (d / "partial.md").write_text("# PARTIAL — NOT APPROVED\n")
        v = self.s.view(rid)
        self.assertEqual(v["state"]["status"], "partial")
        self.assertIn("NOT APPROVED", v["partial"])
        self.assertIsNone(v["gate_screen"])


class WebSafetyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = make_root()
        cls.s = Server(cls.root)

    @classmethod
    def tearDownClass(cls):
        cls.s.close()
        shutil.rmtree(cls.root, ignore_errors=True)

    def test_W20_live_is_refused_unless_enabled(self):
        code, body, _ = self.s.post("/api/runs", {"scenario": "S01", "mode": "live"})
        self.assertEqual(code, 403)
        self.assertIn("live mode is disabled", body["error"])
        self.assertFalse((self.root / "runs").exists(), "nothing was started")

    def test_W21_public_mode_is_mock_only_and_lists_no_runs(self):
        b = Backend(self.root, allow_live=True, public=True)
        self.assertFalse(b.allow_live)
        self.assertEqual(b.list_runs(), [])
        self.assertEqual(web_main(["--public", "--allow-live"]), 2)

    def test_W21b_public_mode_rate_limits_new_runs(self):
        b = Backend(self.root, public=True)
        for _ in range(10):
            b.admit("203.0.113.9")
        from productlens_web.backend import WebError
        with self.assertRaises(WebError) as cm:
            b.admit("203.0.113.9")
        self.assertEqual(cm.exception.status, 429)
        b.admit("203.0.113.10")  # another visitor is unaffected
        Backend(self.root).admit("203.0.113.9")  # local mode has no limit

    def test_W22_live_needs_typed_confirmation_when_enabled(self):
        b = Backend(self.root, allow_live=True)
        from productlens_web.backend import WebError
        with self.assertRaises(WebError):
            b._mode_args("live", {"confirm": "no", "operator": "x"}, need_confirm=True)
        with self.assertRaises(WebError):
            b._mode_args("live", {"confirm": "yes", "operator": " "}, need_confirm=True)
        args, stdin = b._mode_args("live", {"confirm": "YES", "operator": "Ann\nB"}, need_confirm=True)
        self.assertEqual(args, ["--model", "claude-cli"])
        self.assertEqual(stdin, "yes\nAnn B\n")  # the same answers the terminal prompt reads

    def test_W23_post_must_be_json(self):
        code, body, _ = self.s.post("/api/runs", b"scenario=S01", headers={"Content-Type": "application/x-www-form-urlencoded"})
        self.assertEqual(code, 415)

    def test_W24_foreign_host_header_is_refused(self):
        code, _, _ = self.s.get("/api/runs", headers={"Host": "evil.example"})
        self.assertEqual(code, 403)

    def test_W25_ids_names_and_paths_are_validated(self):
        self.assertEqual(self.s.get("/api/runs/..%2F..%2Fetc")[0], 404)
        self.assertEqual(self.s.get("/api/runs/r-20261220-000000-zzzz")[0], 404)
        self.assertEqual(self.s.post("/api/runs", {"scenario": "../S01"})[0], 400)
        self.assertEqual(self.s.post("/api/runs", {"scenario": "S01", "plant": "F7"})[0], 400)
        self.assertEqual(self.s.get("/../backend.py", raw=True)[0], 404)
        self.assertEqual(self.s.get("/%2e%2e/backend.py", raw=True)[0], 404)
        rid = self.s.start()
        self.assertEqual(self.s.get(f"/api/runs/{rid}/export/state.json", raw=True)[0], 404)
        self.assertEqual(self.s.get(f"/api/runs/{rid}/export/brief.html", raw=True)[0], 404, "not exported before Gate 2")
        code, body, _ = self.s.post(f"/api/runs/{rid}/gate", {"gate": 1, "decision": "approve", "operator": "x", "seen": "short"})
        self.assertEqual(code, 400)

    def test_W26_page_is_served_with_a_content_security_policy(self):
        code, html, headers = self.s.get("/", raw=True)
        self.assertEqual(code, 200)
        self.assertIn(b"ProductLens", html)
        self.assertIn("script-src 'self'", headers["Content-Security-Policy"])
        self.assertEqual(headers["X-Frame-Options"], "DENY")

    def test_W28_landing_page_links_and_assets(self):
        code, html, _ = self.s.get("/", raw=True)
        page = html.decode()
        self.assertIn("https://github.com/AdityaHasija37/ProductLensAI", page)
        self.assertIn("Aditya Hasija", page)
        self.assertIn('href="#/app"', page)
        self.assertIn("after the evaluation", page)
        for asset in ("/app.css", "/app.js"):
            self.assertEqual(self.s.get(asset, raw=True)[0], 200, asset)

    def test_W29_decisions_on_live_runs_are_refused_on_a_mock_only_server(self):
        rid = self.s.start()
        f = self.root / "runs" / rid / "state.json"
        st = json.loads(f.read_text())
        st["mode"] = "live"  # simulated live run, written by the test
        f.write_text(json.dumps(st))
        seen = self.s.view(rid)["gate_screen"]["sha256"]
        code, body, _ = self.s.post(f"/api/runs/{rid}/gate", {"gate": 1, "decision": "defer", "operator": "x", "seen": seen})
        self.assertEqual(code, 403)
        self.assertEqual(json.loads(f.read_text())["status"], "paused_gate1")

    def test_W30_public_server_rate_limits_by_forwarded_address(self):
        srv = Server(self.root, public=True)
        try:
            for _ in range(10):
                self.assertEqual(srv.post("/api/runs", {"scenario": "S01"}, headers={"X-Forwarded-For": "1.2.3.4, 198.51.100.7"})[0], 201)
            self.assertEqual(srv.post("/api/runs", {"scenario": "S01"}, headers={"X-Forwarded-For": "198.51.100.7"})[0], 429)
            self.assertEqual(srv.post("/api/runs", {"scenario": "S01"}, headers={"X-Forwarded-For": "198.51.100.8"})[0], 201)
            code, body, _ = srv.post("/api/runs", {"scenario": "S01", "mode": "live"}, headers={"X-Forwarded-For": "198.51.100.9"})
            self.assertEqual(code, 403, "public mode never runs live")
            self.assertEqual(srv.get("/api/runs", headers={"Host": "demo.example"})[1], [], "any host, runs not listed")
            # Behind Cloudflare, CF-Connecting-IP wins over a spoofed X-Forwarded-For
            for i in range(10):
                self.assertEqual(srv.post("/api/runs", {"scenario": "S01"}, headers={"CF-Connecting-IP": "192.0.2.50", "X-Forwarded-For": f"10.0.0.{i}"})[0], 201)
            self.assertEqual(srv.post("/api/runs", {"scenario": "S01"}, headers={"CF-Connecting-IP": "192.0.2.50", "X-Forwarded-For": "10.9.9.9"})[0], 429)
        finally:
            srv.close()

    def test_W27_web_layer_never_writes_run_files_itself(self):
        src = (REPO / "productlens_web" / "backend.py").read_text() + (REPO / "productlens_web" / "server.py").read_text()
        for banned in ("write_text", "write_bytes", "open(", "os.replace", "shutil"):
            self.assertNotIn(banned, src, banned)


if __name__ == "__main__":
    unittest.main()
