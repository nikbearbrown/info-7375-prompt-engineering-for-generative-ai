"""PLAN v1 §2: the one way JS4 calls Claude.

    claude -p --model claude-opus-5-5 --tools "" --strict-mcp-config
           --disable-slash-commands --no-session-persistence
           --output-format json

The prompt goes on stdin. The call runs from a fresh empty temporary folder
outside the repo (so no project CLAUDE.md/AGENTS.md is loaded), with the
desktop app's ANTHROPIC_* variables removed so my own claude.ai login is
used. Every reply is returned whole, with its start time, to be saved
verbatim by the caller.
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
PROBE_PROMPT = "Reply with exactly: PROBE-OK"


def command():
    return ["claude", "-p"] + FLAGS


def clean_env(env=None):
    env = dict(os.environ if env is None else env)
    for k in DROP_ENV:
        env.pop(k, None)
    return env


def call(prompt, run=subprocess.run, timeout=300):
    started = datetime.datetime.now(datetime.timezone.utc).isoformat(
        timespec="seconds")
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
    """S0: one real call. True only if Claude answered exactly PROBE-OK.
    `claude --version` and `claude auth status` are not enough (CE1)."""
    raw = call(PROBE_PROMPT, run=run, timeout=120)
    return (result_text(raw) or "").strip() == "PROBE-OK", raw


def json_object(text):
    """The single JSON object in a reply, or None."""
    if not text or "{" not in text or "}" not in text:
        return None
    try:
        return json.loads(text[text.index("{"): text.rindex("}") + 1])
    except json.JSONDecodeError:
        return None
