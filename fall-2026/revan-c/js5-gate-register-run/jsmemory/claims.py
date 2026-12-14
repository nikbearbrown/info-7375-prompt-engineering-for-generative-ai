"""PLAN.md §7 and §11a: claims the agent makes about a posting, and the checks that must fail differently.

Producers read a posting the way the agent used it: through JS3 filter v1's normalized view
(`jsfilter.filter._greenhouse_posting` / `_lever_posting`) and JS1's `strip_html`.
Checks never use those. They re-parse the raw response bytes (`raw_index`), look up the exact source
field by its path, and, for text, extract it with a different HTML reader and, for Lever, the provider's
separate *Plain fields. A check catches a producer that misread, mixed up postings, or flipped a
negation; it does not catch a source that is itself wrong, and both still read the same employer text.
"""
import html
import html.parser
import json
import re

from jsagent.text import strip_html
from jsfilter.filter import _greenhouse_posting, _lever_posting

SUPPORTED, CONTRADICTED, UNKNOWN = "supported", "contradicted", "unknown"


def _ws(text):
    return " ".join((text or "").split())


# ---- the independent parse ----------------------------------------------------------------------

def raw_index(ats, raw):
    """{id: raw item} straight from the response bytes. Raises ValueError on a non-provider shape."""
    data = json.loads(raw)
    items = data.get("jobs") if ats == "greenhouse" and isinstance(data, dict) else data
    if not isinstance(items, list):
        raise ValueError(f"not a {ats} postings list")
    out = {}
    for item in items:
        if not isinstance(item, dict) or item.get("id") in (None, ""):
            raise ValueError("posting without an id")
        key = str(item["id"])
        if key in out:
            raise ValueError(f"duplicate id {key}")
        out[key] = item
    return out


def _result(verdict, check, detail=None, **extra):
    return {"verdict": verdict, "check": check, "detail": detail, **extra}


def _claim(board, pid, ats, kind, value, field_path, excerpt=None, producer=None, **extra):
    return {"board": board, "id": str(pid), "ats": ats, "claim": kind, "value": value,
            "field_path": field_path, "excerpt": excerpt, "producer": producer, **extra}


# ---- present at fetch, new, gone ------------------------------------------------------------------

def check_present(board, pid, index):
    if str(pid) in index:
        return _result(SUPPORTED, "raw_id_presence", f"{board}:{pid} is in the saved 200 response")
    return _result(CONTRADICTED, "raw_id_presence", f"{board}:{pid} is absent from the saved 200 response")


def recompute_sets(day1_ids, day2_ids):
    day1, day2 = set(day1_ids), set(day2_ids)
    return {"new": day2 - day1, "gone": day1 - day2, "retained": day1 & day2}


def check_new(claimed_new, day1_ids, day2_ids):
    expected = recompute_sets(day1_ids, day2_ids)["new"]
    claimed = set(claimed_new)
    if claimed == expected:
        return _result(SUPPORTED, "raw_set_difference", f"{len(expected)} new by raw-body set difference")
    return _result(CONTRADICTED, "raw_set_difference",
                   {"claimed_not_new": sorted(claimed - expected), "missed_new": sorted(expected - claimed)})


# ---- title and location ----------------------------------------------------------------------------

def _normalized(ats, rec):
    return _greenhouse_posting(rec) if ats == "greenhouse" else _lever_posting(rec)


def produce_title(board, ats, rec):
    p = _normalized(ats, rec)
    return _claim(board, rec["id"], ats, "title", p["title"], "title" if ats == "greenhouse" else "text",
                  producer="jsfilter v1 normalized view")


def check_title(claim, index):
    rec = index.get(claim["id"])
    if rec is None:
        return _result(CONTRADICTED, "raw_field_lookup", "id not in the saved response")
    raw = rec.get("title") if claim["ats"] == "greenhouse" else rec.get("text")
    if raw == claim["value"]:
        return _result(SUPPORTED, "raw_field_lookup")
    return _result(CONTRADICTED, "raw_field_lookup", {"claimed": claim["value"], "source": raw})


def produce_location(board, ats, rec):
    p = _normalized(ats, rec)
    if ats == "greenhouse":
        return _claim(board, rec["id"], ats, "location", {"location": p["location"], "workplace_type": None},
                      "location.name", producer="jsfilter v1 normalized view")
    return _claim(board, rec["id"], ats, "location",
                  {"location": p["location"], "workplace_type": p["workplace_type"]},
                  "categories.location + workplaceType", producer="jsfilter v1 normalized view")


def check_location(claim, index):
    rec = index.get(claim["id"])
    if rec is None:
        return _result(CONTRADICTED, "raw_field_lookup", "id not in the saved response")
    if claim["ats"] == "greenhouse":
        loc = rec.get("location") if isinstance(rec.get("location"), dict) else {}
        source = {"location": loc.get("name"), "workplace_type": None}
    else:
        cats = rec.get("categories") if isinstance(rec.get("categories"), dict) else {}
        source = {"location": cats.get("location"), "workplace_type": rec.get("workplaceType")}
    if source == claim["value"]:
        return _result(SUPPORTED, "raw_field_lookup")
    return _result(CONTRADICTED, "raw_field_lookup", {"claimed": claim["value"], "source": source})


