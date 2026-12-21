"""Reading finished runs: the review queue, the timeline (scout show) and report.md.

Everything here reads the files a run leaves in runs/<run_id>/ (trace.jsonl,
gate_trace.jsonl, approvals.jsonl, gate_proposal.json, pending_proposal.json) and writes
only report.md and gate_proposal.json, which are harness records, not tool output. Nothing
here calls a retriever, the Verifier or a policy, and nothing here goes through
write_brief: a brief is still written only by the dispatcher after a recorded approval.

Added 2026-12-18 (hardening sprint, contract section 12 amendment).
"""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from arl.scout.exits import ExitCode
from arl.scout.gate import (
    APPROVALS_NAME,
    PENDING_NAME,
    Citation,
    Proposal,
    fingerprint,
    proposal_payload,
    visible,
)
from arl.scout.trace import to_jsonable

TRACE_NAME = "trace.jsonl"
GATE_TRACE_NAME = "gate_trace.jsonl"
GATE_PROPOSAL_NAME = "gate_proposal.json"
CLI_ORIGIN = "scout-cli"  # written into gate_proposal.json by the scout CLI (2026-12-18)
DEFAULT_QUEUE_LIMIT = 20
REPORT_NAME = "report.md"
BRIEF_NAME = "brief.md"


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    """Every JSON line of a file; an empty list when the file does not exist."""
    if not path.is_file():
        return []
    with path.open() as f:
        return [json.loads(line) for line in f if line.strip()]


def read_json(path: Path) -> dict[str, Any] | None:
    """A JSON object from a file, or None when the file does not exist."""
    if not path.is_file():
        return None
    data: dict[str, Any] = json.loads(path.read_text())
    return data


def proposal_from_payload(data: dict[str, Any]) -> Proposal:
    """Rebuild a Proposal from a saved payload (pending_proposal.json, gate_proposal.json)."""
    created = data.get("created_at")
    run_info = data.get("run_info")
    return Proposal(
        question=data["question"],
        final_query=data["final_query"],
        cited=[Citation(c["pid"], c["snippet"]) for c in data["cited"]],
        exit_code=ExitCode(data["exit_code"]),
        trace_sha256=data["trace_sha256"],
        created_at=datetime.fromisoformat(created) if created else None,
        run_info=dict(run_info) if run_info else None,
    )


def save_gate_proposal(run_dir: Path, proposal: Proposal, origin: str = CLI_ORIGIN) -> Path:
    """Record the proposal the gate showed (payload, fingerprint, time, origin) as a harness
    file. `origin` says which harness made the run; the review queue uses it."""
    path = run_dir / GATE_PROPOSAL_NAME
    record = proposal_payload(proposal) | {
        "fingerprint": fingerprint(proposal),
        "created_at": to_jsonable(proposal.created_at),
        "origin": origin,
    }
    path.write_text(json.dumps(record, indent=2) + "\n")
    return path


# --- the review queue ---------------------------------------------------------------


@dataclass(frozen=True)
class PendingRun:
    """A run whose proposal was deferred and has not been decided since."""

    run_id: str
    question: str
    exit_code: str
    cited: list[str]
    created_at: datetime | None
    tier: str = "unknown"  # fixture or mini
    origin: str = "script"  # scout-cli, or script (eval_mini.py, controlled_failure.py)


def is_pending(run_dir: Path) -> bool:
    """A run is pending only while the LAST decision in its approvals.jsonl is a defer.

    pending_proposal.json must exist (it is what review shows) and no brief.md may exist.
    After an approve or refuse the run leaves the queue; pending_proposal.json is kept as
    part of the audit record, never deleted.
    """
    if not (run_dir / PENDING_NAME).is_file() or (run_dir / BRIEF_NAME).exists():
        return False
    decisions = read_jsonl(run_dir / APPROVALS_NAME)
    return bool(decisions) and decisions[-1].get("decision") == "defer"


def run_origin(run_dir: Path) -> str:
    """scout-cli or script.

    The scout CLI writes gate_proposal.json, with "origin": "scout-cli" since 2026-12-18
    (gate_proposal.json files from earlier on 2026-12-18 have no origin field and were
    also written only by the CLI). eval_mini.py and controlled_failure.py call gate_run
    directly and never write gate_proposal.json; their older runs are also recognised by
    the run-id naming of eval_mini.py (`_eval`). Runs from before 2026-12-18 with no
    gate_proposal.json are counted as script runs.
    """
    if "_eval" in run_dir.name:
        return "script"
    shown = read_json(run_dir / GATE_PROPOSAL_NAME)
    if shown is None:
        return "script"
    return str(shown.get("origin", CLI_ORIGIN))


