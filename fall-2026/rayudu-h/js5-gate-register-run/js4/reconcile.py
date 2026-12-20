"""PLAN.md S10: recompute every number in a run's report from the trace, the saved raw files and the
notes as they were before the run, with an independent reader (checks.raw_ids), and compare."""
from __future__ import annotations

import gzip
import json
from pathlib import Path

from . import checks


def reconcile(run_dir: Path) -> dict:
    run_dir = Path(run_dir)
    report = json.loads((run_dir / "report.json").read_text())
    before = json.loads((run_dir / "notes-before.json").read_text())
    trace = [json.loads(l) for l in open(run_dir / "trace.jsonl")]
    start = next(e for e in trace if e["event"] == "run-start")
    mismatches = []
    if report.get("plan_sha256") != start.get("plan_sha256"):
        mismatches.append({"what": "PLAN.md sha256", "report": report.get("plan_sha256"), "trace": start.get("plan_sha256")})
    for label, r in report["boards"].items():
        if r.get("status") != "ok":
            continue
        system, board = label.split(":", 1)
        raw = gzip.decompress((run_dir / "raw" / f"{system}-{board}.json.gz").read_bytes())
        ids = set(checks.raw_ids(system, raw))
        keys = {f"{system}:{board}:{i}" for i in ids}
        prev = {k for k, e in before["entries"].items() if e["board"] == label}
        recomputed = {"today": len(keys), "new": len(keys - prev),
                      "gone_candidates": len({k for k in prev if before["entries"][k]["status"] == "listed"} - keys)}
        for field, val in recomputed.items():
            if r.get(field) != val:
                mismatches.append({"what": f"{label} {field}", "report": r.get(field), "recomputed": val})
        diff_event = [e for e in trace if e["event"] == "S4-diff" and e["board"] == label]
        if diff_event and diff_event[-1]["new"] != r.get("new"):
            mismatches.append({"what": f"{label} new (trace vs report)", "report": r.get("new"), "trace": diff_event[-1]["new"]})
    return {"ok": not mismatches, "mismatches": mismatches}
