"""One writer in a premortem race (PLAN.md section 10), run as its own operating-system process.

  python3 tests/js4_race_worker.py init <runs>
  python3 tests/js4_race_worker.py race <runs> <barrier-dir> <n> <real|wv1> <watcher> <board> <posting-key> <title>

It reads the newest notes version, waits at a file barrier until all n writers have read, then writes
through the store's commit (P8, then P8b after a stale write). It prints one JSON line. A writer
that waits more than 30 seconds stops with exit 3 ("defer"), so a missing partner cannot hang it."""
import json
import os
import pathlib
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

from js4 import store  # noqa: E402
from tests import js4_wrong_versions  # noqa: E402
from tests.test_js4_store import posting_changes  # noqa: E402

BARRIER_TIMEOUT = 30


def main(argv):
    if argv[0] == "init":
        runs = pathlib.Path(argv[1])
        store.Store(runs / "memory", runs_root=runs).init(run="race-init")
        return 0
    _, runs, barrier, n, impl, watcher, board, key, title = argv
    runs, barrier, n = pathlib.Path(runs), pathlib.Path(barrier), int(n)
    cls = js4_wrong_versions.LastWriterWins if impl == "wv1" else store.Store
    s = cls(runs / "memory", runs_root=runs)
    base, _, sha = s.newest()
    # The process id keeps two copies of one watcher (T3) from naming their barrier files alike: macOS's
    # monotonic clock ticks coarsely, and two equal names left one file and a 30 s wait (fixed 2026-12-06).
    me = f"{watcher}-{os.getpid()}-{time.monotonic_ns()}"
    (barrier / f"ready-{me}").write_text(str(base))
    start = time.monotonic()
    while len(list(barrier.glob("ready-*"))) < n:
        if time.monotonic() - start > BARRIER_TIMEOUT:
            print(json.dumps({"watcher": watcher, "read_version": base, "result": "defer: barrier timed out"}))
            return 3
        time.sleep(0.005)
    out = s.commit(base, sha, posting_changes(key, title, sid=f"src-{me}", watcher=watcher), watcher, {board},
                   f"race-{me}", "LIVE")
    print(json.dumps({"watcher": watcher, "read_version": base, "result": out["result"],
                      "version": out.get("version"), "value": title}))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
