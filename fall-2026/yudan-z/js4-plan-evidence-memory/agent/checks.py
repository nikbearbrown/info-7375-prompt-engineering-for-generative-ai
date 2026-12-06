"""The checks of PLAN §6 / EVIDENCE.md. Each one reads the SOURCE (the raw board response) by its own code,
deliberately not by the functions that produced the claim (agent/ats.py, agent/rule.py, agent/filter.py).
"""
import hashlib
import html
import json
import random
import re

# ---------------------------------------------------------------- separate id extractor (PLAN S10 b, #14)


def ids_in_raw(system, raw):
    """Posting ids straight from the raw JSON. Written separately from ats.parse(); it applies the one rule the
    parser applies (Ashby isListed False is not listed) and returns ids as strings."""
    data = json.loads(raw)
    if system == "greenhouse":
        jobs, total = data["jobs"], (data.get("meta") or {}).get("total")
        ids = [str(j["id"]) for j in jobs]
    elif system == "ashby":
        ids, total = [str(j["id"]) for j in data["jobs"] if j.get("isListed") is not False], None
    elif system == "lever":
        ids, total = [str(j["id"]) for j in data], None
    else:
        raise ValueError(system)
    return ids, total


def sha256(raw):
    return hashlib.sha256(raw).hexdigest()


# ---------------------------------------------------------------- location rule, written separately (#13)
US_STATES = {"Alabama", "Alaska", "Arizona", "Arkansas", "California", "Colorado", "Connecticut", "Delaware",
             "Florida", "Georgia", "Hawaii", "Idaho", "Illinois", "Indiana", "Iowa", "Kansas", "Kentucky",
             "Louisiana", "Maine", "Maryland", "Massachusetts", "Michigan", "Minnesota", "Mississippi", "Missouri",
             "Montana", "Nebraska", "Nevada", "New Hampshire", "New Jersey", "New Mexico", "New York",
             "North Carolina", "North Dakota", "Ohio", "Oklahoma", "Oregon", "Pennsylvania", "Rhode Island",
             "South Carolina", "South Dakota", "Tennessee", "Texas", "Utah", "Vermont", "Virginia", "Washington",
             "West Virginia", "Wisconsin", "Wyoming", "District of Columbia", "D.C."}
US_CODES = {"AL", "AK", "AZ", "AR", "CA", "CO", "CT", "DE", "FL", "GA", "HI", "ID", "IL", "IN", "IA", "KS", "KY",
            "LA", "ME", "MD", "MA", "MI", "MN", "MS", "MO", "MT", "NE", "NV", "NH", "NJ", "NM", "NY", "NC", "ND",
            "OH", "OK", "OR", "PA", "RI", "SC", "SD", "TN", "TX", "UT", "VT", "VA", "WA", "WV", "WI", "WY", "DC"}
US_WORDS = {"US", "USA", "United States", "U.S.", "Washington D.C.", "Washington DC"}
# Canadian provinces: "Toronto, ON, CA" is Canada, not California (found in the first day-1 run, 2026-12-05)
CA_PROVINCES = {"ON", "BC", "QC", "AB", "MB", "NS", "NB", "NL", "PE", "SK", "YT", "NT", "NU"}


def place_is_us(place):
    """One place -> 'us', 'not-us' or 'insufficient'. A place is US only if it names the US or a US state."""
    p = place.strip()
    if not p:
        return "insufficient"
    parts = [x.strip() for x in re.split(r"[,\-–/()]", p) if x.strip()]
    if len(parts) >= 2 and parts[-1] == "CA" and parts[-2] in CA_PROVINCES:
        return "not-us"
    if any(x in US_WORDS or x in US_STATES or x in US_CODES for x in parts):
        return "us"
    if parts and all(x.lower() in ("remote", "hybrid", "hq", "anywhere") for x in parts):
        return "insufficient"
    return "not-us"


def location_check(location):
    """Whole location string -> 'us' (every place in the US), 'not-us' (no place in the US), 'partly' or
    'insufficient'. 'or' and ';' separate places."""
    places = [x for x in re.split(r";| or ", location or "") if x.strip()]
    verdicts = {place_is_us(x) for x in places} or {"insufficient"}
    if verdicts == {"us"}:
        return "us"
    if verdicts == {"not-us"}:
        return "not-us"
    if "insufficient" in verdicts and "us" not in verdicts:
        return "insufficient"
    return "partly"


# ---------------------------------------------------------------- quote exists (#6, #7)


def normalise(text):
    """The stated normalisation (PLAN §6): HTML-unescape twice, strip tags, collapse whitespace."""
    t = html.unescape(html.unescape(text or ""))
    t = re.sub(r"<[^>]+>", " ", t)
    return re.sub(r"\s+", " ", t).strip()


def quote_exists(quote, raw_text):
    q = normalise(quote).rstrip(" .…")
    return bool(q) and q in normalise(raw_text)


NEG = re.compile(r"\b(not|no|unable|cannot|can't|won't|will not|without|ineligible|n't)\b", re.I)
SPONSOR = re.compile(r"sponsor", re.I)


def rules_out_sponsorship(quote):
    """Independent of the filter: does this sentence, by itself, rule sponsorship out?
    'yes' if a negation and 'sponsor' are both in it, 'no' if 'sponsor' is there without a negation,
    'insufficient' if 'sponsor' is not there."""
    if not SPONSOR.search(quote or ""):
        return "insufficient"
    return "yes" if NEG.search(quote) else "no"


# ---------------------------------------------------------------- pay (claim generator and its check)
PAY = re.compile(r"\$\s?\d{2,3}(?:,\d{3})+(?:\.\d{2})?\s*(?:-|–|—|to)\s*\$\s?\d{2,3}(?:,\d{3})+(?:\.\d{2})?")


def pay_claim(plain_text):
    """The CLAIM side: the first $ range in the posting's plain text (as the agent stores it)."""
    m = PAY.search(plain_text or "")
    return m.group(0) if m else None


def pay_check(claim, raw_text):
    """The CHECK side: the claimed range occurs in the raw response after normalisation."""
    return "not-applicable" if claim is None else ("pass" if quote_exists(claim, raw_text) else "fail")


# ---------------------------------------------------------------- seeded draw (#17)


def draw(ids, k, seed):
    ids = sorted(ids)
    return random.Random(seed).sample(ids, min(k, len(ids)))


# ---------------------------------------------------------------- summary template (#18) and S10
PLACEHOLDER = re.compile(r"\{\{([a-z0-9_.]+)\}\}")


def render(template, values):
    return PLACEHOLDER.sub(lambda m: str(values[m.group(1)]), template)


def check_summary(summary, template, values):
    """S10 (a): rebuild the summary from the template and the recomputed values; every difference is a
    mismatch (claimed value vs recomputed value). A number outside a placeholder also fails."""
    problems = []
    for key in PLACEHOLDER.findall(template):
        if key not in values:
            problems.append({"key": key, "problem": "no recomputed value"})
    stripped = PLACEHOLDER.sub("", template)
    for d in re.findall(r"(?<![\w.-])\d+(?![\w.-])", re.sub(r"`[^`]*`", "", stripped)):
        problems.append({"key": None, "problem": f"number {d} outside a placeholder"})
    expected = render(template, values)
    if expected != summary:
        exp_lines, got_lines = expected.splitlines(), summary.splitlines()
        for i, (e, g) in enumerate(zip(exp_lines, got_lines)):
            if e != g:
                problems.append({"line": i + 1, "recomputed": e, "claimed": g})
        if len(exp_lines) != len(got_lines):
            problems.append({"problem": "line count differs"})
    return problems
