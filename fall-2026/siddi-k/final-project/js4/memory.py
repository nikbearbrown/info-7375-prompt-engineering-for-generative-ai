"""The agent's seen-postings memory (PLAN.md §6): built once from JS3's saved Nov 26 collection (S1), then updated
by each run through the versioned store (S9). Every remembered fact names where it came from."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from . import collect, policy

SCHEMA = "js4-memory-v1"
DAY1_RUN = "2026-11-26T02-59-56Z"
# Review finding 5 (D22): a byte-for-byte copy inside this folder (data/js3-day1/PROVENANCE.md), so a fresh clone of
# the project folder runs on its own. It is read, never written: data/js3-day1 is outside the write roots.
DAY1_DIR = policy.ROOT / "data" / "js3-day1" / DAY1_RUN
ON_BOARD = ("listed", "live", "conflicting")      # statuses that mean "memory thinks it is on the board"


def key(p: dict) -> str:
    return f"{p['board']}:{p['id']}"


def source_label(board: str, system: str, run: str, at: str, how: str) -> dict:
    return {"run": run, "at": at, "source": f"{system} board list for {board!r}", "how": how}


def build_v1(day1_dir: Path = DAY1_DIR) -> dict:
    """The data for memory version 1. Refuses if the saved collection is not the one JS3 recorded."""
    summary = json.loads(policy.check_read(day1_dir / "summary.json").read_text(encoding="utf-8"))
    raw = policy.check_read(day1_dir / "postings.jsonl.gz").read_bytes()
    import gzip
    if hashlib.sha256(gzip.decompress(raw)).hexdigest() != summary["postings_sha256"]:
        raise ValueError("day-1 postings do not match the sha256 JS3 recorded; refusing to build memory from them")
    postings = collect.load_postings(day1_dir)
    run, at = summary["run_id"], summary["finished_at"]
    entries = {}
    for p in postings:
        seen = source_label(p["board"], p["system"], run, at, "JS3 live collection, saved; read on 2026-12-06")
        entries[key(p)] = {"board": p["board"], "id": p["id"], "title": p["title"],
                           "location": p["location"].get("name") or "",
                           "first_seen": seen, "last_listed": seen,
                           "status": "listed", "status_basis": "on the board list; no per-posting lookup was made",
                           "status_as_of": {"run": run, "at": at}, "live_check": None}
    return {"schema": SCHEMA, "postings": entries,
            "runs": [{"run": run, "role": "day 1: JS3's live collection of 2026-11-26, read from its saved files",
                      "postings_sha256": summary["postings_sha256"]}]}


def diff(memory: dict, base_version: int, summary: dict, postings: list[dict]) -> dict:
    """S3: per board, new / still listed / not listed. A board that did not finish OK is not diffed (PLAN §3)."""
    remembered = memory["postings"]
    out = {"base_version": base_version, "collection_run": summary["run_id"], "boards": {}}
    for b in summary["boards"]:
        board = b["board"]
        mine = {k: v for k, v in remembered.items() if v["board"] == board}
        if b["status"] != "ok":
            out["boards"][board] = {"status": "not_diffed", "reason": b.get("reason"),
                                    "remembered_undecided": sorted(k for k, v in mine.items() if v["status"] in ON_BOARD)}
            continue
        today = {key(p) for p in postings if p["board"] == board}
        # "on the board" as memory last knew it: an explicit on_list flag (written from v2 on), else the v1 status
        on_board = {k for k, v in mine.items() if v.get("on_list", v["status"] in ON_BOARD)}
        new = today - set(mine)
        still = today & on_board
        back = today & (set(mine) - on_board)
        not_listed = on_board - today
        sets = {"new": sorted(new), "still_listed": sorted(still), "reappeared": sorted(back),
                "not_listed": sorted(not_listed)}
        checks = {
            "today_count": len(today) == len(new) + len(still) + len(back),
            "remembered_count": len(on_board) == len(still) + len(not_listed),
            "disjoint": not (new & still or new & back or still & back or not_listed & today),
            "new_not_in_memory": not (new & set(remembered)),
        }
        out["boards"][board] = {"status": "diffed", **{k: v for k, v in sets.items()},
                                "counts": {k: len(v) for k, v in sets.items()} | {"today": len(today),
                                                                               "remembered_on_board": len(on_board)},
                                "edge_checks": checks}
        if not all(checks.values()):
            raise ValueError(f"S3 edge conditions failed for {board}: {checks}")
    return out
