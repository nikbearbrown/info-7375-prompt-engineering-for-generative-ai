"""Read-only tools. Offline mode serves SYNTHETIC fixtures; every call goes through policy.authorize."""
import json
import os
from pathlib import Path

from .policy import authorize

ROOT = Path(__file__).resolve().parents[2]
FIX = ROOT / "fixtures" / "boston-lax"


def offline() -> bool:
    return os.environ.get("WAYPOINT_OFFLINE", "1") == "1" or not os.environ.get("ANTHROPIC_API_KEY")


def _load(name):
    return json.loads((FIX / name).read_text())


def search_places(tag=None, area=None):
    places = _load("places.json")["places"]
    return [p for p in places if (tag is None or tag in p["tags"]) and (area is None or p["area"] == area)]


def search_flights(origin=None, destination=None, date=None):
    return _load("transport.json")["options"]


TOOLS = {"search_places": search_places, "search_flights": search_flights}


def call(name, **kwargs):
    authorize(name)
    fn = TOOLS.get(name)
    if fn is None:
        return {"error": f"tool {name!r} allowed but not implemented yet"}
    return fn(**kwargs)
