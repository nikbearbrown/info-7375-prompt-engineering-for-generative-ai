"""Recomputes every evaluation number from a run folder's decisions.jsonl and Isaac's label files.

Why separate from run_eval.py: the check must not share code with what it checks (the independent
check idea of R34). It imports nothing from agent/ and re-reads the labels from the CSV files, so a
bug in the agent or in run_eval.py cannot also bend the numbers.

D12 lines (D24: 60 labels, held-out 30): recall of Isaac's apply >= 0.90; precision of the agent's
apply >= 0.70; made-up quotes == 0; the agent beats the rule-only baseline (more agreement with
Isaac). needs_isaac and queued postings are not counted as apply; they are reported on their own.

Run: python3 eval/recompute.py runs/eval-<side>-<stamp>   (writes metrics.json there, prints it)
"""

import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def isaac_labels() -> dict:
    out = {}
    for batch, name in (("b1", "labels.csv"), ("b2", "labels_b2.csv")):
        with open(ROOT / "labels" / name, newline="") as f:
            for r in csv.DictReader(f):
                out[f"{batch}:{r['board']}:{r['posting_id']}"] = r["label"].strip().lower()
    return out


def score(rows, who, truth) -> dict:
    tp = sum(1 for r in rows if truth[r["key"]] == "apply" and r[who]["label"] == "apply")
    fn = sum(1 for r in rows if truth[r["key"]] == "apply" and r[who]["label"] != "apply")
    fp = sum(1 for r in rows if truth[r["key"]] == "skip" and r[who]["label"] == "apply")
    tn = sum(1 for r in rows if truth[r["key"]] == "skip" and r[who]["label"] == "skip")
    other = sum(1 for r in rows if r[who]["label"] not in ("apply", "skip"))
    return {"apply_apply": tp, "apply_missed": fn, "skip_but_apply": fp, "skip_skip": tn,
            "needs_isaac_or_queued": other,
            "recall": round(tp / (tp + fn), 3) if tp + fn else None,
            "precision": round(tp / (tp + fp), 3) if tp + fp else None,
            "agreement": round(sum(1 for r in rows if r[who]["label"] == truth[r["key"]]) / len(rows), 3)}


def main() -> None:
    run = Path(sys.argv[1])
    rows = [json.loads(l) for l in (run / "decisions.jsonl").open()]
    truth = isaac_labels()
    agent, base = score(rows, "agent", truth), score(rows, "baseline", truth)
    made_up = sum(len(r.get("bad_quotes") or []) for r in rows)
    lines = {
        "recall_of_isaac_apply_ge_0.90": agent["recall"] is not None and agent["recall"] >= 0.90,
        "precision_of_agent_apply_ge_0.70": agent["precision"] is not None and agent["precision"] >= 0.70,
        "made_up_quotes_eq_0": made_up == 0,
        "agent_beats_baseline": agent["agreement"] > base["agreement"],
    }
    m = {"run": run.name, "postings": len(rows), "isaac_apply": sum(truth[r["key"]] == "apply" for r in rows),
         "claude_calls": sum(1 for r in rows if r.get("claude_called")), "made_up_quotes": made_up,
         "agent": agent, "baseline": base, "d12_lines": lines,
         "needs_isaac": [r["key"] for r in rows if r["agent"]["label"] == "needs_isaac"],
         "queued": [r["key"] for r in rows if r["agent"]["label"] == "queued"]}
    (run / "metrics.json").write_text(json.dumps(m, indent=1) + "\n")
    print(json.dumps(m, indent=1))


if __name__ == "__main__":
    main()
