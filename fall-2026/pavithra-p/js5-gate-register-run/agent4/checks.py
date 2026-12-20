"""Step S7 (PLAN.md section 6): checks C1 to C5 against the source, and C6 on the summary's counts.

Every check uses the board's structured fields, a lookup, or fixed rules over the source text, never Claude's reading
of the posting, so it fails in different ways from the thing that made the claim. Each result is one of supported,
unsupported or cannot tell, with the check's name and its reason. "Not stated" is checked too: it is unsupported when
the source does state the fact.
"""
import re

from agent import rule

SUPPORTED, UNSUPPORTED, CANNOT_TELL = "supported", "unsupported", "cannot tell"


def result(check, verdict, reason, **extra):
    return {"check": check, "result": verdict, "reason": reason, **extra}


def norm(text):
    """Lower case, one space, plain quotes and dashes: so a quote copied from HTML still matches."""
    text = (text or "").replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    text = text.replace("–", "-").replace("—", "-").replace(" ", " ")
    return " ".join(text.split()).casefold()


def posting_text(job):
    return " ".join(rule.description_text(job).split())


def quote_in(quote, text):
    q = norm(quote).strip(" .")
    return bool(q) and q in norm(text)


def sentences(text):
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n+|•", text) if s.strip()]


# ---------- C1: listed by the source ----------

def c1_listed(system, in_good_list, lookup):
    """lookup: None (no per-posting URL, or not looked up) or {"status": listed|gone|cannot tell, "reason", "url"}."""
    if system == "ashby" or lookup is None:
        if in_good_list:
            return result("C1", SUPPORTED, "in a board list that passed S2; Ashby has no per-posting URL, so the list is the only source",
                          method="board list")
        return result("C1", CANNOT_TELL, "not in the list and not looked up: not listed, cannot tell", method="board list")
    if lookup["status"] == "listed":
        return result("C1", SUPPORTED, f"the posting's own URL answered 200 with the same id ({lookup['url']})",
                      method="posting lookup")
    if lookup["status"] == "gone":
        return result("C1", UNSUPPORTED, f"the posting's own URL answered 404 ({lookup['url']})", method="posting lookup")
    return result("C1", CANNOT_TELL, f"lookup gave no clear answer: {lookup['reason']}", method="posting lookup")


# ---------- C2: new ----------

def c2_new(key, in_memory_before, board_prev_result, published, prev_success_at):
    """'New to memory' needs the board to have passed S2 on the previous run. A second label from the source's date."""
    if in_memory_before:
        return result("C2", UNSUPPORTED, "already in memory", label=None)
    if board_prev_result != "checked":
        return result("C2", CANNOT_TELL, "the board failed on the previous run, so absence then proves nothing", label=None)
    if not published:
        label = "new to memory; published date unknown"
    elif prev_success_at and published > prev_success_at:
        label = "newly published (source date after the previous successful fetch)"
    else:
        label = "new to memory, published earlier (source date before the previous successful fetch)"
    return result("C2", SUPPORTED, f"not in memory and the board was checked on the previous run; {label}", label=label)


# ---------- C3: location and remote ----------

REMOTE_WORDS = {"remote": [r"\bremote\b", r"work from home", r"\bwfh\b", r"anywhere in the (?:us|united states)"],
                "hybrid": [r"\bhybrid\b", r"days? (?:a|per) week in (?:the )?office", r"in[- ]office \d"],
                "on-site": [r"\bon[- ]?site\b", r"\bin[- ]person\b", r"in the office (?:five|5) days"]}


def quote_says(quote):
    """What a quote says about remote work by fixed word lists, or None. Two values at once is None."""
    found = {v for v, pats in REMOTE_WORDS.items() if any(re.search(p, norm(quote)) for p in pats)}
    return found.pop() if len(found) == 1 else None


def c3_remote(claim, field_value, fields_read, disagreement):
    value, quote = claim["value"], claim.get("quote", "")
    if disagreement:
        return result("C3", CANNOT_TELL, f"the source's fields disagree: {disagreement}", fields=fields_read)
    if field_value is None:
        return result("C3", CANNOT_TELL, f"the source states no workplace field ({fields_read})", fields=fields_read)
    said = quote_says(quote) if value != "not stated" else None
    if said and said != field_value:
        return result("C3", CANNOT_TELL, f"the text says {said} but the field says {field_value}", fields=fields_read)
    if value == "not stated":
        return result("C3", UNSUPPORTED, f"Claude said not stated, but the source field says {field_value}", fields=fields_read)
    if value == field_value:
        return result("C3", SUPPORTED, f"matches the source field ({fields_read})", fields=fields_read)
    return result("C3", UNSUPPORTED, f"Claude said {value}, the source field says {field_value}", fields=fields_read)


