"""Independent plan checks (plain code, no model). Issue codes: docs/CONTRACT.md."""
from .budget import compute
from .timeutil import minutes


def travel_minutes(a, b):
    from .planner import travel_minutes as tm
    return tm(a, b)


def _issue(code, level, where, detail=""):
    return {"code": code, "level": level, "where": where, "detail": detail}


def validate(plan, trip):
    issues = []
    facts = plan.get("facts", {})
    currency = plan.get("currency", "USD")

    if trip["budget"].get("currency", currency) != currency:
        issues.append(_issue("currency_mismatch", "error", "plan", "plan vs budget currency"))

    for fid, f in facts.items():
        if not f.get("source") or not f.get("retrieved_on"):
            issues.append(_issue("undated_source", "error", fid, "fact needs source and retrieved_on"))
        if f.get("kind") == "price":
            if f.get("currency", currency) != currency:
                issues.append(_issue("currency_mismatch", "error", fid, f"{f.get('currency')} != {currency}"))
            if f.get("status") != "ok" or f.get("amount") is None:
                issues.append(_issue("price_unavailable", "warning", fid, "price not available; total is incomplete"))

    def ref(fid, kind, where):
        f = facts.get(fid)
        if f is None or f.get("kind") != kind:
            issues.append(_issue("ungrounded", "error", where, f"{fid!r} is not a known {kind} fact"))
            return None
        return f

    t = plan.get("transport") or {}
    if t.get("cost_fact"):
        ref(t["cost_fact"], "price", "transport")
    lg = plan.get("lodging") or {}
    if lg.get("nightly_fact"):
        ref(lg["nightly_fact"], "price", "lodging")

    for day in plan.get("days", []):
        blocks = day.get("blocks", [])
        for b in blocks:
            where = b["id"]
            s, e = minutes(b["start"]), minutes(b["end"])
            if s >= e:
                issues.append(_issue("bad_time", "error", where, "start must be before end"))
            if b.get("cost_fact"):
                ref(b["cost_fact"], "price", where)
            h = ref(b.get("hours_fact"), "hours", where) if b.get("hours_fact") else None
            if h:
                status = h.get("status", "open")
                if status == "unknown":
                    issues.append(_issue("hours_unknown", "warning", where,
                                         f"opening hours not known for {day.get('date')}; check before going"))
                elif status == "closed":
                    issues.append(_issue("closed_at_time", "error", where, f"closed on {day.get('date')}"))
                else:
                    windows = h.get("windows") or [[h["open"], h["close"]]]
                    if not any(minutes(a) <= s and e <= minutes(c) for a, c in windows):
                        shown = ", ".join(f"{a}-{c}" for a, c in windows)
                        issues.append(_issue("closed_at_time", "error", where,
                                             f"{b['start']}-{b['end']} outside {shown}"))
        ordered = sorted(blocks, key=lambda b: minutes(b["start"]))
        for a, b in zip(ordered, ordered[1:]):
            if minutes(b["start"]) < minutes(a["end"]):
                issues.append(_issue("overlap", "error", b["id"], f"overlaps {a['id']}"))
            elif a.get("lat") is not None and b.get("lat") is not None:
                need = travel_minutes(a, b)
                gap = minutes(b["start"]) - minutes(a["end"])
                if need is not None and need > gap:
                    issues.append(_issue("travel_too_long", "error", b["id"],
                                         f"~{need} min from {a['place']} (estimate), only {gap} min gap"))

    r = compute(plan, trip)
    if r["total"] > trip["budget"]["amount"]:
        issues.append(_issue("over_budget", "error", "plan",
                             f"{r['total']:.2f} > {trip['budget']['amount']:.2f} {currency}"))
    return issues


def errors(issues):
    return [i for i in issues if i["level"] == "error"]
