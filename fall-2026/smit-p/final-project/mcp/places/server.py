"""Waypoint places MCP server (stdio, read-only).

Thin wrapper over Waypoint's backend: Wikivoyage listings and guide text, parsed with the same code the
trip planner uses (waypoint.providers.wikivoyage, waypoint.tripdata, waypoint.hours, waypoint.guide_search).
Every result keeps its source page, revision id and retrieval date. Every call is checked by
waypoint.policy.authorize first; there are no booking, paying or sending tools.

Run: backend/.venv/bin/python mcp/places/server.py
"""
import sys
from datetime import date
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "backend"))

from mcp.server.mcpserver import MCPServer  # noqa: E402
from mcp.server.mcpserver.exceptions import ToolError  # noqa: E402
from mcp.types import ToolAnnotations  # noqa: E402

from waypoint import tripdata  # noqa: E402
from waypoint.config import load_env  # noqa: E402
from waypoint.guide_search import search as guide_search  # noqa: E402
from waypoint.hours import parse_for_date  # noqa: E402
from waypoint.money import parse_price  # noqa: E402
from waypoint.net import ToolError as SourceError  # noqa: E402
from waypoint.policy import PermissionDenied, authorize  # noqa: E402
from waypoint.providers import geo, wikivoyage  # noqa: E402

load_env()
READ_ONLY = ToolAnnotations(read_only_hint=True, destructive_hint=False, idempotent_hint=True, open_world_hint=True)
KINDS = {"see", "do", "eat", "drink", "buy", "sleep"}
mcp = MCPServer("waypoint-places", instructions=(
    "Read-only travel-guide data from Wikivoyage (CC BY-SA 4.0). Places carry a source page, revision id and "
    "retrieval date. Hours are parsed from the guide's free text; 'unknown' means the text could not be read, "
    "never a guess. Prices are as listed, in the listed currency, not converted."))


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


def _date(s, field="date"):
    try:
        return date.fromisoformat(s)
    except (TypeError, ValueError):
        raise ValueError(f"{field} must be YYYY-MM-DD, got {s!r}")


_GUIDES = {}


def _guide(city):
    """The city's guide and its places, built the way tripdata.gather builds them (ids match the planner's)."""
    key = city.strip().lower()
    if not key:
        raise ValueError("city is empty")
    if key in _GUIDES:
        return _GUIDES[key]
    d = geo.geocode(city)
    dm = d["match"]
    typed = city.split(",")[0].strip()
    qualified = [f"{dm['name']} ({q})" for q in (dm.get("admin1"), dm.get("country")) if q and q != dm["name"]]
    g = wikivoyage.city_guide(typed, alt_names=qualified + [dm["name"]])
    cc = dm.get("country_code") or ""
    local_ccy = tripdata.COUNTRY_CURRENCY.get(cc) or ("EUR" if cc in tripdata.EURO else None)
    places, seen = [], set()
    for l in g["listings"]:
        if l["kind"] == "go":
            continue
        pid = tripdata._pid(l["page"], l["name"])
        if pid in seen:
            continue
        seen.add(pid)
        tags, relaxed = tripdata.tags_for(l)
        places.append({
            "id": pid, "name": l["name"], "kind": l["kind"],
            "area": l["page"].rsplit("/", 1)[1] if "/" in l["page"] else l["page"],
            "tags": tags, "relaxed": relaxed, "lat": l["lat"], "lon": l["lon"], "address": l["address"] or None,
            "url": l["url"], "content": l["content"], "hours_raw": l["hours_raw"], "price_raw": l["price_raw"],
            "price_listed": parse_price(l["price_raw"], local_ccy),
            "source": {"page": l["page"], "revid": l["revid"], "page_url": l["page_url"],
                       "retrieved_on": l["retrieved_on"], "license": g["license"]}})
    out = {"city": dm, "guide_title": g["title"], "pages": g["pages"], "license": g["license"],
           "sections": g["sections"], "places": places, "errors": g["errors"]}
    _GUIDES[key] = out
    return out


