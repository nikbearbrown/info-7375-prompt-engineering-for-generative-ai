"""The dispatcher: every tool call goes through here (contract sections 3 and 4).

Order of checks for each call:
  1. Is the tool in POLICY? Unknown tools are DENIED, even if a callable was supplied.
  2. Are the arguments valid? (search k must be 1..20; read_passage needs a pid)
  3. write_brief only (contract sections 4 and 12, amended 2026-12-17 after the audit):
     an Approval with decision "approve" from a non-automatic approver, its fingerprint
     equal to the current proposal's and every fingerprinted field shown; run_id equal
     to this run; the target is runs/<run_id>/brief.md and nothing else (resolved,
     symlinks followed, still inside the run folder), and it does not exist yet; the
     same approval is recorded in runs/<run_id>/approvals.jsonl; and the sha256 of
     runs/<run_id>/trace.jsonl still equals the proposal's trace_sha256.
Every call, allowed or denied, becomes one trace line with its verdict.
No tool here opens a network connection.
"""

from __future__ import annotations

import hashlib
from collections.abc import Callable
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Any, cast

from arl.scout.gate import (
    AUTO_APPROVER,
    Approval,
    Proposal,
    fingerprint,
    is_recorded,
    render_brief,
    shown_fields,
)
from arl.scout.toolspec import POLICY, SEARCH_TOOLS
from arl.scout.trace import TraceWriter

MAX_K = 20
TRACE_NAME = "trace.jsonl"
RUN_TRACE_NAME = "trace.jsonl"  # the run's own trace, whatever this dispatcher traces to
BRIEF_NAME = "brief.md"
__all__ = ["POLICY", "SEARCH_TOOLS", "Dispatcher", "ToolResult", "Verdict"]


class Verdict(str, Enum):
    """The dispatcher's decision on one call."""

    ALLOWED = "ALLOWED"
    DENIED = "DENIED"


@dataclass(frozen=True)
class ToolResult:
    """Outcome of one call. `error` is set when an allowed tool raised."""

    verdict: Verdict
    value: Any = None
    reason: str = ""
    error: str | None = None


def _safe_run_id(run_id: str) -> str:
    if not run_id or run_id in {".", ".."} or "/" in run_id or "\\" in run_id:
        raise ValueError(f"invalid run_id {run_id!r}")
    return run_id


