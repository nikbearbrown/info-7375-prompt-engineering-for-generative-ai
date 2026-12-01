"""Demonstration (PLAN.md 1d): a write with the wrong expected_version is rejected.

Reads the current memory version N, then tries to write with expected_version N - 1,
as a writer that read an older copy would. write_memory must raise StaleWriteError and
leave memory.json byte-for-byte unchanged. Writes output/stale_write_demo.txt.
"""
from __future__ import annotations

import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from js4.memory import StaleWriteError, read_memory, write_memory

REPO = Path(__file__).resolve().parents[1]
OUT = REPO / "output"
MEMORY = OUT / "memory.json"
LIVENESS = OUT / "liveness_results.json"
RESULT = OUT / "stale_write_demo.txt"


def _sha(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def run(memory_path=MEMORY, liveness_path=LIVENESS, result_path=RESULT) -> dict:
    memory_path = Path(memory_path)
    current = read_memory(memory_path)["version"]
    if current < 2:
        raise SystemExit(f"memory.json is at version {current}; version - 1 would be {current - 1}, "
                         "which is not a version that ever existed. Run js4/run_2.py first.")
    attempted = current - 1
    label = f"run_{current + 1}"
    before = _sha(memory_path)
    liveness = json.loads(Path(liveness_path).read_text(encoding="utf-8"))
    outcome = {"attempted_expected_version": attempted, "version_on_disk": current,
               "run_label_attempted": label}
    try:
        write_memory(liveness, label, memory_path, expected_version=attempted)
        outcome.update(result="WRITE ACCEPTED (this is a failure of the stale-write rule)")
    except StaleWriteError as exc:
        outcome.update(result="StaleWriteError raised", error=str(exc),
                       error_expected_version=exc.expected_version, error_actual_version=exc.actual_version)
    after = _sha(memory_path)
    outcome.update(sha256_before=before, sha256_after=after, file_unchanged=before == after,
                   version_after=read_memory(memory_path)["version"])

    text = "\n".join([
        "Stale write demonstration",
        f"Run at: {datetime.now(timezone.utc).isoformat(timespec='seconds')}",
        "",
        f"Attempted: write_memory(liveness_results, {label!r}, output/memory.json, expected_version={attempted})",
        f"  (a writer that last read version {attempted} and does not know it has since changed)",
        f"Version on disk before the attempt: {current}",
        "",
        f"What happened: {outcome['result']}",
        f"Error message: {outcome.get('error', '(none)')}",
        f"Error fields: expected_version={outcome.get('error_expected_version')}, "
        f"actual_version={outcome.get('error_actual_version')}",
        "",
        f"memory.json sha256 before: {before}",
        f"memory.json sha256 after:  {after}",
        f"memory.json unchanged: {outcome['file_unchanged']}",
        f"Version on disk after the attempt: {outcome['version_after']}",
        "",
    ])
    Path(result_path).write_text(text, encoding="utf-8")
    return outcome


def main() -> int:
    outcome = run()
    print(json.dumps(outcome, indent=2))
    return 0 if outcome["file_unchanged"] and "error" in outcome else 1


if __name__ == "__main__":
    sys.exit(main())
