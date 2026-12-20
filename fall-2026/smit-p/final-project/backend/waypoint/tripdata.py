"""Gather everything a trip needs from live sources, once, into one record.

Every provider failure is recorded in `errors` and the trip continues without that piece
(resilience): a missing source shows up as "unavailable", never as an invented value.
"""
import hashlib
import math
import os
from datetime import date, timedelta

from .hours import parse_for_date
from .money import parse_price
from .net import ToolError
from . import notable
from .providers import events as ev
from .providers import flights, fx, geo, hotels, perdiem, route, weather, wikivoyage

COUNTRY_CURRENCY = {"US": "USD", "JP": "JPY", "GB": "GBP", "CA": "CAD", "AU": "AUD", "IN": "INR", "MX": "MXN",
                    "CH": "CHF", "CN": "CNY", "KR": "KRW", "TH": "THB", "SG": "SGD", "NZ": "NZD"}
EURO = {"AT", "BE", "HR", "CY", "EE", "FI", "FR", "DE", "GR", "IE", "IT", "LV", "LT", "LU", "MT", "NL", "PT", "SK",
        "SI", "ES"}

INTEREST_WORDS = {
    "museums": ["museum", "gallery", "art", "exhibit"],
    "outdoors": ["park", "garden", "hike", "trail", "beach", "lake", "nature", "botanical", "canyon"],
    "views": ["view", "observatory", "tower", "lookout", "skyline", "summit", "pier"],
    "history": ["histor", "mission", "monument", "temple", "shrine", "castle", "palace", "capitol", "memorial", "old town"],
    "food": ["market", "food", "restaurant", "cafe", "bakery"],
    "nightlife": ["bar", "club", "nightlife", "brewery", "cocktail"],
    "shows": ["theatre", "theater", "comedy", "concert", "music", "show", "opera", "jazz", "live"],
    "shopping": ["shop", "mall", "market", "boutique", "store"],
    "family": ["zoo", "aquarium", "theme park", "children", "kids"],
}
RELAXED_WORDS = ["park", "garden", "beach", "cafe", "tea", "lake", "botanical", "spa", "view"]


def _pid(page, name):
    return "p-" + hashlib.sha1(f"{page}|{name}".encode()).hexdigest()[:8]


# Currencies with an ECB reference rate (Frankfurter) that the budget can be typed in.
BUDGET_CURRENCIES = ("USD", "EUR", "GBP", "INR", "JPY", "CAD", "AUD", "CNY", "SGD", "CHF", "MXN", "KRW", "THB",
                     "NZD", "HKD", "ZAR", "BRL")


def normalize_trip(t: dict) -> dict:
    start = date.fromisoformat(t["start_date"])
    end = date.fromisoformat(t["end_date"])
    if end < start:
        raise ValueError("end_date is before start_date")
    if (end - start).days > 13:
        raise ValueError("trips are limited to 14 days")
    # The budget may be typed in another currency. Planning and every check stay in USD: the amount is converted once,
    # at the ECB reference rate (Frankfurter), and the rate, its date and source are kept so the page can show it back.
    ccy = str(t.get("currency") or "USD").upper()
    if ccy not in BUDGET_CURRENCIES:
        raise ValueError(f"budget currency must be one of {', '.join(BUDGET_CURRENCIES)}")
    amount = float(t["budget"])
    if not 0.1 <= float(t.get("mpg", 30)) <= 1000:
        raise ValueError("mpg must be between 0.1 and 1000")
    if not 0 <= float(t.get("gas_usd_per_gal", 3.50)) <= 1000:
        raise ValueError("gas price must be between 0 and 1000")
    if amount > 1e12:
        raise ValueError("budget exceeds the supported range")
    if not amount > 0:
        raise ValueError("budget must be more than 0")
    entered = None
    budget_usd = amount
    if ccy != "USD":
        r = fx.rate(ccy, "USD")
        budget_usd = round(amount * r["rate"], 2)
        entered = {"amount": amount, "currency": ccy, "rate_to_usd": r["rate"], "rate_date": r["date"],
                   "source": r["source"], "url": r["url"], "retrieved_on": r["retrieved_on"]}
    return {
        "origin": t["origin"].strip(), "destination": t["destination"].strip(),
        "start_date": start.isoformat(), "end_date": end.isoformat(),
        "travelers": max(1, min(8, int(t.get("travelers", 1)))),
        "budget": {"amount": budget_usd, "currency": "USD", "entered": entered,
                   "scope": "whole trip, whole party: round-trip transport + lodging + listed food and activity "
                            "prices; excludes local transit, shopping, tips and anything without a listed price"},
        "pace": t.get("pace", "moderate") if t.get("pace") in {"relaxed", "moderate", "packed"} else "moderate",
        "interests": [i for i in t.get("interests", []) if i in INTEREST_WORDS] or ["museums", "food", "views"],
        "transport_mode": t.get("transport_mode", "auto"),
        "assumptions": {"mpg": float(t.get("mpg", 30)), "gas_usd_per_gal": float(t.get("gas_usd_per_gal", 3.50)),
                        "max_drive_h_per_day": float(t.get("max_drive_h_per_day", 8))},
    }


