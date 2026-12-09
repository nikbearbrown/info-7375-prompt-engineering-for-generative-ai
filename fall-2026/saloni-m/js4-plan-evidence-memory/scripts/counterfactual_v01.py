"""What PLAN v0.1 would have written for the truncated-list trigger. Offline replay; memory is NOT changed.

    python3 scripts/counterfactual_v01.py out/runs/<run>-premortem-truncated-W2 W2

v0.1 treated any 200 with jobs as a complete fetch. This replays the run's saved (truncated) raw
response through memory.apply_board with seen=True on a COPY of the state version the run read,
and counts what would have been marked gone.
"""
import copy
import gzip
import json
import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
from js4 import memory  # noqa: E402
from js4.boards import _parse  # noqa: E402


def main(run_dir, w):
    trace = json.load(open(os.path.join(run_dir, w, "trace.json"), encoding="utf-8"))
    v = trace["edges"]["S4->S5,S8"]["version_read"]
    state = json.load(open(os.path.join(HERE, "out", "state", "versions", f"seen.v{v}.json"), encoding="utf-8"))
    out = {"COUNTERFACTUAL": "offline replay under PLAN v0.1's rule; nothing was written to memory",
           "run": os.path.basename(run_dir), "state_version_replayed_on": v, "boards": []}
    for b in json.load(open(os.path.join(run_dir, w, "boards.json"), encoding="utf-8")):
        system, board = b["key"].split(":")
        with gzip.open(os.path.join(HERE, b["raw_file"]), "rb") as f:
            items, _ = _parse(system, board, f.read())
        s = copy.deepcopy(state)
        c = memory.apply_board(s, dict(b, seen=True, status="ok (as v0.1 would have judged it)"), items, {},
                               "replay", "counterfactual", w)
        out["boards"].append({"board": b["key"], "actual_status_v0.2": b["status"], "postings_in_truncated_body": len(items),
                              "v0.1_would_mark_gone": c["gone"], "v0.2_marked_gone": 0})
    dest = os.path.join(HERE, "out", "premortem", f"counterfactual-v0.1-{w}.json")
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    json.dump(out, open(dest, "w", encoding="utf-8"), indent=1)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
