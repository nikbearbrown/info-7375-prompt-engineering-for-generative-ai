"""Command line: python3.13 -m agent [--config config.json] [--seed BOARD_KEY=PATH ...] [--approve PATH ...]
                                   [--test-hook second-write-before-s7] [--plant-new-count BOARD_KEY=N]

It prints S8's summary: only what S5 supported as fact, every other claim with its label, and
every withdrawn claim with the value claimed and the value found."""

import argparse
import sys

from .run import PLANT_STEP, TEST_HOOKS, run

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


def plant_arg(text):
    key, sep, number = text.partition("=")
    if not sep or not key or not number.isdigit():
        raise argparse.ArgumentTypeError(f"{text!r} is not BOARD_KEY=N with N a whole number, e.g. greenhouse:duolingo=99")
    return key, int(number)


def print_summary(report):
    """S8's summary (report['summary']); the board lines are the run's record of S1 and S2."""
    print(report["exit"]["line"])
    summary = report.get("summary")
    if summary is None:
        for line in report["boards"]:
            print(f"- {line['board']} [{line['mode']}]: {line['status']}" + (f" ({line['reason']})" if line.get("reason") else ""))
    else:
        for board in summary["boards"]:
            facts = ", ".join(f"{k} {v}" for k, v in board["facts"].items())
            print(f"- {board['board']}: {board['status']}" + (f"; checked: {facts}" if facts else ""))
            for entry in board["labeled"]:
                print(f"    [{entry['label']}] {entry['claim']}")
        for posting in summary["postings"]:
            place = f" (shortlist {posting['shortlist_position']})" if posting["shortlist_position"] else ""
            print(f"  {posting['board']} {posting['id']}{place}")
            for fact in posting["facts"]:
                print(f"    {fact}")
            for entry in posting["labeled"]:
                print(f"    [{entry['label']}] {entry['claim']}")
        for entry in summary["withdrawn"]:
            where = f"{entry['board']} {entry.get('id') or ''}".strip()
            claim = entry["claim"]
            if claim.startswith(f"{entry['board']}: "):
                claim = claim[len(entry["board"]) + 2:]  # a board-level claim names its board once
            print(f"  WITHDRAWN {where}: {claim} (claimed {entry['claimed']}, found {entry['found']})")
    proposal = report.get("proposal")
    if proposal:
        # S9 (PLAN.md v2.3 §8 A2): the proposal and its SHA-256; never an approval (APPROVAL.md §0).
        print(proposal["line"] + (f" (sha256 {proposal['sha256']})" if proposal.get("sha256")
                                  else f" ({proposal['reason']})"))
    notes = report.get("notes")
    if notes and notes.get("line"):
        print(f"{notes['line']} ({notes['reason']})")
    elif notes:
        for watcher in notes["watchers"]:
            print(f"notes: watcher {watcher['watcher']} appended {watcher['appended']} entries to {watcher['where']} "
                  f"({watcher['status']}), resting on {notes['state_file']}")
    found = report.get("instructions_in_postings") or {}
    if found.get("matches"):
        print(found["heading"])
        for match in found["matches"]:
            # The sentence itself is quoted in the report file as posting text; the console names only where it is.
            print(f"  {match['board']} {match['id']}, {match['field']}: {', '.join(match['phrases'])}")
    planted = report.get("planted")
    if planted:
        if planted.get("applied"):
            print(f"planted step used: {planted['step']}, {planted['board']} new = {planted['planted']} "
                  f"(constructed), file {planted['file']}")
        else:
            print(f"planted step not applied: {planted['reason']}", file=sys.stderr)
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
    parser = argparse.ArgumentParser(prog="python3.13 -m agent",
                                     description="JS5 agent (GATE.md v0.8, CONTRACT.md v0.26, PLAN.md v2.3, "
                                                 "EVIDENCE_MATRIX.md v1.3)")
    parser.add_argument("--config", default="config.json", help="config file (default: config.json)")
    parser.add_argument("--seed", type=seed_arg, action="append", default=[], metavar="BOARD_KEY=PATH",
                        help="read this board from a saved response under evidence/ instead of fetching it (repeatable)")
    parser.add_argument("--approve", action="append", default=[], metavar="PATH",
                        help="approve one write to this exact path on this run (GATE.md §5; repeatable)")
    parser.add_argument("--test-hook", choices=TEST_HOOKS, default=None,
                        help="seeded runs only (every board --seed'ed): a second state write immediately before S7")
    parser.add_argument(f"--{PLANT_STEP}", dest="plant", type=plant_arg, default=None, metavar="BOARD_KEY=N",
                        help="seeded run (a) only (every board --seed'ed): plant N as BOARD_KEY's new count in a "
                             "planted copy of the draft summary, which S5 then checks")
    args = parser.parse_args(argv)
    seeds = {}
    for key, path in args.seed:
        if key in seeds:
            parser.error(f"--seed names {key} twice")
        seeds[key] = path
    report = run(args.config, seeds=seeds, approvals=args.approve, test_hook=args.test_hook, plant_new_count=args.plant)
    print_summary(report)
    if report.get("report_error"):
        return REPORT_NOT_WRITTEN
    return EXIT_CODES[report["exit"]["kind"]]


if __name__ == "__main__":
    sys.exit(main())
