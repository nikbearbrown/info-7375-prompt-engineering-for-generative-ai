"""Run the agent loop over a set of incidents.

  python -m citeline.run --split dev                     # Claude, 3 runs per incident
  python -m citeline.run --split heldout
  python -m citeline.run --split dev --model baseline    # keyword baseline, same checker
  python -m citeline.run --ids dev-02 --runs 1           # one incident
  python -m citeline.run --split dev --version v2        # v2: log not in the prompt, read-only MCP tools (CONTRACT_V2)
  python -m citeline.run --ids ho-06 ho-07 --label heldout2 --version v2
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
from .model_v2 import bind_claude_v2
from .policy import safe_write
from .prompt import build_prompt
from . import prompt_v2
from .report import score, render

ROOT = Path(__file__).resolve().parents[1]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", choices=["dev", "heldout"])
    ap.add_argument("--ids", nargs="*")
    ap.add_argument("--model", choices=["claude", "baseline"], default="claude")
    ap.add_argument("--runs", type=int, default=None)
    ap.add_argument("--max-calls", type=int, default=40)
    ap.add_argument("--max-minutes", type=float, default=None, help="default 15 (v1) or 30 (v2, decision 17)")
    ap.add_argument("--version", choices=["v1", "v2"], default="v1")
    ap.add_argument("--label", default=None, help="results folder label; default: the split, or 'ids'")
    a = ap.parse_args(argv)
    if a.version == "v2" and a.model == "baseline":
        sys.exit("the baseline has no v2; run it without --version")
    v2 = a.version == "v2"
    max_minutes = a.max_minutes if a.max_minutes is not None else (30 if v2 else 15)
    incidents = load_incidents(ROOT / "incidents", split=a.split, ids=a.ids)
    if not incidents:
        sys.exit("no incidents selected")
    runs = a.runs or (1 if a.model == "baseline" else 3)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    label = a.label or a.split or "ids"
    results = ROOT / "results" / f"{label}-{a.model}{'-v2' if v2 else ''}-{stamp}"
    results_root = ROOT / "results"

    failures = []                                       # model calls that failed (not bad answers: failed calls)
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
                failures.append(str(e))
                print(f"model call failed: {str(e)[:200]}", file=sys.stderr)
                return ""

    hooks = {}
    if v2:
        bind_raw = bind_claude_v2(results, ROOT / "incidents", results_root)

        def bind_model(inc):
            model = bind_raw(inc)

            def safe(prompt):
                try:
                    return model(prompt)
                except ModelError as e:                  # a failed call counts as a broken answer, nothing seen
                    safe_write(results / "envelopes.jsonl", json.dumps({"incident": inc["id"], "error": str(e)}) + "\n",
                               results_root, append=True)
                    failures.append(str(e))
                    print(f"model call failed: {str(e)[:200]}", file=sys.stderr)
                    return "", set()
            return safe

        hooks = {"prompt_fn": lambda inc: prompt_v2.build_prompt_v2(), "bind_model": bind_model,
                 "prompt_meta": {"version": prompt_v2.PROMPT_VERSION, "sha256": prompt_v2.prompt_sha256()}}

    print(f"{len(incidents)} incident(s), {runs} run(s) each, model={a.model} {a.version} -> {results.relative_to(ROOT)}")
    summary = run_loop(incidents, model_fn, Budget(a.max_calls, max_minutes * 60), results, runs_per_incident=runs, **hooks)
    keys = {i["id"]: i["key"] for i in incidents}
    sc = score(summary, keys)
    safe_write(results / "score.json", json.dumps(sc, indent=2) + "\n", results_root)
    report = render(sc, f"{label} · {a.model} {a.version} · {stamp}")
    if v2:
        report += v2_lines(summary, results)
    safe_write(results / "report.md", report, results_root)
    print(report)
    if failures:                                        # found by the stranger run: say why, don't hide it
        print(f"\nWARNING: {len(failures)} of {summary['calls']} model call(s) FAILED, so their runs show as "
              f"CONTRACT BROKEN. This is not a bad answer. First error: {failures[0][:300]}", file=sys.stderr)
        print('Check that the claude CLI works and is logged in:  claude -p "say ok"', file=sys.stderr)
        if len(failures) >= summary["calls"]:
            sys.exit(1)


def v2_lines(summary: dict, results: Path) -> str:
    """Extra v2 rows: the seen check, and how Claude used the tools (from the saved envelopes)."""
    runs = [r for rs in summary["incidents"].values() for r in rs if r.get("check") and "seen" in r["check"]]
    seen_ok = sum(1 for r in runs if r["check"]["seen"])
    envs = []
    p = results / "envelopes.jsonl"
    if p.exists():
        envs = [json.loads(l) for l in p.read_text().splitlines() if l.strip()]
    turns = [e["num_turns"] for e in envs if isinstance(e.get("num_turns"), int)]
    capped = sum(1 for e in envs if e.get("subtype") == "error_max_turns")
    errors = sum(1 for e in envs if "error" in e)
    out = ["", "## v2 only", "",
           f"- seen check (every cited line was returned by a tool): {seen_ok}/{len(runs)} answered runs",
           f"- model calls: {len(envs)} · turns per call: " + (f"min {min(turns)}, median {sorted(turns)[len(turns) // 2]}, max {max(turns)}" if turns else "n/a"),
           f"- calls that hit --max-turns: {capped} · failed calls: {errors}", ""]
    return "\n".join(out)


if __name__ == "__main__":
    main()
