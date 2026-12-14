"""Stale writes to the seen-postings memory, shown three ways. Nothing here
changes memory/: (2) and (3) work on a SCRATCH copy in out/stale-demo/.

    python3 -B demos/stale_memory.py

1. The gate refuses a replay of 2026-11-24 now that memory exists.
2. Past the gate: the day-1 observation applied to memory v2 is rejected
   because it is older than what memory already saw (right version, old data).
3. Compare-and-swap: two writers both read v2; the second write is rejected.
"""

import hashlib
import json
import pathlib
import shutil
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from agent import corpus, memory  # noqa: E402

OUT = ROOT / "out" / "stale-demo"


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()[:16]


def main():
    shutil.rmtree(OUT, ignore_errors=True)
    OUT.mkdir(parents=True)
    log = []
    real = ROOT / "memory/seen.json"
    before = sha(real)

    # 1. the gate
    r = subprocess.run([sys.executable, "-B", "-m", "agent.js4", "day",
                        "--replay", "runs/2026-11-24T220432Z-live",
                        "--seeded"], cwd=ROOT, capture_output=True,
                       text=True)
    log.append(f"1. replay via the CLI -> exit {r.returncode}: "
               f"{r.stdout.strip()}")

    # 2. past the gate: old observation, current version
    shutil.copy(real, OUT / "seen.json")
    store = memory.Store(OUT / "seen.json", OUT / "versions")
    cur = store.read()
    day1 = json.loads((ROOT / "memory/diffs/v0-to-v1.json").read_text())
    posts = corpus.load(ROOT / day1["run"])
    obs = {"run": day1["run"], "kind": "seeded",
           "observed_at": day1["observed_at"], "boards": {}}
    for p in posts:
        b = obs["boards"].setdefault(f"{p['ats']}/{p['board']}", {
            "status": "ok", "raw_sha256": None, "postings": []})
        b["postings"].append({"key": p["key"], "title": p["title"]})
    try:
        memory.apply_observation(cur, obs)
        log.append("2. UNEXPECTED: the old observation was accepted")
    except memory.StaleWrite as e:
        log.append(f"2. day-1 data (observed {day1['observed_at']}) applied "
                   f"to memory v{cur['version']} -> REJECTED: {e}")

    # 3. compare-and-swap between two writers on the scratch copy
    w1, w2 = store.read(), store.read()
    v = store.write(dict(w1, note="writer 1"), base_version=w1["version"])
    log.append(f"3. writer 1 read v{w1['version']}, wrote -> v{v}")
    try:
        store.write(dict(w2, note="writer 2"), base_version=w2["version"])
        log.append("3. UNEXPECTED: writer 2's stale write was accepted")
    except memory.StaleWrite as e:
        log.append(f"3. writer 2 read v{w2['version']} -> REJECTED: {e}")

    after = sha(real)
    log.append(f"memory/seen.json sha256 before {before}, after {after}: "
               + ("unchanged" if before == after else "CHANGED"))
    (OUT / "output.txt").write_text("\n".join(log) + "\n")
    print("\n".join(log))


if __name__ == "__main__":
    main()
