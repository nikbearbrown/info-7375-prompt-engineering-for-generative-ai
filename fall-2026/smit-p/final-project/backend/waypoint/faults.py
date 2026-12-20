"""Controlled-failure switches, off unless WAYPOINT_FAULT names them (comma-separated). For the course's
"predicted -> triggered -> caught -> recovered" exercise; never set in normal use.

edit_touches_other_day: after the editor (Claude or rules) returns, silently drop the last stop of a neighbouring
day, as a buggy editor would. The independent edit check must reject the proposal before any gate opens.
"""
import copy
import os


def active(name: str) -> bool:
    return name in {f.strip() for f in os.environ.get("WAYPOINT_FAULT", "").split(",") if f.strip()}


def touch_other_day(plan, day_no):
    new = copy.deepcopy(plan)
    others = [d for d in new["days"] if d["day"] != day_no and d["blocks"]]
    if not others:
        return new, None
    victim = min(others, key=lambda d: abs(d["day"] - day_no))
    dropped = victim["blocks"].pop()
    return new, f"dropped {dropped['place']} from day {victim['day']}"
