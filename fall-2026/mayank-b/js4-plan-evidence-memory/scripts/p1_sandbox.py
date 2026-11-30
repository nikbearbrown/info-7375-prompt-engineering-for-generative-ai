#!/usr/bin/env python3
"""Premortem P1, triggered on purpose in a SANDBOX copy, with and without the version check.

What it does, both times on the day-1 REPLAY data (JS3's saved 2026-11-25 responses, no network, no Claude):
  1. makes a throwaway project root (config copied, fresh state v0) in --sandbox;
  2. runs W-GH and W-AS at the same time; W-AS HOLDS its write until W-GH has written (the forced interleaving);
  3. variant "wrong-version": Store(check_version=False), i.e. last writer wins (the planted wrong version);
     variant "design": the real store (expected-version check).
Writes the outcome, the memory version files and the rejection log of each variant to runs/<id>-P1-SANDBOX/.
The shared state/ of the real agent is never touched.
"""
import json
import shutil
import sys
import threading
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "src"))
from js4 import memory, notes, policy  # noqa: E402
from js4.store import Store  # noqa: E402
from js4.watcher import Watcher  # noqa: E402


def make(sandbox: Path, name: str) -> Path:
    base = sandbox / name
    root = base / "js4"
    if base.exists():
        shutil.rmtree(base)
    (root / "config").mkdir(parents=True)
    for f in ("boards.json", "budgets.json", "filter.json", "claim-rules.json", "plan.json"):
        shutil.copy(HERE / "config" / f, root / "config" / f)
    (base / "js3-filter-tool-score").symlink_to(HERE.parent / "js3-filter-tool-score")   # so the replay path resolves
    Store(root, "memory").init(memory.empty())
    Store(root, "notes").init(notes.empty())
    return root


def run(root: Path, run_id: str, check_version: bool) -> dict:
    r = lambda p: json.loads((root / p).read_text())
    b = r("config/boards.json")
    cfg = {"boards": b, "budgets": r("config/budgets.json"), "filter": r("config/filter.json"),
           "claim_rules": r("config/claim-rules.json"), "seeds": b["seeds"], "replay": b["replay"], "claims_sample": b["claims_sample"]}
    ws = [Watcher(root, run_id, n, cfg, mode="replay", call_claude=None, hold_writes=(n == "W-AS"),
                  check_version=check_version, replay_dir=b["replay"]["dir"]) for n in ("W-GH", "W-AS")]
    out = {}
    ts = [threading.Thread(target=lambda w=w: out.__setitem__(w.name, w.run())) for w in ws]
    for t in ts:
        t.start()
    for t in ts:
        t.join(300)
    final = json.loads((root / "state/memory.json").read_text())
    rej = (root / "state/rejections.jsonl").read_text().splitlines() if (root / "state/rejections.jsonl").exists() else []
    return {"check_version": check_version, "final_version": final["version"], "final_written_by": final["written_by"],
            "boards_in_memory": sorted(final["boards"]), "postings_in_memory": memory.stats(final),
            "writes": {w: out[w]["memory_write"]["attempts"] for w in out}, "rejections": [json.loads(x) for x in rej]}


def main():
    sandbox = Path(sys.argv[sys.argv.index("--sandbox") + 1])
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H-%M-%SZ")
    dest = f"runs/{stamp}-P1-SANDBOX"
    result = {"label": "SANDBOX, triggered on purpose: day-1 REPLAY data, no network, no Claude; the agent's real state/ untouched",
              "prediction": "PLAN.md §7 P1 (approved 2026-11-30 05:20 ET, before this run)"}
    for name, cv in (("wrong-version-last-writer-wins", False), ("design-expected-version", True)):
        root = make(sandbox, name)
        res = run(root, f"{stamp}-p1-{name}", cv)
        result[name] = res
        for f in sorted((root / "state/versions").glob("memory.v*.json")):
            d = json.loads(f.read_text())
            policy.write_text(HERE, f"{dest}/{name}/{f.name}.summary.json", json.dumps(
                {"version": d["version"], "parent_version": d["parent_version"], "written_by": d["written_by"],
                 "boards": sorted(d["boards"]), "postings": memory.stats(d)}, indent=1), run_id=dest.split("/", 1)[1])
    policy.write_text(HERE, f"{dest}/result.json", json.dumps(result, indent=1), run_id=dest.split("/", 1)[1])
    print(json.dumps({k: (v if not isinstance(v, dict) else {kk: v[kk] for kk in ("final_version", "boards_in_memory", "writes")}) for k, v in result.items()}, indent=1))


if __name__ == "__main__":
    main()