class Dispatcher:
    """Checks POLICY, runs allowed tools, records every call in the run's trace."""

    def __init__(
        self,
        tools: dict[str, Callable[..., Any]],
        *,
        runs_root: Path,
        run_id: str,
        trace_name: str = TRACE_NAME,
        on_trace: Callable[[dict[str, Any]], None] | None = None,
    ) -> None:
        self.tools = dict(tools)
        self.runs_root = Path(runs_root)
        self.run_id = _safe_run_id(run_id)
        self.run_dir = self.runs_root / self.run_id
        self.run_dir.mkdir(parents=True, exist_ok=True)
        self.trace_path = self.run_dir / trace_name
        self.trace = TraceWriter(self.trace_path, on_append=on_trace)
        self.proposal: Proposal | None = None
        self.budget_left: Callable[[], dict[str, int]] = dict

    def set_proposal(self, proposal: Proposal) -> None:
        """The proposal a write_brief approval must match."""
        self.proposal = proposal

    # --- checks -----------------------------------------------------------------------

    def _check_args(self, tool: str, args: dict[str, Any]) -> str | None:
        """None if valid, else the denial reason."""
        if tool in SEARCH_TOOLS:
            query, k = args.get("query"), args.get("k", 10)
            if not isinstance(query, str) or not query.strip():
                return "query must be a non-empty string"
            if not isinstance(k, int) or isinstance(k, bool) or not 1 <= k <= MAX_K:
                return f"k must be an integer from 1 to {MAX_K}, got {k!r}"
        elif tool == "read_passage":
            if not isinstance(args.get("pid"), str):
                return "pid must be a string"
        return None

    def _write_target(self, args: dict[str, Any]) -> tuple[Path | None, str]:
        """(resolved path, "") if write_brief may run, else (None, denial reason)."""
        approval = args.get("approval")
        if not isinstance(approval, Approval):
            return None, "no approval"
        if approval.decision != "approve":
            return None, f"approval decision is {approval.decision!r}, not 'approve'"
        if approval.approver == AUTO_APPROVER:
            return None, "an automatic approver cannot approve a write"
        if self.proposal is None:
            return None, "no current proposal"
        if approval.fingerprint != fingerprint(self.proposal):
            return None, "approval fingerprint does not match the current proposal"
        missing = [f for f in shown_fields(self.proposal) if f not in approval.fields_shown]
        if missing:
            return None, f"approval did not show every fingerprinted field: {missing}"
        if args.get("run_id") != self.run_id:
            return None, f"run_id {args.get('run_id')!r} is not this run ({self.run_id!r})"
        rel = args.get("path", BRIEF_NAME)
        if rel != BRIEF_NAME:
            return None, f"write_brief writes only {BRIEF_NAME}, not {rel!r}"
        root = self.run_dir.resolve()
        target = (self.run_dir / BRIEF_NAME).resolve()  # follows a symlinked brief.md
        if target.parent != root:
            return None, f"{BRIEF_NAME} resolves outside runs/{self.run_id}/"
        if target.exists():
            return None, f"{BRIEF_NAME} already exists; a brief is never overwritten"
        if not is_recorded(self.run_dir, approval):
            return None, "approval is not recorded in this run's approvals.jsonl"
        trace = self.run_dir / RUN_TRACE_NAME
        if not trace.is_file():
            return None, f"{RUN_TRACE_NAME} is missing; the approved trace cannot be checked"
        if hashlib.sha256(trace.read_bytes()).hexdigest() != self.proposal.trace_sha256:
            return None, f"{RUN_TRACE_NAME} no longer matches the approved trace_sha256"
        return target, ""

    # --- the one entry point -------------------------------------------------------------

    def call(
        self,
        tool: str,
        args: dict[str, Any] | None,
        *,
        step: int = 0,
        decision: str = "",
        note: str = "",
    ) -> ToolResult:
        """Check, run (if allowed) and trace one tool call."""
        args = dict(args or {})
        result = self._run(tool, args)
        notes = [n for n in (note, result.reason, result.error and f"error: {result.error}") if n]
        label = getattr(result.value, "retriever", None)
        if label:
            notes.append(f"retriever={label}")
        self.trace.append(
            {
                "step": step,
                "decision": decision,
                "tool": tool,
                "args": _trace_args(args),
                "result_pids": _result_pids(tool, args, result),
                "policy_verdict": result.verdict.value,
                "budget_left": self.budget_left(),
                "note": "; ".join(notes),
            }
        )
        return result

    def _run(self, tool: str, args: dict[str, Any]) -> ToolResult:
        if tool not in POLICY:
            return ToolResult(Verdict.DENIED, reason=f"tool {tool!r} is not in POLICY")
        reason = self._check_args(tool, args)
        if reason:
            return ToolResult(Verdict.DENIED, reason=reason)
        if POLICY[tool] == "gated_write":
            target, reason = self._write_target(args)
            if target is None:
                return ToolResult(Verdict.DENIED, reason=reason)
            try:
                target.parent.mkdir(parents=True, exist_ok=True)
                # _write_target returns a target only when a proposal is set.
                target.write_text(render_brief(cast(Proposal, self.proposal)))
            except OSError as exc:
                return ToolResult(Verdict.ALLOWED, reason="write failed", error=str(exc))
            return ToolResult(Verdict.ALLOWED, value=str(target))
        fn = self.tools.get(tool)
        if fn is None:
            return ToolResult(Verdict.DENIED, reason=f"tool {tool!r} is not available")
        try:
            if tool in SEARCH_TOOLS:
                value = fn(args["query"], args.get("k", 10))
            else:
                value = fn(args["pid"])
        except Exception as exc:  # noqa: BLE001  a tool failure is recorded, not raised
            return ToolResult(Verdict.ALLOWED, error=f"{type(exc).__name__}: {exc}")
        return ToolResult(Verdict.ALLOWED, value=value)


def _trace_args(args: dict[str, Any]) -> dict[str, Any]:
    """Args as shown in the trace: an Approval is reduced to fingerprint and decision."""
    out = dict(args)
    approval = out.get("approval")
    if isinstance(approval, Approval):
        out["approval"] = {
            "fingerprint": approval.fingerprint,
            "decision": approval.decision,
            "approver": approval.approver,
        }
    return out


def _result_pids(tool: str, args: dict[str, Any], result: ToolResult) -> list[str]:
    if result.verdict is not Verdict.ALLOWED or result.error:
        return []
    if tool in SEARCH_TOOLS:
        return [str(hit[0]) for hit in result.value]
    if tool == "read_passage":
        return [args["pid"]]
    return []
