"""PREMORTEM.md §2: trigger the predicted lost update on purpose, deterministically.

Both workers read the notes at the same version; a barrier waits until both have read; then AB writes, then GH writes.
Run twice: NAIVE writer (DEMONSTRATION ONLY: read-append-overwrite) and the REAL writer (js4.run.Worker._commit,
the same code the agent uses). Output: demo/premortem/ (fresh each time).

    python3 tools/premortem.py
"""
import json
import shutil
import sys
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from js4.run import Worker  # noqa: E402
from js4.vstore import VStore, naive_write  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "demo" / "premortem"
NOTES = {"AB": [{"worker": "AB", "posting_id": "openai-1", "kind": "new", "quoted_text": "Data Scientist"},
                {"worker": "AB", "posting_id": "notion-7", "kind": "gone", "quoted_text": "Analytics Engineer"}],
         "GH": [{"worker": "GH", "posting_id": "databricks-3", "kind": "new", "quoted_text": "AI Engineer"}]}


def naive():
    p = OUT / "naive" / "notes.json"
    p.parent.mkdir(parents=True)
    naive_write(p, {"notes": [{"worker": "seed", "posting_id": "x", "kind": "seed"}]})
    bar, go_gh, log = threading.Barrier(2), threading.Event(), []

    def w(name):
        doc = json.loads(p.read_text())
        log.append(f"{name} read notes with {len(doc['notes'])} note(s)")
        bar.wait()
        if name == "GH":
            go_gh.wait()
        doc["notes"] += NOTES[name]
        naive_write(p, doc)
        log.append(f"{name} wrote notes with {len(doc['notes'])} note(s), no error")
        if name == "AB":
            go_gh.set()
    ts = [threading.Thread(target=w, args=(n,)) for n in ("AB", "GH")]
    [t.start() for t in ts]
    [t.join() for t in ts]
    final = json.loads(p.read_text())["notes"]
    return {"writer": "naive (DEMONSTRATION ONLY)", "log": log, "final_workers": sorted({n["worker"] for n in final}),
            "final_count": len(final), "ab_notes_lost": not any(n["worker"] == "AB" for n in final)}


def real():
    store = VStore(OUT / "real" / "notes", "notes")
    store.init({"kind": "notes", "notes": [{"worker": "seed", "posting_id": "x", "kind": "seed"}]})
    bar, go_gh, log, outcome = threading.Barrier(2), threading.Event(), [], {}
    t0 = time.monotonic()

    def w(name):
        doc, v, _, _ = store.read_head()
        log.append(f"{name} read notes v{v}")
        ctx = {"run_dir": OUT / "real", "read_roots": [ROOT], "elapsed": lambda: round(time.monotonic() - t0, 3),
               "notes_snapshot": doc, "notes_v_read": v, "notes_store": store, "run_id": "premortem",
               "day_label": "premortem trigger", "mem_snapshot": {"boards": {}}}
        wk = Worker(name, [], ctx)
        bar.wait()
        if name == "GH":
            go_gh.wait()

        def build(base):
            d = json.loads(json.dumps(base))
            d["notes"] = d.get("notes", []) + NOTES[name]
            return d
        outcome[name] = wk._commit(store, v, build, "notes")
        log.extend(json.dumps(e) for e in wk.trace if "notes" in e["kind"])
        if name == "AB":
            go_gh.set()
    ts = [threading.Thread(target=w, args=(n,)) for n in ("AB", "GH")]
    [t.start() for t in ts]
    [t.join() for t in ts]
    final, v, _, _ = store.read_head()
    return {"writer": "real (PLAN.md §3a)", "log": log, "outcome": outcome, "final_version": v,
            "final_workers": sorted({n["worker"] for n in final["notes"]}), "final_count": len(final["notes"]),
            "ab_notes_lost": not any(n["worker"] == "AB" for n in final["notes"])}


if __name__ == "__main__":
    if OUT.exists():
        shutil.rmtree(OUT)
    res = {"ran_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "naive": naive(), "real": real()}
    (OUT / "result.json").write_text(json.dumps(res, indent=1))
    for k in ("naive", "real"):
        r = res[k]
        print(f"{r['writer']}: final notes from {r['final_workers']} ({r['final_count']}), AB lost: {r['ab_notes_lost']}")
        print("   " + "\n   ".join(r["log"]))
