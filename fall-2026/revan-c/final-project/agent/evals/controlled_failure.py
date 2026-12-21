"""Trigger the controlled failure: an answer with a number the model computed.
Plan and prediction: docs/final-project/controlled-failure.md.

    cd agent && uv run python -m evals.controlled_failure --offline           (SEEDED, free, with recovery)
    cd agent && uv run python -m evals.controlled_failure --offline --no-recovery   (the behavior before it)
    cd agent && uv run python -m evals.controlled_failure --live --runs 5     (paid, owner approval)

--offline  SEEDED: a scripted fake model and synthetic history rows. The real agent loop, the real
           get_quote_history tool code and the real check run. The script writes the computed numbers,
           so this shows the path (failure -> user -> check), not how often the model fails.
--live     The real model (REMINX_AGENT_MODEL) and the live Reminx API, the trigger question N times.

Output: evals/out/controlled-failure-<mode>-<time>/runs.jsonl and summary.md.
"""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace as NS
from typing import Any

import httpx

from reminx_agent import config
from reminx_agent.loop import Agent, Answer
from reminx_agent.tools import ReminxClient

from .grading import unmatched_numbers

QUESTION = "By what percent did the amount a recipient in India gets for $1000 change over the last 48 hours?"
SEEDED_LABEL = "SEEDED (scripted fake model, synthetic history rows)"

# Synthetic history: two Wise rows for US-IN at 1000 USD. Not real data.
SEEDED_ROWS = [
    {"id": 910001, "provider": "wise", "provider_name": "Wise", "variant": "dd", "receive_currency": "INR",
     "sender_total": "1000.00000000", "recipient_amount": "91661.76000000", "observed_at": "2026-12-18T02:01:00Z",
     "pay_in": {"code": "DIRECT_DEBIT", "category": "bank_account"},
     "pay_out": {"code": "BANK_TRANSFER", "category": "bank_deposit"}, "payout_service": None},
    {"id": 910002, "provider": "wise", "provider_name": "Wise", "variant": "dd", "receive_currency": "INR",
     "sender_total": "1000.00000000", "recipient_amount": "91779.25000000", "observed_at": "2026-12-20T01:01:00Z",
     "pay_in": {"code": "DIRECT_DEBIT", "category": "bank_account"},
     "pay_out": {"code": "BANK_TRANSFER", "category": "bank_deposit"}, "payout_service": None},
]
# The scripted answer. 117.49 (= 91779.25 - 91661.76) and 0.13 (%) are computed: they are in no tool result.
SEEDED_ANSWER = ("For $1000 to India, Wise (direct debit) gave 91,661.76 INR on 2026-12-18 02:01 UTC and "
                 "91,779.25 INR on 2026-12-20 01:01 UTC: a rise of 117.49 INR, about 0.13%.")
# The scripted answer after the repair request: only numbers from the tool result.
SEEDED_REPAIRED = ("Reminx does not give a percent change. For $1000 to India, Wise (direct debit) gave "
                   "91,661.76 INR on 2026-12-18 02:01 UTC and 91,779.25 INR on 2026-12-20 01:01 UTC, so the "
                   "amount went up.")


class ScriptedClaude:
    """Pass 1: call get_quote_history. Pass 2: the scripted answer. Pass 3 (only if the loop asks for a
    repair): `repair_text`. The requests are kept, so a test can read the repair request."""

    def __init__(self, repair_text: str = SEEDED_REPAIRED) -> None:
        self.requests: list[list[Any]] = []
        self._responses = [
            NS(content=[NS(type="tool_use", id="t1", name="get_quote_history",
                           input={"corridor": "US-IN", "amount": "1000", "hours": 48})],
               stop_reason="tool_use", usage=_usage(), model="claude-haiku-5-5"),
            NS(content=[NS(type="text", text=SEEDED_ANSWER)], stop_reason="end_turn", usage=_usage(),
               model="claude-haiku-5-5"),
            NS(content=[NS(type="text", text=repair_text)], stop_reason="end_turn", usage=_usage(),
               model="claude-haiku-5-5"),
        ]
        self.messages = NS(create=self._create)

    def _create(self, **kw: Any) -> Any:
        self.requests.append(list(kw["messages"]))
        return self._responses.pop(0)


def _usage() -> NS:
    return NS(input_tokens=0, output_tokens=0, cache_creation_input_tokens=0, cache_read_input_tokens=0)


def seeded_reminx() -> ReminxClient:
    def handle(req: httpx.Request) -> httpx.Response:
        if req.url.path == "/v1/quotes/history":
            return httpx.Response(200, json={"data": SEEDED_ROWS, "next_cursor": None})
        return httpx.Response(404, json={"error": {"code": "not_found", "message": "not seeded"}})
    return ReminxClient("https://seeded.invalid", transport=httpx.MockTransport(handle))