def run_tier(run_dir: Path, data: dict[str, Any]) -> str:
    """fixture or mini, from the saved run_info; falls back to the qid in the run id."""
    tier = str((data.get("run_info") or {}).get("tier", ""))
    for name in ("fixture", "mini"):
        if tier.startswith(name):
            return name
    return "fixture" if "_fx-" in run_dir.name else "mini"


def pending_runs(runs_root: Path) -> list[PendingRun]:
    """Every pending run under runs_root, newest first."""
    out: list[PendingRun] = []
    if not runs_root.is_dir():
        return out
    for run_dir in (p for p in runs_root.iterdir() if p.is_dir()):
        if not is_pending(run_dir):
            continue
        data = read_json(run_dir / PENDING_NAME) or {}
        created = data.get("created_at")
        out.append(
            PendingRun(
                run_id=run_dir.name,
                question=str(data.get("question", "")),
                exit_code=str(data.get("exit_code", "")),
                cited=[str(c.get("pid")) for c in data.get("cited", [])],
                created_at=datetime.fromisoformat(created) if created else None,
                tier=run_tier(run_dir, data),
                origin=run_origin(run_dir),
            )
        )
    oldest = datetime.min.replace(tzinfo=UTC)
    return sorted(out, key=lambda r: (r.created_at or oldest, r.run_id), reverse=True)


@dataclass(frozen=True)
class QueueView:
    """What `scout review` prints: the shown rows and what was left out."""

    rows: list[PendingRun]
    total: int  # pending runs that pass the filters
    hidden_scripts: int
    hidden_other_tier: int


def queue_view(
    runs: list[PendingRun],
    *,
    limit: int | None = DEFAULT_QUEUE_LIMIT,
    include_scripts: bool = False,
    tier: str | None = None,
) -> QueueView:
    """Filter (script runs, tier) and cut to `limit` (None = all), keeping newest first."""
    kept = runs
    hidden_scripts = 0
    if not include_scripts:
        hidden_scripts = sum(r.origin != CLI_ORIGIN for r in kept)
        kept = [r for r in kept if r.origin == CLI_ORIGIN]
    hidden_tier = 0
    if tier:
        hidden_tier = sum(r.tier != tier for r in kept)
        kept = [r for r in kept if r.tier == tier]
    shown = kept if limit is None else kept[:limit]
    return QueueView(shown, len(kept), hidden_scripts, hidden_tier)


def format_view(view: QueueView, now: datetime | None = None) -> str:
    """The queue table followed by one line on what was left out."""
    lines = [format_queue(view.rows, now)]
    if len(view.rows) < view.total:
        lines.append(f"showing {len(view.rows)} of {view.total} (use --all or --limit N)")
    if view.hidden_scripts:
        lines.append(f"{view.hidden_scripts} script runs hidden (use --include-scripts)")
    if view.hidden_other_tier:
        lines.append(f"{view.hidden_other_tier} runs from the other tier hidden (--tier)")
    return "\n".join(lines)


def format_age(created_at: datetime | None, now: datetime | None = None) -> str:
    """'3d 4h', '2h 5m' or '7m'; '?' when the time was not recorded."""
    if created_at is None:
        return "?"
    seconds = int(((now or datetime.now(UTC)) - created_at).total_seconds())
    days, rest = divmod(max(seconds, 0), 86400)
    hours, rest = divmod(rest, 3600)
    minutes = rest // 60
    if days:
        return f"{days}d {hours}h"
    if hours:
        return f"{hours}h {minutes}m"
    return f"{minutes}m"


def format_queue(rows: list[PendingRun], now: datetime | None = None) -> str:
    """The review queue as a fixed-width table."""
    if not rows:
        return "No pending proposals."
    table = [("run_id", "exit_code", "cited", "age", "question")]  # newest first
    for r in rows:
        cited = ",".join(r.cited) or "-"
        table.append((r.run_id, r.exit_code, cited, format_age(r.created_at, now), r.question))
    widths = [max(len(row[i]) for row in table) for i in range(4)]
    lines = []
    for row in table:
        cells = [row[i].ljust(widths[i]) for i in range(4)] + [visible(row[4])[:80]]
        lines.append("  ".join(cells).rstrip())
    return "\n".join(lines)


# --- the timeline (scout show) ------------------------------------------------------


def _step_or_raw(fmt: Callable[[dict[str, Any]], str], line: dict[str, Any]) -> str:
    """A formatted trace line, or the raw line marked malformed (e.g. a hand-edited trace)."""
    try:
        return fmt(line)
    except (KeyError, TypeError):
        return f"[malformed trace line] {json.dumps(line, ensure_ascii=False)[:200]}"


