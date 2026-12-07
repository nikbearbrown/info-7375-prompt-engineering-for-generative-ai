"""S8: the tool evidence matrix as code (EVIDENCE.md). One function per claim type.

Each check returns {"claim", "check", "result", "basis", "why", ...} with result one of:
  verified      the claim-specific check passed, from a route other than the one that produced the claim
  contradicted  the check disagrees with the claim  -> the claim is NOT written to memory as fact
  not_checkable the check could not run, or only the generator's own route is available (said so in "why")

None of these functions calls Claude or the network: they read what S3/S6 already fetched (the board's own
bytes and structured fields) and the memory. "verified" never means "true in the world"; it means the
claim agrees with the employer's published source on the date in the evidence.
"""
import datetime as dt
import html
import re
import unicodedata

from js3 import textutil as tu

# v1: as frozen before day 1. v2 (2026-11-28, after day 1; PLAN §9): C3 no longer passes a hybrid/onsite claim on a
# board without a workplace field, reads "remote" in the structured location as a workplace, checks the quote, and
# marks sources_disagree; C4 ignores lexicon hits inside equal-opportunity (non-discrimination) sentences.
# v3 (2026-11-28, after day 2; PLAN §9): C5 also reads amounts written "132,948.00–189,927.00 USD" (decimals,
# currency after the range), i.e. any thousands-separated number in a sentence that names a currency or pay.
# v4 (2026-11-28, after the TA-style review): C3 — when the claim's quote is in the posting AND names the
# structured workplace too ("US (remote), Boston (hybrid), or New York (hybrid)"), the posting offers several
# arrangements; a one-value claim cannot be checked against it: not_checkable, sources_disagree. Any C3
# contradiction whose quote IS in the posting is now flagged sources_disagree (v2-v3 required the cities to match).
# v5 (2026-11-28, after Omkar's blind hand check, cards 8 and 9): C5 — a claimed min AND max must be ONE range the
# employer states ("$133,000 - $213,000"), not two numbers taken from different ranges (Toast's zone C minimum and
# zone A maximum). Numbers that appear but in different ranges -> contradicted.
CHECKS_VERSION = "v5"

# ---------- text normalisation shared by the quote checks ----------
_QUOTES = {"‘": "'", "’": "'", "“": '"', "”": '"', "–": "-", "—": "-",
           " ": " ", "•": " "}


def norm(s):
    s = html.unescape(html.unescape(s or ""))
    s = re.sub(r"<[^>]+>", " ", s)
    s = unicodedata.normalize("NFKC", s)
    for a, b in _QUOTES.items():
        s = s.replace(a, b)
    return re.sub(r"\s+", " ", s).strip().lower()


def quote_in_source(quote, source_text):
    q = norm(quote).strip(" .\"'")
    return bool(q) and q in norm(source_text)


# ---------- C1: still live ----------
def check_live(board_status, listed, lookup):
    """Claim: "live as of this run" (generator: the board list, S3/S5). Check: the per-posting lookup (S6)."""
    c = {"claim": "live", "check": "C1 per-posting lookup"}
    if lookup is None:
        return dict(c, result="not_checkable", basis="none", why="no lookup row")
    if lookup.get("method") == "none":
        return dict(c, result="not_checkable", basis="board list only",
                    why="ashby: no per-posting endpoint; the only evidence is the same list that made the claim")
    if lookup["status"] == "live":
        if not listed:
            return dict(c, result="contradicted", basis="lookup 200",
                        why="lookup says live but the board list this run did not contain it")
        return dict(c, result="verified", basis=f"HTTP {lookup.get('http_status')} at {lookup['observed_utc']}",
                    why="per-posting endpoint returned the same id")
    if lookup["status"] == "gone":
        return dict(c, result="contradicted", basis=f"HTTP {lookup.get('http_status')} at {lookup['observed_utc']}",
                    why="per-posting endpoint says it is gone")
    return dict(c, result="not_checkable", basis="lookup failed", why=lookup.get("reason", ""))


