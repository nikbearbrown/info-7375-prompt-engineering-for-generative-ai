"""Independent recount of a JS4 import (PLAN.md v0.2 step I exit condition).

    .venv/bin/python checks/import_recount.py <js3_run_dir> <out_root> [--expect 777,170,32]

Imports nothing from agent/. It:
1. parses each board's raw listing named in <js3_run_dir>/summary.json and counts unique IDs;
2. counts the postings per board in <out_root>/memory.json, and checks that the two ID sets
   are equal per board;
3. checks memory.json equals memory/v{version}.json byte for byte, and that version == 1;
4. re-hashes every file listed in the import manifest and compares the SHA-256 values;
5. checks every imported fact keeps the original observation time (not the import time).
Exit 0 if all hold (and --expect matches), 1 otherwise, 2 if unreadable.
"""

import argparse
import hashlib
import json
import sys
from pathlib import Path


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("js3_run_dir", type=Path)
    ap.add_argument("out_root", type=Path)
    ap.add_argument("--expect", default=None, help="comma-separated counts in summary board order")
    args = ap.parse_args(argv)
    problems = []
    try:
        summary = json.loads((args.js3_run_dir / "summary.json").read_bytes())
        run_id = summary["run_id"]
        source_ids = {}
        for b in summary["boards"]:
            rel = b["raw_paths"][-1].split(f"runs/{run_id}/", 1)[1]
            data = json.loads((args.js3_run_dir / rel).read_bytes())
            ids = []
            for job in data["jobs"]:
                if job["id"] not in ids:
                    ids.append(job["id"])
            source_ids[b["board"]] = ids
        raw = (args.out_root / "memory.json").read_bytes()
        memory = json.loads(raw)
        snap = (args.out_root / "memory" / f"v{memory['version']}.json").read_bytes()
        manifests = sorted((args.out_root / "import").glob("*/manifest.json"))
        manifest = json.loads(manifests[-1].read_bytes()) if manifests else None
    except (OSError, ValueError, KeyError, IndexError) as err:
        print(f"error: {err}", file=sys.stderr)
        return 2
    mem_ids = {}
    for rec in memory["postings"].values():
        mem_ids.setdefault(f"{rec['provider']}/{rec['board']}", []).append(rec["posting_id"])
    print(f"source run: {run_id}")
    print("board               source_unique  memory_postings  same_id_set")
    counts = []
    for board, ids in source_ids.items():
        mine = mem_ids.get(board, [])
        same = set(ids) == set(mine) and len(mine) == len(set(mine))
        counts.append(len(ids))
        problems += [] if same else [f"{board}: memory IDs differ from the source listing"]
        print(f"{board:<20}{len(ids):>13}{len(mine):>17}  {'yes' if same else 'NO'}")
    total = sum(counts)
    print(f"total               {total:>13}{len(memory['postings']):>17}")
    extra = set(mem_ids) - set(source_ids)
    if extra:
        problems.append(f"memory has boards not in the source: {sorted(extra)}")
    if args.expect is not None:
        want = [int(x) for x in args.expect.split(",")]
        print(f"expected counts {want}: {'match' if want == counts else 'DIFFERENT'}")
        if want != counts:
            problems.append(f"counts {counts} != expected {want}")
    print(f"memory version {memory['version']}; v{memory['version']} snapshot equals memory.json: {snap == raw}")
    if memory["version"] != 1:
        problems.append("import must produce version 1")
    if snap != raw:
        problems.append("snapshot differs from memory.json")
    if manifest is None:
        problems.append("no import manifest")
    else:
        for f in manifest["files"]:
            name = f["path"].split(f"{Path(args.js3_run_dir).name}/", 1)[-1]
            actual = hashlib.sha256((args.js3_run_dir / name).read_bytes()).hexdigest()
            ok = actual == f["sha256"]
            print(f"sha256 {'ok ' if ok else 'BAD'} {actual}  {f['path']}")
            if not ok:
                problems.append(f"hash mismatch for {f['path']}")
        observed = {fact["observed_at"] for rec in memory["postings"].values()
                    for fact in [rec["first_seen"], rec["last_seen"], rec["status"], *rec["facts"].values()]}
        print(f"observation times in memory: {sorted(observed)}; import time: {manifest['imported_at']}")
        if observed != {manifest["observed_at"]} or manifest["imported_at"] in observed:
            problems.append("imported facts do not all keep the original observation time")
        print(f"label: {manifest['label']!r}; source label: {manifest['source_label']}; run ID: {manifest['run_id']}")
    for p in problems:
        print("PROBLEM", p)
    print("RESULT:", "FAIL" if problems else "PASS")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
