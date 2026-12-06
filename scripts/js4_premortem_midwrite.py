"""JS4 premortem: a worker killed mid-write (PLAN.md section 15). SEEDED, under out/seeded/premortem-midwrite/.

The prediction was committed in PLAN.md section 15 (commit aef1fa4) before this script existed.

The trigger: W-L writes to a seeded copy of the memory. Inside this test process only, os.replace is wrapped so that W-L pauses after
the new version is fully written to the temporary file and before the rename. The parent kills W-L (SIGKILL) at that moment. The
agent's code (jsagent/memory.py) is not changed. Then:
  - W-G tries to write (expected: stale lock, no write)
  - the lock is cleared with --clear-lock on this command line (run by Claude)
  - W-G writes again
Each of the seven predictions is recorded as right or wrong, along with the "design is wrong" conditions.

    /usr/bin/python3 -B scripts/js4_premortem_midwrite.py --from memory/versions/v0002.json.gz --clear-lock
"""
import argparse
import gzip
import hashlib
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

OUT = ROOT / "out" / "seeded" / "premortem-midwrite"
PROVIDER = {"W-G": "greenhouse", "W-L": "lever"}


def change_for(worker):
    def change(doc):
        for b in doc["boards"].values():
            if b["provider"] == PROVIDER[worker]:
                b["days"]["premortem-midwrite"] = {"outcome": "observed", "count": 0, "fetched_at": None,
                                                   "from": {"seeded": "mid-write trigger"}, "by": worker}
    return change


def child_paused(directory):
    """W-L: pause between the complete temporary file and the rename, and wait to be killed."""
    real_replace = os.replace

    def paused_replace(src, dst):
        if str(dst).endswith("notes.json"):
            (Path(directory) / "paused_before_rename").write_text(str(src))
            time.sleep(600)
        return real_replace(src, dst)
    memory.os.replace = paused_replace
    memory.update(memory.Store(directory), "W-L", change_for("W-L"), note="SEEDED mid-write premortem")


