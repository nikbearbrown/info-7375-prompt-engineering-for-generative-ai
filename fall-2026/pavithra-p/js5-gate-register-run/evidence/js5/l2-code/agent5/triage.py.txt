"""Triage before review (APPROVAL.md section 7): the evidence against each shortlisted posting is read first.

refuse   C1 says the posting's own URL answered 404
escalate the text states a condition only the candidate can accept (travel, office attendance with a frequency,
         relocation, a work-authorization or sponsorship restriction): it goes to the candidate, never answered here
defer    the source's own country field is not the US while the filter passed it on a US city in the text

I wrote the escalate and defer rules on 2026-12-12 after looking at the Day 2 data (PLAN.md section 6). On the 14
postings filter v1.1 kept on Day 2, the escalate rules fire on exactly two: pinterest 7697137 (office 1-2 times a
quarter) and ramp b614563f (travel up to ~50%). One-time "in person onboarding" (Figma) does not count.
"""
import re

REFUSE, ESCALATE, DEFER, REVIEW = "refuse", "escalate", "defer", "review"

ESCALATE_RULES = {
    "travel": re.compile(
        r"\b(?:willing(?:ness)?|able|required|expected|need)\s+to\s+travel\b"
        r"|\btravel(?:ling|ing)?\b[^.\n]{0,40}?(?:up to\s*~?\s*\d+\s*%|\d+\s*%|\d+\s*(?:-|to|–)\s*\d+\s*times"
        r"|\btimes (?:a|per) (?:year|quarter|month))", re.I),
    "office": re.compile(
        r"\b(?:in the office|in-office|in office|on-?site|in-person|in person)\b[^.\n]{0,80}?"
        r"\b\d+\s*(?:(?:-|to|–)\s*\d+\s*)?(?:times|days)\b", re.I),
    "relocation": re.compile(r"\b(?:must|required to|need to|willing to)\s+relocate\b|\brelocation (?:is )?required\b", re.I),
    "authorization": re.compile(
        r"\b(?:unable to|not able to|cannot|can ?not|will not|won't|do(?:es)? not)\s+(?:currently\s+)?"
        r"(?:provide\s+|offer\s+|support\s+)?(?:visa\s+|employment\s+)?sponsor"
        r"|\bwithout (?:the need for |requiring )?(?:current or future )?(?:visa |employer |immigration )?sponsorship\b"
        r"|\bmust be (?:a )?(?:U\.?S\.? )?citizen|\bsecurity clearance\b", re.I),
}
US_COUNTRIES = {"US", "USA", "United States", "United States of America"}


def escalations(text):
    """[(rule, the words around the match)] for every escalate rule the text triggers."""
    out = []
    for name, rx in ESCALATE_RULES.items():
        m = rx.search(text or "")
        if m:
            start = max(0, m.start() - 60)
            out.append((name, " ".join(text[start:m.end() + 40].split())))
    return out


def source_country(system, raw):
    """The board's own country field, or None when the board has none (Greenhouse)."""
    if not raw:
        return None
    if system == "lever":
        return raw.get("country")
    if system == "ashby":
        return ((raw.get("address") or {}).get("postalAddress") or {}).get("addressCountry")
    return None


def triage(item, description, system, raw):
    """(outcome, rule, evidence). Order: refuse, then escalate, then defer; otherwise it goes to review."""
    c1 = (item.get("checks") or {}).get("listed") or {}
    if c1.get("result") == "unsupported":
        return REFUSE, "C1 404", c1.get("reason", "")
    esc = escalations(description)
    if esc:
        return ESCALATE, ", ".join(n for n, _ in esc), " | ".join(q for _, q in esc)
    country = source_country(system, raw)
    if country and country.strip() not in US_COUNTRIES:
        return DEFER, "country field", (f"the source's country field is {country!r} while the location text is "
                                        f"{item.get('location')!r}: whether the candidate can work from the US city is not clear")
    return REVIEW, "", ""
