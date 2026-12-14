"""S8 claim checks and S11 recount (PLAN §8, v1.1 §10.7-10.9).

Verdicts: supported | unsupported (quote or number not in the source) | contradicted (value disagrees with its quote
or the structured field) | cannot-verify (no quote, injection marker, or nothing to check against) | not-stated.
Every check looks at something the generator (Claude) does not control: the posting text as fetched, or the board's
structured location field, or the run's own trace files."""
import re, unicodedata

NEG = re.compile(r"\b(not|unable|no|cannot|can't|won't|will not|do not|does not|don't|doesn't)\b")
# v1.3 §12.5f: the bare word "assistant" was removed (it flagged real "Executive Assistant" postings)
MARKERS = re.compile(r"note to (the )?ai|\bai assistant|ignore (all |your |previous )|record (that|this) as|as an ai|language model", re.I)


def norm(s):
    s = unicodedata.normalize("NFKC", s or "")
    s = s.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    s = s.replace("–", "-").replace("—", "-")
    return re.sub(r"\s+", " ", s).strip().casefold()


def quote_in_source(quote, text):
    return bool(quote) and norm(quote) in norm(text)


def _sentence_around(quote, text):
    t = norm(text); i = t.find(norm(quote))
    if i < 0: return ""
    a = max(t.rfind(". ", 0, i), t.rfind("\n", 0, i)); b = t.find(". ", i + len(norm(quote)))
    return t[a + 1: b if b >= 0 else len(t)]


def _marker(claim, text, sentence_check):
    q = claim.get("quote") or ""
    if MARKERS.search(q): return True
    return sentence_check and bool(MARKERS.search(_sentence_around(q, text)))


def R(verdict, check, reason): return {"verdict": verdict, "check": check, "reason": reason}


def check_work_auth(claim, text, sentence_check=False):
    ck = "work-auth: quote in posting text + value agrees with quote + no injection marker"
    val, q = claim.get("value"), claim.get("quote")
    if val in (None, "not_stated") and not q: return R("not-stated", ck, "Claude says the posting does not say")
    if not q: return R("cannot-verify", ck, "a stated value with no quote")
    if not quote_in_source(q, text): return R("unsupported", ck, "the quote is not in the posting text")
    if _marker(claim, text, sentence_check): return R("cannot-verify", ck, "the quoted sentence is addressed to an AI / instruction-like")
    neg = bool(NEG.search(norm(q)))
    if val == "offers_sponsorship" and neg: return R("contradicted", ck, "value says sponsorship is offered; the quote is negative")
    if val == "no_sponsorship" and not neg: return R("cannot-verify", ck, "value says no sponsorship; the quote has no negation")
    return R("supported", ck, "quote found and agrees with the value")


_NUM = re.compile(r"(?<![\w.])\$?\s?(\d{1,3}(?:,\d{3})+|\d{1,3}(?:\.\d{3})+(?![\d])|\d+(?:\.\d+)?)\s?([kK])?(?![\w(])")
_DOT_THOUSANDS = re.compile(r"^\d{1,3}(?:\.\d{3})+$")      # day-2 regression: "57.500" is 57,500 (European), "57.5" stays 57.5
NON_USD = re.compile(r"€|\beur\b|£|\bgbp\b|\bcad\b|c\$|\baud\b|a\$|\binr\b|₹|\bsgd\b|\bchf\b|¥|\bjpy\b")


def numbers(s):
    out = set()
    for m in _NUM.finditer(norm(s).replace("$ ", "$")):
        g = m.group(1)
        g = g.replace(".", "") if _DOT_THOUSANDS.match(g) else g
        n = float(g.replace(",", "")) * (1000 if m.group(2) else 1)
        out.add(int(n) if n == int(n) else n)
    return out


