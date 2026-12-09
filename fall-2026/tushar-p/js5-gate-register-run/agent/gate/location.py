"""Location-field conflict (APPROVAL.md §2 "Location").

Compares G3's verdict (which reads the location text) with a separately supplied structured
field from the same saved posting, with the same outcomes JS4's checks/location_check.py uses
(frozen at 925ef2c2), reimplemented here so the gate does not depend on a CLI script:

Greenhouse: does offices[].name contain exactly "US"?
  G3 pass + US office -> agree; G3 fail + US office -> DISAGREE; G3 unknown + US office ->
  g3-unknown; no US office -> unresolved (absence of "US" does not prove non-US).
Ashby: address.postalAddress.addressCountry ("United States" is US).
  US + pass -> agree; US + fail -> DISAGREE; non-US + fail -> agree; non-US + pass ->
  UNRESOLVED-CONFLICT; missing -> unresolved; G3 unknown -> g3-unknown.

DISAGREE and UNRESOLVED-CONFLICT escalate. A US office tag never turns a G3 fail into a pass.
"""

US_COUNTRY = "United States"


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
        return {"field": field, "value": names, "outcome": "unresolved",
                "detail": "no office named US; absence does not prove non-US"}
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
