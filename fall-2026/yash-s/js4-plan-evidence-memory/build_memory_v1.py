#!/usr/bin/env python3
"""S0: build memory version 1 once, from JS2's pinned 2026-11-10 raw listings (PLAN.md v1.1, sections 2 and 7).

usage (from this folder):
  python3 build_memory_v1.py                      # the real memory/ folder (create-only)
  python3 build_memory_v1.py --memory-dir <dir>   # a copy, for tests and demonstrations

Refuses if memory/postings.json already exists. Checks that the ids in each raw listing equal
the ids in JS2's state for that board (PLAN §4, edge S0 -> S1). Every fact is labeled
kind "js2-import" with the raw file and its sha256. JS2's files are only read.
"""
import argparse
import json
import sys
from pathlib import Path

import pins
import shared_memory as SM

HERE = Path(__file__).resolve().parent
BOARDS = (("anthropic", "greenhouse", "raw-greenhouse-anthropic-attempt1-http200.json"),
          ("openai", "ashby", "raw-ashby-openai-attempt1-http200.json"))
OBSERVED_AT = "2026-11-10T04:38:13Z"


def build(memory_dir, js2=pins.JS2):
    problems = pins.verify()
    if problems:
        raise SystemExit("pinned files differ: " + "; ".join(problems))
    postings, boards, check = {}, {}, {}
    for board, ats, fname in BOARDS:
        raw_path = Path(js2) / pins.RUN_1110 / fname
        raw = raw_path.read_bytes()
        raw_sha = pins.sha256(raw_path)
        jobs = json.loads(raw)["jobs"]
        state = json.loads((Path(js2) / "state" / f"{ats}-{board}.state.json").read_text(encoding="utf-8"))
        same = {str(j["id"]) for j in jobs} == {str(i) for i in state["seen_ids"]}
        check[board] = {"raw_ids": len(jobs), "js2_state_ids": len(state["seen_ids"]), "equal": same}
        if not same:
            raise SystemExit(f"{board}: the raw listing's ids differ from JS2's state; memory version 1 not built")
        for i, j in enumerate(jobs):
            loc = (j.get("location") or {}).get("name") if ats == "greenhouse" else \
                " · ".join(x for x in [j.get("location") or ""] + [(s or {}).get("location") or "" for s in j.get("secondaryLocations") or []] if x)
            postings[f"{board}:{j['id']}"] = {
                "board": board, "id": str(j["id"]), "quoted_untrusted": {"title": j.get("title") or "", "location": loc or ""},
                "facts": [{"type": "listed", "label": {"kind": "js2-import", "run": "js2 run-2026-11-10T043813Z",
                                                       "raw_file": f"js2/{pins.RUN_1110}/{fname}", "raw_sha256": raw_sha,
                                                       "json_path": f"jobs[{i}]", "observed_at": OBSERVED_AT,
                                                       "verified": "S0 cross-checked against JS2 state"}}]}
        boards[board] = {"last_run": "js2 run-2026-11-10T043813Z", "last_listing_sha256": raw_sha, "suspicious": False}
    pstore, nstore = SM.stores(memory_dir)
    psha = pstore.create_version_1({"boards": boards, "postings": postings}, who="S0")
    nsha = nstore.create_version_1({"notes": []}, who="S0")
    SM.append_log(pstore.log_path, {"t": SM.now_utc(), "store": "postings", "event": "s0-check", "who": "S0",
                                    "boards": check, "postings_sha256": psha, "notes_sha256": nsha})
    return check, len(postings)


def main(argv=None):
    ap = argparse.ArgumentParser(description="S0: build memory version 1 from JS2's 2026-11-10 data.")
    ap.add_argument("--memory-dir", default=str(HERE / "memory"))
    a = ap.parse_args(argv)
    try:
        check, n = build(a.memory_dir)
    except SM.MemoryError_ as e:
        print(f"REFUSED: {e}", file=sys.stderr)
        return 2
    print(f"memory version 1: {n} postings; check against JS2 state: {check}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
