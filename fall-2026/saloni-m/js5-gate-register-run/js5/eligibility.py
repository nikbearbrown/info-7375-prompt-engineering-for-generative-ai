"""APPROVAL.md section 5: location and work authorization for the fictional persona (new in JS5).

check(posting, cfg) -> {"decision": "ok"|"skip"|"escalate", "reasons": [...], "flags": [...]}.
Rules are read from config/eligibility.json. Matching is whole-word (JS1 rule, js5/text.py), so
"itar" never matches "guitar" and "us" never matches "status". No model is called.
"""
import unicodedata

from js5.text import has_phrase, words


def fold(s):
    """v1.1 (2026-12-13, after the first live run): 'São Paulo' split into 's', 'o', 'paulo' and was not
    recognised. Accents are removed before matching: 'São Paulo' -> 'Sao Paulo'."""
    return "".join(c for c in unicodedata.normalize("NFKD", s or "") if not unicodedata.combining(c))


def _hits(text, phrases):
    t = fold(text)
    return [p for p in phrases if has_phrase(t, fold(p))]


def location_class(location, cfg):
    loc = fold(location or "")
    if not words(loc):
        return "unknown", []
    us = _hits(loc, cfg["us_markers"])
    non = _hits(loc, cfg["non_us_markers"])
    if us:
        return "us", us
    if non:
        return "non_us", non
    return "unknown", []


def check(posting, cfg):
    reasons, flags = [], []
    decision = "ok"
    lc, lhits = location_class(posting.get("location"), cfg)
    if lc == "non_us":
        decision = "skip"
        reasons.append(f"location outside the US only: {posting.get('location')!r} (matched {lhits})")
    elif lc == "unknown":
        flags.append(f"location not recognised: {posting.get('location')!r}; reviewer checks it")
    text = posting.get("text") or ""
    skip = _hits(text, cfg["skip_phrases"])
    esc = _hits(text, cfg["escalate_phrases"])
    ok = _hits(text, cfg["ok_phrases"])
    if skip and ok:
        decision = "escalate" if decision != "skip" else decision
        reasons.append(f"authorization wording conflicts: says {ok} and {skip}")
    elif skip:
        decision = "skip"
        reasons.append(f"authorization: {skip}")
    elif esc:
        if decision != "skip":
            decision = "escalate"
        reasons.append(f"authorization wording needs someone qualified: {esc}")
    elif ok:
        flags.append(f"sponsorship stated: {ok}")
    else:
        flags.append("authorization not stated; check before applying")
    return {"decision": decision, "reasons": reasons, "flags": flags, "location_class": lc,
            "eligibility_version": cfg["eligibility_version"]}
