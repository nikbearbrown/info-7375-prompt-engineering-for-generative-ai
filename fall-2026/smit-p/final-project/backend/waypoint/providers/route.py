"""Driving route via the public OSRM demo server (OpenStreetMap data). Keyless; paced to 1 req/s."""
from ..net import ToolError, fetch_json
from .geo import haversine_km


def drive(a, b):
    f = fetch_json(f"https://router.project-osrm.org/route/v1/driving/{a[1]},{a[0]};{b[1]},{b[0]}",
                   {"overview": "false"}, ttl_hours=24 * 7)
    if f.data.get("code") != "Ok" or not f.data.get("routes"):
        raise ToolError("not_found", f"no driving route ({f.data.get('code')})", "OSRM")
    r = f.data["routes"][0]
    km, straight = r["distance"] / 1000, haversine_km(a, b)
    # A road is never shorter than the straight line. The demo server snaps far-apart points (e.g. across an ocean)
    # to whatever road is nearest in its data and returns a short, meaningless route: reject it, do not use it.
    if straight > 50 and km < 0.95 * straight:
        raise ToolError("bad_response", f"router returned an impossible route ({km:.0f} km by road for "
                                        f"{straight:.0f} km in a straight line); no driving option", "OSRM")
    return {"distance_km": round(r["distance"] / 1000, 1), "duration_h": round(r["duration"] / 3600, 1),
            "source": "OSRM demo server (OpenStreetMap)", "url": f.url, "retrieved_on": f.retrieved_on}