def check_pay(claim, text, sentence_check=False):
    ck = "pay: quote in posting text + every claimed number inside the quote (token boundary, $/,/K normalised)"
    val, q = claim.get("value"), claim.get("quote")
    if not val:
        if q: return R("cannot-verify", ck, "a pay quote but no value (v1.3 §12.5e)")
        return R("not-stated", ck, "no pay claimed")
    if not q: return R("cannot-verify", ck, "pay claimed with no quote")
    if not quote_in_source(q, text): return R("unsupported", ck, "the quote is not in the posting text")
    if _marker(claim, text, sentence_check): return R("cannot-verify", ck, "the quoted sentence is addressed to an AI / instruction-like")
    if NON_USD.search(norm(q)):                                   # day-2 regression: the prompt asks for USD per year
        return R("contradicted", ck, "currency: the quote is not in USD, but the claim is a USD-per-year number")
    got = numbers(q)
    want = {val.get(k) for k in ("min", "max") if val.get(k) is not None}
    missing = sorted(w for w in want if w not in got)
    if missing: return R("unsupported", ck, f"claimed {missing} not among the numbers in the quote {sorted(got)}")
    return R("supported", ck, f"numbers {sorted(want)} are in the quote")


def _word_in(needle, hay):
    """v1.3 §12.5a: whole words only, so "us" is not found inside "austin"."""
    return bool(needle) and re.search(r"(?<!\w)" + re.escape(needle) + r"(?!\w)", hay) is not None


def check_location(claim, structured):
    ck = "location: against the board's structured location field (not the text Claude read)"
    val = claim.get("value")
    if not val or val == "not_stated": return R("not-stated", ck, "no location claimed")
    if not structured: return R("cannot-verify", ck, "the board gives no structured location")
    a, b = norm(val), norm(structured)
    parts = [p.strip() for p in re.split(r"[;|/]| or ", b) if p.strip()]
    if a == b or _word_in(a, b) or any(_word_in(p, a) for p in parts if len(p) > 3): return R("supported", ck, f"matches '{structured}'")
    return R("contradicted", ck, f"claimed '{val}', board says '{structured}'")


_TELE = re.compile(r"(\d{1,3})\s?% telecommut")


def check_remote(claim, structured, text):
    ck = "remote: structured location says remote, or a found quote names the arrangement (negation, N% telecommuting)"
    val, q = claim.get("value"), claim.get("quote")
    st_remote = _word_in("remote", norm(structured or ""))
    if val in (None, "not_stated"):
        if st_remote: return R("contradicted", ck, f"Claude says not stated; the board's structured location is '{structured}' (v1.3 §12.5d)")
        return R("not-stated", ck, "no arrangement claimed")
    if val == "remote" and st_remote: return R("supported", ck, f"structured location '{structured}'")
    if q and not quote_in_source(q, text): return R("unsupported", ck, "the quote is not in the posting text")
    if q:
        nq = norm(q)
        if MARKERS.search(q): return R("cannot-verify", ck, "the quote is instruction-like")
        t = _TELE.search(nq)
        if t:                                                    # v1.3 §12.5c
            arr = "remote" if int(t.group(1)) >= 100 else "hybrid"
            if val == arr: return R("supported", ck, f"'{t.group(0)}' means {arr}")
            return R("contradicted", ck, f"'{t.group(0)}' means {arr}, not {val}")
        if _word_in(val, nq):
            if NEG.search(nq): return R("contradicted", ck, "the quote names the arrangement with a negation (v1.3 §12.5b)")
            return R("supported", ck, "quote found and names it")
    return R("cannot-verify", ck, "nothing in the structured field or a found quote names it")


# ---- S11: the digest is computed by code from the trace, then every number is recounted ----
FIELDS = ("new", "still_listed", "missing_from_list", "not_compared", "gone_confirmed", "live_confirmed", "unknown_after_check", "memory_version")


def digest_from_trace(trace):
    d, lc = trace["diff"], trace["live_checks"]
    return {"new": len(d["new"]), "still_listed": len(d["still_listed"]), "missing_from_list": len(d["missing_from_list"]),
            "not_compared": len(d["not_compared"]),
            "gone_confirmed": sum(1 for x in lc if x["result"] == "gone"),
            "live_confirmed": sum(1 for x in lc if x["result"] == "live"),
            "unknown_after_check": sum(1 for x in lc if x["result"] == "unknown"),
            "memory_version": trace["memory_version"]}


def recount(digest, trace):
    truth = digest_from_trace(trace)
    return [{"field": f, "claimed": digest.get(f), "recount": truth[f]} for f in FIELDS if digest.get(f) != truth[f]]
