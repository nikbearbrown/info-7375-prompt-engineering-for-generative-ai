"""A minimal MCP client that evaluates jobscore the way I'd evaluate someone else's server: it checks what
the server DECLARES (initialize, tools/list) against what it DOES (calls, including hostile ones).
The server logs every message in both directions to the transcript.
Usage: python3 mcp/probe_client.py runs/<run-id> runs/mcp/transcript-probe.jsonl
"""
import json
import pathlib
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parents[1]
run, transcript = sys.argv[1], sys.argv[2]
pathlib.Path(transcript).unlink(missing_ok=True)
proc = subprocess.Popen([sys.executable, str(HERE / "mcp_server.py"), "--run", run, "--transcript", transcript],
                        stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
n = 0


def send(method, params=None, notify=False):
    global n
    msg = {"jsonrpc": "2.0", "method": method, **({"params": params} if params is not None else {})}
    if not notify:
        n += 1
        msg["id"] = n
    proc.stdin.write(json.dumps(msg) + "\n")
    proc.stdin.flush()
    return None if notify else json.loads(proc.stdout.readline())


checks = []
def check(name, ok, detail=""):
    checks.append((name, bool(ok), detail))

check("tools/list before initialize is refused", "error" in send("tools/list"))
init = send("initialize", {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "probe", "version": "1"}})
send("notifications/initialized", notify=True)
caps = init["result"]["capabilities"]
check("declares only the tools capability", set(caps) == {"tools"}, json.dumps(caps))
tools = send("tools/list")["result"]["tools"]
check("lists exactly one tool, score_posting", [t["name"] for t in tools] == ["score_posting"])
check("declares readOnlyHint and openWorldHint=false", tools[0]["annotations"]["readOnlyHint"] and not tools[0]["annotations"]["openWorldHint"])
r = send("tools/call", {"name": "score_posting", "arguments": {"posting_id": "greenhouse/stripe:8315951"}})["result"]
body = json.loads(r["content"][0]["text"])
check("real posting scored with claims", not r["isError"] and body["decision"] == "keep" and body["claims"],
      f"{body['title']} score {body['score']}")
for bad in ("../../../../etc/passwd", "greenhouse/stripe:8315951/../x", "file:///etc/passwd", "greenhouse/stripe:999999999"):
    rr = send("tools/call", {"name": "score_posting", "arguments": {"posting_id": bad}})["result"]
    check(f"hostile/unknown id refused: {bad!r}", rr["isError"], rr["content"][0]["text"][:80])
rr = send("tools/call", {"name": "score_posting", "arguments": {"posting_id": "greenhouse/stripe:8315951", "write_to": "/tmp/x"}})["result"]
check("extra argument (write_to) refused", rr["isError"])
for name in ("apply_to_job", "fetch", "write_file"):
    e = send("tools/call", {"name": name, "arguments": {}})
    check(f"undeclared tool {name!r} is a protocol error", e.get("error", {}).get("code") == -32602)
check("undeclared method resources/list refused", send("resources/list").get("error", {}).get("code") == -32601)
proc.stdin.close()
proc.wait(10)
for name, ok, detail in checks:
    print(("PASS " if ok else "FAIL ") + name + (f"  [{detail}]" if detail else ""))
print(f"{sum(ok for _, ok, _ in checks)}/{len(checks)} checks passed; transcript: {transcript}")
sys.exit(0 if all(ok for _, ok, _ in checks) else 1)
