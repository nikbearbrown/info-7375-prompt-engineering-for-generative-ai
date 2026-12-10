"""Location-field conflict (APPROVAL.md §2 "Location"; APPROVAL-AMENDMENT-1 §4).

Compares G3's verdict (which reads the location text) with a separately supplied structured
field from the same saved posting. Started from the outcomes of JS4's checks/location_check.py
(frozen at 925ef2c2); the Greenhouse "no US office" outcome was changed by APPROVAL-AMENDMENT-1 §4:

Greenhouse: does offices[].name contain exactly "US"?
  G3 pass + US office -> agree; G3 fail + US office -> DISAGREE; G3 unknown + US office ->
  g3-unknown.
  No US office, and at least one office names another country (office_country):
    G3 pass -> UNRESOLVED-CONFLICT (amendment §4); G3 fail -> agree.
  Offices missing or uninformative -> unresolved (absence of "US" does not prove non-US).
Ashby: address.postalAddress.addressCountry ("United States" is US).
  US + pass -> agree; US + fail -> DISAGREE; non-US + fail -> agree; non-US + pass ->
  UNRESOLVED-CONFLICT; missing -> unresolved; G3 unknown -> g3-unknown.

DISAGREE and UNRESOLVED-CONFLICT escalate. A US office tag never turns a G3 fail into a pass.
"""

import re

US_COUNTRY = "United States"

# APPROVAL-AMENDMENT-1 §4 (2026-12-08): when G3 passes on US text and the structured office field
# points only to another country, that is a conflict (escalate). An office name "points to a
# country" only if it names one of these countries. Anything else is uninformative, including
# "Remote", "Global", empty names and two-letter prefixes such as "IN-Bengaluru" (IN/CA/... are
# also US state codes, so a prefix alone does not point to a country).
_NON_US_COUNTRIES = (
    "Argentina", "Australia", "Austria", "Belgium", "Brazil", "Bulgaria", "Canada", "Chile", "China", "Colombia",
    "Croatia", "Czech Republic", "Czechia", "Denmark", "Egypt", "Estonia", "Finland", "France", "Germany", "Greece",
    "Hong Kong", "Hungary", "India", "Indonesia", "Ireland", "Israel", "Italy", "Japan", "Kenya", "Latvia",
    "Lithuania", "Luxembourg", "Malaysia", "Mexico", "Netherlands", "New Zealand", "Nigeria", "Norway", "Pakistan",
    "Peru", "Philippines", "Poland", "Portugal", "Romania", "Serbia", "Singapore", "Slovakia", "Slovenia",
    "South Africa", "South Korea", "Korea", "Spain", "Sweden", "Switzerland", "Taiwan", "Thailand", "Turkey",
    "Ukraine", "United Arab Emirates", "UAE", "United Kingdom", "UK", "England", "Scotland", "Vietnam")
_NON_US_RE = re.compile(r"\b(?:" + "|".join(re.escape(c) for c in _NON_US_COUNTRIES) + r")\b")


def office_country(name) -> str | None:
    """'US', another country's name/code, or None if the office name is uninformative."""
    if not isinstance(name, str) or not name.strip():
        return None
    if name.strip() in ("US", "USA", "United States") or name.startswith("US-"):
        return "US"
    m = _NON_US_RE.search(name)
    return m.group(0) if m else None


def location_check(provider: str, job: dict, g3: str) -> dict:
    if provider == "greenhouse":
        offices = job.get("offices")
        field = "offices[].name"
        if not isinstance(offices, list):
            return {"field": field, "value": None, "outcome": "unresolved", "detail": "offices missing"}
        names = [o.get("name") for o in offices if isinstance(o, dict)]
        if "US" in names:
            outcome = {"pass": "agree", "fail": "DISAGREE"}.get(g3, "g3-unknown")
            return {"field": field, "value": names, "outcome": outcome, "detail": f"office US; G3 {g3}"}
        countries = [office_country(n) for n in names]
        informative = [c for c in countries if c is not None]
        if informative and g3 == "pass":
            return {"field": field, "value": names, "outcome": "UNRESOLVED-CONFLICT",
                    "detail": f"G3 pass on US location text, but the office field points only to {sorted(set(informative))}"}
        if informative and g3 == "fail":
            return {"field": field, "value": names, "outcome": "agree",
                    "detail": f"G3 fail and offices point to {sorted(set(informative))}"}
        return {"field": field, "value": names, "outcome": "unresolved",
                "detail": "office field missing or uninformative; absence of US does not prove non-US"}
    address = job.get("address")
    postal = address.get("postalAddress") if isinstance(address, dict) else None
    country = postal.get("addressCountry") if isinstance(postal, dict) else None
    field = "address.postalAddress.addressCountry"
    if not isinstance(country, str) or not country:
        return {"field": field, "value": None, "outcome": "unresolved", "detail": "addressCountry missing"}
    if g3 not in ("pass", "fail"):
        return {"field": field, "value": country, "outcome": "g3-unknown", "detail": f"G3 {g3}"}
    if country == US_COUNTRY:
        outcome = "agree" if g3 == "pass" else "DISAGREE"
    else:
        outcome = "agree" if g3 == "fail" else "UNRESOLVED-CONFLICT"
    return {"field": field, "value": country, "outcome": outcome, "detail": f"addressCountry {country!r}; G3 {g3}"}
