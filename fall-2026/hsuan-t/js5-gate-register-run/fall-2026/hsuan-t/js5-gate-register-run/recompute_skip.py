#!/usr/bin/env python3
"""Recompute the skip rate from one decisions.jsonl, reading nothing else.

Usage: python fall-2026/hsuan-t/js5-gate-register-run/recompute_skip.py <decisions.jsonl>
Prints `skip rate: <skips>/<decisions> = <rate>`; lines without id and decision (the SEEDED
meta line) are not decisions and are not counted. Exit 2 when the file has no decisions.
"""

import json
import sys
from pathlib import Path


def skip_rate(path: Path) -> tuple[int, int]:
    records = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if line.strip():
            obj = json.loads(line)
            if isinstance(obj, dict) and "id" in obj and "decision" in obj:
                records.append(obj)
    return sum(1 for r in records if r["decision"] == "skip"), len(records)


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("usage: recompute_skip.py <decisions.jsonl>", file=sys.stderr)
        return 2
    skips, total = skip_rate(Path(argv[1]))
    if total == 0:
        print(f"no decisions in {argv[1]}", file=sys.stderr)
        return 2
    print(f"skip rate: {skips}/{total} = {skips / total:.4f}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
