"""Verdicts: Lavanya R's rules turned into code.

Order (notes/2026-12-14-rules-and-premortem-draft3.md, part A), first match wins:
  1 unclear   2 blocked   3 fail   4 warning   5 pass
"Confirmed" (draft 4): Claude judges whether the README caused a failure; the code checks
that the quote Claude cites really is in the receipt and that the cited line and command
are the step's own. If that check fails, the defect is not confirmed and the step is
blocked, with the citation failure in the report.
Independent check (draft 3, part C): a network signal in a failed receipt overrides a
Claude "fail" to blocked; Claude's original verdict and the signal are kept.
"""
import json
import re
from dataclasses import dataclass, field
from typing import Optional

from .receipt import Receipt
from .signals import find_network_signal, find_warning_signal
from .steps import Step

PLACEHOLDER = re.compile(r"<[A-Za-z][A-Za-z0-9 _.-]*>")


class ContractError(ValueError):
    """Claude's reply does not follow the required format."""


@dataclass
class Policy:
    """What the runner refuses to run. Each entry: (pattern, the limitation reported)."""
    refused: list = field(default_factory=lambda: [
        (r"(^|[;&|]\s*)sudo\b", "the runner does not permit sudo"),
        (r"(^|[;&|]\s*)su\b", "the runner does not permit switching user (su)"),
        (r"\bdbeaver\b", "the runner cannot open GUI applications (DBeaver)"),
        (r"\baws\s+configure\b", "the runner has no cloud credentials (aws configure)"),
        (r"(^|[;&|]\s*)docker\b", "the runner does not run Docker inside the sandbox"),
        (r"(^|[;&|]\s*)systemctl\b", "the runner has no system service manager (systemctl)"),
    ])

    def limitation(self, command: str) -> Optional[str]:
        for pattern, why in self.refused:
            if re.search(pattern, command, re.IGNORECASE):
                return why
        return None


@dataclass
class Verdict:
    label: str                       # unclear | blocked | fail | warning | pass
    reason: str
    evidence: dict
    ran: bool
    claude_original: Optional[str] = None
    override_signal: Optional[str] = None


@dataclass
class Status:
    status: str                      # "not run"
    stopped_by: int


def preflight(step: Step, policy: Policy) -> Optional[Verdict]:
    """Decide before running, from the README line alone. None means: go ahead and run."""
    base = {"readme_line": step.readme_line, "readme_text": step.text}
    if not step.command:
        return Verdict("unclear", "the instruction names no runnable command; not guessed",
                       base, ran=False)
    limit = policy.limitation(step.command)
    if limit:
        return Verdict("blocked", f"clear instruction, but {limit}",
                       {**base, "runner_limitation": limit}, ran=False)
    m = PLACEHOLDER.search(step.command)
    if m:
        return Verdict("fail", "the README leaves a literal placeholder where a real value is needed",
                       {**base, "placeholder": m.group(0)}, ran=False)
    return None


def parse_claude_reply(text: str, step: Step) -> dict:
    """Accept exactly one JSON object with the four fields, nothing around it."""
    t = (text or "").strip()
    if not (t.startswith("{") and t.endswith("}")):
        raise ContractError("reply is not a single JSON object")
    try:
        obj = json.loads(t)
    except json.JSONDecodeError as e:
        raise ContractError(f"reply is not valid JSON: {e}") from None
    keys = {"verdict", "readme_line", "quote", "reason"}
    if not isinstance(obj, dict) or not (set(obj) == keys or set(obj) == keys | {"paths"}):
        raise ContractError(f"reply fields must be exactly {sorted(keys)} plus optional 'paths', "
                            f"got {sorted(obj) if isinstance(obj, dict) else type(obj).__name__}")
    paths = obj.get("paths", [])
    if not isinstance(paths, list) or not all(isinstance(x, str) for x in paths):
        raise ContractError("paths must be a list of text")
    obj["paths"] = paths
    if obj["verdict"] not in ("fail", "blocked"):
        raise ContractError(f"verdict must be fail or blocked, got {obj['verdict']!r}")
    if not isinstance(obj["readme_line"], int) or obj["readme_line"] != step.readme_line:
        raise ContractError(f"readme_line must be {step.readme_line}, got {obj['readme_line']!r}")
    if not isinstance(obj["quote"], str) or not isinstance(obj["reason"], str) or not obj["reason"].strip():
        raise ContractError("quote and reason must be text, and reason must not be empty")
    return obj


