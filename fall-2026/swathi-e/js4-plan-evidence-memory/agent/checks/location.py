"""K3 location recomputation from alternative raw fields (EVIDENCE-MATRIX.md C3).

Greenhouse: offices[].location / offices[].name, never location.name.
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


def recompute_us(posting, provider):
    """Return {"us": True|False|None, "evidence": {...}}; None when the evidence is insufficient."""
    raise NotImplementedError


def compare(claim_us, recomputed):
    """Return {"result": "passed"|"failed"|"insufficient", "claim", "recomputed"}."""
    raise NotImplementedError
