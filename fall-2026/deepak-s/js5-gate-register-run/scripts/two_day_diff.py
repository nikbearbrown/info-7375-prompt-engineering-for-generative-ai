"""The two-day diff in readable form, every fact labeled with the run it came from.

Usage (offline, from the js4-plan-evidence-memory folder):
    python3 scripts/two_day_diff.py runs/20261206T190004Z

Reads runs/R/js4/diff.json and runs/R/js4/liveness.json (committed). Prints counts per board,
then every changed field and every gone candidate with its liveness label, and the first new
postings. Written by Claude Code (claude-opus-5-5), 2026-12-06.
"""
import json
import sys


def main(run_dir, new_shown=15):
    run_dir = run_dir.rstrip("/")
    d = json.load(open(f"{run_dir}/js4/diff.json", encoding="utf-8"))
    lv = {r["key"]: r for r in json.load(open(f"{run_dir}/js4/liveness.json", encoding="utf-8"))["results"]}
    R = d["run_id"]
    boards = sorted({x["board"] for x in d["new"] + d["gone_candidates"]} | {x["key"].rsplit(":", 1)[0] for x in d["changed"]})
    print(f"# Two-day diff: memory version {d['state_version']} (day 1) against run {R} (day 2)")
    print("board | new | gone candidates | changed fields")
    for b in boards:
        print(f"{b} | {sum(1 for x in d['new'] if x['board'] == b)} | "
              f"{sum(1 for x in d['gone_candidates'] if x['board'] == b)} | "
              f"{sum(1 for x in d['changed'] if x['key'].startswith(b + ':'))}")
    print(f"total | {len(d['new'])} | {len(d['gone_candidates'])} | {len(d['changed'])}; unknown (failed boards): {len(d['unknown'])}")
    print("\n# changed fields (before: value [source run] -> after: value [source run])")
    for x in d["changed"]:
        b, a = x["before"], x["after"]
        print(f"{x['key']} {x['field']}: {b['value']!r} [{b['source_run']}] -> {a['value']!r} [{a['source_run']}]")
    print("\n# gone candidates (memory said live [source run]; absent from run; S5 label)")
    for x in d["gone_candidates"]:
        m = x["memory_said"]
        print(f"{x['key']}: memory live={m['live']} [{m['source_run']}, {m['method']}]; absent from [{x['absent_from_run']}]; "
              f"S5: {lv.get(x['key'], {}).get('label')}")
    print(f"\n# new postings (first {new_shown} of {len(d['new'])}; all in {run_dir}/js4/diff.json)")
    for x in d["new"][:new_shown]:
        print(f"{x['key']} [first seen in {x['source_run']}]")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
