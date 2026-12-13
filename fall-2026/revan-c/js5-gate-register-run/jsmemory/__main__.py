"""python -m jsmemory {day1-seeded|day2-live} [--approve-state-write]

Exit code: 0 finished, 10 incomplete, 11 budget-exhausted, 12 error, 13 refused (PLAN.md §5).
"""
import argparse
import pathlib
import sys

from .run import DAYS, run_day

REPO = pathlib.Path(__file__).resolve().parent.parent


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m jsmemory", description=__doc__.splitlines()[0])
    ap.add_argument("day", choices=sorted(DAYS))
    ap.add_argument("--approve-state-write", action="store_true",
                    help="allow this run to write state/js4/ (memory and notes); nothing else")
    args = ap.parse_args(argv)
    t = run_day(args.day, base=REPO, approve_state_write=args.approve_state_write)
    print(f"run {t['run_id']} ({t['mode']}): {t['status']} (exit {t['exit_code']})")
    if t["stop_reason"]:
        print(f"  reason: {t['stop_reason']}")
    print(f"  requests: {t['requests_made']}  elapsed: {t['elapsed_seconds']} s  steps: {' '.join(t['steps'])}")
    for b in t["boards"]:
        print(f"  {b['board']:10} {b['mode']:6} {b['outcome']:11} postings={b['postings']} "
              f"http={b['http_status']} sha256={str(b['sha256'])[:12]}  {b['raw_path']}")
    print(f"  memory: v{t['state_version_before']} -> v{t['state_version_after']}  "
          f"commits={len(t['memory']['commits'])} stale rejections={len(t['memory']['rejections'])}")
    if t["diff"]:
        for board, d in t["diff"].items():
            print(f"  diff {board:10} new={len(d['new'])} gone={len(d['gone'])} retained={len(d['retained'])}")
        print(f"  fresh-is-not-true: {len(t['fresh_not_true'])} posting(s) memory listed as present are absent")
    if t["summary_check"]:
        print(f"  summary check: {'ok' if t['summary_check']['ok'] else t['summary_check']['mismatches']}")
    print(f"  trace: {t['trace_path']}")
    return t["exit_code"]


if __name__ == "__main__":
    sys.exit(main())
