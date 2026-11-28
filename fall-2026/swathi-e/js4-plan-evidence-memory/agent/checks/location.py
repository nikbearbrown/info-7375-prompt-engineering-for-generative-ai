"""K3 location recomputation from alternative raw fields (EVIDENCE-MATRIX.md C3).

Greenhouse: offices[].location only (never offices[].name or location.name).
Ashby: address.postalAddress.addressCountry and secondaryLocations[].address.

US rule (PLAN.md v2.3 section 5): a case-sensitive whole-word token from
{United States, United States of America, USA, US} ("us" and "usa" do not
count); mixed US and non-US is US with both listed as evidence.
Not US (us False) only with explicit country evidence: an Ashby addressCountry
that is present and is not a US token, or a Greenhouse office location with
three or more comma-separated parts whose last part is not a US token.
Otherwise insufficient (us None): missing fields, state-only, city-only, or a
Greenhouse location with one or two parts and no US token. Never guessed.
"""

import re

_US_TOKEN = re.compile(r"(?<!\w)(?:United States of America|United States|USA|US)(?!\w)")
US, NOT_US, INSUFFICIENT = "us", "not us", "insufficient"


def _has_us_token(text):
    return bool(_US_TOKEN.search(text))


def _classify_office(location):
    if _has_us_token(location):
        return US
    parts = [part.strip() for part in location.split(",")]
    if len(parts) >= 3 and parts[-1]:
        return NOT_US
    return INSUFFICIENT


def _combine(classes):
    """Any US -> True; every value explicitly non-US -> False; otherwise None."""
    if US in classes:
        return True
    if classes and all(c == NOT_US for c in classes):
        return False
    return None


def _greenhouse(posting):
    offices = posting.get("offices")
    locations = [o.get("location") for o in offices if isinstance(o, dict)] if isinstance(offices, list) else []
    locations = [loc for loc in locations if isinstance(loc, str) and loc.strip()]
    classes = [_classify_office(loc) for loc in locations]
    evidence = {"field": "offices[].location",
                "values": [{"value": loc, "class": c} for loc, c in zip(locations, classes)]}
    return _combine(classes), evidence


def _country(holder):
    """addressCountry from holder["address"]["postalAddress"] or, failing that, holder["address"]."""
    address = holder.get("address") if isinstance(holder, dict) else None
    if not isinstance(address, dict):
        return None
    postal = address.get("postalAddress")
    country = postal.get("addressCountry") if isinstance(postal, dict) else None
    if country is None:
        country = address.get("addressCountry")
    return country.strip() if isinstance(country, str) and country.strip() else None


def _ashby(posting):
    holders = [("address", posting)]
    secondary = posting.get("secondaryLocations")
    for i, item in enumerate(secondary if isinstance(secondary, list) else []):
        holders.append((f"secondaryLocations[{i}].address", item))
    values = []
    for field, holder in holders:
        country = _country(holder)
        if country is not None:
            values.append({"field": field, "value": country, "class": US if _has_us_token(country) else NOT_US})
    evidence = {"field": "addressCountry", "values": values}
    return _combine([v["class"] for v in values]), evidence


def recompute_us(posting, provider):
    """Return {"us": True|False|None, "evidence": {...}}; None when the evidence is insufficient."""
    if provider == "greenhouse":
        us, evidence = _greenhouse(posting)
    elif provider == "ashby":
        us, evidence = _ashby(posting)
    else:
        raise ValueError(f"unknown provider: {provider!r}")
    return {"us": us, "evidence": evidence}


def compare(claim_us, recomputed):
    """Return {"result": "passed"|"failed"|"insufficient", "claim", "recomputed"}."""
    value = recomputed["us"]
    if value is None or claim_us is None:
        result = "insufficient"
    else:
        result = "passed" if claim_us is value else "failed"
    return {"result": result, "claim": claim_us, "recomputed": value}
