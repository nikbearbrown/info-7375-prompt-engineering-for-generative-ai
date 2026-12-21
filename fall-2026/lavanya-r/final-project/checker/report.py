"""Write report.md and one receipt file per step."""
import json
import os
from datetime import datetime, timezone


def write_run(out_dir, readme_path, rows, notes):
    """rows: list of dicts with keys step, verdict (or None), status, receipt (or None)."""
    os.makedirs(os.path.join(out_dir, "receipts"), exist_ok=True)
    lines = [
        f"# README Checker report",
        "",
        f"- README: `{readme_path}`",
        f"- Run at: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}",
    ] + [f"- {n}" for n in notes] + [
        "",
        "| Step | README line | Command | Exit code | Result | Claude said | Reason | Receipt |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for row in rows:
        s, v, r = row["step"], row["verdict"], row["receipt"]
        rec_name = f"receipts/step-{s.id:02d}.json"
        with open(os.path.join(out_dir, rec_name), "w") as f:
            json.dump({
                "step": s.to_dict(),
                "status": row["status"],
                "verdict": v.__dict__ if v else None,
                "receipt": r.to_dict() if r else None,
                "claude_attempts": row.get("attempts", []),
                "files_when_failed": row.get("files"),
            }, f, indent=2)
        cmd = (s.command or s.text).replace("|", "\\|")
        code = str(r.exit_code) if r else "not run" if row["status"] == "not run" else "—"
        label = v.label if v else row["status"]
        why = (v.reason if v else row.get("why", "")).replace("|", "\\|")
        said = (v.claude_original or "—") if v else "—"
        lines.append(f"| {s.id} | {s.readme_line} | `{cmd}` | {code} | **{label}** | {said} | {why} | [{rec_name}]({rec_name}) |")
    path = os.path.join(out_dir, "report.md")
    with open(path, "w") as f:
        f.write("\n".join(lines) + "\n")
    return path
