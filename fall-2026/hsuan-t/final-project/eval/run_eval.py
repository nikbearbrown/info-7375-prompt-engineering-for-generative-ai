"""Runs the agent's decide path on one side of the split and writes a run folder (F9, D12, R29).

Why: the evaluation must use the same code a daily run uses (prefilter -> real `claude -p`
extraction -> quote check -> decide), plus the rule-only baseline (D11), and keep every raw Claude
reply with its time, so each number in EVAL_REPORT.md can be traced and recomputed
(eval/recompute.py reads only what this writes and the label files).

Budget (GATE §3, D20): 40 Claude calls and 600 s of Claude time per run. Postings past the budget
are written as `queued`; `--resume <run dir>` runs only those, with a fresh budget, and says so.

Run:  python3 eval/run_eval.py --side dev
      python3 eval/run_eval.py --side held_out          (once, after the final code is committed)
      python3 eval/run_eval.py --resume runs/eval-dev-<stamp>
"""

import argparse
import json
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from agent.baseline import extract_by_rules           # noqa: E402
from agent.budget import Budget                       # noqa: E402
from agent.claude import cli                          # noqa: E402
from agent.claude.cli import ClaudeCallError          # noqa: E402
from agent.decide import decide, prefilter            # noqa: E402
from agent.extract import system_prompt, user_message, parse_reply  # noqa: E402
from agent.extraction import ExtractionError          # noqa: E402
from agent.quote_check import bad_quotes              # noqa: E402
from eval.data import labels, postings, side_keys     # noqa: E402


def _inputs():
    profile = json.loads((ROOT / "personas" / "aarav-patel.profile.json").read_text())
    resume = json.loads((ROOT / "personas" / "aarav-patel.resume.json").read_text())
    aliases = json.loads((ROOT / "data" / "skill_aliases.json").read_text())
    return profile, [k for s in resume["skills"] for k in s["keywords"]], aliases


def _v(v) -> dict:
    return {"label": v.label, "step": v.step, "missing": list(v.missing), "reason": v.reason}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def evaluate(keys, run_dir: Path, previous: dict | None = None) -> None:
    profile, skills, aliases = _inputs()
    ps, labs = postings(keys), labels()
    budget, ask = Budget(), None
    replies = (run_dir / "claude_replies.jsonl").open("a")
    rows = dict(previous or {})
    for k in keys:
        if k in rows and rows[k]["agent"]["label"] != "queued":
            continue
        p = ps[k]
        row = {"key": k, "title": p.title, "location": p.location, "isaac": labs[k]}
        base = decide(p, extract_by_rules(p), profile, skills, aliases)
        row["baseline"] = _v(base)
        first = prefilter(p, profile)
        if first:
            row["agent"], row["claude_called"], row["bad_quotes"] = _v(first), False, []
        elif budget.stops_claude():
            row["agent"] = {"label": "queued", "step": None, "missing": [], "reason": budget.stops_claude()}
            row["claude_called"], row["bad_quotes"] = False, []
        else:
            ask = ask or cli.make_ask(timeout_s=min(300.0, budget.claude_seconds_left()))
            budget.start_claude()            # counts the call; its return value is a timeout, not a time
            t0 = time.monotonic()
            when = _now()
            try:
                reply = ask(system_prompt(), user_message(p))
                rec = {"key": k, "when_utc": when, "reply_text": reply.text, "stop_reason": reply.stop_reason, "meta": reply.meta}
                try:
                    if reply.stop_reason not in (None, "end_turn", "stop_sequence"):
                        raise ExtractionError(f"reply stopped early: {reply.stop_reason}", reply.text)
                    e = parse_reply(reply.text)
                    row["bad_quotes"] = bad_quotes(e, p.content)
                    row["extraction"] = e
                    row["agent"] = _v(decide(p, e, profile, skills, aliases))
                except ExtractionError as err:
                    row["bad_quotes"], row["agent"] = [], {"label": "needs_isaac", "step": None, "missing": [],
                                                           "reason": f"extraction error: {err}"}
            except ClaudeCallError as err:
                rec = {"key": k, "when_utc": when, "error": str(err)}
                row["bad_quotes"], row["agent"] = [], {"label": "needs_isaac", "step": None, "missing": [],
                                                       "reason": f"claude call failed: {err}"}
            budget.end_claude(time.monotonic() - t0)
            replies.write(json.dumps(rec, ensure_ascii=False) + "\n")
            replies.flush()
            row["claude_called"] = True
        rows[k] = row
        print(f"{k}: isaac={row['isaac']['label']} agent={row['agent']['label']}/{row['agent']['step']} "
              f"baseline={row['baseline']['label']}", flush=True)
    with (run_dir / "decisions.jsonl").open("w") as f:
        for k in keys:
            f.write(json.dumps(rows[k], ensure_ascii=False) + "\n")
    meta_path = run_dir / "run.json"
    meta = json.loads(meta_path.read_text()) if meta_path.exists() else {}
    meta.setdefault("parts", []).append({"finished_utc": _now(), "budget": budget.snapshot()})
    meta_path.write_text(json.dumps(meta, indent=1) + "\n")
    out = subprocess.run([sys.executable, str(ROOT / "eval" / "recompute.py"), str(run_dir)],
                         capture_output=True, text=True)
    print(out.stdout, out.stderr)


def main() -> None:
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--side", choices=["dev", "held_out"])
    g.add_argument("--resume")
    a = ap.parse_args()
    if a.resume:
        run_dir = ROOT / a.resume
        meta = json.loads((run_dir / "run.json").read_text())
        previous = {json.loads(l)["key"]: json.loads(l) for l in (run_dir / "decisions.jsonl").open()}
        evaluate(side_keys(meta["side"]), run_dir, previous)
        return
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H%M%SZ")
    run_dir = ROOT / "runs" / f"eval-{a.side}-{stamp}"
    run_dir.mkdir(parents=True)
    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, cwd=ROOT).stdout.strip()
    dirty = subprocess.run(["git", "status", "--porcelain", "--", "agent", "prompts", "data", "personas", "eval"],
                           capture_output=True, text=True, cwd=ROOT).stdout.strip()
    (run_dir / "run.json").write_text(json.dumps({"side": a.side, "started_utc": _now(), "code_commit": commit,
                                                  "uncommitted_code_changes": bool(dirty), "claude_line": "cli",
                                                  "model": cli.MODEL if hasattr(cli, "MODEL") else None}, indent=1) + "\n")
    evaluate(side_keys(a.side), run_dir)


if __name__ == "__main__":
    main()
