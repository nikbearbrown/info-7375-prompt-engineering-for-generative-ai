"""Run the JS5 pre-screen over eval/EVAL_SET.json (APPROVAL.md section 7).

  python3 tools/run_eval.py [--out-dir evidence/js5]

Snapshot ids for G1 are the ids in the Dec 6 raw file (the proposal scope).
Each item's posting is read from its own source_raw. Prints a per-item table,
the skip rate (REFUSE + DEFER + ESCALATE) / evaluated, and every
disagreement with Rithika's expected outcome BY ID. Writes the same text to
<out-dir>/eval-run-<UTC>.txt.

The pre-screen does not run the filter, so items whose expected outcome
rests on a filter rule (fellow, manager, sales titles) can disagree. That is
reported, not hidden.
"""

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from js4 import postings  # noqa: E402
from js5.proposal import PASS, prescreen  # noqa: E402

SCOPE_RAW = "out/raw/20261206T213058Z-live_scaleai.json"
EVAL_SET = ROOT / "eval" / "EVAL_SET.json"
GATE_CFG = ROOT / "config" / "gate.json"
OUTCOMES = ("pass", "REFUSE", "DEFER", "ESCALATE")


def load_postings(rel, cache):
    if rel not in cache:
        cache[rel] = postings.by_id(
            postings.parse_raw((ROOT / rel).read_bytes()))
    return cache[rel]


def evaluate(eval_items, gate_cfg):
    cache = {}
    snapshot_ids = set(load_postings(SCOPE_RAW, cache))
    rows = []
    for item in eval_items:
        pid = int(item["id"])
        posting = load_postings(item["source_raw"], cache).get(pid)
        if posting is None:
            rows.append({"id": pid, "agent": "MISSING",
                         "expected": item["expected_outcome"],
                         "why": f"not in {item['source_raw']}",
                         "title": item.get("title", "")})
            continue
        result = prescreen(posting, snapshot_ids, gate_cfg)
        why = "; ".join(f"{k} {v['result']}"
                        for k, v in result["checks"].items()
                        if v["result"] != PASS)
        rows.append({"id": pid, "agent": result["result"],
                     "expected": item["expected_outcome"],
                     "why": why or "all checks pass",
                     "title": posting["title"]})
    return rows


def report(rows, now):
    lines = [f"JS5 eval run {now} | eval set {EVAL_SET.relative_to(ROOT)} | "
             f"G1 snapshot {SCOPE_RAW}", "",
             "id         | agent    | expected | agree | failed checks | "
             "title"]
    for row in rows:
        agree = "yes" if row["agent"] == row["expected"] else "NO"
        lines.append(f"{row['id']} | {row['agent']:<8} | "
                     f"{row['expected']:<8} | {agree:<5} | {row['why']} | "
                     f"{row['title']}")
    evaluated = [r for r in rows if r["agent"] in OUTCOMES]
    skipped = [r for r in evaluated if r["agent"] != PASS]
    counts = {o: sum(r["agent"] == o for r in evaluated) for o in OUTCOMES}
    rate = len(skipped) / len(evaluated) if evaluated else 0.0
    lines += ["", "counts: " + ", ".join(f"{k} {v}"
                                         for k, v in counts.items()),
              f"skip rate: {len(skipped)}/{len(evaluated)} = {rate:.1%} "
              "(target >= 50%)"]
    disagreements = [r for r in rows if r["agent"] != r["expected"]]
    lines += ["", f"disagreements: {len(disagreements)} of {len(rows)}"]
    for row in disagreements:
        lines.append(f"  {row['id']}: agent {row['agent']}, expected "
                     f"{row['expected']} ({row['why']}) {row['title']}")
    return "\n".join(lines) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(prog="tools/run_eval.py")
    parser.add_argument("--out-dir", default=str(ROOT / "evidence" / "js5"))
    args = parser.parse_args(argv)
    gate_cfg = json.loads(GATE_CFG.read_text("utf-8"))
    eval_items = json.loads(EVAL_SET.read_text("utf-8"))["items"]
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    text = report(evaluate(eval_items, gate_cfg), stamp)
    out = Path(args.out_dir) / f"eval-run-{stamp}.txt"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")
    print(text + f"wrote {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
