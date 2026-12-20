"""Weather for the trip dates via Open-Meteo. Forecast when dates are within 15 days;
otherwise the same calendar dates last year, labeled as past observations (not a forecast)."""
from datetime import date, timedelta

from ..net import fetch_json

DAILY = "temperature_2m_max,temperature_2m_min,precipitation_sum,weather_code"


def weather(lat, lon, start: date, end: date, today: date | None = None):
    today = today or date.today()
    if start <= today + timedelta(days=15) and end >= today:
        f = fetch_json("https://api.open-meteo.com/v1/forecast",
                       {"latitude": lat, "longitude": lon, "daily": DAILY + ",precipitation_probability_max",
                        "timezone": "auto", "start_date": max(start, today).isoformat(),
                        "end_date": min(end, today + timedelta(days=15)).isoformat()}, ttl_hours=3)
        kind, label = "forecast", "Open-Meteo forecast"
        shift = 0
    else:
        shift = 1
        while True:  # same dates, most recent past year that has fully happened
            try:
                ps, pe = start.replace(year=start.year - shift), end.replace(year=end.year - shift)
            except ValueError:  # Feb 29
                ps, pe = start - timedelta(days=365 * shift), end - timedelta(days=365 * shift)
            if pe < today - timedelta(days=5):
                break
            shift += 1
        f = fetch_json("https://archive-api.open-meteo.com/v1/archive",
                       {"latitude": lat, "longitude": lon, "daily": DAILY, "timezone": "auto",
                        "start_date": ps.isoformat(), "end_date": pe.isoformat()}, ttl_hours=24 * 30)
        kind, label = "past_observed", f"Open-Meteo archive: same dates {ps.year} (observed, NOT a forecast)"
    d = f.data["daily"]
    days = []
    for i, t in enumerate(d["time"]):
        trip_date = date.fromisoformat(t).replace(year=date.fromisoformat(t).year + shift) if shift else date.fromisoformat(t)
        days.append({"date": trip_date.isoformat(), "observed_date": t if shift else None,
                     "tmax_c": d["temperature_2m_max"][i], "tmin_c": d["temperature_2m_min"][i],
                     "precip_mm": d["precipitation_sum"][i],
                     "precip_prob_pct": (d.get("precipitation_probability_max") or [None] * len(d["time"]))[i]})
    return {"kind": kind, "source": label, "url": f.url, "retrieved_on": f.retrieved_on, "days": days}
