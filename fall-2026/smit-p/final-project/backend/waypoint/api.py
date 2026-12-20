"""FastAPI app. Run: cd backend && .venv/bin/uvicorn waypoint.api:app --reload --port 8000"""
import base64
import copy
import hashlib
import hmac
import json
import os
import secrets
import uuid
from pathlib import Path
from threading import Lock

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from .net import current_owner as _owner
from . import tools
from .agent import edit_plan
from .budget import compute
from .diff import diff_plans
from .edit import check_edit
from .gate import decide, open_gate
from .validator import validate

VAR = Path(__file__).resolve().parents[1] / "var"
VAR.mkdir(exist_ok=True)
app = FastAPI(title="Waypoint")
PLANS, GATES = {}, {}


# An unguessable session credential scopes trips and decisions to their creator.
_decisions = Lock()
_session_key = secrets.token_bytes(32)


def _signature(value):
    return hmac.new(_session_key, value.encode(), "sha256").hexdigest()


@app.middleware("http")
async def session(request: Request, call_next):
    if request.method == "POST" and request.headers.get("sec-fetch-site") == "cross-site":
        return JSONResponse({"detail": "cross-site request denied"}, status_code=403)
    password = os.getenv("WAYPOINT_PASSWORD")
    if password and request.url.path != "/api/health":
        expected = b"Basic " + base64.b64encode(("waypoint:" + password).encode())
        if not secrets.compare_digest(request.headers.get("authorization", "").encode(), expected):
            return JSONResponse({"detail": "authentication required"}, status_code=401,
                                headers={"WWW-Authenticate": 'Basic realm="Waypoint"'})
    value, _, signature = request.cookies.get("wp_session", "").partition(".")
    fresh = not value or not secrets.compare_digest(signature.encode(), _signature(value).encode())
    if fresh:
        value = secrets.token_urlsafe(32)
    credential = value + "." + _signature(value)
    owner = hashlib.sha256(credential.encode()).hexdigest()
    token = _owner.set(owner)
    try:
        response = await call_next(request)
        if fresh and request.url.path in {"/api/plan", "/api/trips"} and response.status_code == 200:
            response.set_cookie("wp_session", credential, httponly=True, samesite="strict",
                                secure=request.url.scheme == "https")
        return response
    finally:
        _owner.reset(token)


def _owned(record):
    return record is not None and _owner.get() and record.get("owner") == _owner.get()


def _log(rec):
    with (VAR / "decisions.jsonl").open("a") as f:
        f.write(json.dumps(rec) + "\n")


class TripIn(BaseModel):
    origin: str = Field("Boston, MA", max_length=200)
    destination: str = Field("Los Angeles, CA", max_length=200)
    budget: float = Field(1500, gt=0, le=1e12, allow_inf_nan=False)


class EditIn(BaseModel):
    day: int = Field(ge=1, le=14)
    request: str = Field(min_length=1, max_length=2000)


class DecisionIn(BaseModel):
    decision: str = Field(max_length=16)
    seen_sha256: str = Field(max_length=64)
    by: str = Field(min_length=1, max_length=100)


def _view(pid):
    p = PLANS[pid]
    return {"plan_id": pid, "version": p["version"], "trip": p["trip"], "plan": p["plan"],
            "budget": compute(p["plan"], p["trip"]), "issues": validate(p["plan"], p["trip"]),
            "transport_options": tools.call("search_flights"), "history": p["history"],
            "mode": "offline (synthetic fixtures)" if tools.offline() else "live"}


@app.get("/api/health")
def health():
    from .config import claude_available, load_env
    load_env()
    return {"ok": True, "claude": claude_available(),
            "optional_keys": {k: bool(os.environ.get(k)) for k in ("TICKETMASTER_API_KEY", "GSA_API_KEY", "SERPAPI_KEY")},
            "demo_fixture_mode": "POST /api/plan (synthetic Boston-LA)", "live_mode": "POST /api/trips"}


@app.post("/api/plan")
def create_plan(t: TripIn):
    if "boston" not in t.origin.lower() or "los angeles" not in t.destination.lower():
        raise HTTPException(422, "Offline mode only has synthetic data for Boston -> Los Angeles.")
    trip = json.loads((tools.FIX / "trip.json").read_text())
    trip["budget"]["amount"] = t.budget
    plan = json.loads((tools.FIX / "plan_original.json").read_text())
    pid = uuid.uuid4().hex[:8]
    PLANS[pid] = {"owner": _owner.get(), "trip": trip, "plan": plan, "version": 1, "history": []}
    return _view(pid)


@app.get("/api/plan/{pid}")
def get_plan(pid: str):
    if not _owned(PLANS.get(pid)):
        raise HTTPException(404, "unknown plan")
    return _view(pid)


@app.post("/api/plan/{pid}/edit")
def propose_edit(pid: str, e: EditIn):
    if not _owned(PLANS.get(pid)):
        raise HTTPException(404, "unknown plan")
    p = PLANS[pid]
    base_version = p["version"]
    r = edit_plan(p["plan"], p["trip"], e.day, e.request)
    if r["status"] != "done" or not r.get("proposal"):
        return {"status": r["status"], "message": r.get("message"), "engine": r.get("engine")}
    new = r["proposal"]
    errors = [i for i in check_edit(p["plan"], new, e.day, p["trip"]) if i["level"] == "error"]
    if errors:
        return {"status": "rejected_by_checks", "errors": errors}
    d = diff_plans(p["plan"], new)
    proposal = {"plan_id": pid, "base_version": base_version, "day": e.day, "request": e.request,
                "diff": d, "plan": new}
    proposal.update(budget_before=compute(p["plan"], p["trip"]), budget_after=compute(new, p["trip"]))
    g = open_gate(proposal)
    GATES[g["gate_id"]] = g
    return {"status": r["status"], "engine": r["engine"], "steps": r["steps"], "trace": r["trace"],
            "gate_id": g["gate_id"], "sha256": g["sha256"], "diff": d, "proposed_plan": new,
            "checks": check_edit(p["plan"], new, e.day, p["trip"]),
            "budget_before": compute(p["plan"], p["trip"]), "budget_after": compute(new, p["trip"])}


