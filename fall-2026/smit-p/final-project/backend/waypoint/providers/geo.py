"""Geocoding via Open-Meteo (GeoNames data). Keyless."""
from ..net import ToolError, fetch_json

URL = "https://geocoding-api.open-meteo.com/v1/search"


def geocode(query: str):
    """'Los Angeles, CA' -> best match + alternatives. Qualifier after the comma filters admin1/country."""
    name, _, qual = query.partition(",")
    name, qual = name.strip(), qual.strip().lower()
    if not name:
        raise ToolError("not_found", "empty place name")
    f = fetch_json(URL, {"name": name, "count": 10, "language": "en", "format": "json"}, ttl_hours=24 * 30)
    res = f.data.get("results") or []
    if not res:
        raise ToolError("not_found", f"no place called {name!r}", "Open-Meteo geocoding")

    def fits(r):
        if not qual:
            return True
        hay = " ".join(str(r.get(k, "")) for k in ("admin1", "country", "country_code")).lower()
        return qual in hay or (len(qual) == 2 and qual.upper() == US_STATES.get(r.get("admin1", ""), ""))

    pool = [r for r in res if fits(r)] or res
    pool.sort(key=lambda r: -(r.get("population") or 0))
    pick = lambda r: {"name": r["name"], "admin1": r.get("admin1"), "country": r.get("country"),
                      "country_code": r.get("country_code"), "lat": r["latitude"], "lon": r["longitude"],
                      "timezone": r.get("timezone"), "population": r.get("population")}
    return {"match": pick(pool[0]), "alternatives": [pick(r) for r in pool[1:4]],
            "source": "Open-Meteo geocoding (GeoNames)", "url": f.url, "retrieved_on": f.retrieved_on}


def suggest(prefix: str, limit=6):
    """Places whose name starts with `prefix`, most populous first, for type-ahead. Each `value`
    is written so geocode() picks that same place back ("Portland, OR", "Kyoto, Kyoto")."""
    name = prefix.partition(",")[0].strip()
    if len(name) < 2:
        return []
    f = fetch_json(URL, {"name": name, "count": 20, "language": "en", "format": "json"}, ttl_hours=24 * 30)
    out, seen = [], set()
    for r in sorted(f.data.get("results") or [], key=lambda r: -(r.get("population") or 0)):
        st = US_STATES.get(r.get("admin1") or "") if r.get("country_code") == "US" else None
        # US: "Name, ST". Elsewhere "Name, Country" for the country's most populous match (geocode picks
        # that one back), else "Name, Region" to pin a smaller namesake.
        value = f"{r['name']}, {st or r.get('country') or ''}".rstrip(", ")
        if value in seen and not st and r.get("admin1"):
            value = f"{r['name']}, {r['admin1']}"
        if value in seen:
            continue
        seen.add(value)
        label = ", ".join(x for x in (r["name"], r.get("admin1"), r.get("country")) if x)
        out.append({"value": value, "label": label, "country_code": r.get("country_code"),
                    "population": r.get("population"), "lat": r["latitude"], "lon": r["longitude"]})
        if len(out) >= limit:
            break
    return out


US_STATES = {"Alabama": "AL", "Alaska": "AK", "Arizona": "AZ", "Arkansas": "AR", "California": "CA", "Colorado": "CO",
             "Connecticut": "CT", "Delaware": "DE", "District of Columbia": "DC", "Florida": "FL", "Georgia": "GA",
             "Hawaii": "HI", "Idaho": "ID", "Illinois": "IL", "Indiana": "IN", "Iowa": "IA", "Kansas": "KS",
             "Kentucky": "KY", "Louisiana": "LA", "Maine": "ME", "Maryland": "MD", "Massachusetts": "MA",
             "Michigan": "MI", "Minnesota": "MN", "Mississippi": "MS", "Missouri": "MO", "Montana": "MT",
             "Nebraska": "NE", "Nevada": "NV", "New Hampshire": "NH", "New Jersey": "NJ", "New Mexico": "NM",
             "New York": "NY", "North Carolina": "NC", "North Dakota": "ND", "Ohio": "OH", "Oklahoma": "OK",
             "Oregon": "OR", "Pennsylvania": "PA", "Rhode Island": "RI", "South Carolina": "SC", "South Dakota": "SD",
             "Tennessee": "TN", "Texas": "TX", "Utah": "UT", "Vermont": "VT", "Virginia": "VA", "Washington": "WA",
             "West Virginia": "WV", "Wisconsin": "WI", "Wyoming": "WY"}


def haversine_km(a, b):
    from math import asin, cos, radians, sin, sqrt
    la1, lo1, la2, lo2 = map(radians, (a[0], a[1], b[0], b[1]))
    h = sin((la2 - la1) / 2) ** 2 + cos(la1) * cos(la2) * sin((lo2 - lo1) / 2) ** 2
    return 2 * 6371.0 * asin(sqrt(h))
