"""Hotels: SerpApi's Google Hotels engine (needs SERPAPI_KEY; free tier). Search only, never books.

Prices (checked live 2026-12-10, Kyoto Dec 11-14, 2 adults): `rate_per_night` is the nightly price and `total_rate`
the whole stay (3 nights: $174 / $523) for one room with the given adults; `extracted_lowest` includes taxes and fees
where Google lists them. Waypoint searches 2 adults per room and multiplies by the number of rooms.
"""
import hashlib
import os
from datetime import datetime, timezone

from ..net import ToolError, fetch_json

URL = "https://serpapi.com/search"


def _num(d, *keys):
    for k in keys:
        v = (d or {}).get(k)
        if isinstance(v, (int, float)) and v > 0:
            return float(v)
    return None


def parse_options(data, limit=12):
    out = []
    for p in data.get("properties") or []:
        night = _num(p.get("rate_per_night"), "extracted_lowest", "extracted_before_taxes_fees")
        total = _num(p.get("total_rate"), "extracted_lowest", "extracted_before_taxes_fees")
        gps = p.get("gps_coordinates") or {}
        if night is None or gps.get("latitude") is None:
            continue  # no price or no location: not usable for a plan
        token = p.get("property_token") or p.get("name", "")
        imgs = p.get("images") or []
        out.append({
            "id": "h-" + hashlib.sha1(token.encode()).hexdigest()[:10],
            "name": p.get("name"), "type": p.get("type") or "hotel", "description": p.get("description"),
            "per_night": night, "total": total, "lat": gps["latitude"], "lon": gps["longitude"],
            "rating": p.get("overall_rating"), "reviews": p.get("reviews"),
            "stars": p.get("extracted_hotel_class"), "location_rating": p.get("location_rating"),
            "image": imgs[0].get("thumbnail") if imgs else None, "link": p.get("link"),
            "check_in_time": p.get("check_in_time"), "check_out_time": p.get("check_out_time"),
            "amenities": (p.get("amenities") or [])[:6],
        })
        if len(out) >= limit:
            break
    return out


def search(city_label, check_in, check_out, adults_per_room):
    key = os.environ.get("SERPAPI_KEY")
    if not key:
        raise ToolError("no_key", "SERPAPI_KEY not set; hotel prices unavailable", "SerpApi")
    f = fetch_json(URL, {"engine": "google_hotels", "q": f"Hotels in {city_label}",
                         "check_in_date": check_in.isoformat(), "check_out_date": check_out.isoformat(),
                         "adults": adults_per_room, "currency": "USD", "gl": "us", "hl": "en", "api_key": key},
                   ttl_hours=12, redact=("api_key",))
    if f.data.get("error"):
        raise ToolError("not_found", f"SerpApi: {f.data['error']}", "SerpApi")
    opts = parse_options(f.data)
    if not opts:
        raise ToolError("not_found", "Google Hotels returned no priced hotels with a location", "SerpApi")
    meta = f.data.get("search_metadata") or {}
    return {"options": opts, "check_in": check_in.isoformat(), "check_out": check_out.isoformat(),
            "nights": (check_out - check_in).days, "adults_per_room": adults_per_room,
            "google_hotels_url": meta.get("google_hotels_url"), "source": "Google Hotels via SerpApi", "url": f.url,
            "retrieved_on": f.retrieved_on,
            "retrieved_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M")}
