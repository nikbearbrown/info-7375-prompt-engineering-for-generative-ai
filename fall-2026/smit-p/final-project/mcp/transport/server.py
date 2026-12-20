"""Waypoint transport MCP server (stdio, read-only).

Thin wrapper over Waypoint's backend providers: nearest airports (OurAirports, local CSV), round-trip fares
(Google Flights via SerpApi; needs SERPAPI_KEY) and driving routes (OSRM). Every call is checked by
waypoint.policy.authorize first; there are no booking, paying or sending tools.

Run: backend/.venv/bin/python mcp/transport/server.py
"""
import sys
from datetime import date
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "backend"))

from mcp.server.mcpserver import MCPServer  # noqa: E402
from mcp.server.mcpserver.exceptions import ToolError  # noqa: E402
from mcp.types import ToolAnnotations  # noqa: E402

from waypoint.config import load_env  # noqa: E402
from waypoint.net import ToolError as SourceError  # noqa: E402
from waypoint.policy import PermissionDenied, authorize  # noqa: E402
from waypoint.providers import airports, flights, geo, route  # noqa: E402

load_env()
READ_ONLY = ToolAnnotations(read_only_hint=True, destructive_hint=False, idempotent_hint=True, open_world_hint=True)
# Same shape tripdata.gather uses for a flight with no fare source.
NO_FARE = {"status": "unavailable", "reason": "no fare source; check an airline or fare search"}
mcp = MCPServer("waypoint-transport", instructions=(
    "Read-only transport facts. Fares come only from Google Flights via SerpApi and are reported as "
    "'unavailable' when there is no key or quota: never estimated. Nothing here books or holds a seat."))


def guarded(policy_name, fn, *args):
    """Authorize with Waypoint's policy, then run; source failures become clear tool errors."""
    try:
        authorize(policy_name)
    except PermissionDenied as e:
        raise ToolError(f"Denied by policy: {e}")
    try:
        return fn(*args)
    except SourceError as e:
        raise ToolError(f"{e.kind}: {e}" + (f" (source: {e.source})" if e.source else ""))
    except ValueError as e:
        raise ToolError(f"bad input: {e}")


def _date(s, field):
    try:
        return date.fromisoformat(s)
    except (TypeError, ValueError):
        raise ValueError(f"{field} must be YYYY-MM-DD, got {s!r}")


def _place(name):
    g = geo.geocode(name)
    return g["match"], g


def _nearest_airports(city):
    m, g = _place(city)
    found = airports.nearest(m["lat"], m["lon"])
    return {"city": m, "airports": found, "source": airports.SOURCE, "geocoding_source": g["source"],
            "note": None if found else "no airport with scheduled service within 300 km"}


def _flight_fares(origin, destination, depart, ret, adults):
    out_d, in_d = _date(depart, "depart"), _date(ret, "return_date")
    if in_d < out_d:
        raise ValueError("return_date is before depart")
    if not 1 <= int(adults) <= 9:
        raise ValueError("adults must be between 1 and 9")
    o, _ = _place(origin)
    d, _ = _place(destination)
    a, b = (o["lat"], o["lon"]), (d["lat"], d["lon"])
    est = flights.flight_estimate(a, b)
    base = {"origin": o, "destination": d, "estimate": est}
    if not est["sensible"]:
        return {**base, "price": {"status": "unavailable", "reason": "under 400 km apart; flying is not sensible"}}
    try:
        fr = flights.fares(a, b, out_d, in_d, int(adults), date.today())
    except SourceError as e:
        if e.kind in {"no_key", "no_quota"}:  # what the planner shows: unavailable, with the reason
            return {**base, "price": NO_FARE, "error": e.as_dict()}
        raise
    fr.pop("search_id", None)
    return {**base, "price_covers": ("all adults" if flights.PRICE_IS_PARTY_TOTAL else "one adult"), **fr}


def _drive_estimate(origin, destination):
    o, _ = _place(origin)
    d, _ = _place(destination)
    r = route.drive((o["lat"], o["lon"]), (d["lat"], d["lon"]))
    return {"origin": o, "destination": d, **r, "basis": "OSRM driving time, no stops"}


@mcp.tool(annotations=READ_ONLY)
def nearest_airports(city: str) -> dict[str, Any]:
    """Airports with scheduled service nearest a city (e.g. "Boston, MA"): large ones within 150 km plus
    medium ones within 60 km, nearest first, with distance in km. Source: OurAirports (public domain)."""
    return guarded("nearest_airports", _nearest_airports, city)


@mcp.tool(annotations=READ_ONLY)
def flight_fares(origin: str, destination: str, depart: str, return_date: str, adults: int = 1) -> dict[str, Any]:
    """Round-trip economy fares between the airports nearest two cities (Google Flights via SerpApi),
    cheapest first. Dates YYYY-MM-DD. Prices are USD for the whole party of `adults`. Without SERPAPI_KEY
    (or with no quota left) the price is reported as unavailable, never estimated. Each call may spend one
    SerpApi search (results are cached 12 h)."""
    return guarded("flight_fares", _flight_fares, origin, destination, depart, return_date, adults)


@mcp.tool(annotations=READ_ONLY)
def drive_estimate(origin: str, destination: str) -> dict[str, Any]:
    """Driving distance (km) and time (hours, no stops) between two cities, from the public OSRM server."""
    return guarded("route_drive", _drive_estimate, origin, destination)


if __name__ == "__main__":
    mcp.run()
