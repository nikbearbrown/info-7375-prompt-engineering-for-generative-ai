"""JS5: copied from ../js4-plan-evidence-memory/js4/claude.py on 2026-12-13; only the package name changed.

Claude calls through the Claude Code CLI (`claude -p`), as in JS3's js3/claude.py.

Each call is a fresh conversation from an empty temp dir, with every built-in tool disallowed and
no MCP servers (--strict-mcp-config): Claude can only answer in text. Posting text goes inside a
<posting_data> tag that the prompt calls data. The agent never runs, fetches or writes anything a
reply names; it only parses the reply as JSON and checks it (js5/checks.py).
"""
import datetime as dt
import json
import os
import subprocess
import tempfile

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL = os.environ.get("CLAUDE_MODEL", "claude-sonnet-5-5")
BUILTINS = ("Bash,Edit,Write,Read,Glob,Grep,WebFetch,WebSearch,NotebookEdit,Task,TodoWrite,SlashCommand,Skill,"
            "BashOutput,KillShell")
CONTENT_CHARS = 12000


def call(prompt, timeout=300):
    args = ["claude", "-p", prompt, "--model", MODEL, "--output-format", "json", "--disallowedTools", BUILTINS,
            "--strict-mcp-config"]
    started = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    with tempfile.TemporaryDirectory() as cwd:
        try:
            proc = subprocess.run(args, cwd=cwd, stdin=subprocess.DEVNULL, capture_output=True, text=True,
                                  timeout=timeout)
        except subprocess.TimeoutExpired:
            return {"started_utc": started, "ok": False, "raw": None, "error": f"timeout after {timeout}s"}
    try:
        meta = json.loads(proc.stdout)
    except json.JSONDecodeError:
        return {"started_utc": started, "ok": False, "raw": proc.stdout[-2000:], "error": proc.stderr[-1000:]}
    return {"started_utc": started, "ok": not meta.get("is_error"), "raw": meta.get("result"), "model": MODEL,
            "models_used": sorted(meta.get("modelUsage") or {}), "session_id": meta.get("session_id")}


def posting_block(p):
    view = {"title": p["title"], "location_field": p.get("location"), "text": (p.get("text") or "")[:CONTENT_CHARS]}
    body = json.dumps(view, indent=1, ensure_ascii=False).replace("</posting_data>", "<\\/posting_data>")
    return f"<posting_data>\n{body}\n</posting_data>"


def fill(template, **parts):
    with open(os.path.join(HERE, template), encoding="utf-8") as f:
        t = f.read()
    for k, v in parts.items():
        t = t.replace("{{" + k + "}}", v)
    return t


def parse_json_reply(raw, lenient=False):
    """Accept a bare JSON object, or one fenced in ```json. With lenient=True (C11, used only to
    re-read saved replies), accept the first complete JSON object and report what trailed it."""
    s = (raw or "").strip()
    if s.startswith("```"):
        s = s.split("\n", 1)[1] if "\n" in s else ""
        s = s.rsplit("```", 1)[0]
    if not lenient:
        return json.loads(s)
    obj, end = json.JSONDecoder().raw_decode(s)
    return dict(obj, _trailing_chars_ignored=len(s) - end)