def decide(step: Step, receipt: Receipt, claude_reply: Optional[dict], files: Optional[dict] = None) -> Verdict:
    """Verdict for a step that ran. claude_reply is only needed when the command failed.
    files: the project's file list taken when the step failed (d04 fix,
    notes/2026-12-19-recovery-and-d04-decisions.md item 3); every path Claude cites must be in it."""
    out = receipt.output
    net = find_network_signal(out)
    ev = {"readme_line": step.readme_line, "command": receipt.command,
          "exit_code": receipt.exit_code, "timed_out": receipt.timed_out}

    if receipt.exit_code == 0 and not receipt.timed_out:
        missing = step.promised_output and step.promised_output not in out
        if missing and net:
            return Verdict("blocked", "promised output missing, and the receipt shows an outside network failure",
                           {**ev, "missing_promised_output": step.promised_output, "signal": net}, ran=True)
        if missing:
            return Verdict("fail", "the README promises output that did not appear",
                           {**ev, "missing_promised_output": step.promised_output}, ran=True)
        warn = find_warning_signal(out)
        if warn:
            return Verdict("warning", "succeeded, but the output contains a warning signal",
                           {**ev, "signal": warn}, ran=True)
        return Verdict("pass", "exit code 0, promised output present or none promised, no warning signal",
                       ev, ran=True)

    # The command failed (non-zero exit or timeout).
    if claude_reply is None:
        return Verdict("blocked", "command failed and no valid Claude judgment is available; cause uncertain",
                       {**ev, "signal": net}, ran=True)
    said = claude_reply["verdict"]
    quote = claude_reply["quote"]
    ev = {**ev, "claude_quote": quote, "claude_reason": claude_reply["reason"]}

    if said == "blocked":
        return Verdict("blocked", "Claude judged the cause outside the README or uncertain",
                       {**ev, "signal": net}, ran=True, claude_original="blocked")

    # Claude said fail: the independent check comes first, then the citation check.
    if net:
        return Verdict("blocked", f"overridden: network failure signal {net!r} in the receipt",
                       {**ev, "signal": net}, ran=True, claude_original="fail", override_signal=net)
    verified = (bool(quote.strip()) and quote in out
                and claude_reply["readme_line"] == step.readme_line
                and receipt.command == step.command)
    ev["citation_verified"] = verified
    cited = claude_reply.get("paths") or []
    if cited:
        listed = set((files or {}).get("paths") or [])
        missing = [x for x in cited if x not in listed]
        ev["claude_paths"], ev["paths_verified"] = cited, not missing and files is not None
        if not ev["paths_verified"]:
            return Verdict("blocked", "citation failed: cited path(s) not in the project's file list: "
                           + ", ".join(missing or cited), ev, ran=True, claude_original="fail")
    if not verified:
        return Verdict("blocked", "citation failed: Claude's quote, line or command does not match the receipt",
                       ev, ran=True, claude_original="fail")
    return Verdict("fail", "documentation defect confirmed by a quote found in the receipt",
                   ev, ran=True, claude_original="fail")


def not_run_after(steps: list, failed_id: int) -> dict:
    """Steps stopped by a fail or blocked step. Each step depends on the previous one
    unless it was marked independent at the gate."""
    stopped = {}
    ids = [s.id for s in steps]
    if failed_id not in ids:
        return stopped
    prev_stopped = True  # the failed step itself counts as stopped for its successor
    for s in steps[ids.index(failed_id) + 1:]:
        if prev_stopped and not s.independent:
            stopped[s.id] = Status("not run", failed_id)
            prev_stopped = True
        else:
            prev_stopped = False
    return stopped
