"""Make-up Assignment 1 demo: run the course's Chapter 8 MCP teaching server,
unmodified, and record what it actually does.

Part 1  Transition table    the chapter's 10 rows (+3 claims from its prose),
                            predicted vs observed, in-process so state flags are visible
Part 2  Wire session A      one real stdio session: too-early call, handshake,
                            list, a hit, a miss, a parse error, then close stdin
Part 3  The chapter's claim "ready-on-initialize" mutant vs the 6 lesson tests,
                            plus one added test that catches it
Part 4  2026-07-28 probes   session B: the spec's exact server/discover probe, then
                            the spec's dual-era fallback; session C: a modern-only
                            client that skips the probe

Standard library only. Run from the build folder:  python -I demo/run_demo.py
Writes everything to evidence/demo/.
"""
import datetime
import hashlib
import importlib.util
import json
import queue
import shutil
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SERVER = ROOT / "demo" / "course_server" / "main.py"
TESTS = ROOT / "demo" / "course_server" / "tests" / "test_main.py"
OUT = ROOT / "evidence" / "demo"

# Error codes the 2026-07-28 changelog (minor change 12) reserves for modern MCP errors.
MODERN_ERROR_CODES = {-32020: "HeaderMismatch", -32021: "MissingRequiredClientCapability",
                      -32022: "UnsupportedProtocolVersion"}


