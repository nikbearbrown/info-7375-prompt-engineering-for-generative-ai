"""PREMORTEM trigger: two writer processes start from the same notes version.

    python scripts/race_demo.py --mode naive   # CONSTRUCTED writer, no lock/no version check
    python scripts/race_demo.py --mode real    # append_notes_with_retry (lock + version check)

Works on a copy, never on out/notes.md: out/race/<mode>/notes.md is a copy of out/notes.md
if that exists, otherwise a CONSTRUCTED seed file at version 5. Both workers read the same
version, wait at a barrier, then write after a delay (W1 0.5 s, W2 1.0 s).
"""

import argparse
import json
import multiprocessing
import shutil
import sys
import time

from _evidence import ROOT, save_evidence

from agent.notes import append_notes_with_retry, naive_append_CONSTRUCTED, read_notes, _render
from agent.policy import check_write, make_dir

DELAYS = {"W1": 0.5, "W2": 1.0}


def worker(mode, name, path, read_version, delay, barrier, queue):
    entry = {"worker": name, "run": f"race-demo-{mode}", "finding": f"CONSTRUCTED race entry from {name}"}
    barrier.wait()  # both processes are past start-up and hold the same read_version
    t = time.monotonic()
    try:
        if mode == "naive":
            v = naive_append_CONSTRUCTED(path, entry, read_version, delay)
            queue.put({"worker": name, "ok": True, "wrote_version": v, "attempts": 1})
        else:
            time.sleep(delay)  # the stale window: still believes read_version
            v, attempts = append_notes_with_retry(path, entry, read_version, str(ROOT))
            queue.put({"worker": name, "ok": True, "wrote_version": v, "attempts": attempts})
    except Exception as e:
        queue.put({"worker": name, "ok": False, "error": f"{type(e).__name__}: {e}"})
    queue.put({"worker": name, "t_done": round(time.monotonic() - t, 3)})


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--mode", required=True, choices=["naive", "real"])
    args = ap.parse_args(argv)

    folder = make_dir(ROOT / "out" / "race" / args.mode, ROOT)
    path = check_write(folder / "notes.md", ROOT)
    real_notes = ROOT / "out" / "notes.md"
    if real_notes.exists():
        shutil.copyfile(real_notes, path)
        seed = "copy of out/notes.md"
    else:
        seed_entries = [{"worker": "SEED", "run": "race-demo-seed", "finding": f"CONSTRUCTED seed {i}"}
                        for i in range(1, 6)]
        path.write_text(_render(5, seed_entries), encoding="utf-8")
        seed = "CONSTRUCTED seed at version 5 (out/notes.md did not exist)"
    start_version, start_entries = read_notes(path)

    ctx = multiprocessing.get_context("spawn")
    barrier, queue = ctx.Barrier(2), ctx.Queue()
    procs = [ctx.Process(target=worker, args=(args.mode, n, str(path), start_version, d, barrier, queue))
             for n, d in DELAYS.items()]
    for p in procs:
        p.start()
    for p in procs:
        p.join(timeout=30)
    results = {}
    while not queue.empty():
        msg = queue.get()
        results.setdefault(msg["worker"], {}).update(msg)

    final_version, entries = read_notes(path)
    race_entries = [e["worker"] for e in entries if e.get("run") == f"race-demo-{args.mode}"]
    lost = [w for w in DELAYS if w not in race_entries]
    out = {
        "mode": args.mode,
        "CONSTRUCTED_writer": args.mode == "naive",
        "notes_file": str(path.relative_to(ROOT.resolve())),
        "seed": seed,
        "start_version": start_version, "start_entries": len(start_entries),
        "both_read_version": start_version,
        "workers": results,
        "final_version": final_version, "final_entries": len(entries),
        "survived": race_entries, "lost": lost,
        "verdict": ("LOST UPDATE: " + ", ".join(lost)) if lost else "both entries kept",
    }
    p1 = save_evidence(f"race_{args.mode}.json", out)
    p2 = save_evidence(f"race_{args.mode}_notes.md", path.read_text(encoding="utf-8"))
    print(json.dumps(out, indent=2))
    print(f"saved: {p1}, {p2}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
