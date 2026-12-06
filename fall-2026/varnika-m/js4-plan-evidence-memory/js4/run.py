"""The JS4 run, in the order of PLAN.md section 4 (S1 -> S2 -> ... -> S11).

    python3 -m js4.run preflight                 # the copy check and S1; no network
    python3 -m agent.loop --note "..."           # S2: JS2's loop, copied here; the one live Day 2 fetch
    python3 -m js4.run analyze --day2 RUN_ID     # S1 again, then S3-S11 on that live run

Exit codes: 0 the run went through (the summary may still be refused: see summary-check.json); 1 a stop.
"""

import argparse
import sys

from js4.common import ROOT, StopRun, check_copies
from js4.days import load_day1


def preflight(root=ROOT):
    copies = check_copies(root)
    day1 = load_day1(root)
    return copies, day1


def main(argv=None):
    parser = argparse.ArgumentParser(description="Job-Search Agent 4 (PLAN.md v5)")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("preflight", help="the copy check and S1, before the live fetch")
    analyze = sub.add_parser("analyze", help="S3-S11 on a live Day 2 run of agent.loop")
    analyze.add_argument("--day2", required=True, help="the run id of the live Day 2 fetch")
    analyze.add_argument("--fake-claude", action="store_true", help="tests only: Worker B answers from a stub")
    args = parser.parse_args(argv)
    try:
        if args.command == "preflight":
            copies, day1 = preflight()
            print("Copies: %d files match their originals (PLAN.md section 3)." % copies["copies_checked"])
            for key, view in day1.items():
                print("S1 %-22s %s  %d postings, %d unique ids  (%s)" % (
                    key, view["body_sha256"][:12], view["parser_count"], len(view["unique_ids"]), view["label"]))
            print("Preflight passed: S2 may run.")
            return 0
        from js4.pipeline import analyze as run_analyze
        return run_analyze(args.day2, fake_claude=args.fake_claude)
    except StopRun as stop:
        print("STOP at %s: %s" % (stop.edge, stop.report), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
