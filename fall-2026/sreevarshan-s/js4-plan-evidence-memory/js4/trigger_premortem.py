"""Demonstration (PLAN.md 1d): trigger the failure predicted in output/PREMORTEM.md.

Runs worker_a and worker_b on the 35 live postings, then has each one append its
notes to the same notes file from its own thread, at the same time, twice:

  unlocked  a copy of js4.workers.append_notes with the lock removed. A barrier makes
            both threads finish reading before either writes, which is the
            interleaving the premortem describes. Each writer then saves the list it
            read plus its own notes, so whoever saves last wins.
  locked    the real js4.workers.append_notes. Each thread sleeps 0.3 s between read
            and write to give the race the same chance; the lock makes the second
            thread wait.

Notes files are written only in a temporary folder. Writes output/premortem_result.txt.
"""
from __future__ import annotations

import json
import os
import sys
import tempfile
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

from js4.memory import read_memory
from js4.workers import (MEMORY, append_notes, postings_from_filter_results, worker_a,
                         worker_b)

REPO = Path(__file__).resolve().parents[1]
RESULT = REPO / "output" / "premortem_result.txt"


def append_notes_unlocked(notes_path: Path, new_notes: list[dict], barrier: threading.Barrier) -> None:
    """Copy of js4.workers.append_notes with the lock removed (the premortem's trigger)."""
    notes_path = Path(notes_path)
    data = json.loads(notes_path.read_text(encoding="utf-8"))
    barrier.wait(timeout=10)                   # both writers have now read the same old file
    data["notes"].extend(new_notes)
    tmp = notes_path.with_name(f"{notes_path.name}.{threading.get_ident()}.tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    os.replace(tmp, notes_path)


def _race(notes_path: Path, a_notes, b_notes, locked: bool) -> dict:
    notes_path.write_text(json.dumps({"notes": []}), encoding="utf-8")
    finished = []
    if locked:
        def append(notes, name):
            append_notes(notes_path, notes, _after_read=lambda: time.sleep(0.3))
            finished.append(name)
    else:
        barrier = threading.Barrier(2)

        def append(notes, name):
            append_notes_unlocked(notes_path, notes, barrier)
            finished.append(name)
    threads = [threading.Thread(target=append, args=(a_notes, "worker_a")),
               threading.Thread(target=append, args=(b_notes, "worker_b"))]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    notes = json.loads(notes_path.read_text(encoding="utf-8"))["notes"]
    counts = {w: sum(n["worker"] == w for n in notes) for w in ("worker_a", "worker_b")}
    return {"mode": "locked" if locked else "unlocked", "counts_in_file": counts,
            "expected": {"worker_a": len(a_notes), "worker_b": len(b_notes)},
            "finish_order": finished,
            "worker_a_survived": counts["worker_a"] == len(a_notes),
            "worker_b_survived": counts["worker_b"] == len(b_notes)}


def run(postings=None, memory=None, result_path: Path = RESULT) -> dict:
    memory = read_memory(MEMORY) if memory is None else memory
    if postings is None:
        status = {(p["board"], p["id"]): p["status"] for p in memory["postings"]}
        postings = [p for p in postings_from_filter_results() if status.get((p["board"], p["id"])) == "live"]
    a_notes, b_notes = worker_a(postings, memory), worker_b(postings, memory)
    with tempfile.TemporaryDirectory() as tmp:
        unlocked = _race(Path(tmp) / "notes_unlocked.json", a_notes, b_notes, locked=False)
        locked = _race(Path(tmp) / "notes_locked.json", a_notes, b_notes, locked=True)

    def describe(r):
        lost = [w for w in ("worker_a", "worker_b") if not r[f"{w}_survived"]]
        return (f"{r['mode']}: file holds worker_a {r['counts_in_file']['worker_a']}/{r['expected']['worker_a']}, "
                f"worker_b {r['counts_in_file']['worker_b']}/{r['expected']['worker_b']} notes; "
                f"finish order {r['finish_order']}; "
                + (f"LOST: {', '.join(lost)}'s notes were overwritten" if lost else "both workers' notes survived"))

    lost_unlocked = [w for w in ("worker_a", "worker_b") if not unlocked[f"{w}_survived"]]
    lines = [
        "Premortem trigger result",
        f"Run at: {datetime.now(timezone.utc).isoformat(timespec='seconds')}",
        f"Postings: {len(postings)} live (memory version {memory['version']}, {memory['run_label']})",
        "",
        "Prediction (output/PREMORTEM.md): without the lock, the second writer overwrites the first; "
        "notes.json contains only worker_b's output.",
        "",
        describe(unlocked),
        describe(locked),
        "",
        "What actually happened:",
        (f"- Without the lock, the failure happened: {', '.join(lost_unlocked)}'s notes were overwritten. "
         f"The file kept only the notes of whichever worker saved last ({unlocked['finish_order'][-1]})."
         if lost_unlocked else "- Without the lock, the failure did NOT happen this time."),
        ("- The prediction named worker_b as the survivor. That matched this run."
         if lost_unlocked == ["worker_a"] else
         "- The prediction named worker_b as the survivor. In this run the survivor was "
         f"{unlocked['finish_order'][-1]}: which one survives depends on thread timing, not on the worker."
         if lost_unlocked else ""),
        ("- With the lock, both workers' notes survived: the second writer waited and appended."
         if locked["worker_a_survived"] and locked["worker_b_survived"] else
         "- With the lock, notes were STILL lost. The design does not do what PREMORTEM.md says."),
        "- The barrier forces both threads to read before either writes. Without it the race is real "
        "but rarely hit, because each write takes milliseconds.",
        "",
    ]
    Path(result_path).write_text("\n".join(l for l in lines if l is not None), encoding="utf-8")
    return {"unlocked": unlocked, "locked": locked}


def main() -> int:
    result = run()
    print(json.dumps(result, indent=2))
    print(RESULT.read_text())
    ok = (not (result["unlocked"]["worker_a_survived"] and result["unlocked"]["worker_b_survived"])
          and result["locked"]["worker_a_survived"] and result["locked"]["worker_b_survived"])
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