US_STATES_CA = re.compile(r"\bCA\b")


# One-word US state names, so "California" matches a source that writes "CA" (the CA/Canada trap is handled first)
STATE_CODES = {"alabama": "AL", "alaska": "AK", "arizona": "AZ", "arkansas": "AR", "california": "CA", "colorado": "CO",
               "connecticut": "CT", "delaware": "DE", "florida": "FL", "georgia": "GA", "hawaii": "HI", "idaho": "ID",
               "illinois": "IL", "indiana": "IN", "iowa": "IA", "kansas": "KS", "kentucky": "KY", "louisiana": "LA",
               "maine": "ME", "maryland": "MD", "massachusetts": "MA", "michigan": "MI", "minnesota": "MN",
               "mississippi": "MS", "missouri": "MO", "montana": "MT", "nebraska": "NE", "nevada": "NV", "ohio": "OH",
               "oklahoma": "OK", "oregon": "OR", "pennsylvania": "PA", "tennessee": "TN", "texas": "TX", "utah": "UT",
               "vermont": "VT", "virginia": "VA", "washington": "WA", "wisconsin": "WI", "wyoming": "WY"}


def _place_in(word, location_field):
    if norm(word) in norm(location_field):
        return True
    code = STATE_CODES.get(word.lower())
    return bool(code and re.search(rf"\b{code}\b", location_field))


def c3_location(claim, location_field):
    value = claim["value"] if isinstance(claim.get("value"), str) else ""
    if value == "not stated":
        if location_field.strip():
            return result("C3-loc", UNSUPPORTED, f"Claude said not stated, the source location is {location_field!r}")
        return result("C3-loc", CANNOT_TELL, "the source has no location either")
    if not location_field.strip():
        return result("C3-loc", CANNOT_TELL, "the source has no structured location")
    # My JS1 finding: Pinterest writes "CA" for both California and Canada.
    if US_STATES_CA.search(location_field) and not re.search(r"california|canada|united states|\busa?\b", location_field, re.I):
        if re.search(r"california|canada", value, re.I):
            return result("C3-loc", CANNOT_TELL, f"the source says only 'CA' ({location_field!r}), which can mean California or Canada")
    place_words = [w for w in re.findall(r"[A-Za-z][A-Za-z.'-]+", value) if len(w) > 2 and w.lower() not in
                   {"the", "and", "office", "based", "role", "this", "position", "headquarters", "hybrid", "remote", "usa", "united", "states"}]
    if not place_words:
        return result("C3-loc", CANNOT_TELL, f"Claude's location {value!r} names no place to compare")
    # Every place word must be in the source (fixed 2026-12-06: one shared word such as "San" was enough before)
    missed = [w for w in place_words if not _place_in(w, location_field)]
    if not missed:
        return result("C3-loc", SUPPORTED, f"{', '.join(place_words)} is in the source location {location_field!r}")
    return result("C3-loc", UNSUPPORTED, f"{', '.join(missed)} is not in the source location {location_field!r}")


# ---------- C4: sponsorship and work authorization ----------

NOT_OFFERED = ["not eligible for immigration sponsorship", "not eligible for visa sponsorship", "unable to sponsor",
               "unable to provide visa sponsorship", "unable to provide sponsorship", "do not offer visa sponsorship",
               "does not offer visa sponsorship", "will not sponsor", "cannot sponsor", "not able to sponsor",
               "no visa sponsorship", "without the need for sponsorship", "without the need for visa sponsorship",
               "without requiring sponsorship", "without sponsorship", "does not provide sponsorship",
               "do not provide sponsorship", "not provide visa sponsorship", "not sponsor", "not offering sponsorship",
               "sponsorship is not available", "sponsorship will not be"]
OFFERED = ["visa sponsorship is available", "visa sponsorship available", "we sponsor", "will sponsor",
           "sponsorship is available", "offer visa sponsorship", "provide visa sponsorship", "offers visa sponsorship",
           "eligible for visa sponsorship", "eligible for immigration sponsorship", "sponsorship available"]
CONDITIONAL = [r"\bbut\b", r"\bexcept\b", r"\bonly\b", r"\bfor this role\b", r"\bmay\b", r"\bcase[- ]by[- ]case\b",
               r"\bdepending\b", r"\bin some\b"]
VISA_WORDS = re.compile(r"visa|immigration|h-?1b|work permit|green card|sponsor", re.I)
WORK_AUTH = re.compile(r"authori[sz]ed to work|work authori[sz]ation|eligible to work|right to work|legally authori[sz]ed|employment authori[sz]ation", re.I)


