"""Listing-gate results per board, from the saved evidence and from the trace, side by side.

    .venv/bin/python checks/gate_report.py <run_dir>

Read-only; imports nothing from agent/. For each saved listing (last attempt per board) it
re-parses the raw bytes: HTTP status (meta file), jobs in the array, unique IDs, exact
duplicates, conflicting duplicate IDs, Greenhouse meta.total, the pre-run accepted count and
the 80% floor, and its own anomaly verdict (PLAN.md v0.2 section 3). It prints the production
gate's verdict from the trace's listing-gate event next to it. Exit 0 if every verdict agrees,
1 if any differs, 2 if unreadable.
"""

import json
import sys
from pathlib import Path


def canon(v):
    return json.dumps(v, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def main(argv=None) -> int:
    argv = argv if argv is not None else sys.argv[1:]
    if len(argv) != 1:
        print(__doc__, file=sys.stderr)
        return 2
    run_dir = Path(argv[0])
    try:
        events = [json.loads(l) for l in (run_dir / "trace.jsonl").read_text().splitlines() if l.strip()]
        pre = json.loads((run_dir / "pre-run-memory.json").read_bytes()) or {"boards": {}}
    except (OSError, ValueError) as err:
        print(f"error: {err}", file=sys.stderr)
        return 2
    gates = {e["board"]: e for e in events if e["operation"] == "listing-gate"}
    bad = 0
    print("board               http  jobs  unique  exact_dups  conflicts  meta.total      baseline  floor(80%)  anomaly(mine)  trace_outcome  agree")
    for meta_path in sorted(run_dir.glob("raw/*/*/attempt-*.meta.json")):
        provider, token = meta_path.parent.parent.name, meta_path.parent.name
        key = f"{provider}/{token}"
        meta = json.loads(meta_path.read_bytes())
        raw = meta_path.with_name(meta_path.name.replace(".meta.json", ".raw"))
        data = json.loads(raw.read_bytes()) if raw.exists() else {}
        jobs = data.get("jobs", []) if isinstance(data, dict) else []
        first, dups, conflicts = {}, 0, set()
        for j in jobs:
            if j["id"] not in first:
                first[j["id"]] = j
            elif canon(j) == canon(first[j["id"]]):
                dups += 1
            else:
                conflicts.add(j["id"])
        base_fact = (pre["boards"].get(key) or {}).get("accepted_listing_count")
        baseline = base_fact["value"] if base_fact else None
        reasons = []
        if meta.get("status") != 200:
            reasons.append(f"HTTP {meta.get('status')}")
        if conflicts:
            reasons.append("conflicting duplicates")
        total = "n/a (Ashby)"
        if provider == "greenhouse":
            m = data.get("meta") if isinstance(data, dict) else None
            total = m.get("total", "missing") if isinstance(m, dict) else "missing"
            if type(total) is not int or total != len(jobs):
                reasons.append(f"meta.total {total} vs {len(jobs)} jobs")
        if not first:
            reasons.append("zero IDs")
        elif baseline is not None and len(first) * 5 < baseline * 4:
            reasons.append("below 80%")
        mine = "yes: " + "; ".join(reasons) if reasons else "no"
        theirs = (gates.get(key) or {}).get("outcome")
        agree = (theirs == "accepted") == (not reasons)
        bad += not agree
        floor = f"{baseline * 0.8:.1f}" if baseline is not None else "-"
        print(f"{key:<20}{str(meta.get('status')):<6}{len(jobs):<6}{len(first):<8}{dups:<12}{len(conflicts):<11}"
              f"{str(total):<16}{str(baseline):<10}{floor:<12}{mine:<15}{str(theirs):<15}{'yes' if agree else 'NO'}")
    print("note: passing the gate does not show the feed is complete; 80% is a chosen review threshold")
    print("RESULT:", "DISAGREEMENT" if bad else "PASS (my verdicts equal the trace's gate outcomes)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
