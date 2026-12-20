"""Launch one of the mcp/ servers with its network providers replaced by SYNTHETIC data (for tests/test_mcp.py).

Usage: python tests/mcp_stubs.py <path to mcp/<name>/server.py>

Geocoding, Wikivoyage, OSRM, Open-Meteo, events and the Wikipedia notability lookup are stubbed; the
places come from the SYNTHETIC fixture fixtures/boston-lax/places.json (hand-written, not real places).
Airports use the real local CSV (no network). The test also sets WAYPOINT_NET=0, so anything that slips
past a stub fails instead of reaching the network.
"""
import json
import runpy
import sys
from datetime import date, timedelta
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))
FIX = BACKEND.parent / "fixtures" / "boston-lax"

from waypoint import notable  # noqa: E402
from waypoint.net import ToolError  # noqa: E402
from waypoint.providers import events, geo, route, weather, wikivoyage  # noqa: E402

CITIES = {  # approximate city-centre coordinates
    "boston": {"name": "Boston", "admin1": "Massachusetts", "country": "United States", "country_code": "US",
               "lat": 42.3584, "lon": -71.0598, "timezone": "America/New_York", "population": 650000},
    "los angeles": {"name": "Los Angeles", "admin1": "California", "country": "United States", "country_code": "US",
                    "lat": 34.0522, "lon": -118.2437, "timezone": "America/Los_Angeles", "population": 3900000},
}
STUB = "SYNTHETIC test stub"


def fake_geocode(query):
    m = CITIES.get(query.partition(",")[0].strip().lower())
    if not m:
        raise ToolError("not_found", f"no place called {query!r}", "Open-Meteo geocoding")
    return {"match": dict(m), "alternatives": [], "source": STUB, "url": "stub://geocode", "retrieved_on": "2026-12-07"}


def fake_city_guide(name, alt_names=(), max_pages=10):
    if name.lower() != "los angeles":
        raise ToolError("not_found", f"no Wikivoyage guide for {name!r}", "Wikivoyage")
    fx = json.loads((FIX / "places.json").read_text())
    listings = []
    for p in fx["places"]:
        h = p.get("hours") or {}
        pr = p.get("price") or {}
        page = f"Los Angeles/{p['area']}"
        listings.append({
            "kind": "eat" if "food" in p["tags"] else "see", "name": p["place"], "lat": None, "lon": None,
            "hours_raw": f"Daily {h['open']}-{h['close']}" if h.get("open") else "",
            "price_raw": f"${pr['amount']:.0f}" if pr.get("amount") else "",
            "content": f"{fx['_label']} Tags: {', '.join(p['tags'])}.", "address": "", "url": None, "section": "",
            "page": page, "revid": 1, "page_url": f"stub://{page}", "retrieved_on": h.get("retrieved_on", "2026-12-07")})
    sections = [{"heading": "Get around", "text": "SYNTHETIC: the Metro Rail connects Downtown and Hollywood. " * 3,
                 "page": "Los Angeles", "revid": 1, "url": "stub://Los_Angeles#Get_around", "retrieved_on": "2026-12-07"},
                {"heading": "Events", "text": "SYNTHETIC: the Rose Parade on New Year's Day draws huge crowds. " * 3,
                 "page": "Los Angeles", "revid": 1, "url": "stub://Los_Angeles#Events", "retrieved_on": "2026-12-07"}]
    return {"title": "Los Angeles", "pages": [{"title": "Los Angeles", "revid": 1, "url": "stub://Los_Angeles",
                                                "retrieved_on": "2026-12-07"}],
            "listings": listings, "sections": sections, "errors": [], "license": "Wikivoyage, CC BY-SA 4.0"}


def fake_drive(a, b):
    return {"distance_km": 4800.0, "duration_h": 44.0, "source": STUB, "url": "stub://osrm", "retrieved_on": "2026-12-07"}


def fake_weather(lat, lon, start, end, today=None):
    days = [{"date": (start + timedelta(days=i)).isoformat(), "observed_date": None, "tmax_c": 20.0, "tmin_c": 10.0,
             "precip_mm": 0.0, "precip_prob_pct": None} for i in range((end - start).days + 1)]
    return {"kind": "past_observed", "source": STUB, "url": "stub://weather", "retrieved_on": "2026-12-07", "days": days}


def fake_events(*args):
    start = next(x for x in args if isinstance(x, date))
    d = start.isoformat()
    return {"events": [
        {"name": "Rose Parade", "type": "Parade", "when": d, "first_date": d, "last_date": d, "time": "08:00",
         "venue": "Colorado Blvd", "address": "", "url": None, "description": STUB},
        {"name": "Watercolor workshop", "type": "Class", "when": d, "first_date": d, "last_date": d, "time": "10:00",
         "venue": "Studio", "address": "", "url": None, "description": STUB}],
        "source": STUB, "url": "stub://events", "retrieved_on": "2026-12-07"}


geo.geocode = fake_geocode
wikivoyage.city_guide = fake_city_guide
route.drive = fake_drive
weather.weather = fake_weather
events.google_events = fake_events
events.events = fake_events
notable.wikipedia_article = lambda title, lang="en": None

if __name__ == "__main__":
    runpy.run_path(sys.argv[1], run_name="__main__")