@app.post("/api/gate/{gid}/decide")
def decide_gate(gid: str, d: DecisionIn):
    with _decisions:
        return _offline_decide(gid, d)


def _offline_decide(gid, d):
    g = GATES.get(gid)
    if g is None or not _owned(PLANS.get(g["proposal"]["plan_id"])):
        raise HTTPException(404, "unknown or closed gate")
    try:
        r = decide(g, d.decision, d.seen_sha256, d.by)
    except ValueError as ex:
        raise HTTPException(422, str(ex))
    prop = g["proposal"]
    p = PLANS[prop["plan_id"]]
    if r["status"] == "approved":
        if p["version"] != prop["base_version"]:
            r["status"] = "stale_view"
            r["detail"] = "plan changed since this proposal was made"
        elif any(i["level"] == "error" for i in check_edit(p["plan"], prop["plan"], prop["day"], p["trip"])):
            r["status"] = "blocked_by_checks"
        else:
            p["plan"] = copy.deepcopy(prop["plan"])
            p["version"] += 1
    if r["status"] != "deferred" and r["seen_sha256"] == g["sha256"]:
        GATES.pop(gid, None)
    rec = {**r, "plan_id": prop["plan_id"], "day": prop["day"], "request": prop["request"]}
    p["history"].append(rec)
    _log(rec)
    return {"decision": rec, "plan": _view(prop["plan_id"])}


# ---------------- live trips (any city) ----------------
from datetime import date as _date, timedelta as _td

from . import trips as _trips
from .config import load_env as _load_env
from .net import ToolError as _ToolError

_load_env()


class LiveTripIn(BaseModel):
    origin: str = Field(min_length=1, max_length=200)
    destination: str = Field(min_length=1, max_length=200)
    start_date: str = (_date.today() + _td(days=30)).isoformat()
    end_date: str = (_date.today() + _td(days=33)).isoformat()
    travelers: int = Field(1, ge=1, le=8)
    budget: float = Field(1500, gt=0, le=1e12, allow_inf_nan=False)
    currency: str = Field("USD", max_length=3)  # the budget's currency; converted to USD at the ECB rate
    pace: str = Field("moderate", max_length=32)
    interests: list[str] = Field(default=["museums", "food", "views"], max_length=20)
    transport_mode: str = Field("auto", max_length=32)
    mpg: float = Field(30, ge=0.1, le=1000, allow_inf_nan=False)
    gas_usd_per_gal: float = Field(3.50, ge=0, le=1000, allow_inf_nan=False)
    engine: str | None = None  # "rules" forces the free rules planner (testing); default: Claude when configured


class LiveEditIn(BaseModel):
    day: int = Field(ge=1, le=14)
    request: str = Field(min_length=1, max_length=2000)
    engine: str | None = None  # "rules" forces the free rules editor (testing); default: Claude when configured


@app.get("/api/suggest")
def live_suggest(q: str = ""):
    """Type-ahead for the From/To fields (Open-Meteo geocoding, keyless) with each place's nearest airports."""
    from .providers import airports, geo
    try:
        items = geo.suggest(q)
    except _ToolError as e:
        return {"items": [], "error": e.as_dict()}
    for it in items:
        it["airports"] = [a["iata"] for a in airports.nearest(it.pop("lat"), it.pop("lon"))]
    return {"items": items, "source": "Open-Meteo geocoding (GeoNames); airports: OurAirports"}


@app.post("/api/trips")
def live_create(t: LiveTripIn):
    try:
        d = t.model_dump()
        eng = d.pop("engine", None)
        if eng not in (None, "rules", "claude"):
            raise ValueError("engine must be 'rules' or 'claude'")
        result = _trips.create(d, engine=eng)
        _trips.TRIPS[result["trip_id"]]["owner"] = _owner.get()
        return result
    except ValueError as e:
        raise HTTPException(422, str(e))
    except _ToolError as e:
        raise HTTPException(502 if e.kind not in {"not_found"} else 404, str(e))


@app.get("/api/trips/{tid}")
def live_get(tid: str):
    if not _owned(_trips.TRIPS.get(tid)):
        raise HTTPException(404, "unknown trip (trips are in memory; restarting the backend clears them)")
    return _trips.view(tid)


@app.post("/api/trips/{tid}/edit")
def live_edit(tid: str, e: LiveEditIn):
    if not _owned(_trips.TRIPS.get(tid)):
        raise HTTPException(404, "unknown trip")
    if e.engine not in (None, "rules", "claude"):
        raise HTTPException(422, "engine must be 'rules' or 'claude'")
    return _trips.propose_edit(tid, e.day, e.request, engine=e.engine)


@app.post("/api/trips/gate/{gid}/decide")
def live_decide(gid: str, d: DecisionIn):
    try:
        with _decisions:
            gate = _trips.GATES.get(gid)
            if not gate or not _owned(_trips.TRIPS.get(gate["proposal"]["trip_id"])):
                raise HTTPException(404, "unknown or closed gate")
            return _trips.decide_gate(gid, d.decision, d.seen_sha256, d.by)
    except KeyError as e:
        raise HTTPException(404, str(e))
    except ValueError as e:
        raise HTTPException(422, str(e))