def timeline_lines(run_dir: Path) -> list[str]:
    """A readable timeline: every run trace line, then every gate trace line and decision."""
    # Imported here: cli imports this module.
    from arl.scout.cli import format_step

    trace = read_jsonl(run_dir / TRACE_NAME)
    gate = read_jsonl(run_dir / GATE_TRACE_NAME)
    approvals = read_jsonl(run_dir / APPROVALS_NAME)
    lines = [f"=== run {run_dir.name} ===", f"--- {TRACE_NAME} ({len(trace)} lines) ---"]
    lines += [_step_or_raw(format_step, x) for x in trace]
    lines.append(f"--- gate decisions ({APPROVALS_NAME}, {len(approvals)}) ---")
    lines += [
        f"{a.get('time', '?')}  {a.get('decision')} by {a.get('approver')}  "
        f"fingerprint {str(a.get('fingerprint', ''))[:16]}..."
        for a in approvals
    ]
    lines.append(f"--- {GATE_TRACE_NAME} ({len(gate)} lines) ---")
    lines += [_step_or_raw(format_step, x) for x in gate]
    files = [n for n in (BRIEF_NAME, PENDING_NAME) if (run_dir / n).exists()]
    lines.append(f"--- outcome files: {', '.join(files) or 'none'} ---")
    return lines


# --- report.md ----------------------------------------------------------------------


def _cell(value: Any) -> str:
    """A table cell: control characters visible, pipes escaped, kept short."""
    return visible(str(value)).replace("|", "\\|")[:160]


def render_report(run_dir: Path) -> str:
    """report.md, rendered only from the run's trace and gate files."""
    trace = read_jsonl(run_dir / TRACE_NAME)
    gate = read_jsonl(run_dir / GATE_TRACE_NAME)
    approvals = read_jsonl(run_dir / APPROVALS_NAME)
    shown = read_json(run_dir / GATE_PROPOSAL_NAME) or read_json(run_dir / PENDING_NAME) or {}
    info = shown.get("run_info") or {}
    exit_line = trace[-1] if trace and trace[-1].get("decision") == "exit" else {}
    out = [
        f"# Scout run report: {run_dir.name}",
        "",
        (
            "Written by the harness from trace.jsonl and the gate files. It is not a brief "
            "and was not written through write_brief."
        ),
        "",
        f"- **Question:** {visible(str(shown.get('question', 'not recorded')))}",
        f"- **Tier:** {info.get('tier', 'not recorded')}",
        f"- **Policy:** {info.get('policy', 'not recorded')}",
        f"- **Verifier:** {info.get('verifier', 'not recorded')}",
        f"- **Retrievers used:** {info.get('retrievers', 'not recorded')}",
        f"- **Exit code:** {exit_line.get('note', 'not recorded')}",
        "",
        f"## Steps ({len(trace)} trace lines)",
        "",
        "| # | step | decision | tool | verdict | note |",
        "|---|---|---|---|---|---|",
    ]
    for i, x in enumerate(trace, 1):
        out.append(
            f"| {i} | {x.get('step')} | {_cell(x.get('decision'))} | {_cell(x.get('tool') or '-')}"
            f" | {_cell(x.get('policy_verdict'))} | {_cell(x.get('note') or '')} |"
        )
    quarantined = [x for x in trace if x.get("policy_verdict") == "QUARANTINED"]
    out += ["", f"## Quarantines ({len(quarantined)})", ""]
    out += [
        f"- {_cell(','.join(x.get('result_pids') or []))}: {_cell(x.get('note'))}"
        for x in quarantined
    ]
    if not quarantined:
        out.append("None.")
    cited = shown.get("cited") or []
    out += ["", f"## Citations ({len(cited)})", ""]
    out += [f"- `{_cell(c.get('pid'))}`: {_cell(c.get('snippet'))}" for c in cited]
    if not cited:
        out.append("None.")
    out += ["", f"## Gate decisions ({len(approvals)})", ""]
    out += [
        f"- {a.get('time', '?')}: **{a.get('decision')}** by {a.get('approver')}" for a in approvals
    ]
    if not approvals:
        out.append("None recorded.")
    writes = [x for x in gate if x.get("tool") == "write_brief"]
    out += ["", f"## write_brief calls at the gate ({len(writes)})", ""]
    out += [f"- {_cell(x.get('policy_verdict'))}: {_cell(x.get('note') or '')}" for x in writes]
    if not writes:
        out.append("None.")
    outcome = "brief.md written" if (run_dir / BRIEF_NAME).exists() else "no brief.md"
    if is_pending(run_dir):
        outcome += "; proposal pending (scout review)"
    out += ["", f"**Outcome:** {outcome}."]
    return "\n".join(out) + "\n"


def write_report(run_dir: Path) -> Path:
    """Write (or rewrite) runs/<run_id>/report.md from the trace and gate files."""
    path = run_dir / REPORT_NAME
    path.write_text(render_report(run_dir))
    return path
