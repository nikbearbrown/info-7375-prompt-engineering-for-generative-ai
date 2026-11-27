"""Command line: python3.13 -m agent [--config config.json] [--seed BOARD_KEY=PATH ...] [--approve PATH ...]
                                   [--test-hook second-write-before-s7]."""

import argparse
import sys

from .replies import CLAUDE_LABEL
from .run import TEST_HOOKS, run

# Decision 2026-11-06: one exit code per GATE.md §1 exit; "finished — with failures" is still 0.
EXIT_CODES = {"finished": 0, "error": 1, "refused": 2, "incomplete": 3, "budget-exhausted": 4}
# Decision 2026-11-27 (Prasad: when the report cannot be written, print the error and exit
# non-zero): its own code, so it is never mistaken for one of the five exits.
REPORT_NOT_WRITTEN = 5


def seed_arg(text):
    key, sep, path = text.partition("=")
    if not sep or not key or not path:
        raise argparse.ArgumentTypeError(f"{text!r} is not BOARD_KEY=PATH, e.g. greenhouse:stripe=evidence/snapshots/x.json")
    return key, path


def print_summary(report):
    print(report["exit"]["line"])
    for line in report["boards"]:
        print(f"- {line['board']} [{line['mode']}]: {line['line']}")
        for record in line.get("new_postings", []):
            print(f"    {record['posting_id']}  {record['title']}  [{record['location.name']}]")
            print(f"        rule verdict (record): {record['rule_verdict']}")
            print(f"        {CLAUDE_LABEL}: {record['claude_line']}")
    state = report.get("state") or {}
    if state.get("written"):
        print(f"state: {state['written']} (read version {state.get('read_version')})")
    if state.get("rejected"):
        print(state["rejected"], file=sys.stderr)
    if report.get("test_hook"):
        print(f"test hook used: {report['test_hook']['name']}, wrote {report['test_hook'].get('wrote')}")
    if report.get("report_file"):
        print(f"report: {report['report_file']}")
    for key in ("report_error", "state_error"):
        if report.get(key):
            print(f"{key}: {report[key]}", file=sys.stderr)


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python3.13 -m agent", description="JS2 loop (GATE.md v0.3, CONTRACT.md v0.8)")
    parser.add_argument("--config", default="config.json", help="config file (default: config.json)")
    parser.add_argument("--seed", type=seed_arg, action="append", default=[], metavar="BOARD_KEY=PATH",
                        help="read this board from a saved response under evidence/ instead of fetching it (repeatable)")
    parser.add_argument("--approve", action="append", default=[], metavar="PATH",
                        help="approve one write to this exact path on this run (GATE.md §5; repeatable)")
    parser.add_argument("--test-hook", choices=TEST_HOOKS, default=None,
                        help="seeded runs only (every board --seed'ed): a second state write immediately before S7")
    args = parser.parse_args(argv)
    seeds = {}
    for key, path in args.seed:
        if key in seeds:
            parser.error(f"--seed names {key} twice")
        seeds[key] = path
    report = run(args.config, seeds=seeds, approvals=args.approve, test_hook=args.test_hook)
    print_summary(report)
    if report.get("report_error"):
        return REPORT_NOT_WRITTEN
    return EXIT_CODES[report["exit"]["kind"]]


if __name__ == "__main__":
    sys.exit(main())
