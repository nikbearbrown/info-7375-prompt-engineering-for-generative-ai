"""Nearest airports with scheduled service, from OurAirports (public domain), trimmed to IATA-coded
large/medium airports in backend/data/airports.csv (retrieved 2026-12-07)."""
import csv
from functools import lru_cache
from pathlib import Path

from .geo import haversine_km

DATA = Path(__file__).resolve().parents[2] / "data" / "airports.csv"
SOURCE = "OurAirports (public domain), retrieved 2026-12-07"


@lru_cache(maxsize=1)
def _all():
    with open(DATA, newline="", encoding="utf-8") as f:
        return [dict(r, lat=float(r["lat"]), lon=float(r["lon"])) for r in csv.DictReader(f)]


def nearest(lat, lon, radius_km=150, limit=3):
    """Large airports within radius_km plus medium ones within 60 km, nearest first.
    Falls back to the single nearest airport of any size within 300 km. [] if none."""
    near = sorted(((haversine_km((lat, lon), (a["lat"], a["lon"])), a) for a in _all()), key=lambda t: t[0])
    large = [(d, a) for d, a in near if d <= radius_km and a["size"] == "large"]
    local = [(d, a) for d, a in near if d <= 60 and a["size"] == "medium"]  # e.g. Springfield IL's own SPI
    pick = sorted(large + local, key=lambda t: t[0])[:limit]
    if not pick:
        pick = [(d, a) for d, a in near if d <= radius_km][:1] or [t for t in near[:1] if t[0] <= 300]
    return [{"iata": a["iata"], "name": a["name"], "city": a["city"], "country": a["country"], "km": round(d)}
            for d, a in pick]
