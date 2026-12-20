"""Trip service: gather live data, plan (Claude if available, else rules), propose edits behind the gate."""
import copy
import json
import re
import uuid
from pathlib import Path

from . import before_you_go, faults
from .budget import compute
from .config import claude_available
from .diff import diff_plans
from .edit import check_edit
from .gate import decide, open_gate
from .planner import build_plan, rules_relax, rules_selection
from .tripdata import gather
from .validator import validate

VAR = Path(__file__).resolve().parents[1] / "var"
TRIPS, GATES = {}, {}
RELAX = re.compile(r"relax|less packed|too packed|slower|lighter|calmer|fewer", re.I)


def _log(rec):
    VAR.mkdir(exist_ok=True)
    with (VAR / "decisions.jsonl").open("a") as f:
        f.write(json.dumps(rec) + "\n")


def _agent(data, client=None):
    from .claude_agent import Agent
    return Agent(data, client=client)


def create(trip_in, client=None, engine=None):
    data = gather(trip_in)
    engine = engine or ("claude" if claude_available() or client else "rules")
    run = {"engine": engine, "status": None, "trace": [], "usage": None}
    plan = None
    if engine == "claude":
        try:
            a = _agent(data, client)
            r = a.plan()
            run.update(status=r["status"], trace=a.trace, usage=a.usage)
            plan = r.get("plan")
        except Exception as e:  # API/auth failure: fall back, and say so
            run.update(status="error", error=f"{type(e).__name__}: {e}")
    if plan is None:
        if engine == "claude":
            run["fallback"] = "rules planner used because the Claude run did not produce an accepted plan"
        plan = build_plan(data, rules_selection(data), "rules")
        run["status"] = run["status"] or "done"
    if any(i["level"] == "error" for i in validate(plan, data["trip"])):
        run["status"] = "draft_with_errors"
    tid = uuid.uuid4().hex[:8]
    TRIPS[tid] = {"data": data, "plan": plan, "version": 1, "history": [], "runs": [{"kind": "plan", **run}]}
    return view(tid)


def view(tid):
    t = TRIPS[tid]
    d, p = t["data"], t["plan"]
    return {"trip_id": tid, "version": t["version"], "trip": d["trip"], "plan": p,
            "budget": compute(p, d["trip"]), "issues": validate(p, d["trip"]),
            "transport_options": d["transport"], "destination": d["destination"]["match"],
            "origin": d["origin"]["match"] if d["origin"] else None,
            "before_you_go": before_you_go.build(d, p), "sources": d["sources"], "errors": d["errors"],
            "history": t["history"], "runs": t["runs"], "claude_available": claude_available(),
            "banner": d.get("banner"), "hotels": d.get("hotels")}


def propose_edit(tid, day, request, client=None, engine=None):
    t = TRIPS[tid]
    base_version = t["version"]
    d, plan = t["data"], t["plan"]
    if day not in {x["day"] for x in plan["days"]}:
        return {"status": "bad_request", "message": f"no day {day}"}
    engine = engine or ("claude" if claude_available() or client else "rules")
    run = {"kind": "edit", "engine": engine, "day": day, "request": request}
    new = None
    if engine == "claude":
        try:
            a = _agent(d, client)
            r = a.edit(plan, day, request)
            run.update(status=r["status"], trace=a.trace, usage=a.usage)
            new = r.get("plan")
        except Exception as e:
            run.update(status="error", error=f"{type(e).__name__}: {e}")
    else:
        if not RELAX.search(request):
            run["status"] = "unsupported_without_claude"
            t["runs"].append(run)
            return {"status": run["status"], "message": "Without Claude, only 'make day N more relaxed' edits work. "
                                                        "Sign in (ant auth login) or set ANTHROPIC_API_KEY for free-form edits."}
        new = rules_relax(d, plan, day)
        run["status"] = "done"
    if new is not None and faults.active("edit_touches_other_day"):
        new, run["fault_injected"] = faults.touch_other_day(new, day)
    t["runs"].append(run)
    if new is None:
        return {"status": run["status"], "message": run.get("error") or f"edit agent stopped: {run['status']}",
                "trace": run.get("trace", [])}
    # Independent check, enforced: a proposal that breaks it never reaches the gate, whoever produced it.
    errs = [i for i in check_edit(plan, new, day, d["trip"]) if i["level"] == "error"]
    if errs:
        run["status"], run["check_errors"] = "rejected_by_checks", errs
        _log({"kind": "edit_rejected_by_checks", "trip_id": tid, "day": day, "request": request, "errors": errs,
              "fault_injected": run.get("fault_injected")})
        return {"status": "rejected_by_checks", "errors": errs, "trace": run.get("trace", []),
                "message": "The proposed change failed the independent checks (" + ", ".join(sorted({e["code"] for e in errs}))
                           + "), so no approval was opened and the trip is unchanged."}
    diff = diff_plans(plan, new)
    if not diff["changed_days"] and not diff["shared"]:
        run["status"] = "no_change"
        return {"status": "no_change", "message": "The editor found nothing to change on that day, so there is nothing to approve.",
                "trace": run.get("trace", [])}
    proposal = {"trip_id": tid, "base_version": base_version, "day": day, "request": request, "diff": diff, "plan": new}
    proposal.update(budget_before=compute(plan, d["trip"]), budget_after=compute(new, d["trip"]))
    g = open_gate(proposal)
    GATES[g["gate_id"]] = g
    return {"status": run["status"], "engine": engine, "trace": run.get("trace", []), "gate_id": g["gate_id"],
            "sha256": g["sha256"], "diff": diff, "proposed_plan": new, "checks": check_edit(plan, new, day, d["trip"]),
            "budget_before": compute(plan, d["trip"]), "budget_after": compute(new, d["trip"])}


def decide_gate(gid, decision, seen, by):
    g = GATES.get(gid)
    if g is None:
        raise KeyError("unknown or closed gate")
    r = decide(g, decision, seen, by)
    prop = g["proposal"]
    t = TRIPS[prop["trip_id"]]
    if r["status"] == "approved":
        recheck = [i for i in check_edit(t["plan"], prop["plan"], prop["day"], t["data"]["trip"]) if i["level"] == "error"]
        if t["version"] != prop["base_version"]:
            r["status"], r["detail"] = "stale_view", "trip changed since this proposal was made"
        elif recheck:  # defence in depth: checked again at approval time
            r["status"], r["detail"] = "blocked_by_checks", ", ".join(sorted({e["code"] for e in recheck}))
        else:
            t["plan"], t["version"] = copy.deepcopy(prop["plan"]), t["version"] + 1
    if r["status"] != "deferred" and r["seen_sha256"] == g["sha256"]:
        GATES.pop(gid, None)
    rec = {**r, "trip_id": prop["trip_id"], "day": prop["day"], "request": prop["request"]}
    t["history"].append(rec)
    _log(rec)
    return {"decision": rec, "trip": view(prop["trip_id"])}
