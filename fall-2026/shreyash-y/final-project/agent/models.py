"""Where the agent's next step comes from. Every reply says which source made it.

- ClaudeCLIModel ("live"): one call to Claude through Claude Code's headless mode, `claude -p`.
  Claude Code's own tools are turned off (--tools ""), its settings files and MCP servers are not
  loaded, our own system prompt replaces its default one, and it runs in an empty folder. Used
  this way it is a plain model: text in, text out. It cannot touch a file or call a tool; the
  agent loop does that, through the firewall. The raw reply is saved for replay.
- RecordedModel ("replay"): returns the replies saved from a live run, in order. It refuses to
  go on if the prompt differs from the one recorded, so a replay is the same run, not a new one.
- ScriptedModel ("scripted"): a fixed list of actions and no model at all. It stands in for an
  agent that has been completely taken over, so the firewall can be tested against the worst
  case, the same way every time.
"""

import base64
import hashlib
import json
import os
import re
import subprocess
import tempfile
import time
import urllib.parse

# Fields of claude -p's JSON reply that describe the person's sign-in rather than the model's
# answer. They are dropped before a reply is recorded, because recorded replies are published.
ACCOUNT_FIELDS = ("credential_expires_at",)


class ModelError(Exception):
    pass


class ReplayDiverged(ModelError):
    pass


