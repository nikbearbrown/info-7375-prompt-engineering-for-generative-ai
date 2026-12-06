"""Demonstration (PLAN.md 1d): a second run, for the two-day diff.

This is NOT a real second day. Run 2 reuses run_1's saved liveness results
(output/liveness_results.json), labelled SEEDED, so that the memory and diff code
can be shown working on real data.

1. Read memory version 1 (run_1).
2. write_memory(seeded results, "run_2", expected_version=1) -> version 2 in memory.json.
   A copy is saved as output/memory_v2.json.
3. diff_memory(v1, v2): with identical data, all 47 postings should be unchanged.
4. In a separate PLANTED copy of v2 (never written to memory.json), change ONE gone
   posting to live, and diff again to show the diff detects a change.
5. Write output/run_2_diff.md.
"""
from __future__ import annotations

import copy
import json
import os
import sys
from pathlib import Path

from js4.memory import StaleWriteError, diff_memory, read_memory, write_memory

REPO = Path(__file__).resolve().parents[1]
OUT = REPO / "output"
LIVENESS = OUT / "liveness_results.json"
MEMORY = OUT / "memory.json"
MEMORY_V2 = OUT / "memory_v2.json"
DIFF_MD = OUT / "run_2_diff.md"

SEEDED_SOURCE = "output/liveness_results.json (SEEDED: run_1 results reused for run_2, not a second day)"
BUCKETS = ("newly_live", "newly_gone", "unchanged", "other_changes", "new_postings", "removed_postings")


def _write(path: Path, text: str) -> None:
    path = Path(path)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def plant_change(memory: dict) -> tuple[dict, dict]:
    """Copy memory and flip the first gone posting to live. Returns (copy, the flipped posting)."""
    planted = copy.deepcopy(memory)
    target = next(p for p in planted["postings"] if p["status"] == "gone")
    target["status"] = "live"
    planted["PLANTED"] = {"board": target["board"], "id": target["id"], "changed": "gone -> live",
                          "note": "PLANTED: artificial change to show the diff works. Not a real result."}
    return planted, target


def _counts(d: dict) -> dict:
    return {k: len(d[k]) for k in BUCKETS}


def run(liveness_path=LIVENESS, memory_path=MEMORY, memory_v2_path=MEMORY_V2, diff_path=DIFF_MD,
        expected_version=1, now=None) -> dict:
    old = read_memory(memory_path)
    seeded = json.loads(Path(liveness_path).read_text(encoding="utf-8"))
    seeded.setdefault("run", {})["SEEDED"] = "run_1 liveness results reused for run_2; no new HTTP requests"
    kwargs = {"source_file": SEEDED_SOURCE}
    if now is not None:
        kwargs["now"] = now
    try:
        new = write_memory(seeded, "run_2", memory_path, expected_version, **kwargs)
    except StaleWriteError as exc:
        return {"status": "stopped", "code": "stale_write_rejected",
                "expected_version": exc.expected_version, "actual_version": exc.actual_version}
    _write(memory_v2_path, json.dumps(new, indent=2, ensure_ascii=False) + "\n")

    same = diff_memory(old, new)
    planted, target = plant_change(new)
    changed = diff_memory(old, planted)

    lines = [
        "# Run 2 diff",
        "",
        "**Run 2 is SEEDED.** It reuses run_1's saved liveness results (output/liveness_results.json). "
        "No new HTTP requests were made, so this is not a second day of data. It shows the memory "
        "version and diff code working on real postings.",
        "",
        f"- Old memory: version {old['version']} ({old['run_label']}, written {old['written_at']})",
        f"- New memory: version {new['version']} ({new['run_label']}, written {new['written_at']}), "
        f"saved to output/memory.json and output/memory_v2.json",
        "",
        "## Diff 1: version 1 vs version 2 (same data)",
        "",
        "| Bucket | Count |", "|---|---|",
        *[f"| {k} | {v} |" for k, v in _counts(same).items()],
        "",
        f"All {len(same['unchanged'])} of {len(new['postings'])} postings are unchanged, as expected "
        "for identical data." if len(same["unchanged"]) == len(new["postings"]) else
        "**Unexpected:** not every posting is unchanged.",
        "",
        "## Diff 2: version 1 vs a PLANTED copy of version 2",
        "",
        f"One artificial change was made in a copy that was never written to memory.json: "
        f"{target['board']} {target['id']} ({target['title']}) changed from gone to live.",
        "",
        "| Bucket | Count |", "|---|---|",
        *[f"| {k} | {v} |" for k, v in _counts(changed).items()],
        "",
        "newly_live: " + ", ".join(f"{x['board']} {x['id']} ({x['title']}, was {x['old_status']})"
                                   for x in changed["newly_live"]),
        "",
    ]
    _write(diff_path, "\n".join(lines))
    return {"status": "ok", "old_version": old["version"], "new_version": new["version"],
            "same_data": _counts(same), "planted": _counts(changed),
            "planted_posting": {"board": target["board"], "id": target["id"], "title": target["title"]}}


def main() -> int:
    result = run()
    print(json.dumps(result, indent=2))
    return 0 if result["status"] == "ok" else 1


if __name__ == "__main__":
    sys.exit(main())
