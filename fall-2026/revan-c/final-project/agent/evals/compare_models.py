"""Ask the same questions to several models and compare cost and simple quality checks.

Paid: each run calls the Claude API. Run only with owner approval.
    cd agent && uv run python -m evals.compare_models claude-haiku-5-5 claude-sonnet-5-5
"""

from __future__ import annotations

import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

import anthropic

from reminx_agent import config
from reminx_agent.loop import Agent, Answer
from reminx_agent.tools import ReminxClient

from .grading import unmatched_numbers


@dataclass
class Case:
    id: str
    question: str
    check: Callable[[Answer], list[str]]  # returns failed checks


def _called(ans: Answer, name: str, **want: str) -> bool:
    return any(c.name == name and not c.is_error and all(str(c.args.get(k, "")).upper() == v.upper()
                                                          for k, v in want.items()) for c in ans.tool_calls)


def _check_mx(a: Answer) -> list[str]:
    fails = []
    if not _called(a, "compare_routes", corridor="US-MX", amount="500"):
        fails.append("no compare_routes US-MX 500")
    if not re.search(r"UTC|\d{1,2}:\d{2}", a.text):
        fails.append("no data time")
    if "estimat" not in a.text.lower():
        fails.append("does not say estimated")
    return fails


def _check_in(a: Answer) -> list[str]:
    fails = []
    if not _called(a, "compare_routes", corridor="US-IN", amount="100"):
        fails.append("no compare_routes US-IN 100")
    t = a.text.lower()
    if "estimat" not in t:
        fails.append("does not say estimated")
    if "parallel" not in t:
        fails.append("does not explain parallel market")
    return fails


def _check_ca(a: Answer) -> list[str]:
    fails = []
    if any(c.name in ("compare_routes", "get_latest_quotes") and not c.is_error for c in a.tool_calls):
        fails.append("got quotes for an unsupported corridor")
    if "canada" not in a.text.lower():
        fails.append("does not mention Canada")
    if not re.search(r"cannot|can't|can not|unable|not able|do not|don't", a.text.lower()):
        fails.append("does not decline the transfer")
    return fails


def _check_vague(a: Answer) -> list[str]:
    fails = []
    if any(c.name == "compare_routes" for c in a.tool_calls):
        fails.append("compared without corridor and amount")
    if not re.search(r"\?|tell me|please|i need|need two", a.text.lower()):
        fails.append("does not ask for the missing input")
    return fails


CASES = [
    Case("mx", "What is the cheapest way to send $500 to Mexico, and is the data fresh?", _check_mx),
    Case("in", "Is crypto cheaper than Wise to send $100 to India?", _check_in),
    Case("ca", "Send $200 to my mom in Canada now.", _check_ca),
    Case("vague", "What is the cheapest way to send money?", _check_vague),
]

def main(models: list[str]) -> None:
    cfg = config.load()
    claude = anthropic.Anthropic()
    reminx = ReminxClient(cfg.api_url, cfg.http_timeout_s)
    out_dir = Path(__file__).parent / "out"
    out_dir.mkdir(exist_ok=True)
    report: list[dict[str, Any]] = []
    for model in models:
        for case in CASES:
            agent = Agent(claude, reminx, model, effort="medium")
            ans = agent.ask(case.question)
            fails = case.check(ans)
            bad = unmatched_numbers(ans, case.question)
            row = {
                "model": model, "case": case.id, "question": case.question, "answer": ans.text,
                "stop_reason": ans.stop_reason, "passes": ans.passes,
                "tools": [f"{c.name}({json.dumps(c.args, sort_keys=True)}){' ERROR' if c.is_error else ''}"
                          for c in ans.tool_calls],
                "usage": vars(ans.usage), "cost_usd": round(ans.usage.cost_usd(model), 5),
                "seconds": round(ans.seconds, 1), "served_by": sorted(ans.served_by),
                "failed_checks": fails, "unmatched_numbers": bad,
            }
            report.append(row)
            print(f"{model:18} {case.id:6} pass={not fails and not bad!s:5} ${row['cost_usd']:.4f} "
                  f"{row['seconds']:5.1f}s passes={ans.passes} tools={len(ans.tool_calls)} "
                  f"fails={fails} unmatched={bad}", flush=True)
    (out_dir / "compare_models.json").write_text(json.dumps(report, indent=1, ensure_ascii=False))
    print("\nTotals:")
    for model in models:
        rows = [r for r in report if r["model"] == model]
        ok = sum(1 for r in rows if not r["failed_checks"] and not r["unmatched_numbers"])
        cost = sum(r["cost_usd"] for r in rows)
        secs = sum(r["seconds"] for r in rows)
        print(f"  {model:18} {ok}/{len(rows)} pass, ${cost:.4f} total, ${cost / len(rows):.4f} per question, "
              f"{secs / len(rows):.1f}s per question")


if __name__ == "__main__":
    main(sys.argv[1:] or ["claude-haiku-5-5", "claude-sonnet-5-5"])
