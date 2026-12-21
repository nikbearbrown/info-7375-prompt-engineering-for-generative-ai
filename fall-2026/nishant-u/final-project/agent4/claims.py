"""Claims: the P5 producers and the P6 decision rules (PLAN.md v2 "Claim decision rules";
EVIDENCE-MATRIX.md). Producers and checkers are separate functions with separate patterns, but
they read the same text, so the sponsorship and pay checks share the producer's source (LIMIT)."""
import html
import re

EVIDENCE_KINDS = ("quote", "trace_ref", "absent")
NEGATIONS = {"not", "no", "unable", "cannot", "can't", "won't", "never", "without", "don't",
             "doesn't", "isn't", "aren't", "nor"}
NEGATION_WINDOW = 8
VISA = r"(?:visa|visas|immigration|h-?1b|work permit|work authori[sz]ation)"
# The checker's core: a visa word and a sponsor word in the same clause.
CORE = re.compile(rf"\b{VISA}\b[^.;:]{{0,40}}?\bsponsor\w*|\bsponsor\w*\b[^.;:]{{0,40}}?\b{VISA}\b", re.I)
AFFIRM = re.compile(
    rf"(?:\b{VISA}\b[^.;:]{{0,30}}\bsponsorship\b\s+(?:is\s+|will\s+be\s+)?(?:available|offered|provided|possible)"
    rf"|\b(?:offer|offers|offering|provide|provides|providing|will|can|do|does|able\s+to)\s+(?:\w+\s+){{0,2}}"
    rf"(?:{VISA}\s+)?sponsor\w*)", re.I)
SPONSOR_WORD = re.compile(r"\bsponsor\w*", re.I)
WORD = re.compile(r"[A-Za-z][A-Za-z'\-]*")
CHECK_MONEY = re.compile(r"(CA\$|C\$|US\$|\$)\s?(\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?\s?([kK])?")


# --- text ----------------------------------------------------------------------------------
def normalise(text):
    """html.unescape until stable (the saved Greenhouse content is escaped twice), strip tags,
    collapse whitespace. One function for P5 and P6."""
    if text is None:
        return ""
    prev, cur = None, str(text)
    for _ in range(10):
        if cur == prev:
            break
        prev, cur = cur, html.unescape(cur)
    cur = re.sub(r"<[^>]+>", " ", cur)
    cur = html.unescape(cur)
    return re.sub(r"\s+", " ", cur).strip()


def field_text(system, job, field):
    value = job
    for part in field.split("."):
        value = value.get(part) if isinstance(value, dict) else None
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, list):
        return "; ".join(str(v.get("location") if isinstance(v, dict) else v) for v in value)
    return normalise(value) if value is not None else ""


def quote_found(evidence, system, job):
    text = field_text(system, job, evidence["field"])
    q = normalise(evidence.get("quote"))
    return bool(q) and q in text


def text_field(system):
    return "content" if system == "greenhouse" else "descriptionPlain"


def location_fields(system):
    return ("location.name",) if system == "greenhouse" else ("location", "secondaryLocations")


# --- P6 checks -----------------------------------------------------------------------------
def _v(verdict, rule, reason):
    return {"verdict": verdict, "rule": rule, "reason": reason}


def verify(claim, system, job):
    ev = claim.get("evidence")
    if not isinstance(ev, dict) or ev.get("kind") not in EVIDENCE_KINDS:
        return _v("unverified", "R0-evidence", "no usable evidence")
    kind = claim.get("type")
    if kind == "location":
        return _location(claim, ev, system, job)
    if kind == "remote":
        return _remote(claim, ev, system, job)
    if kind == "sponsorship":
        return _sponsorship(claim, ev, system, job)
    if kind == "pay":
        return _pay(claim, ev, system, job)
    return _v("unverified", "R0-type", f"no rule for claim type {kind!r} here")


def _location(claim, ev, system, job):
    if ev["kind"] != "quote" or ev["field"] not in location_fields(system):
        return _v("unverified", "LOC-field", f"quote is not from a location field {location_fields(system)}")
    if not quote_found(ev, system, job):
        return _v("unverified", "LOC-quote", "quote is not a substring of the normalised location field")
    value = normalise(claim.get("value"))
    if value and value in field_text(system, job, ev["field"]):
        return _v("verified", "LOC-substring", f"{value!r} is in {ev['field']}")
    return _v("contradicted", "LOC-substring", f"{value!r} is not in {ev['field']}")


WORKPLACE = {"Remote": "remote", "Hybrid": "hybrid", "OnSite": "onsite"}


