"""Choose a presentation only. All displayed prices come from this turn's tool results."""

import json
import re
from decimal import Decimal
from typing import Any

from .fallback import find_request
from .loop import ToolCall
from .tools import ReminxClient, ToolError, run_tool

_TAG = re.compile(r"^\s*\[(compare|flow|fees|time|recipient|history|text)(?::([^\]\n]{1,80}))?\]\s*", re.I)


def presentation(answer: str) -> tuple[str, str, str]:
    match = _TAG.match(answer)
    if not match:
        return "", "", answer
    return match[1].lower(), (match[2] or "").strip().casefold(), answer[match.end():]


def history_view(calls: list[ToolCall]) -> dict[str, Any] | None:
    for call in reversed(calls):
        if call.name == "get_quote_history":
            if call.is_error:
                break
            data = json.loads(call.result)
            if call.chart and call.chart.get("lines"):
                return {**call.chart, "series": data["series"][:3]}
            if data["series"]:
                return {"amount": call.args["amount"], "corridor": call.args["corridor"],
                        "from": data["from"], "to": data["to"], "partial": data["rows_truncated"],
                        "series": data["series"][:3]}
            break
    return None


def comparison_cards(calls: list[ToolCall], view: str, focus: str) -> dict[str, Any] | None:
    if view in ("text", "history"):
        return None
    for call in reversed(calls):
        if call.name != "compare_routes":
            continue
        if call.is_error:
            return None
        data = json.loads(call.result)
        rows = list(data["results"])
        filtered = bool(call.args.get("pay_in") or call.args.get("pay_out"))
        # Direct quote filters do not filter stablecoin legs. Keep them out of
        # filtered rankings, but allow a requested route to explain its own steps.
        if not filtered or view in _FOCUSED:
            for group in ("routes", "banks"):
                rows.extend(data.get(group, {}).get("results", []))
        currency = next((row["receive_currency"] for row in rows if row.get("receive_currency")), None)
        if not rows or not currency:
            return None
        rows.sort(key=lambda row: Decimal(row["effective_rate"]), reverse=True)
        if view and view != "compare":
            focus, _, funding = focus.partition(":")
            focus = focus.strip()
            rows = [r for r in rows if focus == (r.get("asset") or r.get("provider_name") or r.get("name")).casefold()]
            if funding:
                rows = [r for r in rows if r.get("funding_method", "").casefold() == funding.strip()]
            if not rows:
                return None
            rows = rows[:1]
        return {"corridor": data["corridor"], "amount": data["amount"], "currency": currency,
                "view": view or "compare", "reference": (data.get("reference") or {}).get("rate"),
                "checked_at": data["checked_at"], "rows": rows, "filtered": filtered}
    return None


_FOCUSED = {"time", "flow", "recipient", "fees"}
_RULES = (
    ("recipient", r"recipient (?:setup|requirements)|(?:mom|dad|she|he|(?:the )?recipient|they) (?:need|have to)|need (?:a |an )?(?:wallet|account)|receive directly"),
    ("time", r"how (?:long|fast|quickly)|timing|waiting|arrival time|how soon|when (?:will|would)"),
    ("flow", r"step[ -]by[ -]step|how .*?\b(?:work|works|move|moves|flow|flows|travel|travels)\b|walk me through|payment flow"),
    ("fees", r"what (?:are the )?fees|fee breakdown|why .*?(?:cheaper|more)|how much .*?fees|what .*?cost"),
    ("history", r"payout history|price history|historical|last (?:week|24 hours|7 days)|should i wait"),
)
_TARGET = re.compile(r"\b(usdc|usdt|wise|western union)\b", re.I)


def resolve_view(view: str, focus: str, question: str, answer: str) -> tuple[str, str]:
    """Recognize route requests even if the model omits or mislabels its tag."""
    q = question.casefold()
    if view not in _FOCUSED and view != "history":
        view = next((kind for kind, pattern in _RULES if re.search(pattern, q)), view)
    if view not in _FOCUSED:
        return view, focus

    requested = set(_TARGET.findall(q))
    tag = _TARGET.search(focus)
    target = next(iter(requested)) if len(requested) == 1 else tag[1] if tag else focus
    if not target:
        mentioned = set(_TARGET.findall(answer.casefold()))
        if len(mentioned) == 1:
            target = mentioned.pop()
    if target in ("usdc", "usdt"):
        for source in (q, focus, answer.casefold()):
            methods = set(re.findall(r"\b(ach|card)\b", source))
            if len(methods) == 1:
                target += ":" + methods.pop()
                break
            if methods:
                break
    return view, target


def visuals(client: ReminxClient, calls: list[ToolCall], question: str, answer: str,
            view: str, focus: str) -> tuple[dict | None, dict | None]:
    view, focus = resolve_view(view, focus, question, answer)
    if view == "history" or (view in ("", "text") and any(c.name == "get_quote_history" for c in calls)):
        history = history_view(calls)
        if history and history.get("lines"):
            # Prefer the referenced asset and funding method over the highest replay.
            for source in (question.casefold(), answer.casefold()):
                assets = set(re.findall(r"\b(usdc|usdt)\b", source))
                if len(assets) == 1:
                    asset = assets.pop()
                    methods = set(re.findall(r"\b(ach|card)\b", source))
                    method = methods.pop() if len(methods) == 1 else ""
                    history["lines"].sort(key=lambda line: not line.get("route_id", "").startswith(method + ":" + asset + ":")
                                          if method else ":" + asset + ":" not in line.get("route_id", ""))
                    break
        return None, history
    # An explicit route walkthrough can be answered from memory. In that case
    # fetch the requested snapshot, never the dashboard default or a prior price.
    last = next((c for c in reversed(calls) if c.name == "compare_routes"), None)
    omitted = (last is not None and last.args.get("include_routes") is False
               and focus.partition(":")[0] in ("usdc", "usdt"))
    if view in _FOCUSED and focus and (last is None or omitted):
        request = find_request(question, last.args if last else None)
        if request:
            args = {"corridor": request[0], "amount": request[1]}
            try:
                data = run_tool(client, "compare_routes", args)
            except ToolError:
                return None, None
            calls = [ToolCall("compare_routes", args, False, json.dumps(data))]
    comparison = comparison_cards(calls, view, focus)
    if comparison and comparison["view"] == "compare":
        rows = comparison["rows"]
        # Whole words only, so that "otherwise" does not name Wise.
        named = {r["provider_name"] for r in rows if "provider_name" in r
                 and re.search(r"\b" + re.escape(r["provider_name"]) + r"\b", question, re.I)}
        if len(named) == 1:
            provider = named.pop()
            base = next(r for r in rows if r.get("provider_name") == provider)
            for row in rows:
                # Bank payouts are estimates with a range. Do not show them as a difference.
                # Other methods of the named provider would compare it with itself.
                if row.get("provider_name") == provider or "bank_id" in row:
                    continue
                if Decimal(row["sender_total"]) == Decimal(base["sender_total"]):
                    difference = Decimal(row["recipient_amount"]) - Decimal(base["recipient_amount"])
                    row["difference"] = {"provider": provider, "amount": str(difference)}
    return comparison, None
