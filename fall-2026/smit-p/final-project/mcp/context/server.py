"""Waypoint context MCP server (stdio, read-only).

Thin wrapper over Waypoint's backend: weather for trip dates (Open-Meteo forecast, or the same dates last
year labeled as past observations) and events during the trip (Google Events via SerpApi, or Ticketmaster),
each with Waypoint's notability flag (waypoint.notable.classify). Every call is checked by
waypoint.policy.authorize first; there are no booking, paying or sending tools.

Run: backend/.venv/bin/python mcp/context/server.py
"""
import os
import sys
from datetime import date
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "backend"))

from mcp.server.mcpserver import MCPServer  # noqa: E402
from mcp.server.mcpserver.exceptions import ToolError  # noqa: E402
from mcp.types import ToolAnnotations  # noqa: E402

from waypoint import notable  # noqa: E402
from waypoint.config import load_env  # noqa: E402
from waypoint.net import ToolError as SourceError  # noqa: E402
from waypoint.policy import PermissionDenied, authorize  # noqa: E402
from waypoint.providers import events as ev  # noqa: E402
from waypoint.providers import geo, weather as wx, wikivoyage  # noqa: E402

load_env()
READ_ONLY = ToolAnnotations(read_only_hint=True, destructive_hint=False, idempotent_hint=True, open_world_hint=True)
MAX_DAYS = 14  # same limit as a Waypoint trip (tripdata.normalize_trip)
mcp = MCPServer("waypoint-context", instructions=(
    "Read-only trip context. Weather outside the 15-day forecast range is last year's observed weather for the "
    "same dates, labeled as such. Events carry Waypoint's notability rule: notable only with its own Wikipedia "
    "article or a mention in the Wikivoyage guide."))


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


def _range(start, end):
    try:
        a, b = date.fromisoformat(start), date.fromisoformat(end)
    except (TypeError, ValueError):
        raise ValueError(f"start and end must be YYYY-MM-DD, got {start!r}, {end!r}")
    if b < a:
        raise ValueError("end is before start")
    if (b - a).days >= MAX_DAYS:
        raise ValueError(f"at most {MAX_DAYS} days")
    return a, b


def _weather(city, start, end):
    a, b = _range(start, end)
    m = geo.geocode(city)["match"]
    return {"city": m, **wx.weather(m["lat"], m["lon"], a, b, date.today())}


def _events(city, start, end):
    a, b = _range(start, end)
    m = geo.geocode(city)["match"]
    cc = m.get("country_code") or ""
    errors = []
    # Same source choice as tripdata.gather: Google Events when SERPAPI_KEY is set, else Ticketmaster.
    try:
        if os.environ.get("SERPAPI_KEY"):
            evs = ev.google_events(", ".join(x for x in (m["name"], m.get("country")) if x), a, b, date.today())
        else:
            evs = ev.events(m["lat"], m["lon"], a, b)
    except SourceError as e:
        if e.kind in {"no_key", "no_quota"}:
            return {"city": m, "status": "unavailable", "reason": str(e), "error": e.as_dict()}
        raise
    # The guide text for rule (b) of the notability check: the main Wikivoyage page's sections, as in gather.
    guide_text = ""
    try:
        typed = city.split(",")[0].strip()
        qualified = [f"{m['name']} ({q})" for q in (m.get("admin1"), m.get("country")) if q and q != m["name"]]
        g = wikivoyage.city_guide(typed, alt_names=qualified + [m["name"]])
        guide_text = notable.norm(" ".join(s["text"] for s in g["sections"]))
    except SourceError as e:
        errors.append({"part": "guide (for notability)", **e.as_dict()})
    for e in evs["events"]:
        e["notable"], e["notable_reason"] = notable.classify(e, guide_text, cc, errors)
    return {"city": m, "status": "ok", **evs, "errors": errors,
            "notability_rule": "notable = not a routine format AND (own Wikipedia article OR named in the "
                               "Wikivoyage guide); only notable events are scheduled by Waypoint"}


@mcp.tool(annotations=READ_ONLY)
def weather(city: str, start: str, end: str) -> dict[str, Any]:
    """Daily weather for a city between start and end (YYYY-MM-DD, at most 14 days): max/min °C, precipitation.
    Within 15 days it is the Open-Meteo forecast; further out it is the same dates in the most recent past
    year, labeled past_observed (NOT a forecast)."""
    return guarded("weather_forecast", _weather, city, start, end)


@mcp.tool(annotations=READ_ONLY)
def events(city: str, start: str, end: str) -> dict[str, Any]:
    """Events in a city between start and end (YYYY-MM-DD, at most 14 days), each with `notable` and
    `notable_reason` from Waypoint's notability rule. Uses Google Events via SerpApi when SERPAPI_KEY is set
    (spends up to 2 searches, cached 12 h), else Ticketmaster; without either key the result is unavailable."""
    return guarded("search_events", _events, city, start, end)


if __name__ == "__main__":
    mcp.run()
