"""Two real OS processes race for the JS4 notes lock (JS5 F1).

The JS4 tests prove the version gate inside one process. This file starts two separate
processes with multiprocessing's "spawn" start method, releases them together through a
Barrier, and has each one write 50 notes through job_agent.js4's memory Store under its
file lock. If the lock did not hold across processes, one writer would overwrite the
other's notes (fewer than 100 records) or two commits would claim the same version.
"""

import json
import multiprocessing
from pathlib import Path

from job_agent.common.paths import Paths
from job_agent.common.policy import Policy
from job_agent.js4 import memory

WRITES_PER_PROCESS = 50
TOTAL_WRITES = 100


def _store(out: str) -> memory.Store:
    paths = Paths(out=Path(out))
    return memory.Store(paths.out / "state" / "lock-race", Policy.for_run(paths))


# Runs in a spawned child: wait at the barrier, then add 50 notes one locked write at a time.
def _writer(out: str, worker: str, barrier, errors) -> None:
    store = _store(out)
    source = dict.fromkeys(memory.SOURCE_FIELDS, worker)
    stop = multiprocessing.get_context("spawn").Event()
    barrier.wait(timeout=60)
    for i in range(WRITES_PER_PROCESS):
        with store.locked(stop, lambda: 60.0) as held:
            if not held:
                errors.put(f"{worker}: lock not acquired on write {i}")
                return
            current = store.read("notes")
            records = dict(current["records"])
            records[f"{worker}:{i}:note"] = {"source": source, "observations": []}
            prepared = {**current, "records": records}
            if not store.write("notes", current["version"], prepared, source, worker, True):
                errors.put(f"{worker}: write {i} rejected as stale while holding the lock")
                return


def test_two_processes_share_the_notes_lock_without_losing_writes(tmp_path):
    ctx = multiprocessing.get_context("spawn")
    store = _store(str(tmp_path))
    with store.locked(ctx.Event(), lambda: 10.0):
        store.start()
    barrier = ctx.Barrier(2)
    errors = ctx.Queue()
    workers = [ctx.Process(target=_writer, args=(str(tmp_path), name, barrier, errors)) for name in ("a", "b")]
    for proc in workers:
        proc.start()
    for proc in workers:
        proc.join(timeout=120)
    assert [proc.exitcode for proc in workers] == [0, 0]
    problems = []
    while not errors.empty():
        problems.append(errors.get())
    assert problems == []

    notes = store.read("notes")
    keys = list(notes["records"])
    assert len(keys) == TOTAL_WRITES
    assert len(set(keys)) == TOTAL_WRITES
    assert notes["version"] == TOTAL_WRITES

    rows = [json.loads(line) for line in (store.root / "writes.jsonl").read_text().splitlines()]
    committed = [row["actual_version"] for row in rows if row["status"] == "committed"]
    assert len(committed) == TOTAL_WRITES
    assert sorted(committed) == list(range(TOTAL_WRITES))
