#!/usr/bin/env python3
"""Run the gate's per-posting screen over the seeded evaluation set.

Usage (from the repository root): python fall-2026/hsuan-t/js5-gate-register-run/run_eval.py

Reads eval/postings.jsonl, calls gate.screen.screen_posting on each posting and writes
runs/eval-<UTC stamp>/decisions.jsonl (first line: a SEEDED meta record, then one record per
posting with id, decision and the function that made it) and run.log next to it.
The expected/reason columns are never shown to the screen; they only go into the record.
"""

import importlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
EVAL_SET = HERE / "eval" / "postings.jsonl"
FUNCTION = "gate.screen.screen_posting"
HIDDEN = ("expected", "reason")


def load(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def main() -> int:
    sys.path.insert(0, str(HERE))
    screen_posting = importlib.import_module("gate.screen").screen_posting
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H%M%SZ")
    out = HERE / "runs" / f"eval-{stamp}"
    out.mkdir(parents=True, exist_ok=False)
    rows = load(EVAL_SET)
    lines = [json.dumps({"meta": "SEEDED", "source": "eval/postings.jsonl", "function": FUNCTION, "stamp": stamp})]
    log = [f"{stamp} run_eval: {len(rows)} seeded postings from {EVAL_SET.name}"]
    for row in rows:
        decision, why = screen_posting({k: v for k, v in row.items() if k not in HIDDEN})
        lines.append(json.dumps({"id": row["id"], "decision": decision, "function": FUNCTION, "why": why,
                                 "expected": row["expected"], "reason": row["reason"]}, ensure_ascii=False))
        log.append(f"{row['id']}: {decision} ({why}); expected {row['expected']}")
    skips = sum(1 for line in lines[1:] if json.loads(line)["decision"] == "skip")
    log.append(f"skip rate: {skips}/{len(rows)} = {skips / len(rows):.2f}")
    (out / "decisions.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (out / "run.log").write_text("\n".join(log) + "\n", encoding="utf-8")
    print(f"wrote {out / 'decisions.jsonl'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
