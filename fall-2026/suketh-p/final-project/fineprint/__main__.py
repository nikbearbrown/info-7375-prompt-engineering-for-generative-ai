"""Fine Print's command line. Run every command from the final-project folder.

  python3 -B -m fineprint collect --run-id ID --approve ID:MAX

collect is the only command that touches the network, and only inside the approval it is given.
Exit codes (JS5's): 0 finished, 1 error, 3 incomplete, 4 budget-exhausted; 2 is a usage error."""

import argparse
import sys
import time
from pathlib import Path

from fineprint import collect
from fineprint.boards import CAPTURE_BOARDS
from fineprint.policy import NetworkApproval
from jobwatch import net

PROJECT_ROOT = Path(__file__).resolve().parent.parent
EXIT_CODES = {"finished": 0, "error": 1, "incomplete": 3, "budget-exhausted": 4}


def _approval(text):
    try:
        return NetworkApproval.parse(text)
    except ValueError as error:
        raise argparse.ArgumentTypeError(str(error)) from None


def _collect(args, *, root, get, clock, sleep, wall):
    clock = clock or time.monotonic
    if get is None:
        def get(url, deadline):
            return net.https_get(url, deadline, clock=clock)
    result = collect.collect(args.run_id, CAPTURE_BOARDS, root, args.approve, get=get, clock=clock,
                             sleep=sleep or time.sleep, wall=wall or collect.utc_now)
    print(f"collect {result['run_id']}: {result['exit']}: {result['reason']}")
    for entry in result["boards"]:
        http = "" if entry["status"] is None else f"HTTP {entry['status']}"
        count = "" if entry["count"] is None else f"{entry['count']} postings"
        why = f" ({entry['reason']})" if entry["reason"] and entry["reason"] != http else ""
        print(f"  {entry['board']:32} {entry['outcome']:14} {http:9} {count}{why}")
    used = result["used"]
    print(f"  used {used['requests']} of {result['budget']['max_requests'] or 0} approved requests, {used['seconds']:g} s")
    if result["folder"]:
        folder = result["folder"]
        print(f"  evidence: {folder}/results.md, {folder}/trace.json, {folder}/raw/")
    return EXIT_CODES[result["exit"]]


def _parser():
    parser = argparse.ArgumentParser(prog="python3 -B -m fineprint",
                                     description="Fine Print: capture, sampling and labelling tools.")
    commands = parser.add_subparsers(dest="command", required=True)
    run = commands.add_parser("collect", help="one approved capture of the capture boards (the network)")
    run.add_argument("--run-id", required=True, help="a new name for this run's folder under runs/")
    run.add_argument("--approve", type=_approval, metavar="RUN_ID:MAX",
                     help="the student's approval: this run's ID and the most requests it may send")
    run.set_defaults(handler=_collect)
    return parser


def main(argv=None, *, root=None, get=None, clock=None, sleep=None, wall=None):
    try:
        args = _parser().parse_args(argv)
    except SystemExit as stop:              # a usage error (2) or --help (0); argparse printed why
        return stop.code if isinstance(stop.code, int) else 2
    root = Path(root) if root is not None else PROJECT_ROOT
    return args.handler(args, root=root, get=get, clock=clock, sleep=sleep, wall=wall)


if __name__ == "__main__":
    sys.exit(main())
