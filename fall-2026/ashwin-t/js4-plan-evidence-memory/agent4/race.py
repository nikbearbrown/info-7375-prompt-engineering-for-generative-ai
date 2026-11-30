"""SEEDED premortem trigger: two real watcher processes read the same notes revision, then both write.

`race(root, raws, safe=True)` starts one OS process per board. Each process parses its board's saved raw
response, reads shared/notes.json, writes a marker, and waits at a file barrier until both processes have
read the same revision. Then both submit at once.

safe=True   the production protocol (watcher.submit: expected revision/hash, lock, reread, rebase once).
safe=False  WRONG VERSION, labeled: read, wait, then os.replace the merged snapshot with no lock and no
            revision check. This is the lost update the premortem predicts. It exists only here.

No network is used. Everything happens under `root`, which must be a seeded demo or test folder.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path

from . import greenhouse, schema
from .canon import bytes_hash, pretty_bytes, utc_now, write_json
from .watcher import merge, notes_store, submit

BARRIER_TIMEOUT = 20.0


def _barrier(bdir: Path, board: str, rev: int):
    (bdir / f"{board}.read").write_text(str(rev))
    end = time.monotonic() + BARRIER_TIMEOUT
    while len(list(bdir.glob("*.read"))) < 2:
        if time.monotonic() > end:
            raise TimeoutError("barrier: the other watcher never read the notes")
        time.sleep(0.005)
    (bdir / "go").touch()


def _notes_for(raw_path: Path, board: str, run_id: str, observed_utc: str):
    raw = raw_path.read_bytes()
    parsed = greenhouse.parse_list(raw, board)
    sha = bytes_hash(raw)
    note = {"watcher": f"watcher-{board}", "run_id": run_id, "mode": "seeded", "observed_utc": observed_utc,
            "status": "incomplete" if parsed["problems"] else "complete", "count": len(parsed["postings"]),
            "meta_total": parsed["meta_total"], "source_sha256": sha, "source_raw": str(raw_path.name),
            "problems": parsed["problems"]}
    pnotes = [{"key": p["key"], "board": board, "id": p["id"], "title": p["title"], "location": p["location"]["name"],
               "updated_at": p["updated_at"], "source_sha256": sha, "run_id": run_id, "watcher": note["watcher"]}
              for p in parsed["postings"]]
    return note, pnotes


def unsafe_submit(store, namespace, board, note, pnotes, after_read):
    """WRONG VERSION (premortem control). Never used by the agent."""
    doc, rev, _ = store.read()
    after_read(rev)
    new = merge(doc, namespace, board, note, pnotes)
    store.path.parent.mkdir(parents=True, exist_ok=True)
    tmp = store.path.with_name(f".{store.path.name}.{os.getpid()}.unsafe.tmp")
    tmp.write_bytes(pretty_bytes(new))
    os.replace(tmp, store.path)
    return {"result": "overwrote-without-check", "from_revision": rev, "revision": new["revision"]}


def worker_main(argv) -> int:
    root, board, raw_path, safe, run_id, observed = argv
    root = Path(root)
    store = notes_store(root)
    note, pnotes = _notes_for(Path(raw_path), board, run_id, observed)
    bdir = root / "barrier"
    events = root / f"worker-{board}.jsonl"

    def hook(rev):
        if not (bdir / f"{board}.read").exists():
            _barrier(bdir, board, rev)

    def log(e):
        with open(events, "a") as fh:
            fh.write(json.dumps(dict(e, utc=utc_now(), pid=os.getpid())) + "\n")

    if safe == "1":
        res = submit(store, "seeded", board, note, pnotes, rebases=1, after_read=hook, log=log)
    else:
        res = unsafe_submit(store, "seeded", board, note, pnotes, hook)
    log({"event": "result", **res})
    return 0


def race(root: Path, raws: dict, safe: bool, run_id: str, observed_utc: str) -> dict:
    root = Path(root)
    (root / "barrier").mkdir(parents=True, exist_ok=True)
    store = notes_store(root)
    before = store.read()
    procs = [subprocess.Popen([sys.executable, "-m", "agent4.race", str(root), b, str(p), "1" if safe else "0",
                               run_id, observed_utc], cwd=str(Path(__file__).resolve().parent.parent))
             for b, p in raws.items()]
    codes = [p.wait(timeout=60) for p in procs]
    doc, rev, h = store.read()
    doc = doc or schema.empty("seeded")
    boards_now = {bk: n["run_id"] for bk, n in doc["boards"].items()}
    per_board = {b: sum(1 for v in doc["postings"].values() if v["board"] == b and v["run_id"] == run_id)
                 for b in raws}
    worker_events = {b: [json.loads(l) for l in (root / f"worker-{b}.jsonl").read_text().splitlines()]
                     for b in raws if (root / f"worker-{b}.jsonl").exists()}
    result = {"safe": safe, "exit_codes": codes, "revision_before": before[1], "revision_after": rev,
              "board_note_run_ids": boards_now, "postings_from_this_race": per_board,
              "both_updates_kept": all(boards_now.get(f"greenhouse/{b}") == run_id for b in raws),
              "worker_events": worker_events}
    write_json(root / "race-result.json", result)
    return result


if __name__ == "__main__":
    sys.exit(worker_main(sys.argv[1:]))
