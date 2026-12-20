"""Per-posting decision for the gate, exactly as APPROVAL.md says (sections 2, 4, 5, 7).

Each posting gets one decision, and the rule that decided it:
  skip      APPROVAL 5: out of scope (Ashby), not kept by filter v1.2, outside the US, dead, says it does not sponsor
  escalate  APPROVAL 4: requires citizenship or a security clearance ("this needs someone else")
  defer     APPROVAL 4 and 7: live or sponsorship is cannot_check; location cannot be placed ("not yet")
  refuse    APPROVAL 2: a claim on it failed its check (so a yes could not count)
  eligible  everything else: it may go on the shortlist
The order is fixed: skip, then escalate, then defer, then refuse, then eligible.
"""
import re

from agent5 import evidence as ev

SCOPE = ("greenhouse:figma", "lever:spotify")          # APPROVAL 1: Ashby never qualifies

US_STATES = ("AL AK AZ AR CA CO CT DE FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC ND "
             "OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY DC").split()
US_WORDS = re.compile(r"\b(United States|USA|U\.S\.A?\.?|US-[A-Z]{2}|Remote[ ,-]*(US|USA|United States))\b", re.I)
US_STATE = re.compile(r",\s*(" + "|".join(US_STATES) + r")\b")
US_CITIES = re.compile(r"\b(New York|San Francisco|Boston|Chicago|Seattle|Austin|Los Angeles|Denver|Menlo Park|"
                       r"San Mateo|Bellevue|Atlanta|Washington,? D\.?C\.?)\b", re.I)
NON_US = re.compile(r"\b(London|Stockholm|Berlin|Paris|Amsterdam|Dublin|Tokyo|Singapore|Sydney|Melbourne|Toronto|"
                    r"Vancouver|Bengaluru|Bangalore|Pune|Hyderabad|S[aã]o Paulo|Madrid|Munich|Warsaw|Seoul|Mexico City|"
                    r"Canada|United Kingdom|UK|Germany|France|India|Japan|Brazil|Sweden|Netherlands|Ireland|Australia|"
                    r"GB-|DE-|FR-|NL-|SG-|AU-|IN-|JP-|CA-[A-Z]{2}\b)", re.I)

# Escalation (APPROVAL 4): requirement wording only. The bare word "citizenship" occurs in equal-opportunity
# boilerplate ("regardless of ... citizenship") and "first-class citizen" (measured 2026-12-13): not requirements.
CITIZEN_REQ = re.compile(
    r"\b(must|required to|requires?|need to|needs to|have to)\b[^.;]{0,60}\b(U\.?S\.? citizen(ship)?|citizenship|"
    r"security clearance|clearance)\b"
    r"|\b(U\.?S\.? citizenship|security clearance|active clearance)\s+(is|are)\s+(required|mandatory)\b"
    r"|\beligib\w*\s+(for|to obtain)\s+(a\s+|an\s+)?(active\s+)?(U\.?S\.?\s+)?(government\s+)?(security\s+)?clearance\b",
    re.I)
CITIZEN_WORD = re.compile(r"citizen|clearance", re.I)   # the naive version, kept only to measure it

# Sponsorship mentions, v2 (2026-12-13), measured on real postings before the live run:
#  - JS4's R1 counted any "sponsor..." word: "C-level sponsors" (executive sponsors) read as a statement;
#  - "gain sponsorship for enterprise wide deployments" (Figma AE postings) is business sponsorship;
#  - Greenhouse text arrives without sentence breaks (one "sentence" was 1,572 characters), so a "not" 1,000
#    characters away flipped the meaning. So: look only in a WINDOW around each match.
WINDOW = 80
SPONSOR_WORD = re.compile(r"\bsponsor(s|ed|ing|ship)?\b|\bauthori[sz]ed to work\b|\bwork authori[sz]ation\b|\bright to work\b", re.I)
IMMIGRATION = re.compile(r"\b(visas?|immigration|H-?1B|green card|work authori[sz]ation|authori[sz]ed to work|right to work|"
                         r"employment[- ]based|OPT|CPT)\b", re.I)
