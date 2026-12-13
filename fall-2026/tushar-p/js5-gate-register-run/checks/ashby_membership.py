"""Ashby membership check (PLAN.md v0.2 section 7, row 2).

    .venv/bin/python checks/ashby_membership.py <run_dir> <memory.json after the run>

For each Ashby board, reads the run's saved listing (last HTTP-200 attempt) and checks the
memory's statuses against membership, without trusting the stored status:
- a status this run set to "live" from the listing needs the ID in the saved listing;
- a status this run set from the listing for an absent ID must be "unknown", never "gone";
- no Ashby posting may be "gone" from this run at all (there is no Ashby single-job route);
- if the run did not accept the listing (no lookup-free evidence), no status may carry this
  run's listing source.
Imports nothing from agent/. Exit 0 / 1 violation / 2 unreadable.
Limit: presence supports availability at listing time only; absence stays unknown.
"""

import argparse
import json
import sys
from pathlib import Path


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("run_dir", type=Path)
    ap.add_argument("memory", type=Path)
    args = ap.parse_args(argv)
    try:
        summary = json.loads((args.run_dir / "summary.json").read_bytes())
        memory = json.loads(args.memory.read_bytes())
        run_id = summary["run_id"]
        listings = {}
        for meta_path in sorted((args.run_dir / "raw" / "ashby").glob("*/attempt-*.meta.json")):
            meta = json.loads(meta_path.read_bytes())
            raw = meta_path.with_name(meta_path.name.replace(".meta.json", ".raw"))
            if meta.get("status") == 200 and raw.exists():
                data = json.loads(raw.read_bytes())
                listings[meta_path.parent.name] = {j.get("id") for j in data.get("jobs", []) if isinstance(j, dict)}
    except (OSError, ValueError, KeyError) as err:
        print(f"error: {err}", file=sys.stderr)
        return 2
    outcome = {b["board"]: b["listing_outcome"] for b in summary["boards"]}
    src = f"listing:{run_id}"
    violations, counts = [], {}
    for rec in memory["postings"].values():
        if rec["provider"] != "ashby":
            continue
        token, pid, st = rec["board"], rec["posting_id"], rec["status"]
        c = counts.setdefault(token, {"present_live": 0, "absent_unknown": 0, "untouched": 0})
        from_run = st["source"] in (src, f"lookup:{run_id}")
        if st["value"] == "gone" and from_run:
            violations.append(f"{token}/{pid}: marked gone by this run; Ashby absence cannot confirm gone")
            continue
        if not from_run:
            c["untouched"] += 1
            continue
        if outcome.get(f"ashby/{token}") != "accepted":
            violations.append(f"{token}/{pid}: status set from a listing that was {outcome.get(f'ashby/{token}')}")
            continue
        present = pid in listings.get(token, set())
        if st["value"] == "live" and present:
            c["present_live"] += 1
        elif st["value"] == "unknown" and not present:
            c["absent_unknown"] += 1
        else:
            violations.append(f"{token}/{pid}: status {st['value']!r} but the saved listing "
                              f"{'contains' if present else 'does not contain'} it")
    for token, c in sorted(counts.items()):
        print(f"ashby/{token}: listing {outcome.get('ashby/' + token)}; {c}")
    for v in violations:
        print("VIOLATION", v)
    print("RESULT:", "FAIL" if violations else "PASS")
    return 1 if violations else 0


if __name__ == "__main__":
    sys.exit(main())
