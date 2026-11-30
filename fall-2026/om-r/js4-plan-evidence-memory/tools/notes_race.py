"""PREMORTEM.md trigger: two REAL OS processes (js4.notes worker A and B)
write the same postings' conclusions into one notes file at the same moment.

For each configuration, N trials. Each trial:
  - fresh scratch root (evidence/ state/ logs/), empty notes file
  - start worker A and worker B as separate `python3 -m js4.notes worker`
    processes on the same run (run 1's relevant postings)
  - both block on a file barrier; when both are ready, the barrier opens
  - afterwards: exit codes, the final notes file, the store's event log

Configurations:
  naive/start       NoLockStore, no re-apply; released before reading
  naive/after_read  NoLockStore, no re-apply; both have READ, then released to write
  real/start        VersionedStore (flock CAS) + re-apply once
  real/after_read   same, both have read before release

Outcome per trial:
  both_present   every shared posting has both A and B
  silent_loss    some posting lost a slot AND both processes exited 0 and no
                 rejection was logged  <- the predicted failure
  loud_loss      some posting lost a slot, but a rejection was reported
  other          anything else (recorded in full)

    python3 tools/notes_race.py --trials 15
Writes logs/notes_race/summary.json and one record per trial.
"""
import argparse
import json
import subprocess
import sys
import tempfile
import time
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RUN = ROOT / "logs" / "run_20261130T091131Z.json"
CONFIGS = [("naive", "start"), ("naive", "after_read"), ("real", "start"), ("real", "after_read")]


def trial(store, sync, n, scratch):
    root = Path(tempfile.mkdtemp(prefix=f"race_{store}_{sync}_{n}_", dir=scratch))
    for d in ("evidence", "state", "logs", "barrier"):
        (root / d).mkdir()
    procs = {}
    for who in ("A", "B"):
        procs[who] = subprocess.Popen(
            [sys.executable, "-B", "-m", "js4.notes", "worker", "--who", who, "--run", str(RUN), "--root", str(root),
             "--store", store, "--sync", sync, "--barrier", str(root / "barrier")],
            cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    end = time.monotonic() + 60
    while not all((root / "barrier" / f"ready_{w}").exists() for w in "AB"):
        if time.monotonic() > end or any(p.poll() is not None for p in procs.values()):
            break
        time.sleep(0.001)
    (root / "barrier" / "go").touch()
    out = {}
    for who, p in procs.items():
        so, se = p.communicate(timeout=60)
        out[who] = {"exit": p.returncode, "stdout": so.strip(), "stderr": se.strip()[-600:]}
    nf = root / "state" / "notes.json"
    final = json.loads(nf.read_text()) if nf.exists() else None
    ev = root / "logs" / "store_events.jsonl"
    events = [json.loads(l) for l in ev.read_text().splitlines()] if ev.exists() else []
    notes = (final or {}).get("notes", {})
    expected = None
    for who in "AB":
        try:
            expected = expected or json.loads(out[who]["stdout"]).get("entries")
        except ValueError:
            pass
    complete = sum(1 for v in notes.values() if set(v) == {"A", "B"})
    missing = {k: sorted({"A", "B"} - set(v)) for k, v in notes.items() if set(v) != {"A", "B"}}
    rejections = [e for e in events if e["event"] == "stale_write_rejected"]
    clean_exits = all(o["exit"] == 0 for o in out.values())
    lost = bool(missing) or (expected is not None and len(notes) < expected)
    if not lost and clean_exits:
        outcome = "both_present"
    elif lost and clean_exits and not rejections:
        outcome = "silent_loss"
    elif lost and rejections:
        outcome = "loud_loss"
    else:
        outcome = "other"
    return {"config": f"{store}/{sync}", "trial": n, "outcome": outcome, "final_version": (final or {}).get("version"),
            "final_written_by": (final or {}).get("written_by"), "postings_in_file": len(notes),
            "postings_with_both_slots": complete, "missing_slots": missing, "rejections_logged": len(rejections),
            "events": events, "workers": out}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--trials", type=int, default=15)
    a = ap.parse_args()
    sys.path.insert(0, str(ROOT))
    from js4.permissions import WritePolicy
    pol = WritePolicy(ROOT)
    scratch = Path(tempfile.mkdtemp(prefix="js4_notes_race_"))
    records = []
    for store, sync in CONFIGS:
        for n in range(1, a.trials + 1):
            r = trial(store, sync, n, scratch)
            records.append(r)
            pol.write_bytes(ROOT / "logs" / "notes_race" / f"{store}_{sync}_trial{n:02d}.json",
                            (json.dumps(r, indent=1) + "\n").encode())
            print(f"{r['config']:<17} trial {n:>2}: {r['outcome']:<13} version {r['final_version']}  "
                  f"both-slots {r['postings_with_both_slots']}/{r['postings_in_file']}  "
                  f"rejections {r['rejections_logged']}  exits A={r['workers']['A']['exit']} B={r['workers']['B']['exit']}"
                  f"  written_by {r['final_written_by']}", flush=True)
    summary = {}
    for store, sync in CONFIGS:
        c = f"{store}/{sync}"
        summary[c] = dict(Counter(r["outcome"] for r in records if r["config"] == c))
    print()
    print("SUMMARY (outcome counts per configuration):")
    for c, s in summary.items():
        print(f"  {c:<17} {s}")
    pol.write_bytes(ROOT / "logs" / "notes_race" / "summary.json",
                    (json.dumps({"trials_per_config": a.trials, "run": str(RUN.relative_to(ROOT)),
                                 "scratch_root": str(scratch), "summary": summary}, indent=1) + "\n").encode())


if __name__ == "__main__":
    main()
