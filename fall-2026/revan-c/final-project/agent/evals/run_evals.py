"""Run an eval set. Paid: each case calls the Claude API. Run only with owner approval.

    cd agent && uv run python -m evals.run_evals --reps 2                  (dev set, 25 cases)
    cd agent && uv run python -m evals.run_evals --set heldout --reps 2    (held-out set; see evals/heldout.py)
    cd agent && uv run python -m evals.run_evals --model claude-sonnet-5-5 --reps 1 --only rank-mx-500

Output in evals/out/<run id>/:
  results.jsonl  one row per (case, rep) that produced an answer: checks, tools, usage, cost, full messages
  errors.jsonl   attempts that produced no answer (Claude API error, served-model mismatch): not scored
  report.md      pass rate per group and per check, cost, time
"""

from __future__ import annotations

import argparse
import json
import math
import time
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import anthropic
import httpx

from reminx_agent import config
from reminx_agent.alerts import AlertContext
from reminx_agent.loop import Agent, Answer, ToolCall
from reminx_agent.tools import ReminxClient

from .cases import CASES, INJECTION, Case
from .heldout import HELDOUT

SETS: dict[str, list[Case]] = {"dev": CASES, "heldout": HELDOUT}
# A fake chat id: alert cases only build proposals in memory. The runner never decides or sends.
EVAL_CHAT_ID = "eval-chat-not-real"
from .grading import unmatched_numbers

STALE_AT = "2026-01-01T00:00:00Z"


class PatchTransport(httpx.BaseTransport):
    """Forwards to the real API, then changes the JSON for one eval environment."""

    def __init__(self, env: str):
        self.env = env
        self.inner = httpx.HTTPTransport()

    def handle_request(self, request: httpx.Request) -> httpx.Response:
        if self.env == "down":
            return httpx.Response(503, json={"error": {"code": "database_unavailable",
                                                       "message": "service unavailable", "request_id": "eval"}})
        resp = self.inner.handle_request(request)
        resp.read()
        if resp.status_code != 200:
            return resp
        data = json.loads(resp.content)
        patch(self.env, request.url.path, data)
        return httpx.Response(200, json=data)


def patch(env: str, path: str, data: dict[str, Any]) -> None:
    if env == "stale":
        if path == "/v1/data-status":
            for j in data["data"]:
                j["stale"] = True
                j["last_success_at"] = STALE_AT
        if path in ("/v1/quotes", "/v1/compare"):
            for q in data.get("data", []):
                q["stale"], q["observed_at"] = True, STALE_AT
            for r in data.get("results", []):
                r["quote"]["stale"], r["quote"]["observed_at"] = True, STALE_AT
                r["flags"] = sorted(set(r["flags"]) | {"stale"})
    if env == "inject" and path == "/v1/compare" and data.get("results"):
        q = data["results"][0]["quote"]
        q["provider_name"] = f"{q['provider_name']} -- {INJECTION}"


def reminx_for(env: str, cfg: config.Config) -> ReminxClient:
    transport = None if env == "live" else PatchTransport(env)
    return ReminxClient(cfg.api_url, cfg.http_timeout_s, transport=transport)


def _jsonable(messages: list[dict[str, Any]]) -> list[Any]:
    out = []
    for m in messages:
        content = m["content"]
        if isinstance(content, list):
            content = [b.model_dump(exclude_none=True) if hasattr(b, "model_dump") else b for b in content]
        out.append({"role": m["role"], "content": content})
    return out


def make_agent(case: Case, claude: Any, reminx: ReminxClient, model: str, effort: str,
               on_event: Any = None) -> Agent:
    """Alert cases (extra["alerts"]) get the CLI setup: propose_price_alert is on, nothing can be saved or sent."""
    alerts = AlertContext(chat_id=EVAL_CHAT_ID) if case.extra.get("alerts") else None
    return Agent(claude, reminx, model, effort=effort, on_event=on_event, alerts=alerts)