def _remote(claim, ev, system, job):
    value = claim.get("value")
    if ev["kind"] != "quote" or not quote_found(ev, system, job):
        return _v("unverified", "REM-quote", "quote not found in its field")
    if system == "ashby":
        wt = job.get("workplaceType")
        if wt in WORKPLACE:
            if WORKPLACE[wt] == value:
                return _v("verified", "REM-workplaceType", f"workplaceType is {wt}")
            return _v("contradicted", "REM-workplaceType", f"workplaceType is {wt}, not {value}")
        is_remote = job.get("isRemote")
        if is_remote is False:
            return (_v("verified", "REM-isRemote", "isRemote is false") if value == "onsite"
                    else _v("contradicted", "REM-isRemote", "isRemote is false"))
        if is_remote is True:
            if value == "onsite":
                return _v("contradicted", "REM-isRemote", "isRemote is true")
            return _v("unverified", "REM-isRemote-ambiguous", "isRemote true means Remote or Hybrid; workplaceType is missing")
        return _v("unverified", "REM-missing", "isRemote and workplaceType are both missing")
    loc = field_text(system, job, "location.name")
    has_remote = re.search(r"\bremote\b", loc, re.I) is not None
    has_hybrid = re.search(r"\bhybrid\b", loc, re.I) is not None
    if (value == "remote" and has_remote) or (value == "hybrid" and has_hybrid):
        return _v("verified", "REM-location", f"location.name says {value}")
    return _v("contradicted", "REM-location", f"location.name does not say {value}")


def _words_before(text, index, n=NEGATION_WINDOW):
    return [w.lower() for w in WORD.findall(text[:index])][-n:]


def _sponsorship(claim, ev, system, job):
    value = claim.get("value")
    text = field_text(system, job, ev["field"])
    if ev["kind"] == "absent":
        hits = [t for t in ev.get("terms", []) if re.search(rf"\b{re.escape(t)}", text, re.I)]
        if value != "not stated":
            return _v("unverified", "SP-absent", "absent evidence only supports 'not stated'")
        if hits:
            return _v("contradicted", "SP-absent", f"terms found: {hits}")
        return _v("verified", "SP-absent", f"none of {ev.get('terms')} in {ev['field']}")
    if ev["kind"] != "quote" or not quote_found(ev, system, job):
        return _v("unverified", "SP-quote", "quote not found in its field")
    q = normalise(ev["quote"])
    core = CORE.search(q)
    if not core:
        if SPONSOR_WORD.search(q):
            return _v("contradicted", "SP-benefit-sense",
                      "'sponsor' here is not about visas (benefit or business sense, e.g. a retirement plan)")
        return _v("unverified", "SP-no-core", "quote has no visa-sponsorship phrase")
    start = text.find(q) + core.start()
    negated = any(w in NEGATIONS for w in _words_before(text, start))
    if value == "offered":
        if negated:
            return _v("contradicted", "SP-negated", f"a negation within {NEGATION_WINDOW} words before the phrase")
        if AFFIRM.search(q):
            return _v("verified", "SP-affirmative", "affirmative visa-sponsorship phrase, no negation")
        return _v("unverified", "SP-not-affirmative", "visa and sponsor words, but no affirmative phrase")
    if value == "not offered":
        if negated:
            return _v("verified", "SP-negated", "visa-sponsorship phrase with a negation before it")
        return _v("contradicted", "SP-negated", "no negation before the visa-sponsorship phrase")
    return _v("unverified", "SP-value", f"unknown value {value!r}")


def _check_amounts(q):
    out = []
    for sym, num, k in CHECK_MONEY.findall(q):
        n = float(num.replace(",", ""))
        out.append((sym, n * 1000 if k else n))
    return out


def _pay(claim, ev, system, job):
    if ev["kind"] == "absent":
        text = field_text(system, job, ev["field"])
        hits = [t for t in ev.get("terms", []) if t in text]
        if claim.get("value") != "not stated":
            return _v("unverified", "PAY-absent", "absent evidence only supports 'not stated'")
        return (_v("contradicted", "PAY-absent", f"terms found: {hits}") if hits
                else _v("verified", "PAY-absent", f"none of {ev.get('terms')} in {ev['field']}"))
    if ev["kind"] != "quote" or not quote_found(ev, system, job):
        return _v("unverified", "PAY-quote", "quote not found in its field")
    amounts = _check_amounts(normalise(ev["quote"]))
    if len(amounts) < 2:
        return _v("unverified", "PAY-parse", "fewer than two amounts in the quote")
    lo, hi = min(a for _, a in amounts[:2]), max(a for _, a in amounts[:2])
    sym = amounts[0][0]
    currency = "CAD" if sym in ("CA$", "C$") or "CAD" in ev["quote"] else "USD"
    val = claim.get("value") or {}
    if (val.get("min"), val.get("max"), val.get("currency")) == (lo, hi, currency):
        return _v("verified", "PAY-reparse", f"{currency} {lo:,.0f}–{hi:,.0f}")
    return _v("contradicted", "PAY-reparse", f"quote says {currency} {lo:,.0f}–{hi:,.0f}, claim says {val}")


