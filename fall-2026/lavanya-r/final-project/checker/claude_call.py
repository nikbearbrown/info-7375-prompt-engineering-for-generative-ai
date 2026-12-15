"""The one way the README Checker calls Claude.

Adapted from Lavanya R's JS5 agent/claude_call.py (fall-2026/lavanya-r/js5-gate-register-run):
`claude -p` with no tools, no MCP servers, no slash commands, no saved session, JSON output.
The prompt goes on stdin; the call runs from an empty temporary folder so no project
instructions are loaded. Every reply is returned whole with its start time, to be saved.
"""
import datetime
import json
import os
import subprocess
import tempfile

MODEL = "claude-opus-5-5"
FLAGS = ["--model", MODEL, "--tools", "", "--strict-mcp-config",
         "--disable-slash-commands", "--no-session-persistence",
         "--output-format", "json"]
DROP_ENV = ("ANTHROPIC_API_KEY", "ANTHROPIC_BASE_URL", "CLAUDE_CODE_SIMPLE",
            "CLAUDE_CODE_ENTRYPOINT")


def command():
    return ["claude", "-p"] + FLAGS


def clean_env():
    env = dict(os.environ)
    for k in DROP_ENV:
        env.pop(k, None)
    return env


def call(prompt, run=subprocess.run, timeout=300):
    started = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
    with tempfile.TemporaryDirectory() as empty:
        r = run(command(), input=prompt, capture_output=True, text=True,
                cwd=empty, env=clean_env(), timeout=timeout)
    return {"started": started, "command": command(), "exit": r.returncode,
            "stdout": r.stdout, "stderr": (r.stderr or "")[-2000:]}


def result_text(raw):
    """The model's text, or None if the CLI reported an error."""
    try:
        env = json.loads(raw["stdout"])
    except (json.JSONDecodeError, TypeError):
        return None
    if env.get("is_error"):
        return None
    return env.get("result")


def probe(run=subprocess.run):
    raw = call("Reply with exactly: PROBE-OK", run=run, timeout=120)
    return (result_text(raw) or "").strip() == "PROBE-OK", raw
