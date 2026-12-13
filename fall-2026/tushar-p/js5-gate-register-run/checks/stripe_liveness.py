"""Stripe liveness A/B for every looked-up posting (PLAN.md v0.2 section 3 and section 7, row 1).

    .venv/bin/python checks/stripe_liveness.py <run_dir>

A: is the ID absent from the run's saved Stripe listing (last HTTP-200 attempt)?
B: what does the saved single-job lookup response say? 404 -> gone; 200 with the same id ->
   live; anything else (no response, redirect, other status, bad body, other id) -> unknown.
Both timestamps are printed; a disagreement is kept, not erased.

The checker then compares with the summary's lookup results: a claimed "gone" needs A absent
and B 404; a claimed "live" needs B 200 with a matching id; a claimed "unknown" must not have
a 404 or matching 200 behind it. Imports nothing from agent/. Exit 0 / 1 mismatch / 2 unreadable.
Limit: A and B come from the same provider at two moments; agreement is not independent
confirmation, and at most 20 IDs are looked up.
"""

import argparse
import json
import sys
from pathlib import Path


def b_verdict(meta: dict, body, pid: int) -> str:
    if meta.get("kind") != "response":
        return "unknown"
    if meta.get("status") == 404:
        return "gone"
    if meta.get("status") != 200 or not body:
        return "unknown"
    try:
        data = json.loads(body)
    except ValueError:
        return "unknown"
    return "live" if isinstance(data, dict) and type(data.get("id")) is int and data["id"] == pid else "unknown"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("run_dir", type=Path)
    args = ap.parse_args(argv)
    run_dir = args.run_dir
    try:
        summary = json.loads((run_dir / "summary.json").read_bytes())
        board = next((b for b in summary["boards"] if b["board"] == "greenhouse/stripe"), None)
        listing_ids, listing_at = None, None
        for meta_path in sorted((run_dir / "raw/greenhouse/stripe").glob("attempt-*.meta.json")):
            meta = json.loads(meta_path.read_bytes())
            raw = meta_path.with_name(meta_path.name.replace(".meta.json", ".raw"))
            if meta.get("status") == 200 and raw.exists():
                data = json.loads(raw.read_bytes())
                listing_ids = {j["id"] for j in data.get("jobs", []) if isinstance(j, dict)}
                listing_at = meta.get("observed_at")
        rows = []
        lookup_root = run_dir / "lookups/greenhouse/stripe"
        for d in sorted(lookup_root.iterdir(), key=lambda p: int(p.name)) if lookup_root.exists() else []:
            pid = int(d.name)
            meta_path = sorted(d.glob("attempt-*.meta.json"))[-1]
            meta = json.loads(meta_path.read_bytes())
            raw = d / meta_path.name.replace(".meta.json", ".raw")
            body = raw.read_bytes() if raw.exists() else None
            a = "absent" if listing_ids is not None and pid not in listing_ids else (
                "present" if listing_ids is not None else "no listing")
            rows.append((pid, a, listing_at, meta.get("status"), b_verdict(meta, body, pid), meta.get("observed_at")))
    except (OSError, ValueError, KeyError, StopIteration, IndexError) as err:
        print(f"error: {err}", file=sys.stderr)
        return 2
    claims = ((board or {}).get("lookups") or {}).get("results", {})
    bad = 0
    print("listing outcome:", (board or {}).get("listing_outcome"), "| listing observed_at:", listing_at)
    print("posting_id  A(listing)  B(status)  B(verdict)  claimed   lookup observed_at           result")
    for pid, a, _, st, b, at in rows:
        claim = claims.get(str(pid))
        if claim == "gone":
            ok = a == "absent" and b == "gone"
        elif claim == "live":
            ok = b == "live"
        elif claim == "unknown":
            ok = b == "unknown"
        else:
            ok = False
        bad += not ok
        print(f"{pid:<12}{a:<12}{str(st):<11}{b:<12}{str(claim):<10}{str(at):<29}{'agree' if ok else 'MISMATCH'}")
    extra = set(claims) - {str(r[0]) for r in rows}
    for pid in sorted(extra):
        bad += 1
        print(f"{pid:<12}claimed {claims[pid]!r} but no saved lookup response: MISMATCH")
    print(f"looked up: {len(rows)}; claimed gone with A absent and B 404: "
          f"{sum(1 for r in rows if claims.get(str(r[0])) == 'gone' and r[1] == 'absent' and r[4] == 'gone')}")
    print("RESULT:", "FAIL" if bad else "PASS")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
