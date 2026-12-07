"""O4: report.md and report.json for one day-run."""

from __future__ import annotations

import json
from collections import Counter
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any


def _checks(traces: dict[str, dict[str, Any]]) -> dict[str, Counter[str]]:
    out: dict[str, Counter[str]] = {}
    for t in traces.values():
        for claims in t.get("claims", {}).values():
            for c in claims:
                out.setdefault(f"{c['check']['name']} ({c['claim_id']})", Counter())[
                    c["check"]["result"]
                ] += 1
        for r in t.get("k2_new", {}).values():
            out.setdefault("K2 (all new postings)", Counter())[r[0]] += 1
    return out


def write_report(
    day_dir: Path,
    trace: dict[str, Any],
    traces: dict[str, dict[str, Any]],
    verdict: dict[str, Any],
    summary: dict[str, Any] | None,
    diff: dict[str, Any],
) -> None:
    """Writes the day-run's human-readable report into ``day_dir``."""
    m = trace["metrics"]
    checks = _checks(traces)
    now = datetime.now(UTC)
    lines = [
        f"# JS4 day-run {trace['run_id']} ({trace['label']})",
        "",
        f"Memory v{trace['start_version']:04d} → v{trace['end_version']:04d}. "
        f"Steps in order: watchers {trace['watcher_steps']}, "
        f"orchestrator {trace['steps']}; "
        f"a topological order of PLAN.md: {trace['order_ok']}.",
        "",
        "## Metrics (from the trace; recounted from the memory files)",
        "",
        "| metric | value |",
        "|---|---:|",
        *[f"| {k} | {v} |" for k, v in m.items()],
        "",
        f"Independent recount from memory files: {trace['independent_recount']}; "
        f"mismatch: {trace['trace_mismatch'] or 'none'}.",
        "",
        "## Watchers",
        "",
    ]
    for name, t in traces.items():
        lines.append(f"- **{name}**: {t.get('result')}; budget {t.get('budget')}")
        for b in t.get("boards", []):
            lines.append(
                f"  - {b['board']}: status {b['status']}, {b['jobs']} postings, "
                f"complete={b['complete']} {b['why_incomplete'] or ''}"
            )
    lines += [
        "",
        "## Claim checks (result counts)",
        "",
        "| check (claim) | pass | fail | cannot_check |",
        "|---|---:|---:|---:|",
    ]
    lines += [
        f"| {k} | {c['pass']} | {c['fail']} | {c['cannot_check']} |"
        for k, c in sorted(checks.items())
    ]
    lines += [
        "",
        "## Claude summary (O2) and its check (O3)",
        "",
        f"Verdict: **{verdict['verdict']}**.",
        "",
    ]
    if summary:
        lines += [
            f"- `{c.get('metric')}` = {c.get('value')}: {c.get('text')}"
            for c in summary.get("claims", [])
        ]
    lines += ["", *[f"- {r[0]}: {r[1]}" for r in verdict["results"]], ""]
    if verdict["verdict"] != "accepted":
        lines.append("The report's numbers are the trace's, not the summary's.")
    lines += ["", "## Day diff (O5)", ""]
    for board, kinds in sorted(diff.get("boards", {}).items()):
        lines.append(
            f"- {board}: "
            + ", ".join(f"{k} {len(v)}" for k, v in sorted(kinds.items()))
        )
    # confirmed gone first (strongest evidence), then missing
    fnt = sorted(diff.get("fresh_not_true", []), key=lambda f: f["now"] != "gone")
    lines += [
        "",
        f"## Fresh is not true: {len(fnt)} postings memory listed as live, "
        "found missing or gone",
        "",
    ]
    for f in fnt[:15]:
        lines.append(
            f"- `{f['key']}` {f['title']!r}: memory said listed as of {f['as_of']}"
            f" ({f['source_of_that']}); now **{f['now']}** "
            f"({f['now_source_entry'].get('kind')} "
            f"{f['now_source_entry'].get('check', '')} "
            f"{f['now_source_entry'].get('url', '')} "
            f"status {f['now_source_entry'].get('status')})"
        )
    stale = [
        f for f in fnt if now - datetime.fromisoformat(f["as_of"]) > timedelta(hours=24)
    ]
    lines += ["", f"M5: {len(stale)} of these had an `as_of` older than 24 hours.", ""]
    (day_dir / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (day_dir / "report.json").write_text(
        json.dumps(
            {
                "metrics": m,
                "checks": {k: dict(v) for k, v in checks.items()},
                "summary_verdict": verdict["verdict"],
                "fresh_not_true": len(fnt),
            },
            indent=1,
        )
        + "\n"
    )
