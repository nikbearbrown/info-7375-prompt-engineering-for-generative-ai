"""Show the revision rule on the REAL memory (PLAN.md §6): a writer that read version 1 (a replay of the Nov 26
day-1 data) tries to write after the day-2 run moved memory on. The store must reject it and leave memory.json
byte-for-byte unchanged. The rejection lands in state/memory.rejections.jsonl; the result in evidence/stale-write/."""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from js4 import memory, policy  # noqa: E402
from js4.store import StaleWrite, Store  # noqa: E402


def main() -> int:
    store = Store("state/memory.json")
    current, _ = store.read()
    before = hashlib.sha256(store.path.read_bytes()).hexdigest()
    stale_data = memory.build_v1()                       # what a replay of day 1 would write
    try:
        store.write(stale_data, expected_version=1, writer="stale-replay-of-day-1 (demonstration)")
        outcome = "ACCEPTED (the revision rule failed)"
    except StaleWrite as e:
        outcome = f"rejected: {e}"
    after = hashlib.sha256(store.path.read_bytes()).hexdigest()
    res = {"store_version_before": current, "stale_writer_expected_version": 1, "outcome": outcome,
           "memory_sha256_before": before, "memory_sha256_after": after, "unchanged": before == after,
           "rejection_log": "state/memory.rejections.jsonl",
           "last_rejection": json.loads(store.rejections.read_text(encoding="utf-8").splitlines()[-1])
           if store.rejections.exists() else None}
    policy.write_bytes("evidence/stale-write/result.json", (json.dumps(res, indent=1) + "\n").encode("utf-8"))
    print(json.dumps(res, indent=1))
    return 0 if res["unchanged"] and outcome.startswith("rejected") else 1


if __name__ == "__main__":
    sys.exit(main())