def _search_places(city, area, kind, interest, on, limit):
    if kind is not None and kind not in KINDS:
        raise ValueError(f"kind must be one of {sorted(KINDS)} or null")
    day = _date(on) if on else None
    g = _guide(city)
    # same filters and order as the planning agent's search_places (waypoint.claude_agent.Agent._search_places)
    ps = [p for p in g["places"] if p["kind"] != "sleep" or kind == "sleep"]
    if area:
        ps = [p for p in ps if p["area"].lower() == area.lower()]
    if kind:
        ps = [p for p in ps if p["kind"] == kind]
    if interest:
        ps = [p for p in ps if interest.lower() in p["tags"] or interest.lower() in (p["name"] + p["content"]).lower()]
    ps.sort(key=lambda p: (p["price_listed"] is None, -len(p["tags"])))
    limit = max(1, min(int(limit), 100))
    rows = []
    for p in ps[:limit]:
        row = {**p, "content": p["content"][:300]}
        if day:
            row["hours_on_date"] = {"date": day.isoformat(), **parse_for_date(p["hours_raw"], day)}
        rows.append(row)
    areas = {}
    for p in g["places"]:
        areas[p["area"]] = areas.get(p["area"], 0) + 1
    return {"city": g["city"], "guide_title": g["guide_title"], "count": len(ps), "returned": len(rows),
            "places": rows, "areas": areas, "pages": g["pages"], "license": g["license"],
            "source_errors": g["errors"]}


def _place_hours(city, place_id, on):
    day = _date(on)
    g = _guide(city)
    p = next((p for p in g["places"] if p["id"] == place_id), None)
    if p is None:
        raise ValueError(f"no place with id {place_id!r} in the {g['guide_title']} guide; use search_places for ids")
    return {"place_id": p["id"], "name": p["name"], "date": day.isoformat(), "weekday": day.strftime("%A"),
            "hours": parse_for_date(p["hours_raw"], day), "hours_raw": p["hours_raw"], "source": p["source"]}


def _search_guides(city, query, k):
    g = _guide(city)
    hits = guide_search(g["sections"], query, max(1, min(int(k), 8)))
    return {"guide_title": g["guide_title"], "license": g["license"], "passages": [
        {"heading": s["heading"], "text": s["text"], "score": s["score"], "page": s["page"], "revid": s["revid"],
         "url": s["url"], "retrieved_on": s["retrieved_on"]} for s in hits]}


@mcp.tool(annotations=READ_ONLY)
def search_places(city: str, area: str | None = None, kind: str | None = None, interest: str | None = None,
                  date: str | None = None, limit: int = 25) -> dict[str, Any]:
    """Search a city's places from its Wikivoyage guide (main page plus district pages).

    city: e.g. "Kyoto, Japan". area: a district name (see `areas` in the result). kind: see, do, eat, drink, buy
    or sleep (sleep is only returned when asked for). interest: museums, outdoors, views, history, food,
    nightlife, shows, shopping, family, or any word to match in the name/description. date: YYYY-MM-DD to
    include parsed opening hours for that day. Each place has a stable id, listed price text, and its source
    page, revision id and retrieval date.
    """
    return guarded("search_places", _search_places, city, area, kind, interest, date, limit)


@mcp.tool(annotations=READ_ONLY)
def get_place_hours(city: str, place_id: str, date: str) -> dict[str, Any]:
    """Opening hours of one place (id from search_places) on a date (YYYY-MM-DD), parsed from the guide's text.

    Status is open (with windows), closed, or unknown (text missing or unreadable): never guessed.
    """
    return guarded("place_hours", _place_hours, city, place_id, date)


@mcp.tool(annotations=READ_ONLY)
def search_guides(city: str, query: str, k: int = 3) -> dict[str, Any]:
    """Retrieve passages from the city's Wikivoyage guide (e.g. 'getting around', 'stay safe', 'climate'),
    each with page, revision id, URL and retrieval date."""
    return guarded("search_guides", _search_guides, city, query, k)


if __name__ == "__main__":
    mcp.run()
