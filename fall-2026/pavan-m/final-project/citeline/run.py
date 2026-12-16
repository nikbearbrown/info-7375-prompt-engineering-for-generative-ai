"""Run the agent loop over a set of incidents.

  python -m citeline.run --split dev                     # Claude, 3 runs per incident
  python -m citeline.run --split heldout
  python -m citeline.run --split dev --model baseline    # keyword baseline, same checker
  python -m citeline.run --ids dev-02 --runs 1           # one incident
"""
import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from .baseline import keyword_answer
from .budget import Budget
from .data import load_incidents
from .loop import run_loop
from .model import call_claude, ModelError
from .policy import safe_write
from .prompt import build_prompt
from .report import score, render

ROOT = Path(__file__).resolve().parents[1]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", choices=["dev", "heldout"])
    ap.add_argument("--ids", nargs="*")
    ap.add_argument("--model", choices=["claude", "baseline"], default="claude")
    ap.add_argument("--runs", type=int, default=None)
    ap.add_argument("--max-calls", type=int, default=40)
    ap.add_argument("--max-minutes", type=float, default=15)
    a = ap.parse_args(argv)
    incidents = load_incidents(ROOT / "incidents", split=a.split, ids=a.ids)
    if not incidents:
        sys.exit("no incidents selected")
    runs = a.runs or (1 if a.model == "baseline" else 3)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    label = a.split or "ids"
    results = ROOT / "results" / f"{label}-{a.model}-{stamp}"
    results_root = ROOT / "results"

    if a.model == "baseline":
        canned = {build_prompt(i["log_text"]): json.dumps(keyword_answer(i["log_text"])) for i in incidents}
        model_fn = canned.__getitem__
    else:
        def model_fn(prompt):
            try:
                text, env = call_claude(prompt)
                safe_write(results / "envelopes.jsonl", json.dumps(env) + "\n", results_root, append=True)
                return text
            except ModelError as e:                      # a failed call counts as a broken answer
                safe_write(results / "envelopes.jsonl", json.dumps({"error": str(e)}) + "\n", results_root, append=True)
                return ""

    print(f"{len(incidents)} incident(s), {runs} run(s) each, model={a.model} -> {results.relative_to(ROOT)}")
    summary = run_loop(incidents, model_fn, Budget(a.max_calls, a.max_minutes * 60), results, runs_per_incident=runs)
    keys = {i["id"]: i["key"] for i in incidents}
    sc = score(summary, keys)
    safe_write(results / "score.json", json.dumps(sc, indent=2) + "\n", results_root)
    report = render(sc, f"{label} · {a.model} · {stamp}")
    safe_write(results / "report.md", report, results_root)
    print(report)


if __name__ == "__main__":
    main()
