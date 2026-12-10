# Keep command-line validation separate from the offline-testable run.

import argparse
import re
from pathlib import Path

from .run import run


# Refuse typos before creating a run or touching memory.
def plant(value: str) -> tuple[str, str, int]:
    match = re.fullmatch(r"(stripe|openai)\.(fetched|new|missing|kept)=([0-9]+)", value)
    if match is None:
        raise argparse.ArgumentTypeError("expected <board>.<count>=<nonnegative integer>")
    board, count, number = match.groups()
    return board, count, int(number)


# The shell exit describes required work; optional checks have their own statuses.
def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run the JS4 evidence and memory workflow.")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--live", action="store_true")
    mode.add_argument("--seeded-from", type=Path)
    parser.add_argument("--state-dir", type=Path)
    parser.add_argument("--plant-summary", type=plant)
    parser.add_argument("--unsafe-no-version-gate", action="store_true")
    args = parser.parse_args(argv)
    code, folder, reason = run(seed=args.seeded_from, state_dir=args.state_dir,
                               planted=args.plant_summary, unsafe=args.unsafe_no_version_gate)
    print(f"{folder}: {reason}" if folder else reason)
    return code


if __name__ == "__main__":
    raise SystemExit(main())