NEGATION_V2 = re.compile(r"\b(not|unable|cannot|can't|won't|no|without|never)\b", re.I)


def sponsorship_windows(text: str) -> list:
    """Every window of +-WINDOW characters around a sponsor/authorization word that also has immigration context."""
    out = []
    for m in SPONSOR_WORD.finditer(text or ""):
        w = text[max(0, m.start() - WINDOW):m.end() + WINDOW]
        if IMMIGRATION.search(w):
            out.append(w)
    return out


SPONSOR_V2 = type("SponsorV2", (), {"search": staticmethod(lambda s: (sponsorship_windows(s) or [None])[0])})()


def us_norm(text: str) -> str:
    """'U.S.' / 'U.S.A.' -> 'US'. The sentence splitter ends a sentence at "U.S. " (found 2026-12-13: "must be a
    U.S. citizen" and "authorized to work in the U.S. without sponsorship" were cut in two)."""
    return re.sub(r"\bU\.S\.(A\.)?", "US", text or "")


def us_location(posting: dict, raw: dict) -> tuple:
    """('us' | 'non_us' | 'unknown', the evidence). Lever's own `country` field decides where it exists."""
    loc = posting.get("location") or ""
    if posting["board"].startswith("lever:") and raw.get("country"):
        return ("us" if raw["country"] == "US" else "non_us"), f"Lever country={raw['country']} ({loc})"
    if US_WORDS.search(loc) or US_STATE.search(loc) or US_CITIES.search(loc):
        return "us", f"location: {loc}"
    if NON_US.search(loc):
        return "non_us", f"location: {loc}"
    return "unknown", f"location cannot be placed: {loc!r}"


def citizenship_requirement(text: str):
    """The sentence that requires citizenship or a clearance, or None."""
    for s in ev.sentences(us_norm(text)):
        if CITIZEN_REQ.search(s):
            return s
    return None


def sponsorship_rule_v2(text: str):
    """None if no window has immigration context; otherwise the meaning of the first such window."""
    ws = sponsorship_windows(text)
    if not ws:
        return None
    w = ws[0]
    if not re.search(r"sponsor", w, re.I):
        return "requires_authorization"
    return "does_not_sponsor" if NEGATION_V2.search(w) else "sponsors"


def check_sponsorship_v2(claim: dict, text: str) -> dict:
    """The JS4 check (verbatim quote + rule; does_not_say reads the whole text), with the v2 rule."""
    text = us_norm(text)
    q = us_norm(claim.get("quote") or "").strip()
    if not q:
        if claim["value"] != "does_not_say":
            return {"status": "failed", "check": "no quote", "check_value": "does_not_say",
                    "why": f"claim {claim['value']!r} has no quote; only does_not_say passes"}
        hit = next((s for s in ev.sentences(text) if SPONSOR_V2.search(s)), None)
        if hit:
            return {"status": "failed", "check": "whole-text search (v2)", "check_value": hit[:160],
                    "why": "Claude says the posting does not say; this sentence mentions sponsorship or work authorization"}
        return {"status": "verified", "check": "whole-text search (v2)", "check_value": "no mention", "why": ""}
    sent = ev.sentence_with(q, text)
    if sent is None:
        return {"status": "failed", "check": "verbatim lookup", "check_value": "quote not in the posting",
                "why": "the quote is not in the posting text"}
    rule = sponsorship_rule_v2(sent)
    if rule is None:
        return {"status": "failed", "check": "keyword rule (v2)", "check_value": "no sponsorship or authorization in the sentence",
                "why": f"the quoted sentence does not mention sponsorship: {sent[:120]!r}"}
    ok = claim["value"] == rule
    return {"status": "verified" if ok else "failed", "check": "verbatim lookup + rule (v2)", "check_value": rule,
            "why": "" if ok else f"the rule over the sentence gives {rule!r}: {sent[:160]!r}"}


