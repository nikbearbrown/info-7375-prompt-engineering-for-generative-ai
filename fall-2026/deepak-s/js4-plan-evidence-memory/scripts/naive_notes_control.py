"""SEEDED control for the premortem: the same two-worker interleaving WITHOUT the compare-and-swap.

Usage (from the js4-plan-evidence-memory folder):
    python3 scripts/naive_notes_control.py

Runs in a fresh temporary folder and never touches the real notes/notes.json. A SEEDED notes
file starts at version 0. Two threads each read it, wait at a barrier (as `workers --race`
does), then write version + 1 with their own entry. The write goes through tools.write_file, but
there is no lock and no version comparison. The result can vary from run to run (thread timing);
evidence/workers/SEEDED_naive_control.txt records one run. Then the same interleaving runs with js4cas.cas_write
for comparison. Written by Claude Code (claude-opus-5-5), 2026-12-06.
"""
import json
import os
import sys
import tempfile
import threading

sys.path.insert(0, os.getcwd())

from jobwatch import js4cas  # noqa: E402
from jobwatch.policy import Policy  # noqa: E402
from jobwatch.tools import Tools  # noqa: E402


def run(mode):
    root = tempfile.mkdtemp(prefix=f"SEEDED_notes_{mode}_")
    tools = Tools(Policy(root, read_dirs=("notes",), write_dirs=("notes",)), allow_rewrite=True)
    path = os.path.join(root, js4cas.NOTES)
    lock = os.path.join(root, js4cas.NOTES_LOCK)
    js4cas.create(tools, path, lock, {"version": 0, "entries": [], "label": "SEEDED"})
    barrier = threading.Barrier(2)
    log = []

    def worker(name):
        doc, _ = js4cas.read(tools, path)
        barrier.wait()
        if mode == "naive":
            doc["entries"].append({"worker": name})
            doc["version"] += 1
            try:
                tools.write_file(path, js4cas.dumps(doc))
                log.append(f"worker {name}: read v{doc['version'] - 1}, write returned without error for v{doc['version']} (no check)")
            except OSError as e:
                log.append(f"worker {name}: read v{doc['version'] - 1}, write FAILED: {type(e).__name__} "
                           f"(both writers share the temp name .notes.json.tmp in tools.write_file)")
        else:
            try:
                js4cas.cas_write(tools, path, lock, doc["version"], lambda d: (d["entries"].append({"worker": name}), d)[1])
                log.append(f"worker {name}: read v{doc['version']}, accepted")
            except js4cas.StaleWrite as e:
                log.append(f"worker {name}: read v{doc['version']}, REJECTED stale (found v{e.found}); nothing merged")

    ts = [threading.Thread(target=worker, args=(n,)) for n in ("A", "B")]
    [t.start() for t in ts]
    [t.join() for t in ts]
    final = json.loads(tools.read_file(path))
    return log, final


for mode in ("naive", "cas"):
    log, final = run(mode)
    print(f"== SEEDED {mode}: " + ("no lock, no version check" if mode == "naive" else "js4cas.cas_write (the design)"))
    for line in sorted(log):
        print("  " + line)
    workers = [e["worker"] for e in final["entries"]]
    print(f"  final: version {final['version']}, entries from {workers}")
    if mode == "naive":
        print(f"  LOST UPDATE: {2 - len(workers)} of 2 entries missing" if len(workers) < 2 else "  no update lost")
    else:
        print("  the rejected worker's entry is not silently merged; workers --race re-reads and writes again")
