"""S2: one board watcher. It fetches its board through the coordinator, saves the raw bytes, parses them with
the producer parser, and submits its board's records to the shared notes using the revision protocol:

read notes (revision r, hash h) -> build the update -> commit expecting (r, h).
On a stale write it rereads, rebases its own board's update onto the newer notes and resubmits once
(budgets.json worker_rebases). A second conflict ends that board as partial. A watcher never writes
seen-state memory and cannot create approvals.
"""
from __future__ import annotations

import copy
import time
from typing import Callable, Optional

from . import greenhouse, schema
from .canon import utc_now
from .config import list_url
from .store import LockBusy, StaleWrite, VersionedStore

LOCK_WAIT_SECONDS = 0.2


def notes_store(root) -> VersionedStore:
    return VersionedStore(root / "shared/notes.json", schema.validate_notes)


def collect(coord, board: str) -> dict:
    """Fetch and parse one board. Returns the board note and posting notes (not yet written anywhere)."""
    bk = f"greenhouse/{board}"
    res = coord.get(list_url(board), "collection", f"list__greenhouse__{board}")
    note = {"watcher": f"watcher-{board}", "run_id": coord.run_dir.name, "mode": coord.mode,
            "observed_utc": getattr(coord, "source_times", {}).get(board) or utc_now(), "status": "failed", "count": None, "meta_total": None,
            "source_sha256": res.get("sha256"), "source_raw": res.get("raw"), "problems": []}
    postings = []
    if res["outcome"] != "http":
        note["problems"].append(f"no response: {res.get('failure') or res.get('why') or res['outcome']}")
    elif res["status"] != 200:
        note["problems"].append(f"HTTP {res['status']}")
    else:
        raw = (coord.run_dir / res["raw"]).read_bytes()
        try:
            parsed = greenhouse.parse_list(raw, board)
        except greenhouse.ParseError as exc:
            note["problems"].append(f"{exc.kind}: {exc}")
        else:
            postings = parsed["postings"]
            note.update(count=len(postings), meta_total=parsed["meta_total"], problems=parsed["problems"],
                        status="incomplete" if parsed["problems"] else "complete")
    pnotes = []
    for p in postings:
        if len(p["title"]) > schema.MAX_TEXT or len(p["location"]["name"] or "") > schema.MAX_TEXT:
            note["problems"].append(f"{p['key']}: text field longer than {schema.MAX_TEXT}; board marked incomplete")
            note["status"] = "incomplete"
            continue
        pnotes.append({"key": p["key"], "board": board, "id": p["id"], "title": p["title"],
                       "location": p["location"]["name"], "updated_at": p["updated_at"],
                       "source_sha256": note["source_sha256"], "run_id": note["run_id"], "watcher": note["watcher"]})
    coord.log({"event": "watcher-collected", "board": bk, "status": note["status"], "count": note["count"],
               "problems": note["problems"][:5]})
    return {"board_key": bk, "board_note": note, "posting_notes": pnotes, "postings": postings}


def merge(doc: Optional[dict], namespace: str, board: str, board_note: dict, posting_notes: list) -> dict:
    """Replace only this board's entries. An incomplete or failed board keeps its previous posting notes."""
    new = copy.deepcopy(doc) if doc else schema.empty(namespace)
    bk = f"greenhouse/{board}"
    new["boards"][bk] = board_note
    if board_note["status"] == "complete":
        new["postings"] = {k: v for k, v in new["postings"].items() if v["board"] != board}
        for p in posting_notes:
            new["postings"][p["key"]] = p
    new["revision"] = (doc["revision"] if doc else 0) + 1
    return new


def submit(store: VersionedStore, namespace: str, board: str, board_note: dict, posting_notes: list,
           rebases: int = 1, after_read: Optional[Callable[[int], None]] = None, log: Callable = lambda e: None) -> dict:
    tries = 0
    while True:
        doc, rev, h = store.read()
        if after_read:
            after_read(rev)  # test/demo hook: e.g. a barrier so two watchers read the same revision
        new = merge(doc, namespace, board, board_note, posting_notes)
        try:
            ev = store.commit(new, rev, h, actor=board_note["watcher"])
            log({"event": "notes-committed", "board": board, "from_revision": rev, "revision": ev["revision"],
                 "rebases": tries})
            return {"result": "committed", "from_revision": rev, "revision": ev["revision"], "rebases": tries}
        except StaleWrite as exc:
            log({"event": "notes-stale-write-rejected", "board": board, "expected_revision": rev,
                 "current_revision": exc.current_revision, "rebases_so_far": tries})
            if tries >= rebases:
                return {"result": "stale-gave-up", "from_revision": rev, "current_revision": exc.current_revision,
                        "rebases": tries}
            tries += 1
        except LockBusy:
            # PLAN.md section 10 (2026-11-30): a busy lock is a conflict like a stale write. It uses the same
            # single rebase: wait briefly, reread, rebuild. No forced unlock, no unbounded waiting.
            log({"event": "notes-lock-busy", "board": board, "expected_revision": rev, "rebases_so_far": tries})
            if tries >= rebases:
                return {"result": "lock-busy-gave-up", "from_revision": rev, "rebases": tries}
            tries += 1
            time.sleep(LOCK_WAIT_SECONDS)
