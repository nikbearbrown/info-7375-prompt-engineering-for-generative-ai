"""Whether a posting's location fits the profile (PERSONAL.md, Catches: location). Outside the list is a catch.

A posting fits when any of its locations (the primary one and each secondary one) fits:
- an address in the United States whose region is in preferences.regions or whose city is in preferences.cities;
- location text that names one of those cities ("San Francisco", "New York City", "Seattle, WA"), or a region
  word from CITY_ALIASES ("Bay Area", "NYC");
- remote in the US: the text says remote (or anywhere) together with the US ("Remote - US", "United States
  (Remote)"), or the posting says remote and its address or country is the US (Ashby isRemote or workplaceType,
  Lever's remote US postings), or the text is exactly one of preferences.remote_locations;
- remote with no country named ("Remote"): it fits, and the line says the country is not stated.
Text that names only places outside the list, or remote outside the US, does not fit. A posting with no
location at all is a catch too ("location not stated").
"""

from __future__ import annotations

import re

from .. import providers
from .text import flat, has_word

US_WORDS = ("US", "U.S.", "USA", "U.S.A.", "United States", "North America", "Americas", "anywhere in the US")
NON_US_WORDS = ("Canada", "Mexico", "Brazil", "LATAM", "Latin America", "Europe", "EMEA", "UK", "United Kingdom",
                "London", "Ireland", "Germany", "France", "Netherlands", "Spain", "Poland", "Portugal", "India",
                "APAC", "Asia", "Singapore", "Japan", "Australia", "Israel", "Philippines", "Argentina", "Colombia")
CITY_ALIASES = {"nyc": "New York", "new york city": "New York", "manhattan": "New York", "sf": "San Francisco",
                "bay area": "San Francisco", "sf bay area": "San Francisco", "silicon valley": "San Francisco"}


def fit(posting: dict, profile: dict):
    """(True, the place that fits), (False, the places listed) or (None, "location not stated")."""
    prefs = profile["preferences"]
    regions = {r.lower() for r in prefs["regions"]}
    cities = {c.lower(): c for c in prefs["cities"]}
    remote_exact = {r.strip().lower() for r in prefs["remote_locations"]}
    places = [(posting.get("location"), posting.get("address"))]
    places += [(s.get("location"), s.get("address")) for s in posting.get("secondaryLocations") or []
               if isinstance(s, dict)]
    shown = [flat(text) for text, _ in places if isinstance(text, str) and text.strip()]
    remote_posting = (posting.get("isRemote") is True or str(posting.get("workplaceType") or "").lower() == "remote")
    bare_remote = None
    for text, address in places:
        postal = (address or {}).get("postalAddress") if isinstance(address, dict) else None
        postal = postal if isinstance(postal, dict) else {}
        if not postal and isinstance(text, str):
            postal = providers.postal(text.strip()).get("postalAddress") or {}
        country = str(postal.get("addressCountry") or "").lower()
        region = str(postal.get("addressRegion") or "").lower()
        city = str(postal.get("addressLocality") or "").strip().lower()
        label = flat(text) if isinstance(text, str) and text.strip() else (postal.get("addressLocality") or "")
        if country in ("united states", "us", "usa"):
            if region in regions:
                return True, label or postal.get("addressRegion")
            if city in cities or city in CITY_ALIASES:
                return True, label or cities.get(city) or CITY_ALIASES[city]
            if remote_posting:
                return True, f"{label or 'United States'} (remote)"
        if not isinstance(text, str) or not text.strip():
            continue
        lowered = flat(text).lower()
        if lowered in remote_exact:
            return True, flat(text)
        abroad = any(has_word(text, word) for word in NON_US_WORDS)  # "Cambridge, United Kingdom" is not Cambridge, MA
        if not abroad and country in ("", "united states", "us", "usa"):
            for piece in re.split(r"[,;/|()]| - | – ", lowered):
                piece = piece.strip()
                if piece in cities or piece in CITY_ALIASES:
                    return True, flat(text)
        if any(has_word(lowered, word) for word in ("remote", "anywhere", "distributed")):
            if any(has_word(text, word) for word in US_WORDS):
                return True, flat(text)
            if not abroad and bare_remote is None:
                bare_remote = flat(text)
        elif lowered in ("united states", "usa", "us", "u.s."):
            return True, f"{flat(text)} (no city stated)"
    if posting.get("_us_remote") is True:
        return True, "US remote (Lever: remote, country US)"
    if bare_remote is not None:
        return True, f"{bare_remote} (country not stated)"
    if not shown:
        if remote_posting:
            return True, "remote (country not stated)"
        return None, "location not stated"
    return False, "; ".join(shown)
