"""Gate G4 (FILTER.md A, "Location"): is the posting in the US? Returns "us", "not_us" or "unknown"."""
from __future__ import annotations

import re

from .textprep import whole_word

STATES = {
    "alabama": "al", "alaska": "ak", "arizona": "az", "arkansas": "ar", "california": "ca", "colorado": "co",
    "connecticut": "ct", "delaware": "de", "florida": "fl", "georgia": "ga", "hawaii": "hi", "idaho": "id",
    "illinois": "il", "indiana": "in", "iowa": "ia", "kansas": "ks", "kentucky": "ky", "louisiana": "la",
    "maine": "me", "maryland": "md", "massachusetts": "ma", "michigan": "mi", "minnesota": "mn",
    "mississippi": "ms", "missouri": "mo", "montana": "mt", "nebraska": "ne", "nevada": "nv",
    "new hampshire": "nh", "new jersey": "nj", "new mexico": "nm", "new york": "ny", "north carolina": "nc",
    "north dakota": "nd", "ohio": "oh", "oklahoma": "ok", "oregon": "or", "pennsylvania": "pa",
    "rhode island": "ri", "south carolina": "sc", "south dakota": "sd", "tennessee": "tn", "texas": "tx",
    "utah": "ut", "vermont": "vt", "virginia": "va", "washington": "wa", "west virginia": "wv",
    "wisconsin": "wi", "wyoming": "wy", "district of columbia": "dc",
}
CODES = set(STATES.values())
US_WORDS = ("united states", "usa", "us", "u.s.")
US_COUNTRY_VALUES = {"united states", "united states of america", "us", "usa"}
SPLIT_RE = re.compile(r";|\||/|(?<![a-z0-9])or(?![a-z0-9])")
TRAILING_CODE_RE = re.compile(r",\s*([a-z]{2})\s*$")
NORTH_AMERICA = whole_word("north america")
# Filter v1.3 (Siddi, D12, after D07 "Boston, MA (hybrid, three days a week in the office)" failed G4): a note after
# the place hid its state code from TRAILING_CODE_RE. The place is the text before the first note: an opening
# bracket, a dash or middle dot with spaces around it, or a ZIP code. Used only when the config sets
# "location_code_before_note": true, so v1.2 is unchanged.
NOTE_RE = re.compile(r"\s*[(\[]|\s+[-\u2013\u2014\u00b7]\s+|\s+\d{5}(?:-\d{4})?(?!\d)")


def place_before_note(p: str) -> str:
    """"boston, ma (hybrid, ...)" -> "boston, ma"; "austin, tx - hybrid" -> "austin, tx"; no note -> unchanged."""
    return NOTE_RE.split(p, maxsplit=1)[0].strip()


def part_place(part: str, us_place_names=(), code_before_note=False) -> str:
    """One location part, by name only. `us_place_names` is empty in filter v1 (candidate v1.1 adds US cities).
    `code_before_note` (v1.3) also reads a state code that ends the place but is followed by a note."""
    p = part.strip().lower()
    if not p:
        return "unknown"
    if any(whole_word(w).search(p) for w in (*US_WORDS, *us_place_names)):
        return "us"
    m = TRAILING_CODE_RE.search(p)
    if m and m.group(1) in CODES:
        return "us"
    if code_before_note:
        m = TRAILING_CODE_RE.search(place_before_note(p))
        if m and m.group(1) in CODES:
            return "us"
    if any(whole_word(name).search(p) for name in STATES):
        return "us"
    if "remote" in p:
        if NORTH_AMERICA.search(p):
            return "us"
        rest = re.sub(r"[^a-z]+", " ", p.replace("remote", " ")).strip()
        return "unknown" if not rest else "not_us"       # a bare "Remote" is cannot tell; "Remote - Canada" is not
    return "not_us"          # a place the rule does not recognise as US is not guessed to be US


def place_of(name: str, country, us_place_names=(), code_before_note=False) -> tuple[str, str]:
    """(place, the text that decided). A country field, when present, decides instead of the name."""
    if country:
        return ("us" if str(country).strip().lower() in US_COUNTRY_VALUES else "not_us"), f"country={country}"
    places = [(part_place(part, us_place_names, code_before_note), part.strip())
              for part in SPLIT_RE.split((name or "").lower())]
    places = [x for x in places if x[1]] or [("unknown", "")]
    for want in ("us", "unknown"):
        for pl, part in places:
            if pl == want:
                return pl, part
    return "not_us", places[0][1]


def posting_place(loc: dict, us_place_names=(), code_before_note=False) -> dict:
    """Gate G4 for a collected posting: any US entry passes; else unknown if any entry is unknown; else not_us."""
    entries = [(loc.get("name") or "", loc.get("country"))] + [(o.get("name") or "", o.get("country"))
                                                              for o in (loc.get("other") or [])]
    results = [(*place_of(n, c, us_place_names, code_before_note), n) for n, c in entries]
    for want in ("us", "unknown"):
        for pl, why, n in results:
            if pl == want:
                return {"place": pl, "decided_by": why, "entry": n}
    return {"place": "not_us", "decided_by": results[0][1], "entry": results[0][2]}
