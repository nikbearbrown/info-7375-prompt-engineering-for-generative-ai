"""Recount "new to JS4 memory" per board from saved evidence (PLAN.md v0.2 section 7, row 3).

    .venv/bin/python checks/new_count.py <run_dir> [--summary PATH]

Independent of the production diff: imports nothing from agent/. For each board folder under
<run_dir>/raw/<provider>/<token>/, it takes the last saved attempt whose meta says HTTP 200,
parses the listing IDs itself, and subtracts the IDs of that board in the immutable
<run_dir>/pre-run-memory.json. It then compares with the summary's `new` and `new_ids`.

A board the summary reports as unavailable (new = null) is shown with its recount but is not
a mismatch: the recount does not judge the listing gate. A summary number with no parseable
listing behind it IS a mismatch. Exit 0 all comparable boards match, 1 mismatch, 2 unreadable.
Scope limit: JS1/JS2 history is outside JS4 memory, so "new" here is new since the JS3 import.
"""

import argparse
import json
import sys
from pathlib import Path


def ids_from(provider: str, body: bytes):
    try:
        data = json.loads(body)
    except ValueError:
        return None
    if not isinstance(data, dict) or not isinstance(data.get("jobs"), list):
        return None
    out = []
    for job in data["jobs"]:
        value = job.get("id") if isinstance(job, dict) else None
        good = type(value) is int if provider == "greenhouse" else isinstance(value, str) and value != ""
        if not good:
            return None
        if value not in out:
            out.append(value)
    return out


def recount(run_dir: Path) -> dict:
    pre = json.loads((run_dir / "pre-run-memory.json").read_bytes()) or {"postings": {}}
    known = {}
    for rec in pre["postings"].values():
        known.setdefault(f"{rec['provider']}/{rec['board']}", set()).add(rec["posting_id"])
    result = {}
    raw_root = run_dir / "raw"
    for meta_path in sorted(raw_root.glob("*/*/attempt-*.meta.json")) if raw_root.exists() else []:
        provider, token = meta_path.parent.parent.name, meta_path.parent.name
        meta = json.loads(meta_path.read_bytes())
        raw = meta_path.with_name(meta_path.name.replace(".meta.json", ".raw"))
        if meta.get("status") != 200 or not raw.exists():
            continue
        ids = ids_from(provider, raw.read_bytes())
        if ids is None:
            continue
        key = f"{provider}/{token}"
        new = [i for i in ids if i not in known.get(key, set())]
        result[key] = {"listing_ids": len(ids), "pre_run_ids": len(known.get(key, set())), "new": new,
                       "raw": str(raw.relative_to(run_dir))}
    return result


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("run_dir", type=Path)
    ap.add_argument("--summary", type=Path)
    args = ap.parse_args(argv)
    try:
        summary = json.loads((args.summary or args.run_dir / "summary.json").read_bytes())
        counts = recount(args.run_dir)
    except (OSError, ValueError, KeyError) as err:
        print(f"error: {err}", file=sys.stderr)
        return 2
    bad = 0
    print("board               summary_new  recount_new  listing_ids  pre_run_ids  result")
    for b in summary.get("boards", []):
        key, reported = b["board"], b.get("new")
        mine = counts.get(key)
        if mine is None:
            verdict = "MISMATCH (no parseable listing)" if reported is not None else "n/a (no listing)"
            bad += reported is not None
            print(f"{key:<20}{str(reported):>12}{'-':>13}{'-':>13}{'-':>13}  {verdict}")
            continue
        n = len(mine["new"])
        if reported is None:
            verdict = "n/a (summary: unavailable)"
        elif reported == n and sorted(map(str, b.get("new_ids") or [])) == sorted(map(str, mine["new"])):
            verdict = "match"
        else:
            verdict = "MISMATCH"
            bad += 1
        print(f"{key:<20}{str(reported):>12}{n:>13}{mine['listing_ids']:>13}{mine['pre_run_ids']:>13}  {verdict}")
    print("scope: new to JS4 memory since the imported JS3 baseline (not new to JS1/JS2 or newly published)")
    print("RESULT:", "FAIL" if bad else "PASS")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