def admit(claims):
    """A claim with no evidence is refused: dropped from the report and logged (#12)."""
    kept, dropped = [], []
    for c in claims:
        ev = c.get("evidence")
        if isinstance(ev, dict) and ev.get("kind") in EVIDENCE_KINDS:
            kept.append(c)
        else:
            dropped.append({"claim": c, "reason": "no evidence (quote, trace_ref or absent)"})
    return kept, dropped


# --- P5 producers (deliberately simpler than the checks) -------------------------------------
PRODUCE_PAY = re.compile(r"((?:CA)?\$\s?[\d,]{3,}(?:\.\d+)?)\s*(?:-|–|—|to)\s*((?:CA)?\$\s?[\d,]{3,}(?:\.\d+)?)")
SENTENCE_END = re.compile(r"(?<=[.!?])\s")


def _sentence_around(text, i, j):
    starts = [m.end() for m in SENTENCE_END.finditer(text[:i])]
    s = starts[-1] if starts else 0
    m = SENTENCE_END.search(text, j)
    e = m.start() if m else len(text)
    if e - s > 240:
        s, e = max(s, i - 100), min(e, j + 100)
    return text[s:e].strip()


def produce(system, job, key, is_new, observed_at, run_id):
    """Claims for one accepted posting, each with one evidence item."""
    claims = []
    if is_new:
        claims.append({"key": key, "type": "new", "value": True,
                       "evidence": {"kind": "trace_ref", "ref": f"diff.json#new/{key}"}})
    else:
        claims.append({"key": key, "type": "live", "value": True,
                       "evidence": {"kind": "trace_ref", "ref": f"diff.json#reappeared/{key}"}})
    lf = location_fields(system)[0]
    loc = field_text(system, job, lf)
    if loc:
        claims.append({"key": key, "type": "location", "value": loc,
                       "evidence": {"kind": "quote", "field": lf, "quote": loc}})
    if system == "ashby":
        wt = job.get("workplaceType")
        if wt:
            claims.append({"key": key, "type": "remote", "value": WORKPLACE.get(wt, wt.lower()),
                           "evidence": {"kind": "quote", "field": "workplaceType", "quote": wt}})
        elif job.get("isRemote") is not None:
            claims.append({"key": key, "type": "remote", "value": "remote" if job["isRemote"] else "onsite",
                           "evidence": {"kind": "quote", "field": "isRemote",
                                        "quote": "true" if job["isRemote"] else "false"}})
    else:
        m = re.search(r"\b(remote|hybrid)\b", loc, re.I)
        if m:
            claims.append({"key": key, "type": "remote", "value": m.group(1).lower(),
                           "evidence": {"kind": "quote", "field": lf, "quote": m.group(0)}})
    tf = text_field(system)
    text = field_text(system, job, tf)
    m = SPONSOR_WORD.search(text)  # the producer: a bare phrase match on "sponsor"
    if m:
        sentence = _sentence_around(text, m.start(), m.end())
        neg = any(w.lower() in NEGATIONS for w in WORD.findall(sentence))
        claims.append({"key": key, "type": "sponsorship", "value": "not offered" if neg else "offered",
                       "evidence": {"kind": "quote", "field": tf, "quote": sentence}})
    else:
        claims.append({"key": key, "type": "sponsorship", "value": "not stated",
                       "evidence": {"kind": "absent", "field": tf, "terms": ["sponsor", "visa", "H-1B", "immigration"]}})
    m = PRODUCE_PAY.search(text)
    if m:
        nums = [float(re.sub(r"[^\d.]", "", g)) for g in m.groups()]
        currency = "CAD" if "CA$" in m.group(0) or "CAD" in text[m.end():m.end() + 8] else "USD"
        claims.append({"key": key, "type": "pay", "value": {"min": min(nums), "max": max(nums), "currency": currency},
                       "evidence": {"kind": "quote", "field": tf, "quote": m.group(0)}})
    else:
        claims.append({"key": key, "type": "pay", "value": "not stated",
                       "evidence": {"kind": "absent", "field": tf, "terms": ["$"]}})
    for c in claims:
        c["observed_at"], c["run_id"] = observed_at, run_id
    return claims
