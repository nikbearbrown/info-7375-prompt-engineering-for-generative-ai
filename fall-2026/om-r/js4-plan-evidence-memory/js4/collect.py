"""S1 collect (PLAN.md section 1): JS2's agent.loop.run, imported from JS2's
folder and called unchanged, with root = this project. JS2's WritePolicy then
confines every write to this project's evidence/, state/, logs/. Budgets,
retries, the allow-list and the new-board gate are JS2's.

This is the ONLY step that talks to the job boards (PLAN.md R1).

    python3 -m js4.collect                       # later runs
    python3 -m js4.collect --approve-new-boards  # first run here
"""
import argparse
import sys

from js4 import deps

ROOT = deps.ROOT
BOARDS = ["gitlab", "stripe", "palantir"]


def collect(root=ROOT, fetch=None, approve_new_boards=False):
    loop = deps.js2_loop()
    kw = {} if fetch is None else {"fetch": fetch}
    return loop.run(BOARDS, root=root, approved_new_boards=set(BOARDS) if approve_new_boards else (), **kw)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--approve-new-boards", action="store_true")
    args = ap.parse_args(argv)
    loop = deps.js2_loop()
    print(f"# JS2 loop imported from {loop.__file__}")
    print(f"# writing under {ROOT} (evidence/, state/, logs/ only - JS2 WritePolicy)")
    report = collect(approve_new_boards=args.approve_new_boards)
    print(loop.format_report(report))
    return loop.EXIT_CODES[report["exit"]]


if __name__ == "__main__":
    sys.exit(main())
