"""Demonstration (PLAN.md 1d): fresh is not true.

JS2 saved each board's job list on 2026-11-06. Every one of the 47 passed postings was
in those saved responses, so on 2026-11-06 the saved data said all 47 were open.
On 2026-11-30, 12 of them returned 404 and were missing from their board's list.

This script turns the saved 2026-11-06 responses into a HISTORICAL SEEDED STATE and
compares it with memory version 1 (run_1, 2026-11-30):

  - The seeded state is derived today from the genuine saved responses
    (inputs/js2_raw/, subsets of the JS2 files; hashes in inputs/MANIFEST.json).
  - Its created_at is the real time it was made. Its observed_at is when JS2 fetched
    the data, read from the JS2 file names. Nothing is backdated.
  - It has no version number and is not written by write_memory. It is not a memory
    version, and output/memory_v1.json and output/memory_v2.json are not modified
    (their sha256 is checked before and after).

Writes output/fresh_not_true/seeded_state_2026-11-06.json and
output/fresh_not_true/FRESH_NOT_TRUE.md.
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

from js4.load_postings import INPUTS, REPO, SOURCES, TITLE_FIELD
from js4.memory import diff_memory
from js4.run_report import js2_fetch_time

OUT = REPO / "output"
DEMO = OUT / "fresh_not_true"
SEEDED = DEMO / "seeded_state_2026-11-06.json"
REPORT = DEMO / "FRESH_NOT_TRUE.md"
MEMORY_V1 = OUT / "memory_v1.json"
MEMORY_V2 = OUT / "memory_v2.json"
LIVENESS = OUT / "liveness_results.json"
CONFIRM = OUT / "confirmation" / "confirm_gone_result.json"
MANIFEST = INPUTS / "MANIFEST.json"

LIVE_MEANS = ("present in the board's job-list response that JS2 fetched and saved; "
              "JS2 made no separate per-posting check")


def _sha(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def build_seeded_state(sources=SOURCES, manifest_path=MANIFEST, created_at=None) -> dict:
    manifest = {f["bundled"]: f for f in json.loads(Path(manifest_path).read_text())["files"]}
    postings, observed = [], {}
    for board, (ats, path) in sources.items():
        rel = str(Path(path).relative_to(REPO)) if Path(path).is_absolute() else str(path)
        entry = manifest.get(rel, {})
        observed[board] = js2_fetch_time(board, sources)
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
        for job in (raw["jobs"] if ats == "greenhouse" else raw):
            postings.append({
                "board": board, "id": str(job["id"]), "title": job.get(TITLE_FIELD[ats]),
                "status": "live", "checked_at": observed[board],
                "source": {"file": rel, "original_file": entry.get("original"),
                           "original_sha256": entry.get("original_sha256"),
                           "observed_at": observed[board], "live_means": LIVE_MEANS},
            })
    return {
        "kind": "HISTORICAL_SEEDED_STATE",
        "SEEDED": "Derived on created_at from JS2's genuine saved responses of 2026-11-06. "
                  "Not a memory version: no version number, not written by write_memory.",
        "created_at": created_at or datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "observed_at": observed,
        "live_means": LIVE_MEANS,
        "postings": postings,
    }


def run(created_at=None, seeded_path=SEEDED, report_path=REPORT, memory_v1=MEMORY_V1,
        memory_v2=MEMORY_V2, liveness_path=LIVENESS, confirm_path=CONFIRM) -> dict:
    before = {p: _sha(p) for p in (memory_v1, memory_v2)}
    seeded = build_seeded_state(created_at=created_at)
    v1 = json.loads(Path(memory_v1).read_text(encoding="utf-8"))
    d = diff_memory(seeded, v1)
    liveness = {(r["board"], r["id"]): r for r in json.loads(Path(liveness_path).read_text())["results"]}
    confirm = json.loads(Path(confirm_path).read_text())
    listed = {(r["board"], r["id"]): r["in_list"] for r in confirm["rows"]}
    after = {p: _sha(p) for p in (memory_v1, memory_v2)}
    unchanged = before == after

    _write(seeded_path, json.dumps(seeded, indent=2, ensure_ascii=False) + "\n")

    gone = d["newly_gone"]
    example = gone[0]
    ex_live = liveness[(example["board"], example["id"])]
    ex_src = next(p["source"] for p in seeded["postings"]
                  if (p["board"], p["id"]) == (example["board"], example["id"]))
    counts = {k: len(d[k]) for k in ("newly_live", "newly_gone", "unchanged", "other_changes",
                                     "new_postings", "removed_postings")}
    lines = [
        "# Fresh is not true — historical seeded state vs memory version 1",
        "",
        "**SEEDED historical state.** `seeded_state_2026-11-06.json` was derived on "
        f"{seeded['created_at']} from JS2's genuine saved board responses of 2026-11-06. It is not a "
        "memory version: it has no version number and was not written by `write_memory`. Nothing is "
        "backdated. Its `observed_at` is when JS2 fetched the data; its `created_at` is when this file was made.",
        "",
        f"\"Live\" in the seeded state means: {LIVE_MEANS}.",
        "",
        "## Diff: seeded state (2026-11-06) → memory version 1 (run_1, 2026-11-30)",
        "",
        "| Bucket | Count |", "|---|---|",
        *[f"| {k} | {v} |" for k, v in counts.items()],
        "",
        f"{len(gone)} postings the saved data showed as open on 2026-11-06 were gone on 2026-11-30.",
        "",
        "| Board | Id | Title | Seen 2026-11-06 | HTTP on 2026-11-30 | In board list 2026-11-30 | Memory v1 status |",
        "|---|---|---|---|---|---|---|",
    ]
    for g in gone:
        k = (g["board"], g["id"])
        lv = liveness[k]
        lines.append(f"| {g['board']} | {g['id']} | {g['title']} | listed | {lv['http_code']} | "
                     f"{'yes' if listed.get(k) else 'no'} | {lv['status']} |")
    lines += [
        "",
        f"## One posting in detail: {example['title']} ({example['board']}, id {example['id']})",
        "",
        f"1. **Previously observed.** It is a record in JS2's saved {example['board']} job list, fetched "
        f"{ex_src['observed_at']} (`{ex_src['file']}`, a subset of `{ex_src['original_file']}`, original "
        f"sha256 `{ex_src['original_sha256']}`).",
        f"2. **Gone on 2026-11-30.** `{ex_live['check_url']}` returned HTTP {ex_live['http_code']} at "
        f"{ex_live['checked_at']} (`output/liveness_results.json`).",
        f"3. **Confirmed separately.** It was absent from the {example['board']} board's full job list fetched "
        f"at {confirm['fetched_at']} (`output/confirmation/confirm_gone_result.json`).",
        f"4. **Memory.** Memory version 1 (`output/memory_v1.json`) records it as `{ex_live['status']}`.",
        "",
        "So the saved 2026-11-06 data was not true on 2026-11-30. A system that trusted the earlier "
        "snapshot without re-checking would have kept showing this posting as open.",
        "",
        "## What this does not show",
        "",
        "- When between 2026-11-06 and 2026-11-30 each posting closed.",
        "- Whether a closed posting was reposted under a new id.",
        "- That JS4's own memory ever listed these postings as live. Version 1 was written after the "
        "liveness check, so it recorded them as gone from the start. The stale fact is in the 2026-11-06 "
        "snapshot, shown here as a labelled seeded state.",
        "",
        f"memory_v1.json and memory_v2.json unchanged by this script (sha256 before = after): {unchanged}",
        "",
    ]
    _write(report_path, "\n".join(lines))
    return {"counts": counts, "gone": [(g["board"], g["id"]) for g in gone],
            "example": (example["board"], example["id"]), "memory_unchanged": unchanged}


def main() -> int:
    result = run()
    print(json.dumps(result, indent=2))
    return 0 if result["memory_unchanged"] else 1


if __name__ == "__main__":
    sys.exit(main())