# ---------- C2: new ----------
def employer_published(src_ats, raw_job):
    """The employer's own clock for this posting (event clock), as ISO UTC, or None."""
    if not raw_job:
        return None
    if src_ats == "greenhouse":
        v = raw_job.get("first_published")
    elif src_ats == "ashby":
        v = raw_job.get("publishedAt")
    elif src_ats == "lever":
        ms = raw_job.get("createdAt")
        return dt.datetime.fromtimestamp(ms / 1000, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ") if ms else None
    else:
        v = None
    if not v:
        return None
    try:
        t = dt.datetime.fromisoformat(v.replace("Z", "+00:00"))
    except ValueError:
        return None
    return t.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def check_new(is_new, prev_board_observed_utc, prev_board_complete, published_utc):
    """Claim: "new since the last run" (generator: memory diff, S5). Check: the employer's publish date.

    prev_board_observed_utc: when memory last saw a COMPLETE list for this board (None = never)."""
    c = {"claim": "new" if is_new else "seen before", "check": "C2 employer publish date vs memory's last complete look"}
    if not is_new:
        return dict(c, result="not_checkable", basis="n/a", why="only 'new' claims are checked")
    if prev_board_observed_utc is None:
        return dict(c, result="not_checkable", basis="no earlier complete look at this board",
                    why="first run for this board: everything is 'new to memory', which says nothing about the posting")
    if not prev_board_complete:
        return dict(c, result="not_checkable", basis="earlier look was incomplete",
                    why="memory's last look at this board was incomplete, so absence then is not evidence")
    if published_utc is None:
        return dict(c, result="not_checkable", basis="no employer date field", why="board gives no publish date")
    if published_utc > prev_board_observed_utc:
        return dict(c, result="verified", basis=f"published {published_utc} > last look {prev_board_observed_utc}",
                    why="employer published it after memory's last complete look")
    return dict(c, result="contradicted", basis=f"published {published_utc} <= last look {prev_board_observed_utc}",
                why="employer published it BEFORE memory's last complete look: new to memory, not new on the board "
                    "(missed, unlisted then relisted, or memory lost it)")


# ---------- C3: location / remote ----------
def structured_location(src_ats, raw_job):
    """-> (location text from structured fields, workplace type or None). The employer's form fields, not prose."""
    j = raw_job or {}
    if src_ats == "greenhouse":
        names = [(j.get("location") or {}).get("name") or ""]
        names += [(o or {}).get("location") or (o or {}).get("name") or "" for o in j.get("offices") or []]
        return " | ".join(n for n in names if n), None
    if src_ats == "ashby":
        names = [j.get("location") or ""] + [(s or {}).get("location") or "" for s in j.get("secondaryLocations") or []]
        wt = (j.get("workplaceType") or ("Remote" if j.get("isRemote") else "")) or None
        return " | ".join(n for n in names if n), wt
    if src_ats == "lever":
        cat = j.get("categories") or {}
        names = list(cat.get("allLocations") or ([cat["location"]] if cat.get("location") else []))
        return " | ".join(names), j.get("workplaceType") or None
    return "", None


_WT = {"remote": "remote", "hybrid": "hybrid", "onsite": "onsite", "on-site": "onsite", "on site": "onsite",
       "office": "onsite", "in office": "onsite", "in-office": "onsite"}


def _wt(s):
    s = (s or "").strip().lower().replace("_", "")
    return _WT.get(s, _WT.get(s.replace("-", ""), None)) if s else None


def check_location(claim, src_ats, raw_job, source_text=None):
    """Claim (Claude, reading the prose): {"cities": [...], "workplace": remote|hybrid|onsite|not_stated, "quote"}.
    Check: the board's STRUCTURED location / workplace fields (the employer's form fields, not its prose).

    v2: a board with no workplace field (Greenhouse) gives a structured workplace only when its location says
    "remote"; otherwise a hybrid/onsite claim is not_checkable (v1 wrongly passed it). If the claim's quote IS in
    the posting text but the structured field disagrees, the result is contradicted with sources_disagree=True:
    the employer's own text and form disagree, and a person decides."""
    c = {"claim": f"location {claim.get('cities')} / {claim.get('workplace')}", "check": "C3 structured ATS fields"}
    loc, wt = structured_location(src_ats, raw_job)
    if not loc and not wt:
        return dict(c, result="not_checkable", basis="no structured location", why="")
    lnorm = norm(loc)
    swt = _wt(wt)
    if swt is None and "remote" in lnorm:
        swt = "remote"  # v2: "Remote US" in a location field is a workplace statement
    basis = f"structured: {loc!r} / {wt!r}" + (" (remote read from location)" if wt is None and swt == "remote" else "")
    problems, unknown = [], []
    missing = [x for x in claim.get("cities") or [] if norm(x).split(",")[0].strip() not in lnorm]
    if missing:
        problems.append(f"{missing} not in structured location {loc!r}")
    cw = claim.get("workplace")
    quote_ok = None
    if cw and cw != "not_stated":
        if source_text is not None and claim.get("quote"):
            quote_ok = quote_in_source(claim["quote"], source_text)
            if not quote_ok:
                problems.append("the workplace quote is not in the posting")
        if quote_ok and swt is not None and swt != cw and _offers(claim["quote"], swt):
            return dict(c, result="not_checkable", basis=basis, sources_disagree=True,
                        why=f"the posting offers several arrangements ({claim['quote'][:90]!r}); the structured field "
                            f"says {swt!r}; a one-value claim of {cw!r} can be neither confirmed nor refuted")
        if swt is None and cw == "remote":
            problems.append(f"'remote' but the structured location {loc!r} does not say remote "
                            "(and this board has no workplace field)")
        elif swt is None:
            unknown.append(f"the board gives no workplace field and the location {loc!r} does not say remote, "
                           f"so '{cw}' cannot be checked against a structured field")
        elif swt != cw:
            problems.append(f"workplace {cw!r} but the structured field says {swt!r}")
    if problems:
        return dict(c, result="contradicted", basis=basis, why="; ".join(problems),
                    sources_disagree=bool(quote_ok))
    if unknown:
        return dict(c, result="not_checkable", basis=basis, why="; ".join(unknown))
    return dict(c, result="verified", basis=basis, why="every city and the workplace agree")


def _offers(quote, workplace):
    """True if the quote itself names `workplace` as an option (e.g. 'US (remote), Boston (hybrid)')."""
    q = norm(quote)
    words = {"remote": ("remote",), "hybrid": ("hybrid",), "onsite": ("on-site", "onsite", "in office", "in-office")}
    return any(w in q for w in words.get(workplace, ()))


# ---------- C4: sponsorship / work authorization ----------
SPONSOR_TERMS = ["sponsor", "visa", "work authorization", "authorized to work", "authorization to work",
                 "eligible to work", "right to work", "h-1b", "h1b", "immigration", "employment authorization",
                 "work permit", "legally authorized", "u.s. person", "us person", "citizenship", "security clearance"]
NEGATION = re.compile(r"\b(not|unable|no|cannot|can't|won't|will not|without|n't|does not|do not|is not)\b")


EEO = re.compile(r"discriminat|equal (employment )?opportunit|protected (veteran|characteristic|status)")


def _sentence_at(t, i):
    s = max(t.rfind(". ", 0, i), t.rfind("; ", 0, i)) + 1
    e = min([x for x in (t.find(". ", i), t.find("; ", i)) if x >= 0] or [len(t)])
    return t[s:e]


def sponsorship_mentions(source_text):
    """Lexicon hits, skipping hits inside equal-opportunity sentences (v2: 'we do not discriminate on the basis
    of ... citizenship' is not a statement about work authorization)."""
    t = norm(source_text)
    out = []
    for term in SPONSOR_TERMS:
        for m in re.finditer(re.escape(term), t):
            if EEO.search(_sentence_at(t, m.start())):
                continue
            out.append(t[max(0, m.start() - 80): m.end() + 80])
            break
    return out


def check_sponsorship(claim, source_text):
    """Claim (Claude): {"value": sponsors|does_not_sponsor|requires_authorization|not_stated, "quote": str}.
    Check: the quote must be in the employer's text, must be about sponsorship, and its polarity must match;
    'not_stated' is checked by searching the whole text for the sponsorship lexicon."""
    v, q = claim.get("value"), claim.get("quote") or ""
    c = {"claim": f"sponsorship={v}", "check": "C4 quote lookup + lexicon + polarity"}
    if v == "not_stated":
        hits = sponsorship_mentions(source_text)
        if hits:
            return dict(c, result="contradicted", basis=f"{len(hits)} lexicon hit(s)",
                        why=f"claim says not stated, but the text says: …{hits[0]}…")
        return dict(c, result="verified", basis="0 lexicon hits in the full text",
                    why=f"none of {len(SPONSOR_TERMS)} sponsorship terms appears (a lexicon can miss phrasing)")
    if not quote_in_source(q, source_text):
        return dict(c, result="contradicted", basis="quote not found", why=f"quote is not in the posting: {q[:120]!r}")
    nq = norm(q)
    if not any(t in nq for t in SPONSOR_TERMS):
        return dict(c, result="contradicted", basis="quote found", why="the quote is not about sponsorship/authorization")
    neg = bool(NEGATION.search(nq))
    if v == "sponsors" and neg:
        return dict(c, result="contradicted", basis="quote found", why="claim 'sponsors' but the quote is negated")
    if v == "does_not_sponsor" and not neg:
        return dict(c, result="contradicted", basis="quote found", why="claim 'does not sponsor' but the quote has no negation")
    return dict(c, result="verified", basis="quote found verbatim, on topic, polarity agrees", why="")


# ---------- C5: pay ----------
_MONEY = re.compile(r"(?:\$|usd\s?)\s?(\d{1,3}(?:,\d{3})+|\d+(?:\.\d+)?)\s?(k)?\b|(\d{1,3}(?:,\d{3})+)\s?(?:usd)\b",
                    re.I)
_THOUSANDS = re.compile(r"(?<![\d,.])(\d{1,3}(?:,\d{3})+)(?:\.\d{2})?(?![\d,])")
_PAY_WORDS = re.compile(r"\$|\busd\b|salary|base (pay|range)|pay range|compensation|annual(ly)?", re.I)


def money_in_text(text):
    """Amounts in the employer's text: '$120,000', '$140K', '120,000 USD', and (v3) any thousands-separated
    number, with or without '.00', in a sentence that names a currency or pay ('132,948.00–189,927.00 USD')."""
    t = norm(text)
    out = []
    for m in _MONEY.finditer(t):
        num, k, alt = m.group(1), m.group(2), m.group(3)
        v = float((num or alt).replace(",", ""))
        if k:
            v *= 1000
        out.append(v)
    for sent in re.split(r"(?<=[.!?])\s+(?=[a-z0-9$])", t):
        if _PAY_WORDS.search(sent):
            out += [float(m.group(1).replace(",", "")) for m in _THOUSANDS.finditer(sent)]
    return out


def money_structured(lookup_job):
    """Greenhouse pay_input_ranges (only on the per-posting lookup with pay_transparency=true)."""
    out = []
    for r in (lookup_job or {}).get("pay_input_ranges") or []:
        for f in ("min_cents", "max_cents"):
            if r.get(f) is not None:
                out.append(r[f] / 100.0)
    return out


_AMT = r"\$?\s?(?:\d{1,3}(?:,\d{3})+(?:\.\d{2})?|\d+(?:\.\d+)?k)"
_RANGE = re.compile(rf"({_AMT})\s*(?:usd)?\s*(?:-|to)\s*({_AMT})", re.I)


def _amt(x):
    x = x.replace("$", "").replace(",", "").strip().lower()
    return float(x[:-1]) * 1000 if x.endswith("k") else float(x)


def money_ranges(text, lookup_job=None):
    """(low, high) pairs the employer states as ranges: '$133,000 - $213,000', '132,948.00-189,927.00 USD',
    '$140K-$160K', and Greenhouse pay_input_ranges. Used by C5 v5."""
    out = []
    for m in _RANGE.finditer(norm(text)):
        a, b = _amt(m.group(1)), _amt(m.group(2))
        if a >= 1000 and b >= a:
            out.append((a, b))
    for r in (lookup_job or {}).get("pay_input_ranges") or []:
        if r.get("min_cents") is not None and r.get("max_cents") is not None:
            out.append((r["min_cents"] / 100.0, r["max_cents"] / 100.0))
    return out


def _near(a, b):
    return abs(a - b) <= max(1.0, 0.005 * a)


def check_pay(claim, source_text, lookup_job=None):
    """Claim (Claude): {"min": n|null, "max": n|null, "currency", "period", "quote"} or {"not_stated": true}.
    Check: both numbers must appear in the employer's text or in the structured pay range."""
    c = {"claim": f"pay {claim.get('min')}-{claim.get('max')} {claim.get('period') or ''}".strip(),
         "check": "C5 numbers recomputed from the source"}
    found = money_in_text(source_text) + money_structured(lookup_job)
    if claim.get("not_stated"):
        big = [x for x in found if x >= 1000]
        if big:
            return dict(c, claim="pay not stated", result="contradicted", basis=f"{len(big)} amount(s) in source",
                        why=f"claim says not stated; source has {sorted(set(big))[:4]}")
        return dict(c, claim="pay not stated", result="verified", basis="0 amounts >= 1000 in source", why="")
    want = [x for x in (claim.get("min"), claim.get("max")) if x is not None]
    if not want:
        return dict(c, result="not_checkable", basis="claim has no numbers", why="")
    miss = [w for w in want if not any(abs(w - f) <= max(1.0, 0.005 * w) for f in found)]
    if miss:
        return dict(c, result="contradicted", basis=f"source amounts {sorted(set(found))[:6]}",
                    why=f"{miss} not in the source")
    lo, hi = claim.get("min"), claim.get("max")
    ranges = money_ranges(source_text, lookup_job)
    if lo is not None and hi is not None and ranges:
        if any(_near(lo, a) and _near(hi, b) for a, b in ranges):
            return dict(c, result="verified", basis=f"stated ranges {ranges[:4]}", why="min and max are one stated range")
        return dict(c, result="contradicted", basis=f"stated ranges {ranges[:4]}",
                    why=f"{lo:.0f} and {hi:.0f} both appear, but not as one stated range: the claim merges "
                        "different ranges (e.g. pay zones)")
    return dict(c, result="verified", basis=f"source amounts {sorted(set(found))[:6]}",
                why="every number found (no stated range to match it against)")


# ---------- C6: the run report's numbers vs the trace ----------
NUM = re.compile(r"(?<![\w.])(\d{1,3}(?:,\d{3})+|\d+)(?![\w])")


def check_report_numbers(narrative, trace_counts):
    """Claim: the prose summary of a run (generator: Claude, from the counts). Check: recompute from the trace.

    narrative = {"sentences": [...], "numbers_used": [{"label", "value"}]}. Every number in the prose must be
    declared, every declared number must name a trace count, and the values must be equal."""
    problems = []
    declared = {}
    for n in narrative.get("numbers_used") or []:
        declared.setdefault(int(n["value"]), []).append(n["label"])
        if n["label"] not in trace_counts:
            problems.append(f"label {n['label']!r} is not a trace count")
        elif int(trace_counts[n["label"]]) != int(n["value"]):
            problems.append(f"{n['label']}: claim {n['value']} but trace {trace_counts[n['label']]}")
    for s in narrative.get("sentences") or []:
        for m in NUM.finditer(s):
            v = int(m.group(1).replace(",", ""))
            if 1990 <= v <= 2100 or v in (0,):  # years in dates and a bare zero are not counts
                continue
            if v not in declared:
                problems.append(f"prose number {v} in {s[:70]!r} is not declared and so not checked")
            elif not any(int(trace_counts.get(l, -1)) == v for l in declared[v]):
                problems.append(f"prose number {v} does not equal its trace count(s) {declared[v]}")
    res = "contradicted" if problems else "verified"
    return {"claim": "report numbers", "check": "C6 recompute from trace", "result": res,
            "basis": f"{len(narrative.get('numbers_used') or [])} declared numbers vs {len(trace_counts)} trace counts",
            "why": "; ".join(problems)}
