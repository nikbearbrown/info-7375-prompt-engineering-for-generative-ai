"""The skip checks for the evaluation set (APPROVAL.md) and the register's deferral case (REGISTER.md).

Every applicable check is recorded, in the fixed order liveness -> authorization -> location -> keyword
-> filter (Nishant U, 2026-12-12); the first is the primary reason. The location and keyword checks are
this module's own, separate from FILTER v2, so they can disagree with it.

A candidate is a dict: key, title, location, text, status (memory), per_job_status (latest saved JS4
per-job HTTP status, or None), filter_verdict, filter_rule, and optionally constructed.
"""
import re

ORDER = ("liveness", "authorization", "location", "keyword", "filter")
DEAD = (404, 410)
DSO = "ask a school international-student adviser (DSO): does this wording rule out a student on F-1 OPT?"

# Restrictions on who may work, never the benefit ("employer-sponsored retirement plan"), ads
# ("Sponsored Products") or career ("sponsor engineers") senses of "sponsor".
AUTHORIZATION = [re.compile(p, re.IGNORECASE) for p in (
    r"authori[sz]ed to work\b[^.]*\b(without|no)\b[^.]*\bsponsorship",
    r"\b(will not|won't|cannot|can't|unable to|not able to|does not|do not|doesn't|don't)\b[^.]{0,40}\bsponsor\b",
    r"\b(no|without)\s+(visa\s+|employment\s+)?sponsorship\b",
    r"\brequires?\b[^.]{0,20}\b(U\.?S\.?|United States)\s+citizenship\b",
    r"\bmust be (a|an)\s+(U\.?S\.?|United States)\s+citizen\b",
    r"\b(U\.?S\.?|United States)\s+citizens?\s+only\b",
    r"\bsecurity clearance\b",
    r"\b(green card|permanent resident)\b",
)]

US_STATES = ("AL AK AZ AR CA CO CT DE FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM "
             "NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY DC").split()
US_PART = re.compile(r"\bUnited States\b|\bUSA\b|^\s*US\b|\bRemote\s*-\s*US\b|, (" + "|".join(US_STATES) + r")\b")

# Words that match the role or skill vocabulary for the wrong reason (JS3 audit, false friends).
FALSE_FRIENDS = [
    (re.compile(r"\bAML\b"), "'AML' is anti-money laundering, not machine learning"),
    (re.compile(r"\bAds Manager\b"), "'Ads Manager' is a product name, not a role"),
]


def _sentence(text, match):
    start = text.rfind(".", 0, match.start()) + 1
    end = text.find(".", match.end())
    return text[start:end + 1 if end != -1 else len(text)].strip()


def check_liveness(c):
    code = c.get("per_job_status")
    if code in DEAD:
        return f"dead: the saved per-job check returned HTTP {code}"
    if c.get("status") != "live":
        return f"not verifiably live: memory status is {c.get('status')!r}"
    return None


def check_authorization(c):
    text = c.get("text") or ""
    for pattern in AUTHORIZATION:
        m = pattern.search(text)
        if m:
            return f"work-authorization restriction: {_sentence(text, m)!r}"
    return None


def check_location(c):
    loc = c.get("location")
    if not loc:
        return None                     # no location to read; FILTER v2's F3 handles a missing one
    parts = [p for p in loc.split(";") if p.strip()]
    if any(US_PART.search(p) for p in parts):
        return None
    return f"no US location in {loc!r}"


def check_keyword(c):
    title = c.get("title") or ""
    for pattern, why in FALSE_FRIENDS:
        if pattern.search(title):
            return f"keyword-only match in the title {title!r}: {why}"
    return None


def check_filter(c):
    if c.get("filter_verdict") == "reject":
        return f"FILTER v2 rejected it ({c.get('filter_rule') or 'rule not recorded'})"
    return None


CHECKS = {"liveness": check_liveness, "authorization": check_authorization, "location": check_location,
          "keyword": check_keyword, "filter": check_filter}


def judge(candidate):
    reasons = {}
    for name in ORDER:
        why = CHECKS[name](candidate)
        if why:
            reasons[name] = why
    checks = list(reasons)
    out = {"key": candidate.get("key"), "checks": checks, "reasons": reasons,
           "constructed": bool(candidate.get("constructed"))}
    if checks:
        out.update(outcome="skip", check=checks[0], reason=reasons[checks[0]])
        if "authorization" in reasons:
            out["escalate"] = {"to": "school international-student adviser (DSO)", "question": DSO,
                               "wording": reasons["authorization"]}
    elif candidate.get("filter_verdict") != "accept":
        out.update(outcome="defer", check=None,
                   reason=f"FILTER v2 gave no accept ({candidate.get('filter_verdict')!r}); needs my review")
    else:
        out.update(outcome="keep", check=None, reason="no skip check applied")
    return out