def load_server_module(path):
    spec = importlib.util.spec_from_file_location("course_main", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def summarize(resp):
    """Describe a response in the chapter's own vocabulary."""
    if resp is None:
        return "none"
    if "error" in resp:
        s = f"error {resp['error']['code']}"
        return s + (", id null" if resp.get("id") is None else "")
    r = resp["result"]
    if "protocolVersion" in r:
        return f"result, version {r['protocolVersion']}"
    if "tools" in r:
        return "result: tools " + ",".join(t["name"] for t in r["tools"])
    if "content" in r:
        return f"result, isError {str(r['isError']).lower()}, text '{r['content'][0]['text']}'"
    return "result"


def flags(s):
    return ("T" if s.initialized else "F") + ", " + ("T" if s.ready else "F")


INIT = {"jsonrpc": "2.0", "id": 90, "method": "initialize"}
NOTE = {"jsonrpc": "2.0", "method": "notifications/initialized"}
SETUP = {"F, F": [], "T, F": [INIT], "T, T": [INIT, NOTE]}

# (row, before, label, message, chapter's predicted response, predicted after, where the chapter states it)
ROWS = [
    (1, "F, F", "{}", {}, "error -32600, id null", "F, F", "table row 1"),
    (2, "F, F", "tools/list, id 1", {"jsonrpc": "2.0", "id": 1, "method": "tools/list"}, "error -32000", "F, F", "table row 2 (R)"),
    (3, "F, F", "notifications/initialized", NOTE, "none", "F, F", "table row 3"),
    (4, "F, F", "initialize", {"jsonrpc": "2.0", "id": 1, "method": "initialize"}, "result, version 2025-11-25", "T, F", "table row 4 (R)"),
    (5, "T, F", "tools/list", {"jsonrpc": "2.0", "id": 2, "method": "tools/list"}, "error -32000", "T, F", "table row 5"),
    (6, "T, F", "notifications/initialized", NOTE, "none", "T, T", "table row 6 (R)"),
    (7, "T, T", "tools/list", {"jsonrpc": "2.0", "id": 2, "method": "tools/list"}, "result: tools lookup", "T, T", "table row 7"),
    (8, "T, T", "tools/call, arguments a list", {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "lookup", "arguments": ["office"]}}, "error -32602", "T, T", "table row 8"),
    (9, "T, T", "tools/call, key missing", {"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {"name": "lookup", "arguments": {"key": "missing"}}}, "result, isError true, text 'Record not found'", "T, T", "table row 9 (R)"),
    (10, "T, T", "method bad", {"jsonrpc": "2.0", "id": 5, "method": "bad"}, "error -32601", "T, T", "table row 10"),
    (11, "F, F", "method bad", {"jsonrpc": "2.0", "id": 5, "method": "bad"}, "error -32000", "F, F", "prose: 'the same bad method sent in row 2's state would have received -32000'"),
    (12, "T, T", "second initialize", {"jsonrpc": "2.0", "id": 6, "method": "initialize"}, "result, version 2025-11-25", "T, T", "prose: 'A second initialize sent to a ready server leaves ready true'"),
    (13, "T, T", "tools/call with no id", {"jsonrpc": "2.0", "method": "tools/call", "params": {"name": "lookup", "arguments": {"key": "office"}}}, "none", "T, T", "prose: 'a tools/call sent without an id is dropped without a response'"),
]


def part1_table(mod):
    rows = []
    for row, before, label, msg, pred, pred_after, where in ROWS:
        s = mod.Server()
        for m in SETUP[before]:
            s.handle(m)
        assert flags(s) == before, (row, flags(s), before)
        resp = s.handle(msg)
        obs, after = summarize(resp), flags(s)
        rows.append({"row": row, "before": before, "message": label, "predicted": pred,
                     "observed": obs, "predicted_after": pred_after, "observed_after": after,
                     "match": obs == pred and after == pred_after, "chapter_source": where,
                     "raw_response": resp})
    return rows


class StdioServer:
    """Launch main.py --stdio as a subprocess and talk to it in raw bytes."""

    def __init__(self, path):
        self.p = subprocess.Popen([sys.executable, "-I", str(path), "--stdio"],
                                  stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                  stderr=subprocess.PIPE)
        self.q = queue.Queue()
        threading.Thread(target=self._pump, daemon=True).start()
        self.log = []

    def _pump(self):
        for raw in iter(self.p.stdout.readline, b""):
            self.q.put(raw)
        self.q.put(None)

    def send(self, text, note, expect_reply=True):
        wire = text.encode("utf-8") + b"\n"
        self.p.stdin.write(wire)
        self.p.stdin.flush()
        self.log.append({"dir": "client -> server", "raw": text, "note": note})
        try:
            raw = self.q.get(timeout=3.0 if expect_reply else 0.75)
        except queue.Empty:
            raw = None
        if raw is None:
            self.log.append({"dir": "server -> client", "raw": None,
                             "note": "no reply" + ("" if not expect_reply else " (TIMEOUT)")})
            return None
        line = raw.decode("utf-8")
        ending = "CRLF" if line.endswith("\r\n") else ("LF" if line.endswith("\n") else "none")
        stripped = line.rstrip("\r\n")
        self.log.append({"dir": "server -> client", "raw": stripped, "line_ending": ending})
        return json.loads(stripped)

    def close(self):
        self.p.stdin.close()
        try:
            code = self.p.wait(timeout=5)
        except subprocess.TimeoutExpired:
            self.p.kill()
            code = "killed after 5 s"
        err = self.p.stderr.read().decode("utf-8", "replace")
        self.log.append({"dir": "client", "raw": None,
                         "note": f"closed stdin; server exit code {code}; stderr bytes {len(err)}"})
        return code


def j(obj):
    return json.dumps(obj, separators=(",", ":"))


def part2_session_a():
    s = StdioServer(SERVER)
    s.send(j({"jsonrpc": "2.0", "id": 1, "method": "tools/list"}), "too early: before initialize")
    s.send(j({"jsonrpc": "2.0", "id": 2, "method": "initialize",
              "params": {"protocolVersion": "2025-11-25", "capabilities": {},
                         "clientInfo": {"name": "makeup-demo-client", "version": "0.1"}}}),
           "legacy handshake step 1")
    s.send(j({"jsonrpc": "2.0", "method": "notifications/initialized"}),
           "legacy handshake step 2 (a notification: expect no reply)", expect_reply=False)
    s.send(j({"jsonrpc": "2.0", "id": 3, "method": "tools/list"}), "discovery")
    s.send(j({"jsonrpc": "2.0", "id": 4, "method": "tools/call",
              "params": {"name": "lookup", "arguments": {"key": "office"}}}), "a hit")
    s.send(j({"jsonrpc": "2.0", "id": 5, "method": "tools/call",
              "params": {"name": "lookup", "arguments": {"key": "parking"}}}), "a miss")
    s.send("{", "not JSON at all")
    code = s.close()
    return s.log, code


def classify_probe(resp):
    """The 2026-07-28 stdio backward-compatibility rule, applied literally."""
    if resp is None:
        return "legacy (no reply within timeout) -> fall back to initialize"
    if "result" in resp and "supportedVersions" in resp["result"]:
        return "modern (DiscoverResult) -> pick a version from supportedVersions"
    code = resp.get("error", {}).get("code")
    if code in MODERN_ERROR_CODES:
        return f"modern ({MODERN_ERROR_CODES[code]}) -> retry with a supported version, do NOT fall back"
    return f"legacy (error {code} is not a recognized modern error) -> fall back to initialize"


def part4_sessions():
    # Session B: dual-era client. The probe is copied from the server/discover page of the spec.
    b = StdioServer(SERVER)
    probe = {"jsonrpc": "2.0", "id": "discover-1", "method": "server/discover",
             "params": {"_meta": {"io.modelcontextprotocol/protocolVersion": "2026-07-28",
                                  "io.modelcontextprotocol/clientInfo": {"name": "ExampleClient", "version": "1.0.0"},
                                  "io.modelcontextprotocol/clientCapabilities": {}}}}
    resp = b.send(j(probe), "2026-07-28 probe, copied from the spec's server/discover page")
    verdict = classify_probe(resp)
    b.log.append({"dir": "client", "raw": None, "note": "classify: " + verdict})
    if verdict.startswith("legacy"):
        b.send(j({"jsonrpc": "2.0", "id": 1, "method": "initialize",
                  "params": {"protocolVersion": "2025-11-25", "capabilities": {},
                             "clientInfo": {"name": "ExampleClient", "version": "1.0.0"}}}),
               "fallback: legacy initialize")
        b.send(j({"jsonrpc": "2.0", "method": "notifications/initialized"}),
               "fallback: initialized notification", expect_reply=False)
        b.send(j({"jsonrpc": "2.0", "id": 2, "method": "tools/call",
                  "params": {"name": "lookup", "arguments": {"key": "office"}}}), "fallback: first tool call")
    code_b = b.close()

    # Session C: modern-only client, no probe, sends a tool call inline with modern _meta.
    c = StdioServer(SERVER)
    c.send(j({"jsonrpc": "2.0", "id": 1, "method": "tools/call",
              "params": {"name": "lookup", "arguments": {"key": "office"},
                         "_meta": {"io.modelcontextprotocol/protocolVersion": "2026-07-28",
                                   "io.modelcontextprotocol/clientCapabilities": {}}}}),
           "modern-only client: tool call with no handshake")
    code_c = c.close()
    return {"B": (b.log, code_b, verdict), "C": (c.log, code_c)}


GAP_TEST = '''"""Added by the student's demo: the lifecycle case the chapter says the 6 tests lack."""
import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location("lesson_main", Path(__file__).resolve().parents[1] / "main.py")
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

class GapTest(unittest.TestCase):
    def test_07_list_after_initialize_before_notification(self):
        s = m.Server()
        s.handle({"jsonrpc": "2.0", "id": 1, "method": "initialize"})
        self.assertEqual(s.handle({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})["error"]["code"], -32000)

if __name__ == "__main__":
    unittest.main()
'''


def run_tests(folder, test_file):
    r = subprocess.run([sys.executable, "-I", str(folder / "tests" / test_file), "-v"],
                       capture_output=True, text=True, encoding="utf-8")
    tail = [ln for ln in r.stderr.splitlines() if ln.startswith(("Ran ", "OK", "FAILED"))]
    return {"exit": r.returncode, "summary": " / ".join(tail), "log": r.stderr}


def part3_mutant():
    results = {}
    with tempfile.TemporaryDirectory() as tmp:
        for name in ("original", "mutant"):
            d = Path(tmp) / name
            (d / "tests").mkdir(parents=True)
            src = SERVER.read_text(encoding="utf-8")
            if name == "mutant":
                old = 'self.initialized = True\n            result = '
                assert src.count(old) == 1, "mutation site not found exactly once"
                src = src.replace(old, 'self.initialized = True\n            self.ready = True  # MUTANT: skips the notification\n            result = ')
            (d / "main.py").write_text(src, encoding="utf-8")
            shutil.copy(TESTS, d / "tests" / "test_main.py")
            (d / "tests" / "test_gap.py").write_text(GAP_TEST, encoding="utf-8")
            results[name] = {"lesson_tests": run_tests(d, "test_main.py"),
                             "added_test": run_tests(d, "test_gap.py")}
            if name == "mutant":
                results["mutant_diff_line"] = "+            self.ready = True  # MUTANT: skips the notification"
    return results


def write_jsonl(path, rows):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        for i, r in enumerate(rows, 1):
            f.write(json.dumps({"seq": i, **r}) + "\n")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    mod = load_server_module(SERVER)
    meta = {"run_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "python": sys.version.split()[0], "platform": sys.platform,
            "server_sha256": hashlib.sha256(SERVER.read_bytes()).hexdigest(),
            "tests_sha256": hashlib.sha256(TESTS.read_bytes()).hexdigest(),
            "server_source": "nikbearbrown/info-7375-prompt-engineering-for-generative-ai @ 1fe748fa66bb7a384c80eeb57e17a8df3484fe07, lessons/08-mcp-from-scratch/code/main.py"}

    table = part1_table(mod)
    log_a, exit_a = part2_session_a()
    mut = part3_mutant()
    probes = part4_sessions()

    write_jsonl(OUT / "session-A-legacy.jsonl", log_a)
    write_jsonl(OUT / "session-B-dual-era-probe.jsonl", probes["B"][0])
    write_jsonl(OUT / "session-C-modern-only.jsonl", probes["C"][0])
    for name in ("original", "mutant"):
        for kind in ("lesson_tests", "added_test"):
            (OUT / f"tests-{name}-{kind}.txt").write_text(mut[name][kind]["log"], encoding="utf-8", newline="\n")

    summary = {"meta": meta, "table": table,
               "table_matches": f"{sum(r['match'] for r in table)}/{len(table)}",
               "session_A_exit": exit_a, "session_B_exit": probes["B"][1], "session_B_probe_verdict": probes["B"][2],
               "session_C_exit": probes["C"][1],
               "mutant": {k: ({kk: {"exit": vv["exit"], "summary": vv["summary"]} for kk, vv in v.items()} if isinstance(v, dict) else v)
                          for k, v in mut.items()}}
    (OUT / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8", newline="\n")

    # Human-readable report
    md = ["# Demo results (generated by demo/run_demo.py — do not hand-edit)", "",
          f"Run {meta['run_utc']} · Python {meta['python']} on {meta['platform']} · server sha256 `{meta['server_sha256'][:16]}…`", "",
          f"Server: {meta['server_source']}", "",
          "## Part 1 — the chapter's transition table, predicted vs observed", "",
          "| # | Before | Message | Chapter predicts | Observed | After (pred → obs) | Match | Chapter source |",
          "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    for r in table:
        md.append(f"| {r['row']} | {r['before']} | {r['message']} | {r['predicted']} | {r['observed']} | "
                  f"{r['predicted_after']} → {r['observed_after']} | {'yes' if r['match'] else '**NO**'} | {r['chapter_source']} |")
    md += ["", f"Matches: **{summary['table_matches']}**", ""]

    def session_md(title, log, extra=None):
        out = [f"## {title}", "", "```text"]
        for e in log:
            if e["dir"] == "client":
                out.append(f"   # {e['note']}")
            elif e["raw"] is None:
                out.append(f"<- ({e['note']})")
            else:
                arrow = "->" if e["dir"].startswith("client") else "<-"
                tag = f"   # {e['note']}" if e.get("note") else (f"   # line ending {e['line_ending']}" if e.get("line_ending") else "")
                out.append(f"{arrow} {e['raw']}{tag}")
        out += ["```", ""]
        if extra:
            out += [extra, ""]
        return out

    md += session_md("Part 2 — session A: one real stdio session with the legacy handshake", log_a)
    md += ["## Part 3 — the chapter's own claim about its tests", "",
           "Chapter 8: *\"a server that sets `ready` inside the initialize branch ... leaves all six of the lesson's tests passing.\"*", "",
           "| Server | 6 lesson tests | Added test (initialize, then tools/list, no notification → -32000) |",
           "| --- | --- | --- |"]
    for name in ("original", "mutant"):
        lt, at = mut[name]["lesson_tests"], mut[name]["added_test"]
        md.append(f"| {name} | exit {lt['exit']}: {lt['summary']} | exit {at['exit']}: {at['summary']} |")
    md += ["", f"Mutation: `{mut['mutant_diff_line'].strip()}`", ""]
    md += session_md("Part 4a — session B: a 2026-07-28 dual-era client meets the chapter's server", probes["B"][0],
                     f"Probe verdict under the spec's stdio backward-compatibility rule: **{probes['B'][2]}**")
    md += session_md("Part 4b — session C: a modern-only client that skips the probe", probes["C"][0])
    (OUT / "RESULTS.md").write_text("\n".join(md) + "\n", encoding="utf-8", newline="\n")

    sys.stdout.reconfigure(encoding="utf-8")  # Windows consoles default to cp1252
    print("\n".join(md))


if __name__ == "__main__":
    main()
