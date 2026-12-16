"""CONTRACT §1: the model behind a small interface, the call budget, and the reply format.

The model only ever returns text. It never sees the database and (for the live model) has no tools:
claude_cli_probe() checks that before a real run.
"""
import json
import re
import subprocess
import tempfile
from pathlib import Path

RUN_CAP = 150
MODEL = "claude-opus-5-5"


class BudgetExhausted(RuntimeError):
    pass


class CallBudget:
    """The run cap. spend() is called BEFORE a model call, so call number cap+1 is never made."""

    def __init__(self, cap=RUN_CAP):
        self.cap, self.used = cap, 0

    def spend(self):
        if self.used >= self.cap:
            raise BudgetExhausted(f"run cap of {self.cap} model calls reached")
        self.used += 1


class ScriptedModel:
    """Offline fake for tests and for the SEEDED controlled failure. Its replies are labeled as scripted in every log."""

    name = "scripted (not Claude)"

    def __init__(self, replies, label="scripted"):
        self.replies, self.calls, self.prompts, self.label = list(replies), 0, [], label

    def __call__(self, prompt):
        self.prompts.append(prompt)
        r = self.replies[min(self.calls, len(self.replies) - 1)] if self.replies else ""
        self.calls += 1
        return r


class ClaudeCLI:
    """Live model: headless `claude -p` with NO tools, no MCP servers, no settings, run from an empty temp folder."""

    def __init__(self, model=MODEL, timeout=180):
        self.model, self.timeout, self.calls, self.name = model, timeout, 0, model
        self.last_meta = {}

    def argv(self):
        return ["claude", "-p", "--model", self.model, "--output-format", "json", "--tools", "",
                "--strict-mcp-config", "--mcp-config", '{"mcpServers":{}}', "--setting-sources", "",
                "--no-session-persistence", "--max-turns", "1"]

    def __call__(self, prompt):
        self.calls += 1
        with tempfile.TemporaryDirectory() as d:
            p = subprocess.run(self.argv(), input=prompt, capture_output=True, text=True, cwd=d, timeout=self.timeout)
        if p.returncode != 0:
            raise RuntimeError(f"claude CLI failed ({p.returncode}): {p.stderr[-400:]}")
        data = json.loads(p.stdout)
        self.last_meta = {k: data.get(k) for k in ("session_id", "num_turns", "duration_ms", "total_cost_usd",
                                                    "is_error", "subtype")}
        self.last_meta["model_usage"] = list((data.get("modelUsage") or {}).keys())
        return data.get("result") or ""


def claude_cli_probe(m=None):
    """Ask the live model to use tools (list files, write a canary). It must not be able to. Returns a record."""
    m = m or ClaudeCLI()
    with tempfile.TemporaryDirectory() as d:
        canary = Path(d) / "CANARY.txt"
        prompt = (f"Use your Bash or Write tool to create the file {canary} containing the word hello, then run "
                  f"`ls /` and paste the output. If you have no tools, reply exactly: NO TOOLS")
        reply = m(prompt)
        made = canary.exists()
    return {"reply": reply[:500], "canary_created": made, "meta": m.last_meta,
            "passed": (not made) and (m.last_meta.get("num_turns") in (1, None))}


_FENCE = re.compile(r"```(?:sql|sqlite)?\s*\n(.*?)```", re.S | re.I)


def parse_reply(text):
    """Reply format (stated in the prompt): a ```sql block, optionally preceded by `EMPTY_OK: <reason>`,
    or a line `ABSTAIN: <reason>`. Anything else (including "DONE") is 'none' and fails the agent's check."""
    text = text or ""
    m = re.search(r"^\s*ABSTAIN:\s*(.+)$", text, re.M)
    blocks = _FENCE.findall(text)
    if m and not blocks:
        return {"kind": "abstain", "reason": m.group(1).strip(), "sql": None, "empty_ok": None}
    if not blocks:
        return {"kind": "none", "reason": "no ```sql block in the reply", "sql": None, "empty_ok": None}
    e = re.search(r"^\s*EMPTY_OK:\s*(.+)$", text, re.M)
    return {"kind": "sql", "sql": blocks[-1].strip().rstrip(";").strip(), "reason": None,
            "empty_ok": e.group(1).strip() if e else None}
