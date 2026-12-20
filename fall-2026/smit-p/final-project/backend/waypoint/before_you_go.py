"""Before-you-go panel: weather, packing, advance bookings, local transport, events, documents.
Packing items are rules applied to the weather numbers (shown with the rule), not model output."""
import re

from .guide_search import search

BOOK = re.compile(r"reservations? (?:are |is )?(?:required|recommended|essential|needed|advised)|(?:must|should|need to) (?:be )?(?:reserved|booked)|"
                  r"book (?:ahead|in advance|early)|(?:booking|reservation|tickets?) in advance|advance (?:booking|reservation|tickets?)|"
                  r"tickets? (?:are )?(?:required|sell out)|timed[- ]entry|sells? out", re.I)


def packing(weather):
    if not weather:
        return [{"item": "check the weather yourself", "why": "weather source unavailable"}]
    days = weather["days"]
    tmax = max((d["tmax_c"] for d in days if d["tmax_c"] is not None), default=None)
    tmin = min((d["tmin_c"] for d in days if d["tmin_c"] is not None), default=None)
    rain = sum(1 for d in days if (d["precip_mm"] or 0) >= 1 or (d.get("precip_prob_pct") or 0) >= 50)
    out = [{"item": "comfortable walking shoes", "why": "every itinerary day has several stops"}]
    if tmax is not None and tmax >= 27:
        out.append({"item": "sunscreen, hat, water bottle", "why": f"highs up to {tmax:.0f}°C"})
    if tmin is not None and tmin <= 10:
        out.append({"item": "warm layer / jacket", "why": f"lows down to {tmin:.0f}°C"})
    if tmin is not None and tmin <= 0:
        out.append({"item": "gloves, hat, insulated coat", "why": f"lows below freezing ({tmin:.0f}°C)"})
    if rain:
        out.append({"item": "umbrella or rain jacket", "why": f"{rain} day(s) with rain >= 1 mm or >= 50% chance"})
    if weather["kind"] != "forecast":
        out.append({"item": "re-check the forecast 1-2 weeks before", "why": "these are last year's observations, not a forecast"})
    return out


def advance_bookings(plan, places):
    by_id = {p["id"]: p for p in places}
    out = []
    for d in plan["days"]:
        for b in d["blocks"]:
            p = by_id.get(b.get("place_id"))
            if not p or p["kind"] == "event":
                continue
            text = " ".join([p["content"], p["hours_raw"], p["price_raw"]])
            m = BOOK.search(text)
            if m:
                i = max(0, m.start() - 80)
                out.append({"day": d["day"], "place": p["name"], "quote": text[i:m.end() + 80].strip(),
                            "source": f"Wikivoyage: {p['page']} (rev {p['revid']})", "url": p["page_url"]})
    return out


def build(data, plan):
    s = data["sections"]
    tr = search(s, "get around public transit metro bus subway rail taxi", 2)
    safe = search(s, "stay safe crime scams emergency", 1)
    ev = data.get("events")
    err = next((e for e in data["errors"] if e["part"] == "events"), None)
    docs = []
    if data.get("international"):
        docs.append("International trip: check passport validity and the entry/visa rules for your passport, and the plug type and currency.")
    return {"weather": data.get("weather"), "packing": packing(data.get("weather")),
            "advance_bookings": advance_bookings(plan, data["places"]),
            "local_transport": tr, "stay_safe": safe,
            "events": ev["events"] if ev else [], "events_status": "ok" if ev else (err["message"] if err else "unavailable"),
            "documents": docs}
