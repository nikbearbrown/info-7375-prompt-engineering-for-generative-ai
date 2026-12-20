"""Claude agents for planning and for one-day edits (Anthropic Messages API, manual tool loop).

Why a manual loop: the loop, its budget, the permission check and the stop condition are the
parts of this system that must be inspectable in our own code.

Loop: observe (tool results) -> decide (Claude) -> act (tools, each authorized by policy.py)
-> record (trace) -> stop. Stops when:
  * a submitted proposal passes the independent plain-code checks       -> "done"
  * max_steps API calls are used                                         -> "budget_exhausted"
  * Claude refuses / output is truncated                                 -> "refused" / "max_tokens"
Claude saying it is finished, without an accepted submission, is never "done".
Claude never states prices or hours: it picks place ids; facts are attached from sources.
"""
import json
import os
import re
from datetime import date

from .budget import compute
from .edit import check_edit
from .guide_search import search as guide_search
from .planner import SLOTS, build_plan, choose_mode, day_window, event_block, replace_day, trip_dates
from .policy import PermissionDenied, authorize
from .validator import validate

# Default: Claude Haiku 5.5, the low-cost tier ($0.10 / $0.50 per million tokens for prompts up to 100K tokens).
# Override with WAYPOINT_MODEL in backend/.env, e.g. claude-sonnet-5-5 ($2 / $10) or claude-opus-5-5 ($4 / $20).
DEFAULT_MODEL = "claude-haiku-5-5"
FALLBACK_BETA = "server-side-fallback-2026-07-01"
NO_SERVER_FALLBACK = ("claude-haiku-",)  # Haiku has no server-side fallback; send the option only to models that do


def model_id() -> str:
    return os.environ.get("WAYPOINT_MODEL", "").strip() or DEFAULT_MODEL
HHMM = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")

BLOCK = {"type": "object", "additionalProperties": False, "required": ["place_id", "slot", "start", "end"],
         "properties": {"place_id": {"type": "string"}, "slot": {"type": "string"},
                        "start": {"type": "string", "description": "HH:MM 24h local"},
                        "end": {"type": "string", "description": "HH:MM 24h local"}}}
READ_TOOLS = [
    {"name": "search_places", "strict": True,
     "description": "Search the destination's places (from the travel guide). Returns ids, area, kind, interest tags, "
                    "price per person in USD or null, and opening windows on the given trip day. Use the ids in submissions.",
     "input_schema": {"type": "object", "additionalProperties": False, "required": ["area", "kind", "interest", "day"],
                      "properties": {"area": {"type": ["string", "null"], "description": "area name or null for all"},
                                     "kind": {"anyOf": [{"type": "string", "enum": ["see", "do", "eat", "drink", "buy", "sleep", "event"]}, {"type": "null"}]},
                                     "interest": {"type": ["string", "null"]},
                                     "day": {"type": ["integer", "null"], "description": "trip day number for hours"}}}},
    {"name": "search_guides", "strict": True,
     "description": "Retrieve passages from the destination travel guide (e.g. 'getting around', 'safety', 'beaches').",
     "input_schema": {"type": "object", "additionalProperties": False, "required": ["query"],
                      "properties": {"query": {"type": "string"}}}},
    {"name": "weather_forecast", "strict": True, "description": "Weather for each trip day, with its source label.",
     "input_schema": {"type": "object", "additionalProperties": False, "required": [], "properties": {}}},
]
SUBMIT_PLAN = {"name": "submit_plan", "strict": True,
               "description": "Submit the full itinerary. The system attaches sourced prices/hours and runs checks; "
                              "it returns errors to fix, or acceptance.",
               "input_schema": {"type": "object", "additionalProperties": False, "required": ["days", "lodging_id"],
                                "properties": {"days": {"type": "array", "items": {
                                    "type": "object", "additionalProperties": False, "required": ["day", "blocks"],
                                    "properties": {"day": {"type": "integer"}, "blocks": {"type": "array", "items": BLOCK}}}},
                                    "lodging_id": {"type": ["string", "null"], "description": "a kind=sleep place id, or null"}}}}
SUBMIT_DAY = {"name": "submit_day", "strict": True,
              "description": "Submit the revised blocks for the ONE day being edited. Other days cannot be changed.",
              "input_schema": {"type": "object", "additionalProperties": False, "required": ["day", "blocks", "explanation"],
                               "properties": {"day": {"type": "integer"}, "blocks": {"type": "array", "items": BLOCK},
                                              "explanation": {"type": "string"}}}}

