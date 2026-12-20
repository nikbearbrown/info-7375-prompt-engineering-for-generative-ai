"""Edit agent. Offline: a deterministic rule-based editor (NOT Claude), run through the same loop.

Supported offline requests: "relax"/"less packed"/"too packed" for one day.
Anything else returns status "unsupported_offline" instead of guessing.
"""
import copy
import re

from . import tools
from .edit import check_edit
from .loop import run_loop
from .timeutil import minutes

MEALS = {"breakfast", "lunch", "dinner"}
RELAX = re.compile(r"relax|less packed|too packed|slower|lighter", re.I)


def _hhmm(m):
    return f"{m // 60:02d}:{m % 60:02d}"


def _relax_day(plan, day_n, candidates):
    new = copy.deepcopy(plan)
    day = next(d for d in new["days"] if d["day"] == day_n)
    kept = [b for b in day["blocks"] if b.get("fixed") or b["slot"] in MEALS]
    busy = sorted((minutes(b["start"]), minutes(b["end"])) for b in kept)
    for c in candidates:
        start = max(13 * 60 + 60, minutes(c["hours"]["open"]))  # an hour after a 13:00 lunch ends
        end = start + c["duration_min"]
        if end > minutes(c["hours"]["close"]) or any(s < end and start < e for s, e in busy):
            continue
        slug = re.sub(r"[^a-z0-9]+", "-", c["place"].lower()).strip("-")
        pid, hid = f"f-{slug}-price", f"f-{slug}-hours"
        new["facts"][pid], new["facts"][hid] = c["price"], c["hours"]
        kept.append({"id": f"d{day_n}-x1", "slot": "afternoon", "start": _hhmm(start), "end": _hhmm(end),
                     "place": c["place"], "area": c["area"], "cost_fact": pid, "hours_fact": hid, "fixed": False})
        break
    day["blocks"] = sorted(kept, key=lambda b: minutes(b["start"]))
    return new


def edit_plan(plan, trip, day_n, request, max_steps=4):
    if not RELAX.search(request or ""):
        return {"status": "unsupported_offline", "engine": "offline-rules",
                "message": "Offline mode only understands 'make day N more relaxed'. Live Claude editing is not built yet."}
    if day_n not in {d["day"] for d in plan["days"]}:
        return {"status": "bad_request", "message": f"no day {day_n} in this plan"}

    def decide(state):
        if not state["observations"]:
            return {"action": "tool", "tool": "search_places", "args": {"tag": "relaxed"}}
        cands = state["observations"][-1].get("result") or []
        state["proposal"] = _relax_day(plan, day_n, cands)
        return {"action": "finish"}

    def act(state, action):
        return tools.call(action["tool"], **action.get("args", {}))

    def check(state):
        return check_edit(plan, state["proposal"], day_n, trip)

    r = run_loop(decide, act, check, max_steps)
    return {"status": r["status"], "engine": "offline-rules", "proposal": r["state"].get("proposal"),
            "trace": r["trace"], "steps": r["steps"]}
