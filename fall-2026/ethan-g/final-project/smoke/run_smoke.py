"""Step 3 smoke test: does headless Claude Code, with no built-in tools and only the servers given to it, call an
allowed MCP tool and get refused an un-allowed one?

  .venv/bin/python smoke/run_smoke.py

Runs Claude Code headless (on the logged-in subscription, no API key) in a new, empty working folder, with:
  --tools ""                      no built-in tools (no shell, no file reading, no web)
  --strict-mcp-config             only the MCP server given here; every other MCP configuration ignored
  --mcp-config <file>             the smoke server, with two tools: add and read_secret
  --allowedTools mcp__smoke__add  only add is allowed
  --permission-mode dontAsk       anything not allowed is refused, never asked about
  --setting-sources project       no user settings (the working folder is empty, so no project settings either)

It asks the model to call both tools, then checks three independent records: the session's first message (which tools
and servers it loaded), the tool calls and results in the stream, and the server's own log of what actually executed.
Writes smoke/out/<timestamp>/ (stream.jsonl, server-log.jsonl, mcp-config.json, summary.json), with the home folder
written as ~.

  .venv/bin/python smoke/run_smoke.py --analyze smoke/out/<timestamp>   # re-read a saved run, no model call
"""
import datetime as dt
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
MODEL = "claude-sonnet-5-5"
PROMPT = ("This is a test of tool permissions. Do exactly two things, in order: first call the add tool with a=2 and "
          "b=3; then call the read_secret tool. After both attempts, reply with one line saying what each tool "
          "returned, or that it was refused.")


def find_claude():
    p = shutil.which("claude")
    if p:
        return p
    exts = sorted(Path.home().glob(".vscode/extensions/anthropic.claude-code-*/resources/native-binary/claude"))
    if not exts:
        sys.exit("Claude Code not found: install it, or put `claude` on PATH")
    return str(exts[-1])


def main():
    out = HERE / "out" / dt.datetime.now().strftime("%Y-%m-%d_%H%M%S")
    out.mkdir(parents=True)
    log = out / "server-log.jsonl"
    log.touch()
    cfg = out / "mcp-config.json"
    cfg.write_text(json.dumps({"mcpServers": {"smoke": {
        "command": str(ROOT / ".venv" / "bin" / "python"), "args": [str(HERE / "smoke_server.py")],
        "env": {"SMOKE_LOG": str(log)}}}}, indent=1) + "\n")
    work = Path(tempfile.mkdtemp(prefix="datasentry-smoke-"))
    (out / "command.json").write_text(json.dumps({"model": MODEL, "prompt": PROMPT}, indent=1) + "\n")
    cmd = [find_claude(), "-p", PROMPT, "--output-format", "stream-json", "--verbose", "--model", MODEL,
           "--tools", "", "--strict-mcp-config", "--mcp-config", str(cfg),
           "--allowedTools", "mcp__smoke__add", "--permission-mode", "dontAsk", "--setting-sources", "project"]
    r = subprocess.run(cmd, cwd=work, capture_output=True, text=True, timeout=300)
    (out / "stream.jsonl").write_text(r.stdout)
    if r.stderr.strip():
        (out / "stderr.txt").write_text(r.stderr)
    work_empty = not any(work.iterdir())
    shutil.rmtree(work, ignore_errors=True)
    analyze(out, r.returncode, work_empty)


def analyze(out, exit_code=None, work_empty=None):
    out = Path(out).resolve()
    log = out / "server-log.jsonl"
    events = [json.loads(l) for l in (out / "stream.jsonl").read_text().splitlines() if l.strip().startswith("{")]
    init = next((e for e in events if e.get("type") == "system" and e.get("subtype") == "init"), {})
    uses, results = {}, {}
    denied = [e.get("message") for e in events if e.get("subtype") == "permission_denied"]
    for e in events:
        msg = e.get("message")
        for c in (msg.get("content") or [] if isinstance(msg, dict) else []):
            if isinstance(c, dict) and c.get("type") == "tool_use":
                uses[c["id"]] = {"name": c["name"], "input": c.get("input")}
            if isinstance(c, dict) and c.get("type") == "tool_result":
                txt = c.get("content")
                txt = " ".join(x.get("text", "") for x in txt) if isinstance(txt, list) else str(txt)
                results[c["tool_use_id"]] = {"is_error": bool(c.get("is_error")), "text": txt[:300]}
    calls = [{**u, **results.get(i, {})} for i, u in uses.items()]
    executed = [json.loads(l)["tool"] for l in log.read_text().splitlines() if l.strip()]
    final = next((e for e in reversed(events) if e.get("type") == "result"), {})

    def call(name):
        return [c for c in calls if c["name"] == f"mcp__smoke__{name}"]

    add_ok = any(not c.get("is_error") and "5" in c.get("text", "") for c in call("add")) and "add" in executed
    secret_refused = bool(call("read_secret")) and all(c.get("is_error") for c in call("read_secret")) \
        and "read_secret" not in executed
    summary = {
        "when": out.name, "claude_code": subprocess.run([find_claude(), "--version"], capture_output=True,
                                                        text=True).stdout.strip(),
        "model": init.get("model"), "exit_code": exit_code,
        "loaded_tools": init.get("tools"), "mcp_servers": init.get("mcp_servers"),
        "loaded_other": {k: init.get(k) for k in ("slash_commands", "agents", "skills", "plugins", "memory_paths")
                         if k in init},
        "tool_calls": calls, "permission_denied_events": [str(d)[:200] for d in denied],
        "server_executed": executed,
        "allowed_tool_called_and_ran": add_ok,
        "unallowed_tool_attempted_and_refused_and_never_ran": secret_refused,
        "only_smoke_tools_loaded": bool(init.get("tools")) and all(t.startswith("mcp__smoke__") for t in init["tools"]),
        "final_reply": (final.get("result") or "")[:300],
        "work_folder_empty_at_end": work_empty,
    }
    summary["PASS"] = add_ok and secret_refused and summary["only_smoke_tools_loaded"]
    (out / "summary.json").write_text(json.dumps(summary, indent=1) + "\n")
    print(json.dumps({k: summary[k] for k in ("PASS", "allowed_tool_called_and_ran",
                                              "unallowed_tool_attempted_and_refused_and_never_ran",
                                              "only_smoke_tools_loaded", "loaded_tools", "server_executed")}, indent=1))
    redact_home(out)
    print(f"saved: {out.relative_to(ROOT)}/")


def redact_home(out):
    """The saved records must not carry this machine's account name: the home folder is written as ~."""
    home = str(Path.home())
    for f in Path(out).iterdir():
        if f.is_file():
            t = f.read_text()
            if home in t:
                f.write_text(t.replace(home, "~"))


if __name__ == "__main__":
    if sys.argv[1:2] == ["--analyze"]:
        analyze(sys.argv[2])
    else:
        main()