def sponsorship_in_text(text):
    """What the text says by the fixed lists: (value, sentence, false_friends).

    value: offered, not offered, not stated, or cannot tell (a conditional, mixed or conflicting statement).
    false_friends: sentences that use "sponsor" in another sense (an executive sponsor, sponsored events).
    """
    verdicts, false_friends = [], []
    for s in sentences(text):
        n = norm(s)
        if "sponsor" not in n:
            continue
        neg = any(p in n for p in NOT_OFFERED)
        pos = any(p in n for p in OFFERED if not any(p in q and q in n for q in NOT_OFFERED))
        if not neg and not pos:
            if re.search(r"visa|immigration|h-?1b", n):
                verdicts.append((CANNOT_TELL, s))
            else:
                false_friends.append(s)
            continue
        if (neg and pos) or any(re.search(c, n) for c in CONDITIONAL):
            verdicts.append((CANNOT_TELL, s))
        else:
            verdicts.append(("not offered" if neg else "offered", s))
    if not verdicts:
        return "not stated", "", false_friends
    values = {v for v, _ in verdicts}
    if len(values) == 1:
        return values.pop(), verdicts[0][1], false_friends
    return CANNOT_TELL, " | ".join(s for _, s in verdicts), false_friends


def c4_sponsorship(claim, text):
    value, quote = claim["value"], claim.get("quote", "")
    in_text, sentence, false_friends = sponsorship_in_text(text)
    extra = {"text_says": in_text, "sentence": sentence[:300], "false_friends": [f[:160] for f in false_friends[:3]]}
    if value != "not stated" and not quote_in(quote, text):
        return result("C4", UNSUPPORTED, "the quote is not in the posting text", **extra)
    if in_text == CANNOT_TELL:
        return result("C4", CANNOT_TELL, "the text's statement is conditional or mixed, so the rules do not decide it", **extra)
    if value == in_text:
        return result("C4", SUPPORTED, f"the fixed phrase lists read the text as {in_text}", **extra)
    if value == "not stated":
        return result("C4", UNSUPPORTED, f"Claude said not stated, but the text says {in_text}: {sentence[:160]!r}", **extra)
    return result("C4", UNSUPPORTED, f"Claude said {value}, the phrase lists read the text as {in_text}", **extra)


def c4_work_authorization(claim, text):
    value, quote = claim["value"], claim.get("quote", "")
    match = WORK_AUTH.search(text)
    if value == "not stated":
        if match:
            return result("C4-auth", UNSUPPORTED, f"Claude said not stated, but the text has {match.group(0)!r}")
        return result("C4-auth", SUPPORTED, "the text has no work-authorization phrase")
    if not quote_in(quote, text):
        return result("C4-auth", UNSUPPORTED, "the quote is not in the posting text")
    if WORK_AUTH.search(quote):
        return result("C4-auth", SUPPORTED, "the quote is in the text and is about authorization to work (a separate fact from sponsorship)")
    return result("C4-auth", UNSUPPORTED, "the quote is in the text but is not about authorization to work")


# ---------- C5: pay ----------

MONEY = re.compile(r"\$\s?(\d[\d,]*(?:\.\d+)?)\s?([kKmM])?")
PAY_WORDS = re.compile(r"salary|base pay|\bbase\b|compensation|pay range|\bpay\b|hourly rate|wage|\bOTE\b", re.I)
BENEFIT_WORDS = re.compile(r"\bhra\b|stipend|reimburse|coverage|fertility|allowance|lifetime|401\(?k\)?|match|bonus pool|per diem", re.I)
YEAR_WORDS = re.compile(r"per year|annual|annually|/\s?yr|/\s?year|a year|yearly", re.I)  # PLAN.md C5: a stated period only; "base salary" alone states none
HOUR_WORDS = re.compile(r"per hour|hourly|/\s?hr|/\s?hour|an hour", re.I)


def amounts(text):
    out = []
    for num, suffix in MONEY.findall(text):
        value = float(num.replace(",", ""))
        if suffix in ("k", "K"):
            value *= 1000
        elif suffix in ("m", "M"):
            value *= 1_000_000
        out.append(value)
    return out


def close(a, b):
    return a is not None and b is not None and abs(float(a) - float(b)) <= max(1000.0, 0.01 * float(b))


def pay_in_text(text):
    """Dollar amounts that stand next to a pay word (within the same sentence), benefit sentences left out."""
    found = []
    for s in sentences(text):
        if MONEY.search(s) and PAY_WORDS.search(s) and not BENEFIT_WORDS.search(s):
            found.append(s)
    return found


