"""Trigger the failure predicted in PREMORTEM.md (a lost update), on purpose.

    python3 src/trigger_lost_update.py --name trigger-20261128

Works on a COPY of memory/state.json in runs/<name>/memory/, never on the real memory.
Two processes (GH, LA) each run the same update S7 runs (memory.update), but a barrier makes both
read the same version before either writes. Then the CONTROL: the same race with a deliberately
broken writer that skips the version check (labeled DELIBERATE DEFECT). Writes runs/<name>/result.json.
"""
import argparse
import json
import multiprocessing as mp
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import memory  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def marker(worker):
    board = {"GH": "airbnb", "LA": "spotify"}[worker]

    def change(data):
        data = json.loads(json.dumps(data))
        data["boards"][board]["trigger_marker"] = f"written by {worker}"
        return data
    return change


def guarded(path, worker, barrier, q):
    first = {"yes": True}
    change = marker(worker)

    def raced_change(data):
        if first.pop("yes", False):
            barrier.wait()          # both hold the same version; neither has written yet
        return change(data)
    try:
        q.put((worker, "final version", memory.update(path, raced_change, worker, "trigger", note="premortem trigger")))
    except memory.StaleWrite as e:
        q.put((worker, "stopped", str(e)))


def broken(path, worker, barrier, q):
    """DELIBERATE DEFECT: read, wait, then overwrite without any version check."""
    with open(path, encoding="utf-8") as f:
        doc = json.load(f)
    barrier.wait()
    doc["data"] = marker(worker)(doc["data"])
    doc["version"] += 1
    tmp = f"{path}.tmp-{os.getpid()}"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(doc, f)
    os.replace(tmp, path)
    q.put((worker, "wrote without a check", doc["version"]))


def race(target, path):
    barrier, q = mp.Barrier(2), mp.Queue()
    ps = [mp.Process(target=target, args=(path, w, barrier, q)) for w in ("GH", "LA")]
    for p in ps:
        p.start()
    for p in ps:
        p.join()
    events = sorted(q.get() for _ in ps)
    final = memory.read(path)
    markers = {b: final["data"]["boards"][b].get("trigger_marker") for b in ("airbnb", "spotify")}
    log = []
    if os.path.exists(path + ".log.jsonl"):
        with open(path + ".log.jsonl", encoding="utf-8") as f:
            log = [json.loads(x) for x in f]
    return {"events": events, "final_version": final["version"], "markers_in_final_memory": markers,
            "both_workers_kept": all(markers.values()), "write_log": log}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", required=True)
    a = ap.parse_args()
    d = os.path.join(ROOT, "runs", a.name)
    if os.path.exists(d):
        raise SystemExit(f"{d} exists")
    out = {}
    for label, target in (("with_revision_rule", guarded), ("CONTROL_deliberate_defect_no_version_check", broken)):
        md = os.path.join(d, label, "memory")
        os.makedirs(md)
        shutil.copy(os.path.join(ROOT, "memory", "state.json"), os.path.join(md, "state.json"))
        out[label] = {"start_version": memory.read(os.path.join(md, "state.json"))["version"],
                      **race(target, os.path.join(md, "state.json"))}
        for f in os.listdir(md):                          # keep the log and result, not 3 MB copies
            if f.endswith(".json") and f != "state.json":
                os.remove(os.path.join(md, f))
        os.remove(os.path.join(md, "state.json"))
    with open(os.path.join(d, "result.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1)
    for k, v in out.items():
        print(k, json.dumps({x: v[x] for x in ("start_version", "events", "final_version",
                                                "markers_in_final_memory", "both_workers_kept")}))
        for e in v["write_log"]:
            print("   ", e["writer"], e["result"], "read", e["read_version"], "->", e.get("new_version", e.get("file_version")))


if __name__ == "__main__":
    main()