def tags_for(listing):
    hay = f"{listing['name']} {listing['content']} {listing['section']}".lower()
    tags = {i for i, words in INTEREST_WORDS.items() if any(w in hay for w in words)}
    if listing["kind"] == "eat":
        tags.add("food")
    if listing["kind"] == "drink":
        tags.add("nightlife")
    if listing["kind"] == "buy":
        tags.add("shopping")
    relaxed = any(w in hay for w in RELAXED_WORDS)
    return sorted(tags), relaxed


EVENT_MIN = 120  # assumed length when Google gives only a start time


def event_place(e, venue_place, evs, start, end, area_places=()):
    """A notable event as a schedulable place: open only on its dates, at its listed time (2 h assumed)."""
    hours = {}
    for i in range((end - start).days + 1):
        day = (start + timedelta(days=i)).isoformat()
        if e["first_date"] <= day <= e["last_date"]:
            if e["time"]:
                h, m = map(int, e["time"].split(":"))
                t2 = min(h * 60 + m + EVENT_MIN, 23 * 60 + 59)
                close = f"{t2 // 60:02d}:{t2 % 60:02d}"
                hours[day] = {"status": "open", "open": e["time"], "close": close, "windows": [[e["time"], close]],
                              "caveat": f"listed start {e['time']}; {EVENT_MIN // 60} h length assumed"}
            else:
                hours[day] = {"status": "open", "open": "10:00", "close": "21:00", "windows": [["10:00", "21:00"]],
                              "caveat": "no time listed; check the event page"}
        else:
            hours[day] = {"status": "closed", "reason": "the event is not on this date"}
    v = venue_place or {}
    if not v:
        # No venue listing: find a guide area named in the venue/address/title ("Saga-Arashiyama Station" ->
        # Arashiyama) and use the middle of that area's listings as an APPROXIMATE location.
        hay = notable.norm(" ".join(x or "" for x in (e.get("venue"), e.get("address"), e.get("name"))))
        for area in sorted({p["area"] for p in area_places if p["area"]}, key=len, reverse=True):
            if notable.norm(area) and notable.norm(area) in hay:
                pts = [p for p in area_places if p["area"] == area and p["lat"] is not None]
                if pts:
                    v = {"area": area, "lat": sum(p["lat"] for p in pts) / len(pts),
                         "lon": sum(p["lon"] for p in pts) / len(pts), "approx": True}
                break
    return {"id": "e-" + hashlib.sha1((e["name"] + e["first_date"]).encode()).hexdigest()[:8], "kind": "event",
            "name": e["name"], "lat": v.get("lat"), "lon": v.get("lon"), "hours_raw": e["when"], "price_raw": "",
            "content": f"{e.get('type') or 'Event'} at {e.get('venue') or 'venue not given'}. Why it is in the plan: "
                       f"{e['notable_reason']}.", "address": e.get("address"), "url": e.get("url"),
            "page": None, "revid": None, "page_url": evs["url"], "retrieved_on": evs["retrieved_on"],
            "source_label": f"{evs['source']} · {e['when']}", "area": v.get("area"), "tags": ["shows"], "relaxed": False,
            "price": None, "hours": hours, "notable_reason": e["notable_reason"], "event_time": e["time"],
            "location_note": ("approximate: middle of the guide's " + v["area"] + " listings") if v.get("approx") else None,
            "event_dates": [e["first_date"], e["last_date"]]}