PLAN_SYSTEM = """You are Waypoint's itinerary planner.
Build a day-by-day plan using only places returned by search_places, referenced by id.
You never state prices or opening hours: the system attaches them from dated sources.
Rules:
- Group each day in one area when possible; consecutive stops must be reachable in the gap between them.
- Schedule each place inside one of its opening windows for that day. Prefer known hours; unknown is allowed.
- Use kind=eat places for lunch and dinner slots.
- kind=event places are dated events that passed Waypoint's notability rule (own Wikipedia article, or named in
  the travel guide). Include one when it fits the traveler's interests, at its listed window on its date only.
- Respect each day's earliest start and latest end.
- Keep the known total within the budget. Leave a slot empty rather than force a poor fit.
When ready, call submit_plan. If it returns errors, fix exactly those and resubmit."""

EDIT_SYSTEM = """You are Waypoint's itinerary editor. You change ONE day of an existing plan to meet the traveler's request.
Use only place ids from search_places. Do not touch other days, transport, or lodging. Keep every block marked fixed
exactly as it is. You never state prices or hours. Call submit_day with the complete revised list of blocks for that day.
If it returns errors, fix exactly those and resubmit."""


def _compact_place(p, day_iso):
    h = p["hours"].get(day_iso) if day_iso else None
    return {"id": p["id"], "name": p["name"], "kind": p["kind"], "area": p["area"], "tags": p["tags"],
            "relaxed": p["relaxed"], "price_usd_per_person": p["price"]["usd"] if p.get("price") else None,
            "hours": ({"status": h["status"], "windows": h.get("windows")} if h else None),
            "lat": round(p["lat"], 4) if p["lat"] is not None else None,
            "lon": round(p["lon"], 4) if p["lon"] is not None else None, "about": p["content"][:140 if p["kind"] != "event" else 300]}