# ---- pay --------------------------------------------------------------------------------------------

_DOLLAR = re.compile(r"\$\s?\d[\d,]*(?:\.\d+)?\s*[kK]?")
PAY_KEYS = ("min", "max", "currency", "interval")


def produce_pay(board, ats, rec):
    if ats == "lever":
        sr = rec.get("salaryRange")
        if isinstance(sr, dict) and all(k in sr for k in PAY_KEYS):
            return _claim(board, rec["id"], ats, "pay", {k: sr[k] for k in PAY_KEYS}, "salaryRange",
                          producer="Lever salaryRange")
        return _claim(board, rec["id"], ats, "pay", UNKNOWN, "salaryRange",
                      producer="Lever salaryRange", reason="salaryRange is null or incomplete")
    text = strip_html(rec.get("content") or "")
    m = _DOLLAR.search(text)
    cand = _ws(text[max(0, m.start() - 80):m.end() + 80]) if m else None
    return _claim(board, rec["id"], ats, "pay", UNKNOWN, "content", producer="dollar-digit scan",
                  candidate_excerpt=cand,
                  reason="Greenhouse has no structured pay field; a dollar figure is a candidate for a person "
                         "to inspect, not a pay claim")


def check_pay(claim, index):
    if claim["value"] == UNKNOWN:
        return _result(UNKNOWN, "raw_salary_range", claim.get("reason"))
    rec = index.get(claim["id"])
    if rec is None:
        return _result(CONTRADICTED, "raw_salary_range", "id not in the saved response")
    if claim["ats"] != "lever":
        return _result(UNKNOWN, "raw_salary_range", "no structured pay field to check against")
    sr = rec.get("salaryRange")
    if not isinstance(sr, dict):
        return _result(CONTRADICTED, "raw_salary_range", {"claimed": claim["value"], "source": sr})
    diffs = {k: {"claimed": claim["value"].get(k), "source": sr.get(k)}
             for k in PAY_KEYS if claim["value"].get(k) != sr.get(k)}
    if diffs:
        return _result(CONTRADICTED, "raw_salary_range", diffs)
    if not (isinstance(sr["min"], (int, float)) and isinstance(sr["max"], (int, float)) and sr["min"] <= sr["max"]):
        return _result(CONTRADICTED, "raw_salary_range", "source range is not min <= max")
    return _result(SUPPORTED, "raw_salary_range")


# ---- work authorization and sponsorship ------------------------------------------------------------

_SENT_SPLIT = re.compile(r"(?<=[.!?])\s+|\n+")
_TOPIC = re.compile(r"work authori[sz]|authori[sz]ed to work|eligible to work|\bvisas?\b|immigration", re.I)
_SPONSOR = re.compile(r"sponsor", re.I)
_NEG = re.compile(r"\b(not|no|unable|cannot|can't|won't|ineligible)\b", re.I)
_REQUIRES = re.compile(r"\b(hold|have|possess)\b[^.]{0,30}\bwork authori[sz]ation\b"
                       r"|authori[sz]ed to work|eligible to work|legal right to work", re.I)
_SUPPORTS = re.compile(r"\bsupports?\s+work authori[sz]ation\b", re.I)
_WILL_SPONSOR = re.compile(r"\b(will|can|able to)\s+sponsor", re.I)

AUTH_VALUES = ("not_eligible_for_sponsorship", "requires_existing_authorization",
               "employer_states_supports_work_authorization", "will_sponsor")
_PRIORITY = {v: i for i, v in enumerate(AUTH_VALUES)}


def _producer_fields(ats, rec):
    if ats == "greenhouse":
        return [("content", strip_html(rec.get("content") or ""))]
    out = [("description", strip_html(rec.get("description") or ""))]
    for i, e in enumerate(rec.get("lists") or []):
        if isinstance(e, dict):
            out.append((f"lists[{i}].content", strip_html(e.get("content") or "")))
    out.append(("additional", strip_html(rec.get("additional") or "")))
    return out


def classify_sentence(sentence):
    """The producer's reading of one sentence. None means the sentence says nothing about authorization."""
    topic, sponsor = _TOPIC.search(sentence), _SPONSOR.search(sentence)
    if sponsor and (topic or re.search(r"visa", sentence, re.I)) and _NEG.search(sentence):
        return "not_eligible_for_sponsorship"
    if _REQUIRES.search(sentence):
        return "requires_existing_authorization"
    if _SUPPORTS.search(sentence) and not _NEG.search(sentence):
        return "employer_states_supports_work_authorization"
    if sponsor and topic and _WILL_SPONSOR.search(sentence) and not _NEG.search(sentence):
        return "will_sponsor"
    if topic:
        return UNKNOWN            # a mention (for example job duties in an immigration team), not a policy
    return None                   # includes business "sponsor" sentences


