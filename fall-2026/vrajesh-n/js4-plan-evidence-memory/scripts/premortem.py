"""Trigger the failure PLAN.md section 8 predicted: two workers lose each other's notes.

    python scripts/premortem.py results/premortem-triggered.txt

The prediction was committed in PLAN.md before any worker ran (commit d8862c4, 2026-11-29). This script triggers it on purpose:
  (a) a naive writer (read the file, append, write it all back), with a barrier so both workers read before either writes;
  (b) the real compare-and-swap writer (earlybird/store.py) under the same barrier.
In (a) the two writes are serialized by the script: the first attempt wrote at the very same instant and left a torn, unparseable
file, which is a second way a naive writer fails and is not what was predicted. Real worker code runs on the first 60 postings of each saved 2026-12-05 board listing. Temporary folder only; the real notes file is not touched.
"""
import json
import sys
import tempfile
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from earlybird import boards as boardmod, gate, workers  # noqa: E402
from earlybird.resume import load_resume  # noqa: E402
from earlybird.store import Store  # noqa: E402

SCHEMA = "earlybird-notes/1"
OUT = []


def say(s=""):
    OUT.append(s)
    print(s)


def worker_outputs():
    resume = load_resume(ROOT / "data/resume/rohan-desai.example.json")
    new = []
    for f in sorted((ROOT / "data/raw/2026-12-05").glob("*.json")):
        platform, name = f.stem.split("_", 1)
        new += [(f"{platform}:{name}", p) for p in boardmod.parse(platform, f.read_bytes())[:60]]
    return {"A": workers.worker_a(new, resume, "premortem")["entries"], "B": workers.worker_b(new, resume, "premortem")["entries"]}


def naive(tmp, outs):
    path = tmp / "naive-notes.json"
    path.write_text(json.dumps({"entries": []}), encoding="utf-8")
    barrier = threading.Barrier(2, timeout=10)
    one_at_a_time = threading.Lock()   # first try wrote at the same instant and tore the file (invalid JSON): a different failure

    def worker(name):
        data = json.loads(path.read_text(encoding="utf-8"))     # both read the same version
        barrier.wait()
        data["entries"] += outs[name]
        with one_at_a_time:
            path.write_text(json.dumps(data), encoding="utf-8")     # the second write silently replaces the first

    ts = [threading.Thread(target=worker, args=(n,)) for n in "AB"]
    [t.start() for t in ts]
    [t.join() for t in ts]
    return json.loads(path.read_text(encoding="utf-8"))["entries"]


def cas(tmp, outs):
    path = tmp / "cas-notes.json"
    barrier = threading.Barrier(2, timeout=10)
    log, results = [], {}

    def worker(name):
        store = Store(path, SCHEMA, {"entries": []})
        waited = []

        def hold():                      # first attempt only: wait until the other worker has also read and computed
            if not waited:
                waited.append(1)
                barrier.wait()
        store.before_write = hold
        r = workers.write_notes(store, outs[name], retries=gate.CAS_RETRIES)
        results[name] = r
        log.append(f"worker {name}: attempts={r['attempts']} stored at version {r['version']}")

    ts = [threading.Thread(target=worker, args=(n,)) for n in "AB"]
    [t.start() for t in ts]
    [t.join() for t in ts]
    return json.loads(path.read_text(encoding="utf-8")), sorted(log), results


def by_worker(entries):
    return {w: sum(1 for e in entries if e["worker"] == w) for w in "AB"}


def main(out):
    outs = worker_outputs()
    want = {w: len(v) for w, v in outs.items()}
    say("Premortem triggered on purpose. Real worker code, the first 60 postings of each saved 2026-12-05 board listing, temporary folder.")
    say(f"Each worker computed: A {want['A']} entries, B {want['B']} entries (both wrote nothing yet).")
    say("")
    with tempfile.TemporaryDirectory() as t:
        tmp = Path(t)
        say("(a) NAIVE writer: both read version k, both append, both write the whole file back.")
        say("    (The script serializes the two writes. A first try wrote at the same instant and tore the file into invalid JSON, a second naive-writer failure.)")
        n = naive(tmp, outs)
        got = by_worker(n)
        say(f"    entries in the file: A {got['A']}, B {got['B']} (should be {want['A']} and {want['B']})")
        lost = got != want
        say(f"    {'LOST UPDATE: one worker notes are gone and nothing said so.' if lost else 'no loss this time (the prediction did NOT come true)'}")
        say("")
        say("(b) COMPARE-AND-SWAP writer (earlybird/store.py), same barrier.")
        doc, log, results = cas(tmp, outs)
        for line in log:
            say("    " + line)
        got2 = by_worker(doc["entries"])
        say(f"    entries in the file: A {got2['A']}, B {got2['B']} (should be {want['A']} and {want['B']}), file version {doc['version']}")
        retried = sum(1 for r in results.values() if r["attempts"] > 1)
        ids = [e["id"] for e in doc["entries"]]
        say(f"    stale writes rejected and retried: {retried}; duplicate ids: {len(ids) - len(set(ids))}")
        kept = got2 == want and retried == 1 and len(ids) == len(set(ids))
    say("")
    say(f"Result: naive writer lost notes: {lost}. Compare-and-swap kept both workers' notes after one rejection and one retry: {kept}.")
    Path(out).write_text("\n".join(OUT) + "\n", encoding="utf-8")
    return 0 if lost and kept else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1]))
