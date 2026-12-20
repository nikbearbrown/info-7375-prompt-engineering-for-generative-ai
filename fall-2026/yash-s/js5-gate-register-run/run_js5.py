#!/usr/bin/env python3
"""The supervised run (packet/plan.md, steps G4-G6). Nothing here runs unless I start it.

    python3 run_js5.py init-memory                          once: copy JS4's final memory (version 5), pins verified
    python3 run_js5.py preflight                            read-only: pause state, pins, memory consistency
    python3 run_js5.py live --run-id <id> --seed <YYYYMMDD> one LIVE run: both workers at once, then S12, then the proposal

`live` makes at most 14 allow-listed GET requests (JS4's budget, unchanged), writes runs/<id>/,
memory/ versions and checks/<id>/checks.json, and builds proposals/prop-<id>.json only if S12
passed. The run ID's folder must not exist: a run is never repeated into the same evidence.
Every step refuses while paused (fail-closed).
"""
import argparse
import datetime
import json
import shutil
import subprocess
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

import pause as PAUSE
import reuse

HERE = Path(__file__).resolve().parent
ET = ZoneInfo("America/New_York")
MEMORY_FILES = ("postings.json", "postings.lock", "notes.json", "notes.lock", "write-log.jsonl") + \
    tuple(f"{s}.v{k}.json" for s in ("postings", "notes") for k in range(1, 6))


def iso(dt):
    return dt.astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def init_memory(root=HERE):
    """Copy JS4's final memory into memory/, once. HISTORICAL baseline, verified against the pins."""
    PAUSE.require_not_paused(root)
    src, dest = reuse.JS4 / "memory", Path(root) / "memory"
    if dest.exists():
        raise FileExistsError(f"{dest} already exists: the baseline is copied only once")
    for name, want in reuse.PINNED_JS4_MEMORY.items():
        if reuse.sha256(src / name) != want:
            raise reuse.PinError(f"JS4 memory/{name} differs from commit {reuse.JS4_COMMIT}")
    dest.mkdir()
    for name in MEMORY_FILES:
        shutil.copy2(src / name, dest / name)
    mods = reuse.js4()
    for store in mods["shared_memory"].stores(dest):
        store.check()
    record = {"label": "HISTORICAL baseline: JS4's final memory (version 5, after JS4 Day 2 on 2026-12-06)",
              "source": f"js4-plan-evidence-memory/memory/ at commit {reuse.JS4_COMMIT}",
              "copied_at": iso(datetime.datetime.now(datetime.timezone.utc)),
              "files": {n: reuse.sha256(dest / n) for n in MEMORY_FILES}}
    (Path(root) / "checks").mkdir(exist_ok=True)
    with open(Path(root) / "checks" / "memory-import.json", "x", encoding="utf-8") as f:
        f.write(json.dumps(record, indent=1) + "\n")
    return record


def preflight(root=HERE):
    """G4: not paused, pins match, memory consistent. Returns a record; raises on any problem."""
    PAUSE.require_not_paused(root)
    problems = reuse.verify()
    if problems:
        raise reuse.PinError("; ".join(problems))
    mods = reuse.js4()
    versions = {}
    for store in mods["shared_memory"].stores(Path(root) / "memory"):
        doc, h = store.check()
        versions[store.name] = {"version": doc["version"], "sha256": h}
    return {"pause": "running", "pins": "all match", "memory": versions}


def live(run_id, seed, root=HERE):
    pre = preflight(root)                                   # the pause check comes first (fail-closed)
    if Path(root).resolve() != HERE:                        # never start live workers on any other folder
        raise RuntimeError(f"a live run uses only this project's runs/ and memory/ ({HERE}), not {root}")
    run_dir = Path(root) / "runs" / run_id
    if run_dir.exists():
        raise FileExistsError(f"{run_dir} exists: every run has its own ID and evidence")
    run_dir.mkdir(parents=True)
    start = datetime.datetime.now(datetime.timezone.utc)
    rec = {"label": "LIVE", "run_id": run_id, "seed": seed, "boards": ["anthropic", "openai"],
           "observed_at": iso(start), "observation_date": start.astimezone(ET).strftime("%Y-%m-%d"),
           "observed_at_et": start.astimezone(ET).strftime("%Y-%m-%d %H:%M:%S %Z"), "preflight": pre,
           "js4_commit": reuse.JS4_COMMIT}
    with open(run_dir / "run-start.json", "x", encoding="utf-8") as f:
        f.write(json.dumps(rec, indent=1) + "\n")
    procs = [subprocess.Popen([sys.executable, str(HERE / "js5_worker.py"), "--worker", w, "--run-id", run_id, "--seed", str(seed)])
             for w in rec["boards"]]
    codes = [p.wait() for p in procs]
    s12 = subprocess.call([sys.executable, str(reuse.JS4 / "s12_checks.py"), "--run-id", run_id, "--runs-dir", str(Path(root) / "runs"),
                           "--memory-dir", str(Path(root) / "memory"), "--checks-dir", str(Path(root) / "checks")])
    end = {"ended_at": iso(datetime.datetime.now(datetime.timezone.utc)), "worker_exit_codes": dict(zip(rec["boards"], codes)),
           "s12_exit_code": s12}
    with open(run_dir / "run-end.json", "x", encoding="utf-8") as f:
        f.write(json.dumps(end, indent=1) + "\n")
    if codes != [0, 0] or s12 != 0:
        return end, None
    import proposal
    return end, proposal.build(run_id, root)


def main(argv=None):
    ap = argparse.ArgumentParser(description="The supervised run.")
    ap.add_argument("action", choices=["init-memory", "preflight", "live"])
    ap.add_argument("--run-id")
    ap.add_argument("--seed", type=int)
    a = ap.parse_args(argv)
    try:
        if a.action == "init-memory":
            print(json.dumps(init_memory(), indent=1))
        elif a.action == "preflight":
            print(json.dumps(preflight(), indent=1))
        else:
            if not a.run_id or not a.seed:
                ap.error("live needs --run-id and --seed")
            end, built = live(a.run_id, a.seed)
            print(json.dumps(end, indent=1))
            if built is None:
                print("NO PROPOSAL: a worker or S12 failed (packet/plan.md, stop conditions)")
                return 1
            out, fp, counts = built
            print(f"proposal: {out.relative_to(HERE)}\nfingerprint: {fp}\nconfirm prefix: {fp[:12]}\ncounts: {json.dumps(counts)}")
    except (PAUSE.Paused, reuse.PinError, FileExistsError, RuntimeError) as e:
        print(f"REFUSED: {e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
