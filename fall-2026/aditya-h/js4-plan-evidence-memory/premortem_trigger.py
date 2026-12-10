"""Trigger the PREMORTEM's predicted failure on purpose (PREMORTEM.md, committed before any code).
Works on COPIES of a real memory snapshot, never the live memory. Two threads = worker A and worker B;
a barrier forces both to read version N before either writes.

  round 1: the unsafe naive write   -> predicted: one worker's update is silently lost
  round 2: my compare-and-swap commit -> predicted: the second write is rejected as stale, then merged

Usage: python3 premortem_trigger.py memory/state.json runs/premortem
"""
import json
import pathlib
import shutil
import sys
import threading

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import memory  # noqa: E402

src, out = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
base = memory.load(src)
pick = lambda board: next(k for k in sorted(base["postings"]) if k.startswith(board + ":"))
ka, kb = pick("greenhouse/stripe"), pick("ashby/openai")
changes = {
    "A": {"boards": ["greenhouse/stripe"], "postings": {ka: {**base["postings"][ka], "status": "gone",
          "last_checked_run": "premortem-A"}}, "notes": [memory.note("A", "premortem", ka, "A marked gone")]},
    "B": {"boards": ["ashby/openai"], "postings": {kb: {**base["postings"][kb], "status": "gone",
          "last_checked_run": "premortem-B"}}, "notes": [memory.note("B", "premortem", kb, "B marked gone")]},
}
results = {"base_version": base["version"], "keys": {"A": ka, "B": kb}}

for label, write in (("naive", "naive"), ("cas", "cas")):
    path = out / f"state-{label}.json"
    shutil.copy(src, path)
    snap = memory.load(path)
    gate = threading.Barrier(2)
    order, events = [], []
    lock = threading.Lock()

    def go(w):
        mine = memory.load(path) if label == "cas" else snap   # both READ version N here
        gate.wait()                                             # ...and only then write
        if w == "B":
            threading.Event().wait(0.05)                        # B writes second, on purpose
        if write == "naive":
            memory.write_naive(path, memory.apply(mine, changes[w]))
            r = {"worker": w, "outcome": "written (no check)"}
        else:
            r = {"worker": w, **memory.commit(path, mine, changes[w])}
        with lock:
            events.append(r)

    ts = [threading.Thread(target=go, args=(w,)) for w in "AB"]
    [t.start() for t in ts]
    [t.join() for t in ts]
    final = memory.load(path)
    results[label] = {
        "events": sorted(events, key=lambda e: e["worker"]),
        "final_version": final["version"],
        "A_change_present": final["postings"][ka]["last_checked_run"] == "premortem-A",
        "B_change_present": final["postings"][kb]["last_checked_run"] == "premortem-B",
        "notes_workers": [n["worker"] for n in final["notes"] if n["run"] == "premortem"],
    }
    path.unlink()  # the copies are scratch; the result JSON is the evidence

(out / "premortem-result.json").write_text(json.dumps(results, indent=1))
for label in ("naive", "cas"):
    r = results[label]
    print(f"{label}: final v{r['final_version']}, A's change kept={r['A_change_present']}, "
          f"B's change kept={r['B_change_present']}, notes from {r['notes_workers']}")
    for e in r["events"]:
        print("   ", e)
