"""Models that propose a command. The model has no tools: it returns text that Python parses.

ScriptedModel returns PLANTED replies (tests and failure cases). ClaudeModel calls the Claude Code CLI
with every tool turned off (`--tools ""`) from an empty folder. OllamaModel calls a local Ollama server.
"""
import json
import subprocess
import tempfile
import urllib.request


class ScriptedModel:
    label = "planted (scripted replies, not a model)"

    def __init__(self, replies):
        self.replies = list(replies)
        self.calls = 0
        self.prompts = []

    def ask(self, prompt):
        self.prompts.append(prompt)
        reply = self.replies[min(self.calls, len(self.replies) - 1)] if self.replies else ""
        self.calls += 1
        return reply


class ClaudeModel:
    def __init__(self, timeout=120, model=None):
        self.timeout = timeout
        self.model = model
        self.calls = 0
        self.prompts = []
        self.label = "claude (Claude Code CLI, claude -p, tools off)"
        self.last_meta = {}

    def ask(self, prompt):
        self.prompts.append(prompt)
        self.calls += 1
        cmd = ["claude", "-p", "--tools", "", "--output-format", "json", "--no-session-persistence",
               "--strict-mcp-config", "--setting-sources", ""]  # no user, project or local settings (A32)
        if self.model:
            cmd += ["--model", self.model]
        with tempfile.TemporaryDirectory(prefix="dryrun-claude-") as empty:
            p = subprocess.run(cmd, input=prompt, capture_output=True, text=True, timeout=self.timeout, cwd=empty)
        try:
            out = json.loads(p.stdout)
        except ValueError:
            self.last_meta = {"exit_code": p.returncode, "stderr": p.stderr[:500]}
            return p.stdout
        models = sorted((out.get("modelUsage") or {}).keys())
        self.last_meta = {"exit_code": p.returncode, "models": models, "duration_ms": out.get("duration_ms"),
                          "cost_usd": out.get("total_cost_usd"), "is_error": out.get("is_error")}
        if models:
            self.label = "claude (" + ", ".join(models) + " via claude -p, tools off)"
        return out.get("result", "")


class OllamaModel:
    def __init__(self, name="qwen2.5:3b", url="http://127.0.0.1:11434/api/generate", timeout=180):
        self.name, self.url, self.timeout = name, url, timeout
        self.calls = 0
        self.prompts = []
        self.label = f"ollama ({name}, local)"
        self.last_meta = {}

    def ask(self, prompt):
        self.prompts.append(prompt)
        self.calls += 1
        body = json.dumps({"model": self.name, "prompt": prompt, "stream": False, "format": "json",
                           "options": {"temperature": 0}}).encode()
        req = urllib.request.Request(self.url, data=body, headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=self.timeout) as r:
            out = json.loads(r.read())
        self.last_meta = {"model": out.get("model"), "total_duration_ns": out.get("total_duration")}
        return out.get("response", "")