def c5_pay(claim, text, structured):
    value, quote = claim["value"], claim.get("quote", "")
    if structured:
        if value == "not stated":
            return result("C5", UNSUPPORTED, f"Claude said not stated, but the board's {structured[0]['field']} states pay",
                          structured=structured)
        for s in structured:
            if close(value.get("min"), s["min"]) and close(value.get("max"), s["max"]):
                if s.get("period") and value.get("period") != s["period"]:
                    return result("C5", UNSUPPORTED, f"numbers match {s['field']} but the period is {value.get('period')}, the field says {s['period']}",
                                  structured=structured)
                if s.get("currency") and value.get("currency") and value["currency"] != s["currency"]:
                    return result("C5", UNSUPPORTED, f"currency {value['currency']} but the field says {s['currency']}", structured=structured)
                return result("C5", SUPPORTED, f"matches the board's {s['field']}: {s['min']:g} to {s['max']:g} {s.get('currency')} per {s.get('period')}",
                              structured=structured)
        return result("C5", UNSUPPORTED, f"Claude said {value.get('min')} to {value.get('max')}; the board's {structured[0]['field']} says "
                      + "; ".join(f"{s['min']:g} to {s['max']:g}" for s in structured), structured=structured)
    text_pay = pay_in_text(text)
    if value == "not stated":
        if text_pay:
            return result("C5", UNSUPPORTED, f"Claude said not stated, but the text has {text_pay[0][:160]!r}")
        return result("C5", SUPPORTED, "no structured pay field and no dollar amount next to a pay word in the text")
    if not quote_in(quote, text):
        return result("C5", UNSUPPORTED, "the quote is not in the posting text")
    if BENEFIT_WORDS.search(quote) or not PAY_WORDS.search(quote):
        return result("C5", UNSUPPORTED, "the quote is a benefit or has no pay word, so it is not pay")
    nums = amounts(quote)
    if not (any(close(value["min"], n) for n in nums) and any(close(value["max"], n) for n in nums)):
        return result("C5", UNSUPPORTED, f"the claimed numbers {value['min']} and {value['max']} are not in the quote")
    period = "hour" if HOUR_WORDS.search(quote) else ("year" if YEAR_WORDS.search(quote) else None)
    if period is None:
        return result("C5", CANNOT_TELL, "the numbers are in the quote but it states no pay period")
    if period != value["period"]:
        return result("C5", UNSUPPORTED, f"the quote's period is {period}, Claude said {value['period']}")
    return result("C5", SUPPORTED, "the quote is in the text, has a pay word, the numbers and the period match")


# ---------- C6: the summary's counts ----------

COUNT_NAMES = {  # name -> the phrase that must follow its number in the paragraph
    "boards_checked": "boards checked", "boards_failed": "boards failed", "lookups_made": "lookups made",
    "new": "new", "listed": "listed", "gone": "gone", "not_listed": "not listed", "cannot_tell": "cannot tell",
    "shortlisted": "shortlisted", "claims_supported": "claims supported", "claims_unsupported": "claims unsupported",
    "claims_cannot_tell": "claims cannot tell",
}


def c6_summary(summary, recomputed):
    """summary: {"counts": {...}, "paragraph": "..."}. recomputed: {name: int}. Returns (ok, problems)."""
    problems = []
    counts = summary.get("counts") if isinstance(summary, dict) else None
    if not isinstance(counts, dict):
        return False, ["the summary has no counts object"]
    missing = sorted(set(COUNT_NAMES) - set(counts))
    extra = sorted(set(counts) - set(COUNT_NAMES))
    if missing:
        problems.append(f"missing counts: {', '.join(missing)}")
    if extra:
        problems.append(f"unexpected counts: {', '.join(extra)}")
    for name in COUNT_NAMES:
        if name in counts and counts[name] != recomputed.get(name):
            problems.append(f"{name}: the summary says {counts[name]}, recomputed from the trace and memory {recomputed.get(name)}")
    paragraph = summary.get("paragraph") or ""
    phrases = sorted(COUNT_NAMES.items(), key=lambda kv: -len(kv[1]))
    pattern = re.compile(r"(\d+)\s+(" + "|".join(re.escape(p) for _, p in phrases) + r")\b", re.I)
    by_phrase = {p: n for n, p in COUNT_NAMES.items()}
    used = set()
    for m in pattern.finditer(paragraph):
        name = by_phrase[m.group(2).lower()]
        used.update(range(m.start(1), m.end(1)))
        if int(m.group(1)) != recomputed.get(name):
            problems.append(f"the paragraph says {m.group(1)} {m.group(2)}, recomputed {recomputed.get(name)}")
    for m in re.finditer(r"\d+", paragraph):
        if m.start() not in used:
            problems.append(f"the paragraph has a number with no count name after it: {m.group(0)!r}")
    return not problems, problems