def decide(posting: dict, raw: dict, filter_result: dict, live: dict | None, reading: dict | None) -> dict:
    """One decision for one posting. `live` is an S3 result for its own URL; `reading` the Claude reading or None."""
    out = {"id": posting["id"], "board": posting["board"], "title": posting["title"], "location": posting.get("location"),
           "url": posting.get("url"), "score": filter_result.get("score"), "claims": {}, "decision": None, "rule": None,
           "why": ""}

    def done(decision, rule, why):
        out.update(decision=decision, rule=rule, why=why)
        return out

    if posting["board"] not in SCOPE:
        return done("skip", "APPROVAL 1/5: scope", "Ashby postings never qualify: no per-posting live check exists")
    if filter_result.get("verdict") == "cannot_tell":
        # Found by the evaluation set, run 1 (2026-12-13): this used to fall through to "skip", which is JS3's wrong
        # version WV3 ("missing data = not relevant"). Too little text is a cannot_check, and that is "not yet".
        return done("defer", "APPROVAL 4: filter cannot tell (too little text)", filter_result.get("because", "")[:120])
    if filter_result.get("verdict") != "keep":
        return done("skip", "APPROVAL 5: filter v1.2", f"not kept by filter v1.2 ({filter_result.get('because', '')[:80]})")
    where, loc_ev = us_location(posting, raw)
    out["claims"]["location"] = {"value": where, "status": "verified" if where != "unknown" else "cannot_check",
                                 "check": "structured field / location rule", "check_value": loc_ev}
    if where == "non_us":
        return done("skip", "APPROVAL 5: outside the United States", loc_ev)
    if live is not None:
        lv = live["label"]
        out["claims"]["live"] = {"value": lv, "status": "verified" if lv in ("live", "gone") else "cannot_check",
                                 "check": f"GET {live.get('url')} -> {live.get('status')}", "check_value": lv}
        if lv == "gone":
            return done("skip", "APPROVAL 5: dead", f"its own URL answered {live.get('status')}")
    req = citizenship_requirement(posting.get("content_text") or "")
    if req:
        return done("escalate", "APPROVAL 4: citizenship or clearance required", req[:200])
    if reading is not None:
        sp = check_sponsorship_v2(reading["sponsorship"], posting.get("content_text") or "")
        out["claims"]["sponsorship"] = {**reading["sponsorship"], **sp}
        out["claims"]["pay"] = {**reading["pay"], **ev.check_pay(reading["pay"], posting.get("content_text") or "", raw,
                                                                  posting["board"].split(":")[0])}
        if sp["status"] == "verified" and reading["sponsorship"]["value"] == "does_not_sponsor":
            return done("skip", "APPROVAL 5: does not sponsor", sp["check_value"])
    if live is None or out["claims"].get("live", {}).get("status") == "cannot_check":
        return done("defer", "APPROVAL 4: live is cannot_check", f"liveness: {live['label'] if live else 'not checked'}")
    if reading is None:
        return done("defer", "APPROVAL 4: sponsorship is cannot_check", "no valid Claude reading of the posting")
    if out["claims"]["sponsorship"]["status"] == "cannot_check":
        return done("defer", "APPROVAL 4: sponsorship is cannot_check", out["claims"]["sponsorship"].get("why", ""))
    if where == "unknown":
        return done("defer", "APPROVAL 7.2: location cannot be placed", loc_ev)
    failed = [k for k, c in out["claims"].items() if c.get("status") == "failed"]
    if failed:
        return done("refuse", "APPROVAL 2: a claim failed its check",
                    "; ".join(f"{k}: {out['claims'][k].get('why', '')}" for k in failed)[:300])
    note = ""
    if reading["sponsorship"]["value"] == "requires_authorization":
        note = f"APPROVAL 7.1: shown as worded: {reading['sponsorship'].get('quote', '')!r}"
    return done("eligible", "APPROVAL 2", note)
