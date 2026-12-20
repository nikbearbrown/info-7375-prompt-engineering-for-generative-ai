"""One-shot baseline for the eval: ONE Claude call, no tools, no checker feedback, no retries.

It gets the same trip, day windows and candidate places (with their sourced prices and hours) that the agent can
look up, and must answer in one go. Its output is scored by the same plain-code checks as the agent's plan.
For edits it gets the whole current plan and returns the whole revised plan, the way a chat planner would.
"""
import json
import re

from .claude_agent import model_id
from .planner import SLOTS, choose_mode, day_window, trip_dates

SYSTEM = """You are a trip planner. Answer in ONE reply with JSON only, no prose.
Use only the candidate places given, by id. Schedule each place inside its opening hours for that date and inside the
day's earliest_start..latest_end. Use kind=eat places for lunch and dinner. Keep the trip within budget.
For every stop give cost_usd_per_person: the listed price if one is given, otherwise null (do not guess)."""

PLAN_SHAPE = {"days": [{"day": 1, "blocks": [{"place_id": "...", "slot": "morning", "start": "09:30", "end": "11:30",
                                              "cost_usd_per_person": None}]}],
              "lodging_id": "a kind=sleep id or null", "estimated_total_usd": 0}

JSON_OBJ = re.compile(r"\{.*\}", re.S)


def _candidates(data, dates):
    out = []
    for p in data["places"]:
        hours = {}
        for d in dates:
            h = p["hours"].get(d.isoformat())
            if h:
                hours[d.isoformat()] = h.get("windows") if h.get("status") == "open" else h.get("status")
        out.append({"id": p["id"], "name": p["name"], "kind": p["kind"], "area": p["area"], "tags": p["tags"],
                    "price_usd_per_person": p["price"]["usd"] if p.get("price") else None,
                    "hours": hours or "unknown", "lat": round(p["lat"], 4) if p["lat"] is not None else None,
                    "lon": round(p["lon"], 4) if p["lon"] is not None else None})
    return out


def _call(client, user, max_tokens=16000):
    model = model_id()
    resp = client.beta.messages.create(model=model, max_tokens=max_tokens, system=SYSTEM,
                                  messages=[{"role": "user", "content": user}],
                                  thinking={"type": "adaptive"}, output_config={"effort": "medium"})
    u = getattr(resp, "usage", None)
    usage = {"model": model, "calls": 1, "input_tokens": getattr(u, "input_tokens", 0) or 0,
             "output_tokens": getattr(u, "output_tokens", 0) or 0}
    if resp.stop_reason == "refusal":
        return None, usage, "refused"
    text = "".join(b.text for b in resp.content if getattr(b, "type", None) == "text")
    m = JSON_OBJ.search(text)
    if not m:
        return None, usage, "no_json" if resp.stop_reason != "max_tokens" else "max_tokens"
    try:
        return json.loads(m.group(0)), usage, "done"
    except json.JSONDecodeError:
        return None, usage, "bad_json"


def _client(client):
    if client is None:
        import anthropic
        client = anthropic.Anthropic()
    return client


def plan(data, client=None):
    """Returns {"status", "selection" (same shape the planner builds from), "stated", "usage"}."""
    client = _client(client)
    trip, dates, mode = data["trip"], trip_dates(data["trip"]), choose_mode(data)
    n = len(dates)
    days = [{"day": i + 1, "date": d.isoformat(), "weekday": d.strftime("%A"),
             "earliest_start": day_window(data, i, n, mode)[0], "latest_end": day_window(data, i, n, mode)[1]}
            for i, d in enumerate(dates)]
    t = next((t for t in data["transport"] if t["mode"] == mode), {})
    user = json.dumps({
        "trip": {k: trip[k] for k in ("origin", "destination", "travelers", "pace", "interests")},
        "budget_usd_whole_party": trip["budget"]["amount"], "transport": {"mode": mode, "price": t.get("price")},
        "days": days, "slot_template": [{"slot": s, "start": a, "end": b, "kind": k} for s, a, b, k in SLOTS[trip["pace"]]],
        "candidate_places": _candidates(data, dates), "answer_shape": PLAN_SHAPE}, ensure_ascii=False)
    out, usage, status = _call(client, "Plan this trip.\n" + user)
    return _selection(out, mode, usage, status, n)


def edit(data, plan_, day_no, request, client=None):
    """The whole current plan in, the whole revised plan out (no structural guard that only one day changes)."""
    client = _client(client)
    dates = trip_dates(data["trip"])
    current = {"days": [{"day": d["day"], "date": d["date"],
                         "blocks": [{k: b.get(k) for k in ("place_id", "slot", "start", "end", "fixed")} for b in d["blocks"]]}
                        for d in plan_["days"]], "lodging_id": plan_["lodging"].get("place_id")}
    user = json.dumps({"request": request, "change_only_day": day_no, "current_plan": current,
                       "candidate_places": _candidates(data, dates), "answer_shape": PLAN_SHAPE}, ensure_ascii=False)
    out, usage, status = _call(client, f"Revise this plan: {request}. Return the complete revised plan.\n" + user)
    return _selection(out, plan_["transport"]["mode"], usage, status, len(dates), fixed_from=plan_)


def _selection(out, mode, usage, status, n, fixed_from=None):
    if out is None or not isinstance(out.get("days"), list):
        return {"status": status if out is None else "bad_shape", "selection": None, "stated": {}, "usage": usage}
    fixed = {(d["day"], b["place_id"], b["start"]) for d in (fixed_from or {}).get("days", []) for b in d["blocks"] if b.get("fixed")}
    days, stated = [], {}
    for d in out["days"]:
        blocks = []
        for b in d.get("blocks") or []:
            if not all(isinstance(b.get(k), str) for k in ("place_id", "start", "end")):
                continue
            blocks.append({"place_id": b["place_id"], "slot": b.get("slot") or "stop", "start": b["start"], "end": b["end"],
                           "fixed": (d.get("day"), b["place_id"], b["start"]) in fixed})
            if b.get("cost_usd_per_person") is not None:
                stated[b["place_id"]] = b["cost_usd_per_person"]
        if isinstance(d.get("day"), int) and 1 <= d["day"] <= n and d["day"] not in {x["day"] for x in days}:
            days.append({"day": d["day"], "blocks": blocks})
    shape_errors = n - len(days)  # days missing, duplicated or out of range in the answer
    days += [{"day": i, "blocks": []} for i in range(1, n + 1) if i not in {x["day"] for x in days}]
    sel = {"days": sorted(days, key=lambda x: x["day"]), "lodging_id": out.get("lodging_id") if isinstance(out.get("lodging_id"), str) else None,
           "transport_mode": mode}
    return {"status": "done", "selection": sel, "stated": stated, "stated_total": out.get("estimated_total_usd"),
            "shape_errors": shape_errors, "usage": usage}