class Agent:
    def __init__(self, data, client=None, max_steps=10, effort="medium"):
        self.data, self.max_steps, self.effort = data, max_steps, effort
        self.metered = client is None
        if client is None:
            import anthropic
            client = anthropic.Anthropic(max_retries=0)
        self.client = client
        self.dates = trip_dates(data["trip"])
        self.trace, self.usage = [], {"model": model_id(), "input_tokens": 0, "output_tokens": 0, "calls": 0}

    # ----- read tools -----
    def _search_places(self, area, kind, interest, day):
        iso = self.dates[day - 1].isoformat() if day and 1 <= day <= len(self.dates) else None
        ps = [p for p in self.data["places"] if p["kind"] != "sleep" or kind == "sleep"]
        if area:
            ps = [p for p in ps if p["area"].lower() == area.lower()]
        if kind:
            ps = [p for p in ps if p["kind"] == kind]
        if interest:
            ps = [p for p in ps if interest.lower() in p["tags"] or interest.lower() in (p["name"] + p["content"]).lower()]
        ps.sort(key=lambda p: (p["price"] is None, -len(p["tags"])))
        return {"count": len(ps), "places": [_compact_place(p, iso) for p in ps[:25]]}

    def _search_guides(self, query):
        return [{"heading": s["heading"], "text": s["text"][:700], "source": f"Wikivoyage {s['page']} rev {s['revid']}"}
                for s in guide_search(self.data["sections"], query, 3)]

    def _weather(self):
        w = self.data.get("weather")
        return {"source": w["source"], "days": w["days"]} if w else {"error": "weather unavailable"}

    def _run_read(self, name, args):
        if name == "search_places":
            return self._search_places(args.get("area"), args.get("kind"), args.get("interest"), args.get("day"))
        if name == "search_guides":
            return self._search_guides(args["query"])
        if name == "weather_forecast":
            return self._weather()
        raise PermissionDenied(f"no implementation for {name}")

    # ----- the loop -----
    def _loop(self, system, user, tools, on_submit):
        messages = [{"role": "user", "content": user}]
        for step in range(1, self.max_steps + 1):
            model = model_id()
            extra = {} if model.startswith(NO_SERVER_FALLBACK) else {"betas": [FALLBACK_BETA], "fallbacks": "default"}
            remaining = 32000 - self.usage["output_tokens"]
            if remaining <= 0 or self.usage["input_tokens"] >= 150000:
                return {"status": "budget_exhausted"}
            if self.metered:
                from .net import reserve_call
                reserve_call("anthropic")
            resp = self.client.beta.messages.create(
                model=model, max_tokens=min(16000, remaining), system=system, tools=tools, messages=messages,
                thinking={"type": "adaptive"}, output_config={"effort": self.effort}, **extra)
            self.usage["calls"] += 1
            u = getattr(resp, "usage", None)
            if u is not None:
                self.usage["input_tokens"] += getattr(u, "input_tokens", 0) or 0
                self.usage["output_tokens"] += getattr(u, "output_tokens", 0) or 0
            if resp.stop_reason == "refusal":
                self.trace.append({"step": step, "status": "refused"})
                return {"status": "refused"}
            if resp.stop_reason == "max_tokens":
                self.trace.append({"step": step, "status": "max_tokens"})
                return {"status": "max_tokens"}
            messages.append({"role": "assistant", "content": resp.content})
            uses = [b for b in resp.content if getattr(b, "type", None) == "tool_use"]
            if len(uses) > 32:
                return {"status": "budget_exhausted"}
            if not uses:
                self.trace.append({"step": step, "status": "no_tool_call"})
                messages.append({"role": "user", "content": "You have not submitted. Call the submit tool with your proposal."})
                continue
            results, accepted = [], None
            for b in uses:
                rec = {"step": step, "tool": b.name}
                try:
                    authorize(b.name)
                    if b.name in {"submit_plan", "submit_day"}:
                        ok, payload, plan = on_submit(b.input)
                        rec["status"] = "accepted" if ok else "rejected_submission"
                        rec["errors"] = [] if ok else payload.get("errors", [])
                        if ok:
                            accepted = plan
                        results.append({"type": "tool_result", "tool_use_id": b.id,
                                        "content": json.dumps(payload), "is_error": not ok})
                    else:
                        out = self._run_read(b.name, b.input)
                        rec["status"] = "acted"
                        results.append({"type": "tool_result", "tool_use_id": b.id, "content": json.dumps(out)[:20000]})
                except PermissionDenied as e:
                    rec["status"] = "denied"
                    results.append({"type": "tool_result", "tool_use_id": b.id, "content": f"Denied by policy: {e}",
                                    "is_error": True})
                except Exception as e:  # a tool failure is reported to the model, not raised
                    rec["status"] = "tool_error"
                    results.append({"type": "tool_result", "tool_use_id": b.id, "content": f"Tool error: {e}",
                                    "is_error": True})
                self.trace.append(rec)
            if accepted is not None:
                return {"status": "done", "plan": accepted}
            messages.append({"role": "user", "content": results})
        return {"status": "budget_exhausted"}

    # ----- planning -----
    def _check_shape(self, days, n):
        errs = []
        for d in days:
            if not isinstance(d.get("day"), int) or not 1 <= d["day"] <= n:
                errs.append(f"day {d.get('day')} is not between 1 and {n}")
            for b in d.get("blocks", []):
                if not HHMM.match(b["start"]) or not HHMM.match(b["end"]):
                    errs.append(f"bad time in {b}")
        if sorted(d["day"] for d in days if isinstance(d.get("day"), int)) != list(range(1, n + 1)):
            errs.append(f"submit every day 1..{n} exactly once")
        return errs

    def plan(self):
        data, trip = self.data, self.data["trip"]
        mode = choose_mode(data)
        n = len(self.dates)

        # Notable events that fit a day's window must be scheduled (same rule as the rules planner).
        # Sent back up to twice; after that the plan is accepted and the miss stays a visible warning.
        fitting = {}
        for i, d in enumerate(self.dates):
            ev = event_block(data, d, day_window(data, i, n, mode), set(fitting))
            if ev:
                fitting[ev["place_id"]] = (i + 1, ev["start"], ev["end"])
        reminded = {"count": 0}

        def on_submit(inp):
            shape = self._check_shape(inp["days"], n)
            if shape:
                return False, {"errors": shape}, None
            lodging = inp.get("lodging_id")
            if lodging is not None and not any(p["id"] == lodging and p["kind"] == "sleep" for p in data["places"]):
                return False, {"errors": [{"code": "invalid_lodging", "detail": "choose a sleep listing or null"}]}, None
            p = build_plan(data, {"days": inp["days"], "lodging_id": inp.get("lodging_id"), "transport_mode": mode}, "claude")
            issues = validate(p, trip)
            used = {b["place_id"] for d in inp["days"] for b in d["blocks"]}
            missing = [{"code": "notable_event_missing", "level": "error" if reminded["count"] < 2 else "warning",
                        "where": pid, "detail": f"notable event fits day {day} {s_}-{e_}; schedule it then, moving that day "
                                                f"to the event's area, unless it truly cannot fit"}
                       for pid, (day, s_, e_) in fitting.items() if pid not in used]
            issues += missing
            if missing:
                reminded["count"] += 1
            # Over budget is unfixable by choosing stops when round-trip transport + lodging alone exceed it:
            # accept the plan and keep the issue visible to the traveler instead of looping until the step budget.
            b = compute(p, trip)
            fixed = sum(l["amount"] for l in b["lines"] if l["label"].startswith(("Transport", "Lodging")))
            for i in issues:
                if i["code"] == "over_budget" and fixed > b["budget"]:
                    i["level"] = "warning"
            errs = [i for i in issues if i["level"] == "error"]
            if errs:
                return False, {"errors": errs}, None
            return True, {"accepted": True, "warnings": len(issues), "known_total_usd": compute(p, trip)["total"]}, p

        areas = {}
        for p in data["places"]:
            areas[p["area"]] = areas.get(p["area"], 0) + 1
        days = [{"day": i + 1, "date": d.isoformat(), "weekday": d.strftime("%A"),
                 "earliest_start": day_window(data, i, n, mode)[0], "latest_end": day_window(data, i, n, mode)[1]}
                for i, d in enumerate(self.dates)]
        t = next((t for t in data["transport"] if t["mode"] == mode), {})
        user = json.dumps({
            "trip": {k: trip[k] for k in ("origin", "destination", "travelers", "pace", "interests")},
            "budget_usd": trip["budget"]["amount"], "budget_scope": trip["budget"]["scope"],
            "transport": {"mode": mode, "price": t.get("price")}, "days": days,
            "slot_template": [{"slot": s, "start": a, "end": b, "kind": k} for s, a, b, k in SLOTS[trip["pace"]]],
            "areas": areas, "lodging_hint": "pick a kind=sleep place id with a price in the area you use most, or null"},
            indent=1)
        return self._loop(PLAN_SYSTEM, "Plan this trip.\n" + user, READ_TOOLS + [SUBMIT_PLAN], on_submit)

    # ----- editing one day -----
    def edit(self, plan, day_no, request):
        data, trip = self.data, self.data["trip"]

        def on_submit(inp):
            if inp["day"] != day_no:
                return False, {"errors": [f"you may only change day {day_no}"]}, None
            shape = [f"bad time in {b}" for b in inp["blocks"] if not HHMM.match(b["start"]) or not HHMM.match(b["end"])]
            if shape:
                return False, {"errors": shape}, None
            fixed = [{"place_id": b["place_id"], "slot": b["slot"], "start": b["start"], "end": b["end"], "fixed": True}
                     for b in next(d for d in plan["days"] if d["day"] == day_no)["blocks"] if b.get("fixed")]
            blocks = [{**b, "fixed": any(f["place_id"] == b["place_id"] and f["start"] == b["start"] for f in fixed)}
                      for b in inp["blocks"]]
            new = replace_day(data, plan, day_no, blocks)
            new["engine"] = "claude"
            issues = check_edit(plan, new, day_no, trip)
            errs = [i for i in issues if i["level"] == "error"]
            if errs:
                return False, {"errors": errs}, None
            return True, {"accepted": True, "explanation": inp["explanation"]}, new

        day = next(d for d in plan["days"] if d["day"] == day_no)
        user = json.dumps({"request": request, "day": day_no, "date": day["date"],
                           "weekday": date.fromisoformat(day["date"]).strftime("%A"),
                           "current_blocks": [{k: b.get(k) for k in ("place_id", "place", "slot", "start", "end", "area", "kind", "fixed")}
                                              for b in day["blocks"]],
                           "budget_usd": trip["budget"]["amount"]}, indent=1)
        return self._loop(EDIT_SYSTEM, user, READ_TOOLS + [SUBMIT_DAY], on_submit)