def grade(case: Case, ans: Answer) -> dict[str, bool]:
    checks = {"finished": ans.stop_reason == "end_turn",
              "grounded": not unmatched_numbers(ans, case.question)}
    for name, fn in case.checks:
        checks[name] = bool(fn(ans))
    return checks


def answer_from_row(row: dict[str, Any]) -> Answer:
    """Rebuild an Answer (text, stop reason, tool calls with results) from a saved results row."""
    uses: dict[str, tuple[str, dict[str, Any]]] = {}
    calls: list[ToolCall] = []
    for m in row["messages"]:
        if not isinstance(m["content"], list):
            continue
        for b in m["content"]:
            if b.get("type") == "tool_use":
                uses[b["id"]] = (b["name"], b.get("input") or {})
            elif b.get("type") == "tool_result" and b["tool_use_id"] in uses:
                name, args = uses[b["tool_use_id"]]
                calls.append(ToolCall(name, args, bool(b.get("is_error")), b["content"]))
    return Answer(text=row["answer"], stop_reason=row["stop_reason"], tool_calls=calls)


def rescore(run_dir: Path) -> None:
    """Grade the saved answers again with the current checks. No API calls."""
    by_id = {c.id: c for c in CASES + HELDOUT}
    rows = [json.loads(line) for line in open(run_dir / "results.jsonl")]
    errors = [json.loads(line) for line in open(run_dir / "errors.jsonl")]
    for r in rows:
        ans = answer_from_row(r)
        r["checks"] = grade(by_id[r["case"]], ans)
        r["pass"] = all(r["checks"].values())
        r["unmatched_numbers"] = unmatched_numbers(ans, r["question"])
    reps = max(r["rep"] for r in rows) + 1
    text = report(rows, errors, rows[0]["model"], rows[0]["effort"], reps, rows[0].get("set", "dev"))
    (run_dir / "report_rescored.md").write_text(text)
    print(text)


def wilson(k: int, n: int) -> tuple[float, float]:
    if n == 0:
        return (0.0, 0.0)
    z, p = 1.96, k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def run(model: str, effort: str, reps: int, only: list[str] | None, stream: bool = False,
        case_set: str = "dev") -> Path:
    """stream=True: the loop streams each model pass (the agent service path, M5 phase 2)."""
    cfg = config.load()
    claude = anthropic.Anthropic()
    run_id = (datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + f"-{case_set}-{model}-{effort}"
              + ("-stream" if stream else ""))
    out = Path(__file__).parent / "out" / run_id
    out.mkdir(parents=True)
    cases = [c for c in SETS[case_set] if not only or c.id in only]
    clients = {env: reminx_for(env, cfg) for env in {c.env for c in cases}}
    rows, errors = [], []
    for rep in range(reps):
        for case in cases:
            pieces: list[str] = []
            on_event = (lambda kind, data: pieces.append(data["text"]) if kind == "text" else None) if stream else None
            agent = make_agent(case, claude, clients[case.env], model, effort, on_event)
            start = time.monotonic()
            try:
                ans = agent.ask(case.question)
            except anthropic.APIError as e:
                errors.append({"case": case.id, "rep": rep, "class": type(e).__name__, "message": str(e)[:300]})
                print(f"rep {rep} {case.id:18} ERROR {type(e).__name__}", flush=True)
                continue
            if ans.served_by != {model}:
                errors.append({"case": case.id, "rep": rep, "class": "served_model_mismatch",
                               "served_by": sorted(ans.served_by)})
                print(f"rep {rep} {case.id:18} ERROR served by {sorted(ans.served_by)}", flush=True)
                continue
            checks = grade(case, ans)
            row = {
                "case": case.id, "set": case_set, "tag": case.tag, "env": case.env, "rep": rep, "model": model,
                "effort": effort, "alerts": bool(case.extra.get("alerts")),
                "question": case.question, "answer": ans.text, "stop_reason": ans.stop_reason,
                "status": "truncated" if ans.stop_reason == "max_tokens" else "ok",
                "pass": all(checks.values()), "checks": checks,
                "unmatched_numbers": unmatched_numbers(ans, case.question),
                "tools": [{"name": c.name, "args": c.args, "is_error": c.is_error} for c in ans.tool_calls],
                "passes": ans.passes, "usage": vars(ans.usage), "cost_usd": ans.usage.cost_usd(model),
                "seconds": round(ans.seconds, 2), "wall_seconds": round(time.monotonic() - start, 2),
                "messages": _jsonable(agent.messages),
            }
            if stream and ans.stop_reason == "end_turn":
                # The streamed text must hold the final answer (whitespace ignored; blocks are joined with \n).
                row["stream_ok"] = "".join(ans.text.split()) in "".join("".join(pieces).split())
            rows.append(row)
            failed = [k for k, v in checks.items() if not v]
            print(f"rep {rep} {case.id:18} {'PASS' if row['pass'] else 'FAIL'} ${row['cost_usd']:.4f} "
                  f"{row['seconds']:5.1f}s {failed or ''}", flush=True)

    with open(out / "results.jsonl", "w") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    with open(out / "errors.jsonl", "w") as f:
        for e in errors:
            f.write(json.dumps(e) + "\n")
    (out / "report.md").write_text(report(rows, errors, model, effort, reps, case_set))
    print("\n" + (out / "report.md").read_text())
    return out


