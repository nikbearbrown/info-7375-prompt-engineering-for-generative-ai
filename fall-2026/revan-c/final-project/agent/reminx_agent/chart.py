"""Bounded web history. Only summaries enter model context, samples stay in the UI."""
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from typing import Any

from .tools import (ReminxClient, ToolError, _amount, _check_keys, _corridor, _hours,
                    _provider, trim_history)


WEB_HISTORY_DESCRIPTION = (
    "How payouts changed over the last hours for one corridor and amount. For up to 3 providers it returns "
    "one selected method each (the best by latest effective rate): first, last, lowest and highest recipient "
    "amount with times. It also returns stablecoin_estimates, replayed from historical exchange prices. "
    "It does not return every method of a provider."
)


def web_tools(tools: list[dict]) -> list[dict]:
    """The web chat answers get_quote_history with web_history. Describe that result."""
    return [{**t, "description": WEB_HISTORY_DESCRIPTION} if t["name"] == "get_quote_history" else t
            for t in tools]


def web_history(client: ReminxClient, args: dict[str, Any], chart: dict,
                now: datetime | None = None) -> dict:
    _check_keys(args, {"corridor", "amount", "provider", "hours"}, {"corridor", "amount"})
    hours = _hours(args.get("hours", 24))
    end = (now or datetime.now(timezone.utc)).replace(microsecond=0)
    stamp = lambda t: t.strftime("%Y-%m-%dT%H:%M:%SZ")
    start = stamp(end - timedelta(hours=hours))
    params = {"corridor": _corridor(args["corridor"]), "amount": _amount(args["amount"]),
              "from": stamp(end - timedelta(days=7)), "to": stamp(end)}
    window = {"from": start, "to": params["to"], "hours": hours}
    direct = {**params, "limit": 200}
    if "provider" in args:
        direct["provider"] = _provider(args["provider"])
    partial = False
    try:
        page = client.get("/v1/quotes/history", direct)
    except ToolError:
        page, partial = {"data": []}, True
    # Pick one method per provider from the newest observations. Page by variant
    # so 17 hourly methods cannot consume the whole week-long budget together.
    variants = {}
    for q in page["data"]:
        if q.get("recipient_amount") and q.get("sender_total") and Decimal(q["sender_total"]) > 0:
            variants.setdefault((q["provider"], q["variant"]), q)
    ranked = sorted(variants.values(), key=lambda q: Decimal(q["recipient_amount"]) / Decimal(q["sender_total"]), reverse=True)
    selected = {}
    for q in ranked:
        selected.setdefault(q["provider"], q)
    rows, lines = [], []
    for q in list(selected.values())[:3]:
        matching = [r for r in page["data"] if (r["provider"], r["variant"]) == (q["provider"], q["variant"])]
        if page.get("next_cursor"):
            query = {**direct, "provider": q["provider"], "variant": q["variant"]}
            try:
                full = client.get("/v1/quotes/history", query)
                matching = full["data"]
                if full.get("next_cursor"):
                    more = client.get("/v1/quotes/history", {**query, "cursor": full["next_cursor"]})
                    matching = matching + more["data"]
                    partial |= bool(more.get("next_cursor"))
            except ToolError:
                partial = True
        samples = [[r["observed_at"], r["recipient_amount"], r.get("sender_total")]
                   for r in matching if r.get("recipient_amount") is not None]
        rows.extend(r for r in matching if r["observed_at"][:19] >= start[:19])
        lines.append({"provider_name": q["provider_name"], "currency": q["receive_currency"],
                      "pay_in": (q.get("pay_in") or {}).get("category"),
                      "pay_out": q.get("payout_service") or (q.get("pay_out") or {}).get("category"),
                      "samples": samples})
    summary = trim_history(rows, window, partial)
    summary["scope"] = "Selected method per provider, ranked by latest effective rate. Check first/last for coverage."
    routes = {}
    try:
        replay = client.get("/v1/routes/history", params)
        for r in replay["data"]:
            if r.get("route_id") and r.get("recipient_amount") is not None:
                routes.setdefault(r["route_id"], []).append([r["as_of"], r["recipient_amount"], r["sender_total"]])
    except ToolError:
        summary["replay_unavailable"] = True
        partial = True
    estimates = []
    for identity, samples in routes.items():
        samples.sort()
        points = [{"observed_at": t, "recipient_amount": value, "sender_total": sender}
                  for t, value, sender in samples if t[:19] >= start[:19]]
        if not points:
            continue
        value = lambda p: Decimal(p["recipient_amount"])
        estimates.append({"route_id": identity, "currency": replay["currency"], "points": len(points),
                          "first": points[0], "last": points[-1], "lowest": min(points, key=value),
                          "highest": max(points, key=value)})
    estimates.sort(key=lambda r: Decimal(r["last"]["recipient_amount"]), reverse=True)
    summary["stablecoin_estimates"] = estimates[:12]
    summary["basis"] = "Replayed exchange prices with current stored fee schedules. Estimates only."
    for r in estimates[:12]:
        lines.append({"route_id": r["route_id"], "currency": r["currency"], "samples": routes[r["route_id"]]})
    chart.update({**params, "hours": hours, "partial": partial, "lines": lines})
    return summary