def child_writer(directory):
    try:
        v = memory.update(memory.Store(directory, lock_wait_s=5), "W-G", change_for("W-G"), note="SEEDED mid-write premortem")
        print(json.dumps({"worker": "W-G", "result": "written", "version": v}))
    except memory.StaleLock as e:
        print(json.dumps({"worker": "W-G", "result": "stale_lock", "holder": e.holder}))
        sys.exit(3)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def present(doc):
    by = {"W-G": False, "W-L": False}
    for b in doc["boards"].values():
        p = b["days"].get("premortem-midwrite")
        if p:
            by[p["by"]] = True
    return by


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--from", dest="src")
    ap.add_argument("--clear-lock", action="store_true")
    ap.add_argument("--child-paused")
    ap.add_argument("--child-writer")
    a = ap.parse_args()
    if a.child_paused:
        return child_paused(a.child_paused)
    if a.child_writer:
        return child_writer(a.child_writer)
    if OUT.exists():
        sys.exit(f"refused: {OUT} exists")
    d = OUT / "memory"
    # seed: a trimmed copy of the Day-1 version, written as version 1
    data = json.loads(gzip.decompress(Path(a.src).read_bytes()))["doc"]
    trimmed, per = {"schema": data["schema"], "boards": data["boards"], "postings": {}}, {}
    for k, e in data["postings"].items():
        if per.get(e["board"], 0) < 3:
            trimmed["postings"][k], per[e["board"]] = e, per.get(e["board"], 0) + 1
    memory.Store(d).write(0, "seed", trimmed, note=f"SEEDED: trimmed copy of {a.src}")
    before_sha, before_version = sha(d / "notes.json"), memory.Store(d).read()[0]

    # W-L: killed between the temporary file and the rename
    p = subprocess.Popen([sys.executable, "-B", __file__, "--child-paused", str(d)])
    t0 = time.monotonic()
    while not (d / "paused_before_rename").exists() and time.monotonic() - t0 < 20:
        time.sleep(0.01)
    paused = (d / "paused_before_rename").exists()
    os.kill(p.pid, signal.SIGKILL)
    p.wait()
    after_kill = {"notes_sha_unchanged": sha(d / "notes.json") == before_sha}
    try:
        v, _ = memory.Store(d).read()
        after_kill.update(notes_readable=True, notes_version=v)
    except Exception as e:   # broken JSON would land here
        after_kill.update(notes_readable=False, notes_error=str(e))
    tmps = sorted(x.name for x in d.iterdir() if x.name.startswith(".tmp-"))
    tmp_versions = []
    for t in tmps:
        try:
            tmp_versions.append(json.loads((d / t).read_text())["version"])
        except Exception:
            tmp_versions.append("incomplete")
    lock = json.loads((d / ".lock").read_text()) if (d / ".lock").exists() else None
    log_after_kill = [json.loads(l) for l in (d / "writes.jsonl").read_text().splitlines()]

    # W-G: the next writer, before and after the approved clear
    first = subprocess.run([sys.executable, "-B", __file__, "--child-writer", str(d)], capture_output=True, text=True, timeout=60)
    sha_after_refusal = sha(d / "notes.json")
    second = None
    if a.clear_lock:
        memory.Store(d).clear_lock(approved_by="Ethan (--clear-lock on the mid-write premortem command line, run by Claude)")
        second = subprocess.run([sys.executable, "-B", __file__, "--child-writer", str(d)], capture_output=True, text=True, timeout=60)
    final_v, final_doc = memory.Store(d).read()
    versions = sorted(x.name for x in (d / "versions").iterdir())
    log = [json.loads(l) for l in (d / "writes.jsonl").read_text().splitlines()]
    nums = [int(x[1:5]) for x in versions]
    kept = present(final_doc)

    predictions = {
        "1 notes.json is still the last good version (N), complete and readable":
            after_kill.get("notes_readable") is True and after_kill.get("notes_version") == before_version and after_kill["notes_sha_unchanged"],
        "2 a complete temporary file holding version N+1 is left behind": tmp_versions == [before_version + 1],
        "3 the lock is still held by the dead worker": bool(lock) and lock.get("pid") == p.pid,
        "4 the killed write leaves no trace in writes.jsonl": all(e.get("worker") == "seed" for e in log_after_kill),
        "5 the next worker reports a stale lock naming the dead worker, and writes nothing":
            '"stale_lock"' in first.stdout and str(p.pid) in first.stdout and sha_after_refusal == before_sha,
        "6 after --clear-lock, the next write is accepted as version N+1, no gap or duplicate in versions/":
            second is not None and second.returncode == 0 and final_v == before_version + 1 and nums == list(range(1, final_v + 1)),
        "7 the dead worker's change is missing, and nothing claims it was saved":
            kept["W-L"] is False and not any(e.get("worker") == "W-L" and e["outcome"] == "accepted" for e in log),
    }
    design_wrong = {
        "notes.json broken, half-written, or holding the dead worker's version":
            not (after_kill.get("notes_readable") and after_kill["notes_sha_unchanged"]),
        "the lock broken without --clear-lock, or written straight through": '"written"' in first.stdout,
        "a gap or a duplicate in the version numbers": nums != list(range(1, final_v + 1)),
    }
    result = {"SEEDED": True, "prediction": "PLAN.md section 15, committed in aef1fa4 before this script existed",
              "paused_before_rename": paused, "killed_pid": p.pid, "before": {"version": before_version, "sha256": before_sha},
              "after_kill": after_kill, "temporary_files": dict(zip(tmps, tmp_versions)), "lock_after_kill": lock,
              "writes_after_kill": log_after_kill, "next_writer_first": first.stdout.strip(),
              "next_writer_after_clear": second.stdout.strip() if second else None, "final_version": final_v,
              "versions": versions, "writes": log, "changes_present": kept,
              "predictions_right": predictions, "design_wrong_conditions_seen": design_wrong}
    (OUT / "result.json").write_text(json.dumps(result, indent=1) + "\n")
    print(json.dumps({"predictions_right": predictions, "design_wrong_conditions_seen": design_wrong}, indent=1))
    sys.exit(0 if paused else 1)


if __name__ == "__main__":
    main()