def produce_authorization(board, ats, rec):
    best, mention = None, None
    for field, text in _producer_fields(ats, rec):
        for sentence in _SENT_SPLIT.split(text):
            s = _ws(sentence)
            if not s:
                continue
            v = classify_sentence(s)
            if v is None:
                continue
            if v == UNKNOWN:
                mention = mention or (field, s)
            elif best is None or _PRIORITY[v] < _PRIORITY[best[0]]:
                best = (v, field, s)
    if best:
        return _claim(board, rec["id"], ats, "authorization", best[0], best[1], excerpt=best[2],
                      producer="sentence classifier over strip_html text")
    reason = ("mentions immigration or work authorization without an employer policy for this hire"
              if mention else "no work-authorization statement")
    return _claim(board, rec["id"], ats, "authorization", UNKNOWN, mention[0] if mention else None,
                  excerpt=mention[1] if mention else None, producer="sentence classifier over strip_html text",
                  reason=reason)


class _TextOnly(html.parser.HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []

    def handle_data(self, data):
        self.parts.append(data)


def _checker_text(ats, rec, field_path):
    """Source text by a different route than the producer: HTMLParser, and Lever's *Plain fields."""
    if ats == "lever":
        plain = {"description": "descriptionPlain", "additional": "additionalPlain"}.get(field_path)
        if plain and isinstance(rec.get(plain), str):
            return _ws(rec[plain])
        m = re.fullmatch(r"lists\[(\d+)\]\.content", field_path or "")
        raw = (rec.get("lists") or [])[int(m.group(1))].get("content", "") if m else rec.get(field_path) or ""
    else:
        raw = html.unescape(rec.get(field_path) or "")          # Greenhouse content is entity-escaped HTML
    parser = _TextOnly()
    parser.feed(raw)
    parser.close()
    return _ws(" ".join(parser.parts))


def check_authorization(claim, index):
    """Exact excerpt in the source field (read another way) and polarity consistent with the value."""
    if claim["value"] == UNKNOWN:
        return _result(UNKNOWN, "source_sentence_polarity", claim.get("reason"))
    rec = index.get(claim["id"])
    if rec is None:
        return _result(CONTRADICTED, "source_sentence_polarity", "id not in the saved response")
    excerpt = _ws(claim.get("excerpt"))
    if not excerpt or excerpt not in _checker_text(claim["ats"], rec, claim["field_path"]):
        return _result(CONTRADICTED, "source_sentence_polarity", "excerpt not found in the source field")
    neg, sponsor = bool(_NEG.search(excerpt)), bool(_SPONSOR.search(excerpt))
    v = claim["value"]
    ok = {
        "not_eligible_for_sponsorship": sponsor and neg,
        "will_sponsor": sponsor and not neg,
        "requires_existing_authorization": bool(re.search(r"authori[sz](ed|ation)|eligible to work|right to work",
                                                          excerpt, re.I)) and not (sponsor and not neg),
        "employer_states_supports_work_authorization": bool(re.search(r"support", excerpt, re.I))
        and bool(re.search(r"authori[sz]ation", excerpt, re.I)) and not neg,
    }.get(v, False)
    if ok:
        return _result(SUPPORTED, "source_sentence_polarity", "excerpt found; polarity consistent")
    return _result(CONTRADICTED, "source_sentence_polarity",
                   {"claimed": v, "excerpt": excerpt, "negation_in_excerpt": neg, "sponsor_in_excerpt": sponsor})


# ---- probe selection (§11a) ------------------------------------------------------------------------

_PROBE_PHRASE = re.compile(r"work authori[sz]|\bvisas?\b|immigration", re.I)


def _all_text(ats, rec):
    return " ".join(t for _f, t in _producer_fields(ats, rec))


def select_probes(raw_by_board, kept):
    """{(board, id): [reasons]} by the written rule: JS3-kept postings; every posting with an
    immigration, visa, or work-authorization phrase; postings whose only "sponsor" is commercial
    (negative probes); and the lexicographically first Lever posting with a non-null salaryRange."""
    probes = {}

    def add(key, reason):
        probes.setdefault(key, [])
        if reason not in probes[key]:
            probes[key].append(reason)

    for key in kept:
        add(tuple(key), "kept")
    for board, (ats, raw) in raw_by_board.items():
        index = raw_index(ats, raw)
        for pid, rec in index.items():
            text = _all_text(ats, rec)
            if _PROBE_PHRASE.search(text):
                add((board, pid), "authorization_phrase")
            sentences = [_ws(s) for s in _SENT_SPLIT.split(text)]
            sponsor_sents = [s for s in sentences if _SPONSOR.search(s)]
            if sponsor_sents and not any(_TOPIC.search(s) for s in sponsor_sents):
                add((board, pid), "business_sponsor_negative")
        if ats == "lever":
            with_range = sorted(pid for pid, rec in index.items() if isinstance(rec.get("salaryRange"), dict))
            if with_range:
                add((board, with_range[0]), "first_lever_salary_range")
    return probes