def gather(trip_in: dict, today: date | None = None) -> dict:
    trip = normalize_trip(trip_in)
    today = today or date.today()
    errors, sources = [], []
    start, end = date.fromisoformat(trip["start_date"]), date.fromisoformat(trip["end_date"])

    def attempt(label, fn):
        try:
            return fn()
        except ToolError as e:
            errors.append({"part": label, **e.as_dict()})
            return None

    o = attempt("origin", lambda: geo.geocode(trip["origin"]))
    d = attempt("destination", lambda: geo.geocode(trip["destination"]))
    if not d:
        raise ToolError("not_found", f"could not find destination {trip['destination']!r}")
    dm = d["match"]
    sources.append({"what": "destination location", "source": d["source"], "url": d["url"], "retrieved_on": d["retrieved_on"]})
    cc = dm.get("country_code") or ""
    local_ccy = COUNTRY_CURRENCY.get(cc) or ("EUR" if cc in EURO else None)

    typed = trip["destination"].split(",")[0].strip()
    qualified = [f"{dm['name']} ({q})" for q in (dm.get("admin1"), dm.get("country")) if q and q != dm["name"]]
    guide = attempt("places & guide", lambda: wikivoyage.city_guide(typed, alt_names=qualified + [dm["name"]]))
    if guide:
        errors.extend({"part": "guide district page", **e} for e in guide["errors"])
        for p in guide["pages"]:
            sources.append({"what": f"places, hours, prices: {p['title']}", "source": f"Wikivoyage rev {p['revid']} ({guide['license']})",
                            "url": p["url"], "retrieved_on": p["retrieved_on"]})

    rates = {}

    def usd(amount, ccy):
        if ccy == "USD":
            return amount, None
        if ccy not in rates:
            rates[ccy] = attempt(f"exchange rate {ccy}", lambda: fx.rate(ccy, "USD"))
        r = rates[ccy]
        if not r:
            return None, None
        return round(amount * r["rate"], 2), r

    places = []
    if guide:
        for l in guide["listings"]:
            if l["kind"] == "go":
                continue
            pr = parse_price(l["price_raw"], local_ccy)
            price = None
            if pr:
                amt, rate = usd(pr["amount"], pr["currency"])
                if amt is not None:
                    price = {"usd": amt, "original": pr, "fx": rate}
            tags, relaxed = tags_for(l)
            area = l["page"].rsplit("/", 1)[1] if "/" in l["page"] else l["page"]
            hours = {}
            for i in range((end - start).days + 1):
                day = start + timedelta(days=i)
                hours[day.isoformat()] = parse_for_date(l["hours_raw"], day)
            places.append({"id": _pid(l["page"], l["name"]), **{k: l[k] for k in (
                "kind", "name", "lat", "lon", "hours_raw", "price_raw", "content", "address", "url", "page",
                "revid", "page_url", "retrieved_on")}, "area": area, "tags": tags, "relaxed": relaxed,
                "price": price, "hours": hours})
        seen = set()
        places = [p for p in places if not (p["id"] in seen or seen.add(p["id"]))]
    if not any(p["kind"] in {"see", "do"} for p in places):
        errors.append({"part": "places & guide", "error": "not_found", "source": "Wikivoyage",
                       "message": "the travel guide has no sightseeing listings for this destination; the itinerary will be empty"})

    ban = attempt("destination photo", lambda: wikivoyage.banner(guide["title"])) if guide else None
    w = attempt("weather", lambda: weather.weather(dm["lat"], dm["lon"], start, end, today))
    if w:
        sources.append({"what": "weather", "source": w["source"], "url": w["url"], "retrieved_on": w["retrieved_on"]})

    transport = []
    if o:
        om = o["match"]
        a, b = (om["lat"], om["lon"]), (dm["lat"], dm["lon"])
        fe = flights.flight_estimate(a, b)
        fl = {"mode": "flight", "door_to_door_h": fe["door_to_door_h"], "distance_km": fe["distance_km"],
              "time_basis": fe["basis"], "sensible": fe["sensible"],
              "price": {"status": "unavailable", "reason": "no fare source; check an airline or fare search"}}
        fr = attempt("flight fares", lambda: flights.fares(a, b, start, end, trip["travelers"], today)) if fe["sensible"] else None
        if fr:
            # Cheapest fare among those landing on the earliest date seen: a fare $5 cheaper that lands a
            # day later costs a day of the trip. The full list stays visible.
            first_day = min(o["arrive"][:10] for o in fr["options"])
            best = min((o for o in fr["options"] if o["arrive"][:10] == first_day), key=lambda o: o["price"])
            fl["arrival_local"] = best["arrive"]
            fl["chosen_fare"] = fr["options"].index(best)
            party = best["price"] if flights.PRICE_IS_PARTY_TOTAL else best["price"] * trip["travelers"]
            fl.update({"fares": fr["options"], "departure_airports": fr["departure_airports"],
                       "arrival_airports": fr["arrival_airports"], "price_insights": fr["price_insights"],
                       "google_flights_url": fr["google_flights_url"], "source": fr["source"], "url": fr["url"],
                       "retrieved_on": fr["retrieved_on"], "retrieved_at": fr["retrieved_at"]})
            if best["total_minutes"]:
                fl["door_to_door_h"] = round(best["total_minutes"] / 60 + 2.0, 1)
                fl["time_basis"] = "cheapest fare's outbound flight time (Google Flights) + 2 h airports"
            fl["price"] = {"status": "ok", "usd": round(party, 2),
                           "basis": (("cheapest" if best is fr["options"][0] else f"cheapest fare landing {first_day}") +
                                     f" round-trip economy {best['from']}→{best['to']} "
                                     f"({', '.join(best['airlines']) or 'airline not given'}, {best['stops']} stop(s)), "
                                     + (f"${best['price']:.2f} for {trip['travelers']} adult(s)" if flights.PRICE_IS_PARTY_TOTAL
                                        else f"${best['price']:.2f} x {trip['travelers']} adult(s)")
                                     + ("" if flights.PRICE_IS_PARTY_TOTAL is not None else
                                        " (NOT YET CHECKED whether Google's price is per adult or for all; counted per adult)")
                                     + f"; Google Flights price at {fr['retrieved_at']} UTC, changes often")}
            sources.append({"what": "flight fares", "source": fr["source"], "url": fr["url"], "retrieved_on": fr["retrieved_on"]})
        transport.append(fl)
        r = attempt("driving route", lambda: route.drive(a, b))
        if r:
            asm = trip["assumptions"]
            miles = r["distance_km"] * 0.621371
            fuel = round(2 * miles / asm["mpg"] * asm["gas_usd_per_gal"], 2)
            drive_days = max(1, math.ceil(r["duration_h"] / asm["max_drive_h_per_day"]))
            transport.append({"mode": "drive", "door_to_door_h": r["duration_h"], "distance_km": r["distance_km"],
                              "drive_days_each_way": drive_days, "time_basis": "OSRM driving time, no stops",
                              "source": r["source"], "url": r["url"], "retrieved_on": r["retrieved_on"],
                              "price": {"status": "ok", "usd": fuel, "assumption": True,
                                        "basis": f"fuel only, round trip: 2 x {miles:.0f} mi / {asm['mpg']:.0f} mpg x "
                                                 f"${asm['gas_usd_per_gal']:.2f}/gal (your assumptions); excludes en-route motels"}})
            sources.append({"what": "driving route", "source": r["source"], "url": r["url"], "retrieved_on": r["retrieved_on"]})
        transport.append({"mode": "train/bus", "price": {"status": "unavailable", "reason": "no keyless train or bus source"},
                          "door_to_door_h": None, "note": "see the guide's 'By train' / 'By bus' sections"})

    # Hotels (Google Hotels via SerpApi): check in on the landing day when the trip flies, else the first day.
    hot = None
    if os.environ.get("SERPAPI_KEY"):
        from .planner import choose_mode, flight_arrival
        probe = {"trip": trip, "transport": transport}
        arr = flight_arrival(probe) if choose_mode(probe) == "flight" else None
        check_in = max(start, arr[0]) if arr else start
        if check_in < end:
            hot = attempt("hotels", lambda: hotels.search(", ".join(x for x in (dm["name"], dm.get("country")) if x),
                                                          check_in, end, min(2, trip["travelers"])))
            if hot:
                sources.append({"what": "hotels", "source": hot["source"], "url": hot["url"], "retrieved_on": hot["retrieved_on"]})

    pdm = None
    if cc == "US":
        state = geo.US_STATES.get(dm.get("admin1") or "", "")
        if state:
            pdm = attempt("GSA per diem", lambda: perdiem.us_rates(dm["name"], state, start.year, start.month))
            if pdm:
                sources.append({"what": "lodging/meals ceiling (estimate)", "source": pdm["source"], "url": pdm["url"],
                                "retrieved_on": pdm["retrieved_on"]})

    import os as _os
    city_label = ", ".join(x for x in (dm["name"], dm.get("country")) if x)
    if _os.environ.get("SERPAPI_KEY"):
        evs = attempt("events", lambda: ev.google_events(city_label, start, end, today))
    else:
        evs = attempt("events", lambda: ev.events(dm["lat"], dm["lon"], start, end))
    if evs:
        sources.append({"what": "events", "source": evs["source"], "url": evs["url"], "retrieved_on": evs["retrieved_on"]})
        guide_text = notable.norm(" ".join(sec["text"] for sec in (guide["sections"] if guide else [])))
        by_name = {notable.norm(p["name"]): p for p in places}
        for e in evs["events"]:
            e["notable"], e["notable_reason"] = notable.classify(e, guide_text, cc, errors)
            if e["notable"] and e.get("first_date"):
                places.append(event_place(e, by_name.get(notable.norm(e.get("venue") or "")), evs, start, end, places))

    return {"trip": trip, "origin": o, "destination": d, "local_currency": local_ccy,
            "international": bool(o and o["match"].get("country_code") != cc),
            "places": places, "sections": guide["sections"] if guide else [],
            "guide_title": guide["title"] if guide else None,
            "weather": w, "banner": ban, "hotels": hot, "transport": transport, "perdiem": pdm, "events": evs, "fx": {k: v for k, v in rates.items() if v},
            "errors": errors, "sources": sources}
