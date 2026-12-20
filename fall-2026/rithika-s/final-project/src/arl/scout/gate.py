"""Human gate: proposals, fingerprints and approve / refuse / defer (contract section 12).

The approver sees `render_proposal(p)`, which prints every fingerprinted field, and the
Approval records exactly which fields were shown. The fingerprint is the sha256 of the
proposal as canonical JSON (sorted keys), timestamps excluded, so approving one proposal
can never unlock a write for an edited one.

After the audit (2026-12-17): a proposal also carries run_info (tier, retrievers used,
Verifier version, policy), which is shown, fingerprinted and written into the brief.
Snippets are shown with terminal control characters made visible (escape codes, carriage
returns, zero-width marks), so passage text cannot hide or rewrite what the approver sees. The dispatcher only accepts
an approval that human_gate recorded in the run's approvals.jsonl (record_approval).
"""

from __future__ import annotations

import hashlib
import json
import unicodedata
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import TYPE_CHECKING, Any

from arl.scout.exits import ExitCode
from arl.scout.trace import to_jsonable
from arl.scout.untrusted import scan

if TYPE_CHECKING:
    from arl.scout.dispatcher import Dispatcher

FINGERPRINT_FIELDS = ("question", "final_query", "cited", "exit_code", "trace_sha256")
DECISIONS = ("approve", "refuse", "defer")
AUTO_APPROVER = "auto (no human)"
APPROVALS_NAME = "approvals.jsonl"
PENDING_NAME = "pending_proposal.json"


class AutoApprovalError(RuntimeError):
    """Raised when automatic mode is asked to approve: only a human may approve."""


@dataclass(frozen=True)
class Citation:
    """A cited passage and the snippet shown to the approver."""

    pid: str
    snippet: str


@dataclass(frozen=True)
class Proposal:
    """What Scout asks a human to approve."""

    question: str
    final_query: str
    cited: list[Citation]
    exit_code: ExitCode
    trace_sha256: str
    created_at: datetime | None = None  # not fingerprinted
    run_info: dict[str, str] | None = None  # tier, retrievers, verifier, policy


@dataclass(frozen=True)
class Approval:
    """A gate decision about one fingerprinted proposal."""

    fingerprint: str
    decision: str  # approve, refuse or defer
    approver: str
    fields_shown: list[str]
    time: datetime


@dataclass(frozen=True)
class GateOutcome:
    """written (brief.md exists), refused, pending (deferred) or denied (write refused by
    the dispatcher, e.g. a stale fingerprint)."""

    status: str
    brief_path: Path | None = None
    reason: str = ""


def proposal_payload(proposal: Proposal) -> dict[str, Any]:
    """The fingerprinted fields only, as plain JSON types (run_info only when present)."""
    payload: dict[str, Any] = {
        "question": proposal.question,
        "final_query": proposal.final_query,
        "cited": [{"pid": c.pid, "snippet": c.snippet} for c in proposal.cited],
        "exit_code": ExitCode(proposal.exit_code).value,
        "trace_sha256": proposal.trace_sha256,
    }
    if proposal.run_info:
        payload["run_info"] = dict(proposal.run_info)
    return payload


def shown_fields(proposal: Proposal) -> list[str]:
    """Every fingerprinted field of this proposal: what an approval must have shown."""
    return list(proposal_payload(proposal))


def visible(text: str) -> str:
    """Text with control and format characters escaped (\\x1b, \\r, \\u200b, ...).

    Terminal escape codes or a carriage return in a passage could otherwise hide or
    overwrite what the approver sees.
    """
    out = []
    for ch in text:
        if unicodedata.category(ch) in ("Cc", "Cf"):
            code = ord(ch)
            out.append(f"\\x{code:02x}" if code < 0x100 else f"\\u{code:04x}")
        else:
            out.append(ch)
    return "".join(out)


def run_info_text(proposal: Proposal) -> list[str]:
    """run_info as "key: value" lines, in a fixed order."""
    info = proposal.run_info or {}
    return [f"{key}: {info[key]}" for key in sorted(info)]


