"""Model adapters. `mock` (default, offline, deterministic) and `claude-cli` (opt-in, live).

Every adapter returns a ModelResult. The mock adapter stamps its output as mock;
mock results can never be counted as live measurements (T34, T35).
The live adapter runs `claude -p` with Claude Code's own tools switched off,
with a fixed argument list (no shell) and a per-call timeout.
"""

import json
import re
import shutil
import subprocess
import time
from dataclasses import dataclass, field

from .checks import scan_sensitive


class ModelError(Exception):
    """The model call failed or returned something unusable."""


class SensitiveDataBlocked(Exception):
    """A prompt contained credentials or personal data and was not sent (T36)."""


@dataclass
class ModelResult:
    text: str
    mode: str
    model: str
    cost_usd: float = 0.0
    latency_s: float = 0.0
    raw: dict = field(default_factory=dict)


def parse_json(text):
    """Extract one JSON object from model text (tolerates a ```json fence)."""
    m = re.search(r"```(?:json)?\s*(\{.*\})\s*```", text, re.S)
    body = m.group(1) if m else text
    start, end = body.find("{"), body.rfind("}")
    if start < 0 or end < start:
        raise ModelError("no JSON object in model output")
    try:
        return json.loads(body[start : end + 1])
    except ValueError as exc:
        raise ModelError(f"malformed JSON from model: {exc}") from exc


def guard_outbound(system, prompt):
    kinds = scan_sensitive(system + "\n" + prompt)
    if kinds:
        raise SensitiveDataBlocked("prompt not sent: contains " + ", ".join(kinds))


# ---------------------------------------------------------------- mock

class MockModel:
    """Deterministic fixtures. Reads the task from the prompt's JSON block and answers in schema."""

    mode = "mock"
    model = "mock-fixtures-v1"

    def __init__(self, overrides=None):
        # overrides: {role: callable(task) -> dict} lets tests script any behaviour.
        self.overrides = overrides or {}
        self.calls = []

    def complete(self, role, system, prompt):
        guard_outbound(system, prompt)
        task = json.loads(prompt.split("<task>", 1)[1].split("</task>", 1)[0])
        self.calls.append((role, task))
        key = role if role in self.overrides else role.split(":")[0]
        if key in self.overrides:
            out = self.overrides[key](task)
            text = out if isinstance(out, str) else json.dumps(out)
        else:
            text = json.dumps(getattr(self, "_" + role.split(":")[0])(task))
        return ModelResult(text=text, mode=self.mode, model=self.model)

    # agents: turn 1 asks for sources, turn 2 drafts from what it read
    def _agent(self, task):
        if task["turn"] == 1:
            return {"tool_requests": [{"tool": "read_source", "source_id": s["id"]} for s in task["available_sources"]]}
        return self._draft(task["section"], task["sources_read"], task.get("issues", []))

    def _draft(self, section, sources, issues):
        prefix = {"market": "M", "customer": "C", "risk": "K"}[section]
        claims = []
        for i, s in enumerate(sources[:3], 1):
            claims.append({
                "id": f"{prefix}{i}",
                "text": f"{s['publisher']} reports: {s['excerpt']}",
                "status": "supported",
                "source_id": s["id"],
                "quote": s["excerpt"],
            })
        claims.append({"id": f"{prefix}{len(claims) + 1}", "text": f"Assumption to test: the {section} effect holds for this product's users.", "status": "hypothesis", "source_id": None, "quote": None})
        out = {"section": section, "claims": claims, "unknowns": [f"No first-party {section} data for this product."]}
        if section == "risk":
            out["risks"] = [
                {"id": "R1", "scenario": "Users do not adopt the feature", "likelihood": 3, "impact": 4, "rationale": "Adoption is unproven for this product.", "claim_ids": [claims[0]["id"]], "early_signal": "Low usage in week 1", "mitigation": "Stage the rollout"},
                {"id": "R2", "scenario": "The change hurts an existing metric", "likelihood": 2, "impact": 5, "rationale": "Changes can disrupt habits.", "claim_ids": [], "early_signal": "Drop in the guardrail metric", "mitigation": "Guardrail metric with a rollback rule"},
            ]
            out["experiments"] = [
                {"id": "E1", "hypothesis": "The feature improves the objective metric", "method": "50/50 A/B test", "cohort": "New sessions, 2 weeks", "metric": "Objective metric (e.g. completion rate)", "threshold": "+2 percentage points, p < 0.05", "decision_rule": "Ship to 100% only if threshold met and guardrail flat", "risk_ids": ["R1", "R2"]},
            ]
        return out

    def _evaluator(self, task):
        return {"verdict": "pass", "issues": []}

    def _baseline(self, task):
        sources = task["sources"]
        return {
            "sections": {name: self._draft(name, sources, []) for name in ("market", "customer", "risk")},
        }


# ---------------------------------------------------------------- live: claude -p

class ClaudeCLIModel:
    """Live calls through the Claude Code CLI using the operator's existing login.

    Flags (checked against `claude --help`, v2.1.333, 2026-12-14/17):
    --print, --model, --system-prompt, --output-format json, --tools "" (none),
    --no-session-persistence. Cost and model come from the CLI's JSON report.
    """

    mode = "live"

    def __init__(self, model_alias="haiku", timeout_s=180, binary="claude"):
        self.model_alias = model_alias
        self.model = model_alias  # replaced by the exact model id the CLI reports
        self.timeout_s = timeout_s
        self.binary = shutil.which(binary) or binary

    def argv(self, system):
        return [
            self.binary, "--print",
            "--model", self.model_alias,
            "--system-prompt", system,
            "--output-format", "json",
            "--tools", "",
            "--no-session-persistence",
        ]

    def complete(self, role, system, prompt):
        guard_outbound(system, prompt)
        start = time.monotonic()
        try:
            proc = subprocess.run(self.argv(system), input=prompt, capture_output=True, text=True, timeout=self.timeout_s, shell=False)
        except FileNotFoundError as exc:
            raise ModelError("the `claude` CLI is not installed or not on PATH") from exc
        except subprocess.TimeoutExpired as exc:
            raise ModelError(f"claude -p timed out after {self.timeout_s}s") from exc
        latency = time.monotonic() - start
        if proc.returncode != 0:
            raise ModelError(f"claude -p exited {proc.returncode}: {proc.stderr.strip()[:300]}")
        try:
            report = json.loads(proc.stdout)
        except ValueError as exc:
            raise ModelError("claude -p did not return JSON") from exc
        if report.get("is_error"):
            raise ModelError(f"claude -p reported an error: {str(report.get('result'))[:300]}")
        usage = report.get("modelUsage") or {}
        if usage:
            self.model = sorted(usage, key=lambda k: -float(usage[k].get("costUSD", 0) or 0))[0]
        return ModelResult(
            text=report.get("result") or "",
            mode=self.mode,
            model=self.model,
            cost_usd=float(report.get("total_cost_usd") or 0.0),
            latency_s=round(latency, 2),
            raw={k: report.get(k) for k in ("session_id", "num_turns", "usage", "modelUsage", "total_cost_usd", "duration_ms")},
        )


def make_model(name, **kw):
    if name == "mock":
        return MockModel(**kw)
    if name == "claude-cli":
        return ClaudeCLIModel(**kw)
    raise ValueError(f"unknown model adapter {name!r} (use mock or claude-cli)")
