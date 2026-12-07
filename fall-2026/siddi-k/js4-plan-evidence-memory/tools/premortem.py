"""Trigger the premortem's predicted failure on purpose (PLAN.md §7; prediction committed in c0e8aaf9 before this ran).

Both workers' real notes from a run are written concurrently to a notes file in demo/ (never the real notes), after
both have read the same version (a barrier forces it). 20 trials with the NAIVE store (no version check, no lock:
a demonstration of the design the premortem warns about) and 20 with the agent's versioned store. Every outcome is
counted and saved to evidence/premortem/. Usage: python tools/premortem.py RUN_ID"""
from __future__ import annotations

import json
import shutil
import sys
import threading
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from js4 import notes, policy  # noqa: E402
from js4.store import Store  # noqa: E402

TRIALS = 20


def load_notes(run: str, name: str, worker: str) -> list[dict]:
    rows = [json.loads(x) for x in (policy.ROOT / "runs" / run / name).read_text(encoding="utf-8").splitlines() if x]
    out = []
    for r in rows:
        if r.get("verdict") is None:
            continue
        reason = r.get("justification") or "; ".join(r.get("reasons") or []) or f"score {r.get('score')}"
        out.append({"key": r["key"], "verdict": r["verdict"], "reason": str(reason)[:notes.MAX_REASON]})
    return out


def trial(store_cls, path: Path, a_notes, b_notes) -> dict:
    shutil.rmtree(path.parent, ignore_errors=True)
    path.parent.mkdir(parents=True)
    store = store_cls(path)
    barrier = threading.Barrier(2)
    res = {}

    def go(name, payload):
        res[name] = notes.append(store, name, "premortem", payload,
                                 after_read=lambda attempt: barrier.wait() if attempt == 1 else None)
    ts = [threading.Thread(target=go, args=("rules", a_notes)), threading.Thread(target=go, args=("claude", b_notes))]
    for t in ts:
        t.start()
    for t in ts:
        t.join()
    try:
        v, data = store.read()
    except ValueError:
        return {"outcome": "corrupt file (unreadable JSON)", "rules_notes": None, "claude_notes": None}
    got = {w: sum(1 for n in data.get("notes", []) if n["worker"] == w) for w in ("rules", "claude")}
    full = got["rules"] == len(a_notes) and got["claude"] == len(b_notes)
    rejected = sum(1 for r in res.values() for a in r["attempts"] if a["result"].startswith("rejected"))
    outcome = "both workers' notes kept" if full else (
        "lost update: one worker's notes missing" if 0 in got.values() else "partial loss")
    return {"outcome": outcome, "rules_notes": got["rules"], "claude_notes": got["claude"],
            "final_version": v, "stale_rejections": rejected}


def main() -> int:
    run = sys.argv[1]
    a = load_notes(run, "worker_a_rules.jsonl", "rules")
    b = load_notes(run, "worker_b_claude.jsonl", "claude")
    report = {"run": run, "rules_notes": len(a), "claude_notes": len(b), "trials_each": TRIALS,
              "prediction": "PLAN.md §7 (commit c0e8aaf9, before any trigger): lost update", "results": {}}
    for label, cls in (("naive (DEMONSTRATION: no version check, no lock)", notes.NaiveStore),
                       ("versioned (the agent's store)", Store)):
        outcomes = [trial(cls, policy.ROOT / "demo" / "premortem" / cls.__name__ / "notes.json", a, b)
                    for _ in range(TRIALS)]
        counts = {}
        for o in outcomes:
            counts[o["outcome"]] = counts.get(o["outcome"], 0) + 1
        report["results"][label] = {"counts": counts, "trials": outcomes}
        print(label, counts)
    policy.write_bytes("evidence/premortem/results.json",
                       (json.dumps(report, indent=1, ensure_ascii=False) + "\n").encode("utf-8"))
    print("wrote evidence/premortem/results.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