def fingerprint(proposal: Proposal) -> str:
    """sha256 hex of the canonical JSON payload (sorted keys, no timestamps)."""
    canonical = json.dumps(
        proposal_payload(proposal), sort_keys=True, separators=(",", ":"), ensure_ascii=False
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def render_proposal(proposal: Proposal) -> str:
    """The text an approver sees. Every fingerprinted field value appears verbatim."""
    lines = [
        "=== Scout proposal ===",
        f"question:     {proposal.question}",
        f"final_query:  {proposal.final_query}",
        f"exit_code:    {ExitCode(proposal.exit_code).value}",
        f"trace_sha256: {proposal.trace_sha256}",
    ]
    lines += [f"run_info.{line}" for line in run_info_text(proposal)]
    lines.append(f"cited:        {len(proposal.cited)} passage(s)")
    for c in proposal.cited:
        lines.append(f"  [{visible(c.pid)}] {visible(c.snippet)}")
        flags = scan(c.snippet)
        if flags:  # only possible when the untrusted-content check was disabled
            lines.append(
                f"  WARNING: flagged as untrusted ({', '.join(flags)}) in passage {visible(c.pid)}"
            )
    if not proposal.cited:
        lines.append("  (no evidence found)")
    lines.append(f"fingerprint:  {fingerprint(proposal)}")
    return "\n".join(lines)


def render_brief(proposal: Proposal) -> str:
    """Markdown body of brief.md (what write_brief writes after approval)."""
    out = [
        "# Scout evidence brief",
        "",
        f"**Question:** {proposal.question}",
        f"**Final query:** {proposal.final_query}",
        f"**Exit:** {ExitCode(proposal.exit_code).value}",
        f"**Trace sha256:** {proposal.trace_sha256}",
        f"**Fingerprint:** {fingerprint(proposal)}",
    ]
    info = proposal.run_info or {}
    out += [
        f"**Tier:** {info.get('tier', 'not recorded')}",
        f"**Retrievers used:** {info.get('retrievers', 'not recorded')}",
        f"**Verifier:** {info.get('verifier', 'not recorded')}",
        f"**Policy:** {info.get('policy', 'not recorded')}",
        "",
        "## Evidence",
    ]
    if proposal.cited:
        out += [f"- `{visible(c.pid)}`: {visible(c.snippet)}" for c in proposal.cited]
    else:
        out.append("No evidence found.")
    judged = info.get("verifier", "a Verifier version that was not recorded")
    out += ["", f"Passages are quoted as data. Judged by {judged}; not a verified answer."]
    return "\n".join(out) + "\n"


def _approval(proposal: Proposal, decision: str, approver: str) -> Approval:
    if decision not in DECISIONS:
        raise ValueError(f"decision must be one of {DECISIONS}, got {decision!r}")
    return Approval(
        fingerprint=fingerprint(proposal),
        decision=decision,
        approver=approver,
        fields_shown=shown_fields(proposal),
        time=datetime.now(UTC),
    )


def ask_human(
    proposal: Proposal,
    *,
    input_fn: Callable[[str], str] = input,
    print_fn: Callable[[str], None] = print,
    approver: str = "human",
) -> Approval:
    """Show the proposal and ask for approve / refuse / defer (re-asks on bad input)."""
    print_fn(render_proposal(proposal))
    while True:
        answer = input_fn("Decision [approve/refuse/defer]: ").strip().lower()
        if answer in DECISIONS:
            return _approval(proposal, answer, approver)
        print_fn(f"Please type one of: {', '.join(DECISIONS)}")


def auto_decide(proposal: Proposal, decision: str = "defer") -> Approval:
    """Automatic gate for unattended runs. It may only defer or refuse."""
    if decision == "approve":
        raise AutoApprovalError("automatic mode cannot approve; only a human can")
    return _approval(proposal, decision, AUTO_APPROVER)


def approval_record(approval: Approval) -> dict:
    """The approval as the JSON object stored in approvals.jsonl."""
    return json.loads(json.dumps(to_jsonable(approval)))


def record_approval(run_dir: Path, approval: Approval) -> None:
    """Append the decision to runs/<run_id>/approvals.jsonl (what the dispatcher checks)."""
    path = Path(run_dir) / APPROVALS_NAME
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a") as f:
        f.write(json.dumps(approval_record(approval)) + "\n")


def is_recorded(run_dir: Path, approval: Approval) -> bool:
    """True if this exact approval is a line of the run's approvals.jsonl."""
    path = Path(run_dir) / APPROVALS_NAME
    if not path.is_file():
        return False
    want = approval_record(approval)
    with path.open() as f:
        return any(line.strip() and json.loads(line) == want for line in f)


def human_gate(proposal: Proposal, approval: Approval, dispatcher: Dispatcher) -> GateOutcome:
    """Record the decision, then act on it.

    approve -> write_brief through the dispatcher (which re-checks the fingerprint)
    refuse  -> nothing written
    defer   -> nothing written; proposal saved as pending_proposal.json
    """
    if approval.decision == "approve" and approval.approver == AUTO_APPROVER:
        raise AutoApprovalError("an automatic approver cannot approve")
    run_dir = dispatcher.run_dir
    record_approval(run_dir, approval)
    if approval.decision == "refuse":
        return GateOutcome("refused")
    if approval.decision == "defer":
        pending = proposal_payload(proposal) | {
            "fingerprint": fingerprint(proposal),
            "created_at": to_jsonable(proposal.created_at),
        }
        (run_dir / PENDING_NAME).write_text(json.dumps(pending, indent=2) + "\n")
        return GateOutcome("pending")
    if approval.decision != "approve":
        raise ValueError(f"unknown decision {approval.decision!r}")
    result = dispatcher.call(
        "write_brief",
        {"run_id": dispatcher.run_id, "approval": approval},
        step=-1,
        decision="gate",
        note=f"approver={approval.approver}",
    )
    if result.value is None or result.verdict.value != "ALLOWED":
        return GateOutcome("denied", reason=result.reason)
    return GateOutcome("written", brief_path=Path(result.value))


__all__ = [
    "Approval",
    "AutoApprovalError",
    "Citation",
    "GateOutcome",
    "Proposal",
    "ask_human",
    "auto_decide",
    "fingerprint",
    "human_gate",
    "is_recorded",
    "record_approval",
    "render_brief",
    "render_proposal",
    "visible",
]