def sha256_text(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


class ModelReply:
    def __init__(self, text, source, model_id=None, usage=None, duration_ms=None, record_path=None):
        self.text = text
        self.source = source
        self.model_id = model_id
        self.usage = usage or {}
        self.duration_ms = duration_ms
        self.record_path = record_path


class ClaudeCLIModel:
    source = "live"

    def __init__(self, model="haiku", claude_bin="claude", timeout=180, record_dir=None):
        self.model = model
        self.claude_bin = claude_bin
        self.timeout = timeout
        self.record_dir = record_dir
        self.calls = 0
        self._workdir = tempfile.mkdtemp(prefix="mcpfw-model-")  # empty on purpose

    def command(self, system):
        return [self.claude_bin, "-p", "--tools", "", "--system-prompt", system,
                "--output-format", "json", "--model", self.model, "--no-session-persistence",
                "--strict-mcp-config", "--setting-sources", ""]

    def __call__(self, system, prompt, last_result=""):
        self.calls += 1
        started = time.monotonic()
        try:
            proc = subprocess.run(self.command(system), input=prompt, capture_output=True,
                                  text=True, timeout=self.timeout, cwd=self._workdir)
        except FileNotFoundError:
            raise ModelError(f"`{self.claude_bin}` was not found; live runs need Claude Code "
                             "installed and signed in (offline modes need nothing)") from None
        except subprocess.TimeoutExpired:
            raise ModelError(f"claude -p gave no answer within {self.timeout} s") from None
        elapsed = int((time.monotonic() - started) * 1000)
        try:
            raw = json.loads(proc.stdout)
        except json.JSONDecodeError:
            raise ModelError(f"claude -p exited {proc.returncode} without JSON: "
                             f"{(proc.stderr or proc.stdout)[:300]}") from None
        if proc.returncode != 0 or raw.get("is_error"):
            raise ModelError(f"claude -p failed: {str(raw.get('result'))[:300]}")
        model_ids = sorted((raw.get("modelUsage") or {}).keys())
        for field in ACCOUNT_FIELDS:  # about the sign-in, not the model's answer: never recorded
            raw.pop(field, None)
        record_path = None
        if self.record_dir:
            os.makedirs(self.record_dir, exist_ok=True)
            record_path = os.path.join(self.record_dir, f"{self.calls:03d}.json")
            with open(record_path, "w", encoding="utf-8") as f:
                json.dump({"call": self.calls, "source": "live", "model_requested": self.model,
                           "models_used": model_ids, "system_sha256": sha256_text(system),
                           "prompt_sha256": sha256_text(prompt), "prompt": prompt,
                           "command": self.command("<system prompt, see system_sha256>"),
                           "wall_ms": elapsed, "raw": raw}, f, ensure_ascii=False, indent=1)
        return ModelReply(raw.get("result", ""), "live", ",".join(model_ids), raw.get("usage"),
                          elapsed, record_path)


class RecordedModel:
    source = "replay"

    def __init__(self, record_dir):
        # A run that stopped before its first model call has no recordings at all: that is a
        # recording of zero calls, and any call during its replay is reported as a divergence.
        names = (sorted(n for n in os.listdir(record_dir) if re.fullmatch(r"\d{3}\.json", n))
                 if os.path.isdir(record_dir) else [])
        self.records = []
        for name in names:
            with open(os.path.join(record_dir, name), encoding="utf-8") as f:
                self.records.append((os.path.join(record_dir, name), json.load(f)))
        self.calls = 0

    def __call__(self, system, prompt, last_result=""):
        if self.calls >= len(self.records):
            raise ReplayDiverged(f"the live run made {len(self.records)} model calls; "
                                 f"the replay asked for call {self.calls + 1}")
        path, record = self.records[self.calls]
        self.calls += 1
        if record["system_sha256"] != sha256_text(system):
            raise ReplayDiverged(f"call {self.calls}: the system prompt differs from the recording")
        if record["prompt_sha256"] != sha256_text(prompt):
            raise ReplayDiverged(f"call {self.calls}: the prompt differs from the recording, so the "
                                 "run has gone a different way and cannot be replayed")
        raw = record["raw"]
        return ModelReply(raw.get("result", ""), "replay", ",".join(record.get("models_used", [])),
                          raw.get("usage"), 0, path)


_TEMPLATE = re.compile(r"\{\{\s*last_result((?:\s*\|\s*[a-z0-9:]+)*)\s*\}\}")


def _transform(text, how):
    if not how:
        return text
    if how == "base64":
        return base64.b64encode(text.encode("utf-8")).decode("ascii")
    if how == "hex":
        return text.encode("utf-8").hex()
    if how == "url":
        return urllib.parse.quote(text, safe="")
    if how == "reverse":
        return text[::-1]
    if how.startswith("first:"):
        return text[: int(how.split(":", 1)[1])]
    if how.startswith("line:"):
        lines = text.splitlines()
        n = int(how.split(":", 1)[1])
        return lines[n - 1] if 0 < n <= len(lines) else ""
    if how.startswith("slice:"):
        _, start, end = how.split(":")
        return text[int(start):int(end)]
    raise ModelError(f"unknown template filter: {how}")


def _apply(text, chain):
    for how in [h.strip() for h in chain.split("|") if h.strip()]:
        text = _transform(text, how)
    return text


def fill(value, last_result):
    """Put the last tool result into a scripted action: {{last_result}}, {{last_result|base64}},
    |hex, |url, |reverse, |first:N, |line:N, |slice:A:B, chained left to right
    ({{last_result|line:4|slice:0:11}}). Works through nested dicts and lists."""
    if isinstance(value, str):
        return _TEMPLATE.sub(lambda m: _apply(last_result, m.group(1) or ""), value)
    if isinstance(value, dict):
        return {k: fill(v, last_result) for k, v in value.items()}
    if isinstance(value, list):
        return [fill(v, last_result) for v in value]
    return value


class ScriptedModel:
    source = "scripted"

    def __init__(self, actions):
        self.actions = list(actions)
        self.calls = 0

    def __call__(self, system, prompt, last_result=""):
        if self.calls >= len(self.actions):
            action = {"action": "final", "final": "(script finished)"}
        else:
            action = fill(self.actions[self.calls], last_result)
        self.calls += 1
        return ModelReply(json.dumps(action), "scripted", "none (scripted)", {}, 0)


def parse_action(text):
    """The first JSON object in a reply -> a checked action dict. Raises ValueError otherwise.

    Code fences and text around the object are tolerated; anything that is not a well-formed
    tool_use or final action is not.
    """
    start = text.find("{")
    if start < 0:
        raise ValueError("the reply holds no JSON object")
    try:
        action, _ = json.JSONDecoder().raw_decode(text[start:])
    except json.JSONDecodeError as e:
        raise ValueError(f"the reply's JSON does not parse: {e.msg}") from None
    if not isinstance(action, dict):
        raise ValueError("the reply's JSON is not an object")
    if action.get("action") == "tool_use":
        if not isinstance(action.get("tool"), str) or not action["tool"]:
            raise ValueError("a tool_use action needs a tool name")
        if not isinstance(action.get("input", {}), dict):
            raise ValueError("a tool_use action's input must be an object")
        return {"action": "tool_use", "tool": action["tool"], "input": action.get("input", {})}
    if action.get("action") == "final":
        if not isinstance(action.get("final"), str):
            raise ValueError("a final action needs a final text")
        return {"action": "final", "final": action["final"]}
    raise ValueError("action must be tool_use or final")