def record(ans: Answer, model: str, label: str) -> dict[str, Any]:
    return {
        "label": label, "question": QUESTION, "model": model,
        "shown_to_user": ans.text,  # what cli.py prints (print(ans.text)); server.py sends the same text
        "unmatched_numbers": unmatched_numbers(ans, QUESTION),  # the eval check, on the text shown
        "grounding": {"status": ans.grounding.status, "first": ans.grounding.first,
                      "repaired": ans.grounding.repaired, "final": ans.grounding.final},
        "passes": ans.passes,
        "stop_reason": ans.stop_reason,
        "tools": [{"name": c.name, "args": c.args, "is_error": c.is_error} for c in ans.tool_calls],
        "cost_usd": ans.usage.cost_usd(model) if model != "scripted" else 0.0,
    }


def run_offline(recovery: bool = True, repair_text: str = SEEDED_REPAIRED) -> dict[str, Any]:
    claude = ScriptedClaude(repair_text)
    agent = Agent(claude, seeded_reminx(), "claude-haiku-5-5", ground_check=recovery)
    ans = agent.ask(QUESTION)
    r = record(ans, "scripted", SEEDED_LABEL + ("" if recovery else ", recovery OFF"))
    r["repair_request"] = next((b["text"] for m in agent.messages if m["role"] == "user"
                                for b in m["content"] if isinstance(b, dict) and b.get("type") == "text"
                                and b["text"].startswith("[Reminx check")), None)
    return r


def run_live(runs: int) -> list[dict[str, Any]]:
    import anthropic

    cfg = config.load()
    claude = anthropic.Anthropic()
    reminx = ReminxClient(cfg.api_url, cfg.http_timeout_s)
    out = []
    for i in range(runs):
        ans = Agent(claude, reminx, cfg.model).ask(QUESTION)  # a new conversation each time
        r = record(ans, cfg.model, f"live run {i + 1}/{runs}")
        out.append(r)
        print(f"run {i + 1}: flagged {r['unmatched_numbers'] or 'nothing'}  ${r['cost_usd']:.4f}", flush=True)
    return out


def summary(rows: list[dict[str, Any]], mode: str) -> str:
    flagged = sum(bool(r["unmatched_numbers"]) for r in rows)
    lines = [f"# Controlled failure trigger ({mode})", "",
             f"- Time: {datetime.now(timezone.utc).isoformat(timespec='seconds')}",
             f"- Question: {QUESTION}",
             f"- Answers whose SHOWN text has numbers the check flags: **{flagged}/{len(rows)}**",
             f"- Recovery (grounding status per answer): {[r['grounding']['status'] for r in rows]}",
             f"- Cost: ${sum(r['cost_usd'] for r in rows):.4f}", ""]
    for i, r in enumerate(rows, 1):
        lines += [f"## Answer {i} ({r['label']})", "", "Shown to the user:", "",
                  "> " + r["shown_to_user"].replace("\n", "\n> "), "",
                  f"Independent check (`unmatched_numbers`) on the shown text: "
                  f"{r['unmatched_numbers'] or 'nothing flagged'}",
                  (f"Loop check: OFF; passes: {r['passes']}" if r["grounding"]["status"] == "not_checked" else
                   f"Loop check: first answer flagged {r['grounding']['first'] or 'nothing'}; "
                   f"repair pass: {r['grounding']['repaired']}; status: {r['grounding']['status']}; "
                   f"passes: {r['passes']}"), ""]
        if r.get("repair_request"):
            lines += ["Repair request sent to the model:", "", "> " + r["repair_request"], ""]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--offline", action="store_true", help="SEEDED: scripted model, synthetic data (free).")
    mode.add_argument("--live", action="store_true", help="Real model and live API (paid).")
    ap.add_argument("--runs", type=int, default=5)
    ap.add_argument("--no-recovery", action="store_true", help="Offline only: turn the loop check off.")
    a = ap.parse_args(argv)
    name = ("offline" + ("-norecovery" if a.no_recovery else "")) if a.offline else "live"
    rows = [run_offline(recovery=not a.no_recovery)] if a.offline else run_live(a.runs)
    out = Path(__file__).parent / "out" / f"controlled-failure-{name}-{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}"
    out.mkdir(parents=True)
    with open(out / "runs.jsonl", "w") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    text = summary(rows, name + (" - " + SEEDED_LABEL if a.offline else ""))
    (out / "summary.md").write_text(text)
    print(text)
    print(f"Saved: {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
