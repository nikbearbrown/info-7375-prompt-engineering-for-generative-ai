"""Seeded run (a)'s constructed prior state (EVIDENCE_MATRIX.md v1.2 §4; PLAN.md v2.1 §0).

In the folder you name, which must be a throwaway copy of this project (never the real one),
it builds state version 1 exactly as Run 0 does (agent/run0.py: the seed folder checked against
its sums file first, no request, nothing written into the seed folder), except that
greenhouse:duolingo leaves out the first 42 ids in the 2026-11-17 body's order that are not in
vault/final_heldout_ids.tsv. The state is marked constructed. It refuses to write if the folder
already holds a state.

Usage:
    python3.13 tools/build_run_a_prior.py <folder> [--seed-dir evidence/seed_2026-11-17]
                                                   [--sums SHA256SUMS_2026-11-17T195339Z.txt]
"""

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agent import run0  # noqa: E402
from agent.errors import Refusal, RunError  # noqa: E402
from agent.memory import StaleWrite  # noqa: E402

BOARD, LEAVE_OUT = "greenhouse:duolingo", 42


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python3.13 tools/build_run_a_prior.py", description=__doc__.splitlines()[0])
    parser.add_argument("folder", help="the throwaway copy to build the state in")
    parser.add_argument("--seed-dir", default=run0.SEED_DIR)
    parser.add_argument("--sums", default=run0.SUMS)
    args = parser.parse_args(argv)
    folder = Path(args.folder).resolve()
    if folder == ROOT:
        print("refused: name a throwaway copy, never this project folder (EVIDENCE_MATRIX.md §4)", file=sys.stderr)
        return 2
    try:
        report = run0.build(folder, args.seed_dir, args.sums, leave_out=(BOARD, LEAVE_OUT))
    except (run0.Run0Error, StaleWrite, Refusal, RunError) as exc:
        print(f"refused: {exc}", file=sys.stderr)
        return 1
    constructed = report["constructed"]
    print(f"state: {report['state']['written']} (constructed: {BOARD} leaves out {constructed['left_out_count']} ids)")
    if report.get("report_error"):
        print(f"report_error: {report['report_error']}", file=sys.stderr)
        return 5
    print(f"report: {report['report_file']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
