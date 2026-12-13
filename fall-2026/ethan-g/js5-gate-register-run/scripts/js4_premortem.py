"""JS4 premortem trigger (PLAN.md section 7). SEEDED: runs on a trimmed copy of the Day-1 memory version, under out/seeded/premortem/.

Prediction (written in PLAN.md before this ran): a lost update. Both workers read version N; without a revision rule the second
whole-file write silently erases the first worker's boards.

The trigger is deterministic: a barrier makes both worker processes read version N before either writes.
  rule_on     the revision rule on: one write must be rejected as stale, and both workers' changes must survive
  rule_off    the rule off (allowed only on a seeded copy): the same timing, to show what is lost
  stale_lock  a worker is killed while it holds the lock: the other must report a stale lock, not hang and not break it;
              only --clear-lock (given on this command line) clears it

    /usr/bin/python3 -B scripts/js4_premortem.py --from memory/versions/v0002.json.gz [--clear-lock]
"""
import argparse
import gzip
import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from jsagent import memory  # noqa: E402

OUT = ROOT / "out" / "seeded" / "premortem"
PROVIDER = {"W-G": "greenhouse", "W-L": "lever"}


def change_for(worker):
    def change(doc):
        for name, b in doc["boards"].items():
            if b["provider"] == PROVIDER[worker]:
                b["days"]["premortem"] = {"outcome": "observed", "count": 0, "fetched_at": None,
                                          "from": {"seeded": "premortem trigger"}, "by": worker}
    return change


def child(args):
    store = memory.Store(args.dir, lock_wait_s=10, revision_rule=(args.rule == "on"))
    d = Path(args.dir)
    first = {"done": False}

    def barrier():
        if first["done"]:
            return
        first["done"] = True
        (d / f"ready_{args.worker}").write_text("read")
        other = "W-L" if args.worker == "W-G" else "W-G"
        t0 = time.monotonic()
        while not (d / f"ready_{other}").exists():
            if time.monotonic() - t0 > 20:
                raise SystemExit("barrier timeout")
            time.sleep(0.01)
        if args.worker == "W-L":
            time.sleep(0.3)   # W-G writes first, so the outcome is the same every run
    try:
        v = memory.update(store, args.worker, change_for(args.worker), before_write=barrier, note="SEEDED premortem")
        print(json.dumps({"worker": args.worker, "result": "written", "version": v}))
    except memory.StaleLock as e:
        print(json.dumps({"worker": args.worker, "result": "stale_lock", "holder": e.holder}))
        sys.exit(3)


def hold_lock(args):
    store = memory.Store(args.dir)
    store._acquire("W-L (killed while holding the lock)")
    time.sleep(600)


def seed(directory, src):
    data = json.loads(gzip.decompress(Path(src).read_bytes()))["doc"]
    trimmed = {"schema": data["schema"], "boards": data["boards"], "postings": {}}
    per_board = {}
    for k, e in data["postings"].items():
        if per_board.get(e["board"], 0) < 3:
            trimmed["postings"][k] = e
            per_board[e["board"]] = per_board.get(e["board"], 0) + 1
    store = memory.Store(directory, revision_rule=True)
    store.write(0, "seed", trimmed, note=f"SEEDED: trimmed copy of {src}")
    return store


def present(doc):
    by = {"W-G": False, "W-L": False}
    for b in doc["boards"].values():
        p = b["days"].get("premortem")
        if p:
            by[p["by"]] = True
    return by


def two_writers(case, src):
    d = OUT / case / "memory"
    seed(d, src)
    procs = [subprocess.Popen([sys.executable, "-B", __file__, "--child", "--dir", str(d), "--worker", w,
                               "--rule", "on" if case == "rule_on" else "off"], stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              text=True) for w in ("W-G", "W-L")]
    outs = [p.communicate() for p in procs]
    store = memory.Store(d, revision_rule=(case == "rule_on"))
    v, doc = store.read()
    writes = [json.loads(l) for l in (d / "writes.jsonl").read_text().splitlines()]
    kept = present(doc)
    return {"case": case, "final_version": v, "children": [o.strip() for o, _ in outs], "child_errors": [e.strip()[-300:] for _, e in outs],
            "writes": [{k: w.get(k) for k in ("worker", "outcome", "base", "current", "new")} for w in writes],
            "changes_present": kept, "lost": [w for w, ok in kept.items() if not ok],
            "rejections": sum(1 for w in writes if w["outcome"] == "rejected_stale")}


def stale_lock(src, clear):
    d = OUT / "stale_lock" / "memory"
    seed(d, src)
    holder = subprocess.Popen([sys.executable, "-B", __file__, "--hold-lock", "--dir", str(d)])
    t0 = time.monotonic()
    while not (d / ".lock").exists() and time.monotonic() - t0 < 10:
        time.sleep(0.01)
    os.kill(holder.pid, signal.SIGKILL)
    holder.wait()
    (d / "ready_W-L").write_text("no second writer in this case")   # release W-G's barrier: only the lock is under test
    first = subprocess.run([sys.executable, "-B", __file__, "--child", "--dir", str(d), "--worker", "W-G", "--rule", "on"],
                           capture_output=True, text=True, timeout=60)
    res = {"case": "stale_lock", "killed_holder_pid": holder.pid, "first_attempt": first.stdout.strip(),
           "first_exit": first.returncode, "lock_still_there": (d / ".lock").exists()}
    if clear:
        memory.Store(d).clear_lock(approved_by="Ethan (--clear-lock on the premortem command line, run by Claude)")
        second = subprocess.run([sys.executable, "-B", __file__, "--child", "--dir", str(d), "--worker", "W-G", "--rule", "on"],
                                capture_output=True, text=True, timeout=60)
        res.update(after_clear=second.stdout.strip(), after_clear_exit=second.returncode)
    res["writes"] = [json.loads(l) for l in (d / "writes.jsonl").read_text().splitlines()]
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--from", dest="src")
    ap.add_argument("--clear-lock", action="store_true")
    ap.add_argument("--child", action="store_true")
    ap.add_argument("--hold-lock", action="store_true")
    ap.add_argument("--dir")
    ap.add_argument("--worker")
    ap.add_argument("--rule")
    a = ap.parse_args()
    if a.child:
        return child(a)
    if a.hold_lock:
        return hold_lock(a)
    if OUT.exists():
        sys.exit(f"refused: {OUT} exists")
    OUT.mkdir(parents=True)
    result = {"SEEDED": True, "prediction": "lost update (PLAN.md section 7, written before this ran)", "from": a.src,
              "rule_on": two_writers("rule_on", a.src), "rule_off": two_writers("rule_off", a.src),
              "stale_lock": stale_lock(a.src, a.clear_lock)}
    on, off, sl = result["rule_on"], result["rule_off"], result["stale_lock"]
    result["verdict"] = {
        "rule_on: one stale write rejected and nothing lost": on["rejections"] >= 1 and not on["lost"],
        "rule_off: an update was silently lost": bool(off["lost"]) and off["rejections"] == 0,
        "stale lock reported, not broken": '"stale_lock"' in sl["first_attempt"] and sl["lock_still_there"],
        "write succeeds only after the approved clear": (not a.clear_lock) or sl.get("after_clear_exit") == 0}
    (OUT / "result.json").write_text(json.dumps(result, indent=1) + "\n")
    print(json.dumps(result["verdict"], indent=1))
    print("lost with the rule off:", off["lost"])
    sys.exit(0 if all(result["verdict"].values()) else 1)


if __name__ == "__main__":
    main()
