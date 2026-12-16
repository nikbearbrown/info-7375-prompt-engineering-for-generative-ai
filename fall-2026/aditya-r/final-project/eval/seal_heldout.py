#!/usr/bin/env python3
"""Seal (or verify) Aditya's held-out file without printing any of its sentences.

Usage (run by Aditya, from final-project/):
    python3 -B eval/seal_heldout.py seal   ~/DayThread-sealed/heldout-v1.jsonl
    python3 -B eval/seal_heldout.py verify ~/DayThread-sealed/heldout-v1.jsonl

seal:   checks the schema (eval/heldout/SCHEMA.md), refuses a file inside this
        repository, makes the file read-only, and appends one entry to
        eval/heldout/SEAL.md: date, file name, byte count, SHA-256 and row counts
        by label / concern_type / case_type. It prints only counts, field names
        and line numbers, never text.
verify: recomputes the SHA-256 and compares it with the last SEAL.md entry.
        Prints MATCH or MISMATCH only. Safe for Claude to run.

Standard library only. Scaffolding drafted by Claude (Opus 5.5), 2026-12-16.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import stat
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
SEAL = HERE / "heldout" / "SEAL.md"
REQUIRED = ("id", "text", "speaker", "label", "concern_type", "case_type", "family", "written_by")
CONCERN_TYPES = {"fall", "medication", "confusion", "not_eating", "none"}
SLUG = re.compile(r"^[a-z][a-z0-9_]{0,40}$")
SPEAKER = re.compile(r"^(client|other:[a-z][a-z_]{0,30})$")


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 16), b""):
            h.update(block)
    return h.hexdigest()


def inside_repo(path: Path) -> bool:
    repo = PROJECT
    while repo != repo.parent and not (repo / ".git").exists():
        repo = repo.parent
    try:
        path.relative_to(repo if (repo / ".git").exists() else PROJECT)
        return True
    except ValueError:
        return False


def check_schema(path: Path) -> tuple[list[str], Counter, Counter, Counter, int]:
    problems, labels, concerns, cases = [], Counter(), Counter(), Counter()
    seen, rows = set(), 0
    with path.open("r", encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            if not line.strip():
                continue
            rows += 1
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                problems.append(f"line {n}: not valid JSON")
                continue
            if not isinstance(row, dict):
                problems.append(f"line {n}: not a JSON object")
                continue
            for key in REQUIRED:
                if key not in row:
                    problems.append(f"line {n}: missing field '{key}'")
            extra = set(row) - set(REQUIRED)
            if extra:
                problems.append(f"line {n}: unexpected field(s) {sorted(extra)}")
            if row.get("id") in seen:
                problems.append(f"line {n}: duplicate id")
            seen.add(row.get("id"))
            if not isinstance(row.get("text"), str) or not row.get("text", "").strip():
                problems.append(f"line {n}: 'text' must be a non-empty string")
            if not isinstance(row.get("speaker"), str) or not SPEAKER.match(row.get("speaker", "")):
                problems.append(f"line {n}: 'speaker' must be 'client' or 'other:<role>'")
            if row.get("label") not in (0, 1) or isinstance(row.get("label"), bool):
                problems.append(f"line {n}: 'label' must be the integer 0 or 1")
            if row.get("concern_type") not in CONCERN_TYPES:
                problems.append(f"line {n}: 'concern_type' must be one of {sorted(CONCERN_TYPES)}")
            for key in ("case_type", "family"):
                if not isinstance(row.get(key), str) or not SLUG.match(row.get(key, "")):
                    problems.append(f"line {n}: '{key}' must be a lowercase slug (a-z, 0-9, _)")
            if not isinstance(row.get("written_by"), str) or not row.get("written_by", "").strip():
                problems.append(f"line {n}: 'written_by' must be a non-empty string")
            labels[str(row.get("label"))] += 1
            concerns[str(row.get("concern_type"))] += 1
            cases[str(row.get("case_type"))] += 1
    return problems, labels, concerns, cases, rows


def last_sealed_hash() -> str | None:
    if not SEAL.exists():
        return None
    found = re.findall(r"^SHA-256: ([0-9a-f]{64})$", SEAL.read_text(encoding="utf-8"), re.M)
    return found[-1] if found else None


def main(argv: list[str]) -> int:
    if len(argv) != 3 or argv[1] not in ("seal", "verify"):
        print(__doc__.split("\n\n")[1])
        return 2
    path = Path(argv[2]).expanduser().resolve()
    if not path.is_file():
        print("No such file.")
        return 2
    if inside_repo(path):
        print("Refused: the held-out file must live outside this repository.")
        return 2
    digest = sha256(path)
    if argv[1] == "verify":
        expected = last_sealed_hash()
        if expected is None:
            print("No seal recorded in eval/heldout/SEAL.md.")
            return 2
        print("MATCH" if digest == expected else "MISMATCH")
        return 0 if digest == expected else 1
    problems, labels, concerns, cases, rows = check_schema(path)
    if problems:
        print(f"Schema problems ({len(problems)}); nothing sealed:")
        for p in problems[:50]:
            print("  " + p)
        return 1
    os.chmod(path, stat.S_IRUSR | stat.S_IRGRP)  # read-only (0440)
    now = datetime.now().astimezone().isoformat(timespec="seconds")
    entry = (
        f"\n## Seal — {now}\n\n"
        f"Date: {now}\n"
        f"File name: {path.name} (stored outside the repository; not committed until unsealing)\n"
        f"Bytes: {path.stat().st_size}\n"
        f"SHA-256: {digest}\n"
        f"Rows: {rows}\n"
        f"By label: {dict(sorted(labels.items()))}\n"
        f"By concern_type: {dict(sorted(concerns.items()))}\n"
        f"By case_type: {dict(sorted(cases.items()))}\n"
        f"Sealed by: run of eval/seal_heldout.py (the person who ran it is recorded in the commit and FRICTIONAL.md)\n"
    )
    SEAL.parent.mkdir(parents=True, exist_ok=True)
    if not SEAL.exists():
        SEAL.write_text("# Held-out seal manifest\n\nAppend-only. Each entry was written by "
                        "`eval/seal_heldout.py seal`. Contents were not printed.\n", encoding="utf-8")
    with SEAL.open("a", encoding="utf-8") as f:
        f.write(entry)
    print(f"Sealed. Rows: {rows}. SHA-256: {digest}")
    print("Entry appended to eval/heldout/SEAL.md. File set to read-only. Commit SEAL.md now.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
