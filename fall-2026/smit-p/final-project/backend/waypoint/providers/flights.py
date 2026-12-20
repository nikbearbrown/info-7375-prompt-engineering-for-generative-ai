"""Flights.
Fares: SerpApi's Google Flights engine (needs SERPAPI_KEY; free tier). Without a key, or when the search
fails, the fare is reported as unavailable: never guessed.
Time: when no fare search ran, an ESTIMATE from great-circle distance: distance / 800 km/h + 3 h airports."""
import os

from ..net import ToolError, fetch_json
from . import airports
from .geo import haversine_km

URL = "https://serpapi.com/search"
# Whether Google Flights' `price` covers all `adults` or one. Set from a live check (see FRICTIONAL.md).
PRICE_IS_PARTY_TOTAL = True  # checked live 2026-12-07: BOS-KIX 2 adults $2182 = 2 x $1091 (1 adult), same flights


def flight_estimate(a, b):
    km = haversine_km(a, b)
    return {"distance_km": round(km), "door_to_door_h": round(km / 800 + 3.0, 1),
            "basis": "estimate: great-circle km / 800 km/h + 3 h airports", "sensible": km >= 400}


def _leg(l):
    dep, arr = l.get("departure_airport") or {}, l.get("arrival_airport") or {}
    return {"airline": l.get("airline"), "flight_number": l.get("flight_number"),
            "from": dep.get("id"), "depart": dep.get("time"), "to": arr.get("id"), "arrive": arr.get("time"),
            "minutes": l.get("duration")}


def parse_options(data, limit=5):
    """best_flights + other_flights -> options, cheapest first. Options without a price are dropped."""
    out = []
    for group, items in (("best", data.get("best_flights") or []), ("other", data.get("other_flights") or [])):
        for it in items:
            if not isinstance(it.get("price"), (int, float)):
                continue
            legs = [_leg(l) for l in it.get("flights") or []]
            if not legs:
                continue
            out.append({"price": float(it["price"]), "group": group,
                        "airlines": sorted({l["airline"] for l in legs if l["airline"]}),
                        "stops": len(legs) - 1, "total_minutes": it.get("total_duration"),
                        "depart": legs[0]["depart"], "arrive": legs[-1]["arrive"],
                        "from": legs[0]["from"], "to": legs[-1]["to"], "legs": legs,
                        "layovers": [{"airport": x.get("id"), "minutes": x.get("duration"),
                                      "overnight": bool(x.get("overnight"))} for x in it.get("layovers") or []]})
    out.sort(key=lambda o: (o["price"], o["total_minutes"] or 0))
    return out[:limit]


def fares(a, b, outbound, inbound, adults, today):
    """Round-trip economy fares between the airports nearest a and b. Raises ToolError (no_key, not_found...)."""
    key = os.environ.get("SERPAPI_KEY")
    if not key:
        raise ToolError("no_key", "fares need SERPAPI_KEY (free tier at serpapi.com)", "SerpApi Google Flights")
    dep, arr = airports.nearest(*a), airports.nearest(*b)
    if not dep or not arr:
        raise ToolError("not_found", "no airport with scheduled service within 300 km of "
                        + ("the origin" if not dep else "the destination"), "OurAirports")
    if {x["iata"] for x in dep} & {x["iata"] for x in arr}:
        raise ToolError("not_found", "origin and destination share an airport; flying makes no sense", "OurAirports")
    params = {"engine": "google_flights", "departure_id": ",".join(x["iata"] for x in dep),
              "arrival_id": ",".join(x["iata"] for x in arr), "outbound_date": outbound.isoformat(),
              "return_date": inbound.isoformat(), "type": "1", "travel_class": "1", "adults": int(adults),
              "currency": "USD", "hl": "en", "gl": "us", "api_key": key}
    # 12 h cache: repeated plans of the same trip spend no searches (SerpApi's own 1 h cache is free too)
    f = fetch_json(URL, params, ttl_hours=12, redact=("api_key",))
    d = f.data
    if d.get("error"):
        raise ToolError("not_found", f"SerpApi: {str(d['error'])[:200]}", "SerpApi Google Flights")
    opts = parse_options(d, limit=8)
    if not opts:
        raise ToolError("not_found", "Google Flights returned no priced options for these dates", "SerpApi Google Flights")
    meta = d.get("search_metadata") or {}
    pi = d.get("price_insights") or {}
    return {"options": opts, "departure_airports": dep, "arrival_airports": arr, "adults": int(adults),
            "price_insights": {k: pi.get(k) for k in ("lowest_price", "price_level", "typical_price_range") if k in pi},
            "google_flights_url": meta.get("google_flights_url"), "search_id": meta.get("id"),
            "source": "Google Flights via SerpApi", "url": f.url, "retrieved_on": f.retrieved_on, "retrieved_at": f.retrieved_at,
            "cached": f.cached, "airports_source": airports.SOURCE}
