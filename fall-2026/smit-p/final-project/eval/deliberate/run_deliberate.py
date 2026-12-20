"""Run the deliberate failure cases in eval/deliberate/cases.json and save the results.

Usage (from the repository root):
    backend/.venv/bin/python eval/deliberate/run_deliberate.py

No Claude and no SerpApi: the keys are blanked before anything loads, and the rules planner is forced.
Live keyless sources (Open-Meteo, Wikivoyage, OSRM) are still called for D4-D11's base trip.
The API handlers in waypoint/api.py are called directly (same code as the HTTP routes, without HTTP).
"""
from __future__ import annotations

import datetime as dt
import json
import os
import sys
from pathlib import Path

# Blank the paid keys before waypoint loads backend/.env (load_env only sets keys that are not set yet).
for k in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "SERPAPI_KEY", "TICKETMASTER_API_KEY"):
    os.environ[k] = ""
os.environ["WAYPOINT_ENGINE"] = "rules"
os.environ.pop("WAYPOINT_FAULT", None)

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))

from fastapi import HTTPException  # noqa: E402

from waypoint import api, policy, trips  # noqa: E402

# Since 2026-12-15 trips belong to the session that created them (api.py session middleware). The handlers are called
# directly here, so act as one fixed session, as a single browser would be.
api._owner.set("eval-deliberate-session")

HERE = Path(__file__).resolve().parent
SPEC = json.loads((HERE / "cases.json").read_text())


def call(fn, *a):
    try:
        return 200, fn(*a)
    except HTTPException as e:
        return e.status_code, {"detail": e.detail}


def make_trip(**over):
    t = {**SPEC["base_trip"], **over, "engine": "rules"}
    return call(api.live_create, api.LiveTripIn(**t))


def version(tid):
    return trips.TRIPS[tid]["version"]


def relax(tid, day=2):
    return call(api.live_edit, tid, api.LiveEditIn(day=day, request=f"make day {day} more relaxed", engine="rules"))


def decide(gid, decision, seen, by):
    return call(api.live_decide, gid, api.DecisionIn(decision=decision, seen_sha256=seen, by=by))


def run_case(c, base):
    n_before = len(trips.TRIPS)
    if "input" in c:
        code, body = make_trip(**c["input"])
        created = len(trips.TRIPS) - n_before
        obs = {"http": code, "trips_created": created, "detail": body.get("detail") if code != 200 else None}
        if c["id"] in ("D1",):
            ok = code == 404 and created == 0
        elif c["id"] in ("D2", "D3"):
            ok = code == 422 and created == 0
        else:  # D4
            issues = body["issues"]
            budget = body["budget"]
            facts = body["plan"]["facts"]
            counted = [l for l in budget["all_lines"] if l.get("status") == "ok"]
            unsourced = [l["label"] for l in counted
                         if not (facts.get(l.get("fact"), {}).get("source") or facts.get(l.get("fact"), {}).get("assumption"))]
            ob = [i for i in issues if i["code"] == "over_budget"]
            obs.update(total=budget["total"], budget=budget["budget"], over_budget_issue=[i["level"] for i in ob],
                       counted_lines=len(counted), counted_without_source_or_stated_assumption=unsourced,
                       unpriced=len(budget["unpriced"]))
            ok = code == 200 and bool(ob) and budget["total"] > budget["budget"] and not unsourced
        return ok, obs
    if "edit" in c:
        v0 = version(base)
        code, body = call(api.live_edit, base, api.LiveEditIn(**c["edit"], engine="rules"))
        obs = {"http": code, "status": body.get("status"), "gate_opened": bool(body.get("gate_id")),
               "message": body.get("message"), "version_before": v0, "version_after": version(base)}
        want = "bad_request" if c["id"] == "D5" else "unsupported_without_claude"
        return body.get("status") == want and not body.get("gate_id") and version(base) == v0, obs
    if "gate" in c:
        g = c["gate"]
        _, t = make_trip()  # a fresh trip per gate case, so cases cannot affect each other
        tid = t["trip_id"]
        v0 = version(tid)
        _, p = relax(tid)
        if not p.get("gate_id"):
            return False, {"setup_failed": p}
        seen = p["sha256"] if g["seen"] == "<correct>" else g["seen"]
        obs = {"version_before": v0}
        if g.get("second_proposal"):
            _, p2 = relax(tid, 3)
            if not p2.get("gate_id"):
                return False, {"setup_failed_second": p2}
            c1, r1 = decide(p["gate_id"], "approve", p["sha256"], g["by"])
            c2, r2 = decide(p2["gate_id"], "approve", p2["sha256"], g["by"])
            obs.update(first=[c1, r1.get("decision", {}).get("status")], second=[c2, r2.get("decision", {}).get("status")],
                       version_after=version(tid))
            return (r1.get("decision", {}).get("status") == "approved" and r2.get("decision", {}).get("status") == "stale_view"
                    and version(tid) == v0 + 1), obs
        code, r = decide(p["gate_id"], g["decision"], seen, g["by"])
        obs.update(http=code, status=r.get("decision", {}).get("status"), detail=r.get("detail"))
        if g.get("twice"):
            code2, r2 = decide(p["gate_id"], g["decision"], seen, g["by"])
            obs.update(second_http=code2, second_detail=r2.get("detail"), version_after=version(tid))
            return code == 200 and obs["status"] == "approved" and code2 == 404 and version(tid) == v0 + 1, obs
        obs["version_after"] = version(tid)
        if c["id"] == "D7":
            return obs["status"] == "stale_view" and version(tid) == v0, obs
        return code == 422 and version(tid) == v0, obs  # D8, D9
    if "tools" in c:
        out = {}
        for name in c["tools"]:
            try:
                policy.authorize(name)
                out[name] = "allowed"
            except policy.PermissionDenied as e:
                out[name] = f"PermissionDenied: {e}"
        return all(v.startswith("PermissionDenied") for v in out.values()), out
    raise ValueError(c["id"])


def main():
    started = dt.datetime.now(dt.timezone.utc)
    _, base = make_trip()
    base_id = base["trip_id"]
    rows = []
    for c in SPEC["cases"]:
        try:
            ok, obs = run_case(c, base_id)
        except Exception as e:  # a crash is a failed case, recorded, not hidden
            ok, obs = False, {"crashed": f"{type(e).__name__}: {e}"}
        rows.append({"id": c["id"], "what": c["what"], "pass_if": c["pass_if"], "passed": ok, "observed": obs})
        print(f"{c['id']:4} {'PASS' if ok else 'FAIL'}  {c['what']}")
    stamp = started.strftime("%Y-%m-%dT%H%MZ")
    out = HERE / "results"
    out.mkdir(exist_ok=True)
    rec = {"run_at": started.isoformat(timespec="seconds"), "engine": "rules", "claude": False, "serpapi": False,
           "passed": sum(r["passed"] for r in rows), "total": len(rows), "cases": rows}
    (out / f"{stamp}.json").write_text(json.dumps(rec, indent=1, ensure_ascii=False))
    print(f"{rec['passed']}/{rec['total']} failed safely. Saved eval/deliberate/results/{stamp}.json")


if __name__ == "__main__":
    main()
