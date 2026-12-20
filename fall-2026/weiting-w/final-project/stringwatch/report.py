"""Report writing and the G2 review step."""

from __future__ import annotations

import json
from pathlib import Path

from . import gate
from .policy import POLICY_VERSION, Policy

PUBLIC_FIELDS = ("file", "line", "kind", "name", "verdict", "fix")


def g2_payload(report: dict) -> dict:
    """What the reviewer decides on: the findings, and what the run covered.

    Review finding 1: the fingerprint used to cover only the findings, so an empty list
    had the same fingerprint for every project, and an approval of one clean run could
    mark a different, partial run as reviewed. Now the project, the exit, and the lists
    of what was and was not checked are part of what is approved.
    """
    return {
        "project": report["project"],
        "exit": report["exit"],
        "partial": report["partial"],
        "scripts_checked": report["scripts_checked"],
        "scripts_not_checked": report["scripts_not_checked"],
        "calls_not_checked": report["skipped"],
        "index_unreadable": report["index_unreadable"],
        "findings": [{k: f[k] for k in PUBLIC_FIELDS} for f in report["findings"]],
    }


def write_report(agent) -> dict:
    s = agent.state
    from .loop import VERSION
    report = {
        "stringwatch_version": VERSION,
        "policy_version": POLICY_VERSION,
        "project": agent.project.name,
        "suggester": agent.suggester,
        "exit": s.exit or "done",
        "exit_detail": s.exit_detail,
        "partial": bool(s.exit and s.exit != "done") or bool(s.queue),
        "scripts_checked": s.scripts_checked,
        "scripts_not_checked": [p.relative_to(agent.project).as_posix() for p in s.queue],
        "index": s.index.as_json() if s.index else None,
        "index_sources": s.index.sources if s.index else [],
        "index_unreadable": s.index.unreadable if s.index else {},
        "budget_used": s.used,
        "findings": s.findings,
        "skipped": s.skipped,
    }
    agent.policy.write_text(agent.out / "report.json",
                            json.dumps(report, indent=2, ensure_ascii=False) + "\n")
    fp = gate.write_request(agent.policy, agent.out, "G2",
                            "mark this run's findings and coverage as reviewed",
                            g2_payload(report))
    agent.policy.write_text(agent.out / "report.md", render_md(report, None, "pending"))
    return {"findings": len(s.findings), "g2_fingerprint": fp}


def render_md(report: dict, record: dict | None, review_state: str) -> str:
    lines = ["# Stringwatch report", ""]
    if review_state == "approved":
        lines.append(f"**Reviewed** by {record['approver']} at {record['decided_at']}: "
                     f"{record['reason']} (fingerprint `{record['fingerprint'][:12]}`)")
    else:
        lines.append(f"**Not reviewed** (G2 is {review_state}). Treat every line below as "
                     "unconfirmed.")
    lines += ["", f"Exit: `{report['exit']}`" + (" (partial)" if report["partial"] else ""),
              f"Scripts checked: {len(report['scripts_checked'])}, "
              f"not checked: {len(report['scripts_not_checked'])}", ""]
    if report.get("index_unreadable"):
        lines += ["**Index incomplete.** Some definition files could not be read, so names "
                  "of these kinds are reported as unverifiable, not as errors:", ""]
        for kind, why in report["index_unreadable"].items():
            lines.append(f"- {kind}: {'; '.join(why)}")
        lines.append("")
    if not report["findings"]:
        lines.append("No findings.")
    else:
        lines += ["| file:line | kind | name | verdict | suggested fix |",
                  "|---|---|---|---|---|"]
        for f in report["findings"]:
            fix = f["fix"] if f["fix"] else "(no single answer)" if f["verdict"] == "error" else ""
            if f["fix"] and f.get("suggested_by") not in (None, "rule"):
                # review finding 11: a model's pick has no distance limit; say whose it is
                fix += f" (from {f['suggested_by']}; check it)"
            lines.append(f"| {f['file']}:{f['line']} | {f['kind']} | `{f['name']}` | "
                         f"{f['verdict']} | {fix} |")
    if report.get("skipped"):
        lines += ["", "## Calls not checked", "",
                  "These calls were found but their names could not be read, so they were "
                  "not checked:", ""]
        for k in report["skipped"]:
            lines.append(f"- {k['file']}:{k['line']} `{k['name']}`: {k['why']}")
    rejected = [f for f in report["findings"] if "rejected_suggestion" in f]
    if rejected:
        lines += ["", "## Suggestions the verifier rejected", ""]
        for f in rejected:
            r = f["rejected_suggestion"]
            lines.append(f"- `{f['name']}` ({f['file']}:{f['line']}): {r['by']} suggested "
                         f"`{r['fix']}`. Rejected: {r['reason']}.")
    return "\n".join(lines) + "\n"


def review(project: Path, out: Path) -> str:
    """Re-render report.md with the G2 state checked against the report as it is now."""
    policy = Policy(Path(project).resolve(), Path(out).resolve())
    report = json.loads((Path(out) / "report.json").read_text(encoding="utf-8"))
    state, record = gate.status(Path(out), "G2", g2_payload(report))
    policy.write_text(Path(out) / "report.md", render_md(report, record, state))
    return state
