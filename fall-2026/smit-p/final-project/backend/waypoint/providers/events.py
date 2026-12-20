"""Events via Ticketmaster Discovery. Needs TICKETMASTER_API_KEY; without it returns 'no_key' honestly."""
import os

from ..net import ToolError, fetch_json


def events(lat, lon, start, end):
    key = os.environ.get("TICKETMASTER_API_KEY")
    if not key:
        raise ToolError("no_key", "events need TICKETMASTER_API_KEY (free at developer.ticketmaster.com)", "Ticketmaster")
    f = fetch_json("https://app.ticketmaster.com/discovery/v2/events.json",
                   {"apikey": key, "latLong": f"{lat},{lon}", "radius": 25, "unit": "km", "size": 20,
                    "startDateTime": f"{start.isoformat()}T00:00:00Z", "endDateTime": f"{end.isoformat()}T23:59:59Z",
                    "sort": "date,asc"}, ttl_hours=6, redact=("apikey",))
    out = []
    for e in (f.data.get("_embedded") or {}).get("events", []):
        d = e.get("dates", {}).get("start", {})
        pr = (e.get("priceRanges") or [{}])[0]
        out.append({"name": e.get("name"), "date": d.get("localDate"), "time": d.get("localTime"),
                    "venue": ((e.get("_embedded") or {}).get("venues") or [{}])[0].get("name"),
                    "price_min": pr.get("min"), "currency": pr.get("currency"), "url": e.get("url")})
    return {"events": out, "source": "Ticketmaster Discovery API", "url": f.url, "retrieved_on": f.retrieved_on}


# ---------- Google Events via SerpApi (uses SERPAPI_KEY) ----------
import re
from datetime import date as _date

MONTHS = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"]
DAY = re.compile(r"\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.? (\d{1,2})\b")
TIME = re.compile(r"\b(\d{1,2})(?::(\d{2}))?\s*([AP]M)\b", re.I)


def _year_for(mon, day, start, end, today):
    """Google gives 'Jan 7' without a year: the year that puts it inside the trip, else the next one after today."""
    for y in (start.year, end.year, today.year, today.year + 1):
        try:
            d = _date(y, mon, day)
        except ValueError:
            continue
        if start <= d <= end:
            return d
    for y in (today.year, today.year + 1):
        try:
            d = _date(y, mon, day)
        except ValueError:
            continue
        if d >= today:
            return d
    return None


def parse_when(when, start, end, today):
    """'Jan 7, 7:30 PM' / 'Sat, Jan 3 – Sun, Jan 11' -> (first_date, last_date, 'HH:MM' or None)."""
    ds = [(MONTHS.index(m.group(1).lower()[:3]) + 1, int(m.group(2))) for m in DAY.finditer(when or "")]
    if not ds:
        return None, None, None
    a = _year_for(*ds[0], start, end, today)
    b = _year_for(*ds[-1], start, end, today) if len(ds) > 1 else a
    if a and b and b < a:  # range across new year
        b = _date(b.year + 1, b.month, b.day)
    t = TIME.search(when or "")
    hhmm = None
    if t:
        h = int(t.group(1)) % 12 + (12 if t.group(3).upper() == "PM" else 0)
        hhmm = f"{h:02d}:{int(t.group(2) or 0):02d}"
    return a, b, hhmm


def google_events(city, start, end, today):
    key = os.environ.get("SERPAPI_KEY")
    if not key:
        raise ToolError("no_key", "events need SERPAPI_KEY (free at serpapi.com) or TICKETMASTER_API_KEY", "SerpApi Google Events")
    # Google's own date chips reach only this month / next month. Ask with the chip when it covers the trip,
    # then without; at most 2 searches, each cached 12 h. Results are filtered to the trip dates below.
    months_ahead = (start.year - today.year) * 12 + start.month - today.month
    chip = {0: "date:month", 1: "date:next_month"}.get(months_ahead)
    tries = ([{"htichips": chip}] if chip else []) + [{}]
    f, q = None, f"Events in {city}"
    for extra in tries:
        f = fetch_json("https://serpapi.com/search", {"engine": "google_events", "q": q, "hl": "en", "gl": "us",
                                                      **extra, "api_key": key}, ttl_hours=12, redact=("api_key",))
        if not f.data.get("error") and f.data.get("events_results"):
            break
    if f.data.get("error"):
        raise ToolError("not_found", f"SerpApi: {str(f.data['error'])[:200]}", "SerpApi Google Events")
    out = []
    for e in f.data.get("events_results") or []:
        when = (e.get("date") or {}).get("when") or (e.get("date") or {}).get("start_date") or ""
        a, b, hhmm = parse_when(when, start, end, today)
        if not a or b < start or a > end:
            continue  # not during the trip
        tickets = [t for t in e.get("ticket_info") or [] if t.get("link_type") == "tickets"]
        out.append({"name": e.get("title"), "type": e.get("type"), "when": when, "first_date": a.isoformat(),
                    "last_date": b.isoformat(), "time": hhmm, "venue": (e.get("venue") or {}).get("name"),
                    "address": ", ".join(e.get("address") or []), "url": (tickets[0]["link"] if tickets else e.get("link")),
                    "ticket_sellers": sorted({t.get("source") for t in tickets if t.get("source")}),
                    "description": (e.get("description") or "")[:300], "price_min": None, "currency": None})
    return {"events": out, "source": "Google Events via SerpApi", "url": f.url, "retrieved_on": f.retrieved_on,
            "query": q, "found_total": len(f.data.get("events_results") or []),
            "note": "Google lists mostly the coming weeks; trips further out may show few or no events"}
