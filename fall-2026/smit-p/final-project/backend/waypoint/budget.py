"""Budget arithmetic. Units: plan currency (USD); every amount is a whole-party total."""


def _price(plan, fact_id):
    """Return (amount or None, status). None amount means unpriced or missing."""
    f = plan.get("facts", {}).get(fact_id)
    if not f or f.get("kind") != "price":
        return None, "missing"
    if f.get("status") == "estimate":
        return None, "estimate"
    if f.get("status") != "ok" or f.get("amount") is None:
        return None, "unavailable"
    return float(f["amount"]), "ok"


def compute(plan, trip):
    lines, unpriced = [], []

    def add(label, fact_id, multiplier=1):
        amount, status = _price(plan, fact_id)
        if status in {"estimate", "unavailable"}:
            if fact_id not in unpriced:
                unpriced.append(fact_id)
            lines.append({"label": label, "fact": fact_id, "amount": None, "status": status})
            return
        if status == "missing":
            lines.append({"label": label, "fact": fact_id, "amount": None, "status": "missing"})
            return
        lines.append({"label": label, "fact": fact_id, "amount": round(amount * multiplier, 2),
                      "status": "ok", "unit": f"{amount:.2f} x {multiplier}" if multiplier != 1 else None})

    t = plan.get("transport") or {}
    if t.get("cost_fact"):
        add(f"Transport ({t.get('mode', '?')})", t["cost_fact"])
    lg = plan.get("lodging") or {}
    if lg.get("nightly_fact"):
        add(f"Lodging ({lg.get('nights', 0)} nights)", lg["nightly_fact"], lg.get("nights", 0))
    for day in plan.get("days", []):
        for b in day.get("blocks", []):
            if b.get("cost_fact"):
                add(f"Day {day['day']} · {b['place']}", b["cost_fact"])

    priced = [l for l in lines if l["amount"] is not None]
    total = round(sum(l["amount"] for l in priced), 2)
    # "lines" in the contract are the priced lines; they sum exactly to total.
    return {
        "currency": plan.get("currency", "USD"),
        "lines": priced,
        "all_lines": lines,
        "total": total,
        "incomplete": bool(unpriced) or any(l["status"] == "missing" for l in lines),
        "unpriced": unpriced,
        "budget": trip["budget"]["amount"],
        "remaining": round(trip["budget"]["amount"] - total, 2),
        "scope": trip["budget"]["scope"],
    }
