"""Runs the SEEDED failure cases through the real agent path and records which ones fooled it (F9).

Why: the 60 labelled postings only show what one day of three boards happened to contain. These
hand-written traps aim at known weak spots (title vs real job, sponsorship in other words,
preferred vs required, concepts without tools, depth). Each case goes through the same steps as
eval/run_eval.py: prefilter -> real `claude -p` -> quote check -> decide. The output folder name
starts with SEEDED so nobody mistakes it for real postings.

Run:  python3 eval/failure_cases/run_cases.py
"""

import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from agent.budget import Budget                       # noqa: E402
from agent.claude import cli                          # noqa: E402
from agent.claude.cli import ClaudeCallError          # noqa: E402
from agent.common.posting import Posting              # noqa: E402
from agent.decide import decide, prefilter            # noqa: E402
from agent.extract import system_prompt, user_message, parse_reply  # noqa: E402
from agent.extraction import ExtractionError          # noqa: E402
from agent.quote_check import bad_quotes              # noqa: E402
from eval.run_eval import _inputs, _now, _v           # noqa: E402  same persona loading as the eval


def _outcome(case: dict, agent: dict) -> str:
    # "open" cases have no decided answer (ISSUES 3.1), so they cannot fool or pass the agent.
    if case["expected"] == "open":
        return "open"
    same = agent["label"] == case["expected"]
    return "held" if same else "FOOLED"


def main() -> None:
    cases = json.loads((Path(__file__).parent / "cases.json").read_text())["cases"]
    profile, skills, aliases = _inputs()
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H%M%SZ")
    out = ROOT / "runs" / f"SEEDED-failure-cases-{stamp}"
    out.mkdir(parents=True)
    budget, ask = Budget(), None
    replies = (out / "claude_replies.jsonl").open("w")
    results = (out / "results.jsonl").open("w")
    for c in cases:
        p = Posting(id=c["id"], title=c["title"], location=c["location"], content=c["content"])
        row = {"id": c["id"], "trap": c["trap"], "expected": c["expected"], "expected_step": c["expected_step"]}
        first = prefilter(p, profile)
        if first:
            row["agent"], row["claude_called"], row["bad_quotes"] = _v(first), False, []
        else:
            ask = ask or cli.make_ask(timeout_s=min(300.0, budget.claude_seconds_left()))
            budget.start_claude()            # counts the call; its return value is a timeout, not a time
            t0, when = time.monotonic(), _now()
            try:
                reply = ask(system_prompt(), user_message(p))
                replies.write(json.dumps({"id": c["id"], "when_utc": when, "reply_text": reply.text,
                                          "stop_reason": reply.stop_reason, "meta": reply.meta}) + "\n")
                try:
                    e = parse_reply(reply.text)
                    row["extraction"], row["bad_quotes"] = e, bad_quotes(e, p.content)
                    row["agent"] = _v(decide(p, e, profile, skills, aliases))
                except ExtractionError as err:
                    row["bad_quotes"] = []
                    row["agent"] = {"label": "needs_isaac", "step": None, "missing": [], "reason": str(err)}
            except ClaudeCallError as err:
                replies.write(json.dumps({"id": c["id"], "when_utc": when, "error": str(err)}) + "\n")
                row["bad_quotes"] = []
                row["agent"] = {"label": "needs_isaac", "step": None, "missing": [], "reason": str(err)}
            budget.end_claude(time.monotonic() - t0)
            row["claude_called"] = True
        row["outcome"] = _outcome(c, row["agent"])
        results.write(json.dumps(row, ensure_ascii=False) + "\n")
        print(f"{row['outcome']:6} {c['id']}: expected {c['expected']}/{c['expected_step']} "
              f"agent {row['agent']['label']}/{row['agent']['step']} - {row['agent']['reason']}", flush=True)
    (out / "run.json").write_text(json.dumps({"seeded": True, "finished_utc": _now(),
                                              "budget": budget.snapshot()}, indent=1) + "\n")


if __name__ == "__main__":
    main()
