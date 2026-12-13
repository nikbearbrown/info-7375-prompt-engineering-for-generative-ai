"""Planted-error check (PLAN.md §7, R6): the run's own summary must pass; a LABELED copy with one number
changed must be refused, naming both numbers. Default plant: klaviyo postings -> 99.

    .venv/bin/python tools/js4_planted_summary.py runs/js4/<run>_trace.json

Writes runs/js4/planted/<run_id>_{valid,planted}_check.json. Exit 0 only if valid passes and planted fails.
"""
import argparse
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from jsmemory import policy, summary  # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("trace")
    ap.add_argument("--board", default="klaviyo")
    ap.add_argument("--field", default="postings")
    ap.add_argument("--value", type=int, default=99)
    args = ap.parse_args(argv)
    ws = policy.Workspace(ROOT)
    trace = json.loads(ws.read_bytes(args.trace))
    valid = json.loads(ws.read_bytes(trace["summary_path"]))
    planted = summary.plant(valid, board=args.board, field=args.field, value=args.value)
    out = {}
    for name, s in (("valid", valid), ("planted", planted)):
        result = summary.check_summary(s, trace, ws)
        out[name] = result
        ws.write_new(ws.unique_path("runs/js4/planted", f"{trace['run_id']}_{name}_check", ".json"),
                     (json.dumps({"trace": args.trace, "summary": s, "check": result}, indent=1) + "\n").encode())
        print(f"{name:8} {'ACCEPTED' if result['ok'] else 'REFUSED '} {result['mismatches'] or ''}")
    ok = out["valid"]["ok"] and not out["planted"]["ok"]
    print("planted-error check:", "as expected" if ok else "NOT as expected")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