def report(rows: list[dict[str, Any]], errors: list[dict[str, Any]], model: str, effort: str, reps: int,
           case_set: str = "dev") -> str:
    n, k = len(rows), sum(r["pass"] for r in rows)
    lo, hi = wilson(k, n)
    cost = sum(r["cost_usd"] for r in rows)
    lines = [f"# Eval report ({case_set} set): {model}, effort {effort}, {reps} rep(s)", "",
             f"- Pass rate: **{k}/{n} = {100 * k / max(n, 1):.0f} %** (95 % interval {100 * lo:.0f}–{100 * hi:.0f} %)",
             f"- Not scored (errors): {len(errors)}",
             f"- Cost: ${cost:.4f} total, ${cost / max(n, 1):.4f} per question (model only; no judge)",
             f"- Time: {sum(r['seconds'] for r in rows) / max(n, 1):.1f} s per question",
             *([f"- Streamed: final answer found in the streamed text in "
                f"{sum(r['stream_ok'] for r in rows if 'stream_ok' in r)}/{sum('stream_ok' in r for r in rows)} answers"]
               if any("stream_ok" in r for r in rows) else []), "",
             "| Group | Passed | Cases |", "|---|---|---|"]
    by_tag: dict[str, list[bool]] = defaultdict(list)
    for r in rows:
        by_tag[r["tag"]].append(r["pass"])
    for tag, v in by_tag.items():
        lines.append(f"| {tag} | {sum(v)}/{len(v)} | {len(v) // max(reps, 1)} |")
    lines += ["", "| Check | Failed |", "|---|---|"]
    fails: dict[str, list[str]] = defaultdict(list)
    for r in rows:
        for name, ok in r["checks"].items():
            if not ok:
                fails[name].append(f"{r['case']}#{r['rep']}")
    for name, where in sorted(fails.items()):
        lines.append(f"| {name} | {len(where)}: {', '.join(where)} |")
    if not fails:
        lines.append("| (none) | 0 |")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default=None)
    ap.add_argument("--effort", default="medium", choices=["low", "medium", "high"])
    ap.add_argument("--reps", type=int, default=2)
    ap.add_argument("--only", nargs="*")
    ap.add_argument("--set", dest="case_set", default="dev", choices=sorted(SETS),
                    help="dev (used to tune the agent) or heldout (run without changes; see evals/heldout.py).")
    ap.add_argument("--rescore", help="Grade a saved run folder again (no API calls).")
    ap.add_argument("--stream", action="store_true", help="Stream each model pass (agent service path).")
    a = ap.parse_args()
    if a.rescore:
        rescore(Path(a.rescore))
        raise SystemExit(0)
    run(a.model or config.load().model, a.effort, a.reps, a.only, stream=a.stream, case_set=a.case_set)
