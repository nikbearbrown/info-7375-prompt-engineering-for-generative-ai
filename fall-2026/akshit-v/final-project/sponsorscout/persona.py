"""CONTRACT §4: the persona and the G0 checks. Only fictional personas are used."""
import datetime as dt
import json
from pathlib import Path

from sponsorscout import util

LOCATIONS_KEY = "exclude_posting_location_patterns"     # "the excluded-location list" in CONTRACT §4


def load(path):
    """(persona dict or None, sha256 or None, [problems])."""
    p = Path(path)
    if not p.exists():
        return None, None, [f"persona file is missing: {path}"]
    raw = p.read_bytes()
    try:
        persona = json.loads(raw.decode("utf-8"))
    except (ValueError, UnicodeDecodeError) as e:
        return None, util.sha256_bytes(raw), [f"persona file does not parse: {e}"]
    if not isinstance(persona, dict):
        return None, util.sha256_bytes(raw), ["persona file is not a JSON object"]
    return persona, util.sha256_bytes(raw), []


def g0_problems(persona: dict, today: dt.date) -> list:
    """Every reason G0 must stop the run (empty list = the checks pass; I still have to approve)."""
    out = []
    if persona.get("needs_sponsorship") is not True:              # TC-37: missing, or the string "yes"
        out.append(f"needs_sponsorship must be true (found {persona.get('needs_sponsorship')!r})")
    locs = persona.get(LOCATIONS_KEY)
    if not isinstance(locs, list) or not locs or not all(isinstance(x, str) for x in locs):
        out.append(f"the excluded-location list ({LOCATIONS_KEY}) is missing")
    try:
        end = dt.date.fromisoformat(str(persona.get("opt_end_date")))
        if end < today:
            out.append(f"OPT end date {end} is already in the past")
    except ValueError:
        out.append(f"opt_end_date is missing or not a date: {persona.get('opt_end_date')!r}")
    return out


def timeline(persona: dict) -> dict:
    return {"name": persona.get("name"), "fictional": persona.get("_fictional"), "graduation": persona.get("graduation"),
            "visa": persona.get("visa"), "opt_start_date": persona.get("opt_start_date"),
            "opt_end_date": persona.get("opt_end_date"), "needs_sponsorship": persona.get("needs_sponsorship"),
            "excluded_locations": persona.get(LOCATIONS_KEY)}
