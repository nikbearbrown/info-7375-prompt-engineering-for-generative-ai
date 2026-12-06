"""S5 (make claims) and S6 (check claims): the tool evidence matrix, PLAN.md section 6.

Every claim names its generator. A check never uses the same thing as its generator:
  live          generator: today's board list         check: the posting's own URL now (S3)
  new           generator: S2 set difference          check: scripts/recompute_diff.py (imports nothing from agent4)
  remote        generator: Claude reading the text    check: the board's structured field (C4: disagreement -> cannot_check)
  sponsorship   generator: Claude reading the text    check: verbatim quote + a fixed keyword/negation rule (C6)
  pay           generator: Claude reading the text    check: Lever salaryRange, or both numbers in a pay-phrase sentence (C6)
  summary counts (S7, coordinator) are checked by recount() below.
Statuses: verified | failed | cannot_check. A failed claim keeps both values and is never dropped (C5).
"""
import json
import re
import unicodedata

from agent4.claude import ask_claude, parse_json_reply

REMOTE = ("remote", "hybrid", "onsite", "not_stated")
SPONSOR = ("sponsors", "does_not_sponsor", "requires_authorization", "does_not_say")
NEGATION = re.compile(r"\b(not|unable|cannot|can't|won't|no)\b", re.I)          # PLAN.md section 6, as written
PAY_PHRASE = re.compile(r"base range|salary range|pay range|compensation|base salary", re.I)


def normalize(s: str) -> str:
    s = unicodedata.normalize("NFKC", s or "")
    s = s.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    s = s.replace("–", "-").replace("—", "-").replace(" ", " ")
    return re.sub(r"\s+", " ", s).strip().lower()


def sentences(text: str) -> list[str]:
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n+", text or "") if s.strip()]


def sentence_with(quote: str, text: str):
    """The sentence of `text` that contains the (normalized) quote, or None if the quote is not there verbatim."""
    q = normalize(quote)
    if len(q) < 3 or q not in normalize(text):
        return None
    for s in sentences(text):
        if q in normalize(s):
            return s
    return text   # the quote spans a sentence break: judge it against the whole text


# ---------------------------------------------------------------- S5: claims -----------------------------

def validate_reading(obj) -> tuple:
    if not isinstance(obj, dict) or set(obj) != {"remote", "sponsorship", "pay"}:
        return None, "keys must be exactly remote, sponsorship, pay"
    r, s, p = obj["remote"], obj["sponsorship"], obj["pay"]
    if not isinstance(r, dict) or r.get("value") not in REMOTE or not isinstance(r.get("quote"), str):
        return None, f"bad remote: {r!r}"[:120]
    if not isinstance(s, dict) or s.get("value") not in SPONSOR or not isinstance(s.get("quote"), str):
        return None, f"bad sponsorship: {s!r}"[:120]
    if not isinstance(p, dict) or set(p) != {"min", "max", "currency", "quote"} or not isinstance(p["quote"], str):
        return None, f"bad pay: {p!r}"[:120]
    for k in ("min", "max"):
        if p[k] is not None and not isinstance(p[k], (int, float)):
            return None, f"pay {k} must be a number or null"
    return obj, None


def read_posting(posting: dict, template: str, ask=ask_claude) -> dict:
    """One fresh, tool-less Claude session reads the posting (the generator for remote, sponsorship, pay)."""
    reply = ask(template, f"title: {posting['title']}\n\ntext:\n{posting['content_text']}")
    obj, why = parse_json_reply(reply.get("raw_text"))
    if obj is not None:
        obj, why = validate_reading(obj)
    return {"reading": obj, "rejection": why, "session_id": reply.get("session_id"),
            "asked_at_utc": reply.get("asked_at_utc"), "models_reported": reply.get("models_reported"),
            "raw_text": reply.get("raw_text")}


# ---------------------------------------------------------------- S6: checks -----------------------------

def check_live(claim_live: bool, lv: dict | None) -> dict:
    if lv is None or lv["label"] in ("unchecked", "error", "present_in_list", "absent_from_list"):
        why = {"present_in_list": "Ashby has no per-posting check; only the list says so"}.get(
            lv["label"] if lv else "", f"S3 gave {lv['label'] if lv else 'no result'}")
        return {"status": "cannot_check", "check": "S3 per-posting GET", "check_value": lv and lv["label"], "why": why}
    ok = (lv["label"] == "live") == claim_live
    return {"status": "verified" if ok else "failed", "check": f"GET {lv['url']} -> {lv['status']}",
            "check_value": lv["label"], "why": "" if ok else "the board list says live; the posting's own URL says gone"}


def structured_remote(posting_raw: dict, ats: str):
    """(value, detail) from the board's own fields, or (None, why) when there is no single answer."""
    if ats == "lever":
        wt = (posting_raw.get("workplaceType") or "").lower()
        return ({"remote": "remote", "hybrid": "hybrid", "onsite": "onsite"}.get(wt), f"workplaceType={wt or None}")
    if ats == "ashby":
        wt, ir = posting_raw.get("workplaceType"), posting_raw.get("isRemote")
        detail = f"workplaceType={wt}, isRemote={ir}"
        val = {"Remote": "remote", "Hybrid": "hybrid", "OnSite": "onsite"}.get(wt)
        if val is None:
            return None, detail + " (no workplaceType)"
        if (ir is True and val != "remote") or (ir is False and val == "remote"):
            return None, detail + " (the two fields disagree: C4)"
        return val, detail
    return None, "Greenhouse has no remote field; only location.name"


def check_remote(claim: dict, posting_raw: dict, ats: str) -> dict:
    val, detail = structured_remote(posting_raw, ats)
    if val is None:
        return {"status": "cannot_check", "check": "structured field", "check_value": detail, "why": detail}
    ok = claim["value"] == val
    return {"status": "verified" if ok else "failed", "check": "structured field", "check_value": f"{val} ({detail})",
            "why": "" if ok else f"Claude read {claim['value']!r}; the employer's field says {val!r}"}


def sponsorship_rule(sentence: str):
    """PLAN.md section 6, as written: the sentence must mention sponsor/authoriz; negation -> does_not_sponsor."""
    if not re.search(r"sponsor|authoriz", sentence, re.I):
        return None
    return "does_not_sponsor" if NEGATION.search(sentence) else "sponsors"


MENTIONS_SPONSORSHIP = re.compile(r"\b(sponsor\w*|visas?|work authori[sz]\w*|authori[sz]ed to work|right to work)\b", re.I)


def check_sponsorship(claim: dict, text: str) -> dict:
    q = claim["quote"].strip()
    if not q:
        if claim["value"] != "does_not_say":
            return {"status": "failed", "check": "no quote", "check_value": "does_not_say",
                    "why": f"claim {claim['value']!r} has no quote; only does_not_say passes"}
        # Reopened 2026-12-06 (PLAN.md section 10, R1): "does_not_say" used to pass without reading the text.
        hit = next((s for s in sentences(text) if MENTIONS_SPONSORSHIP.search(s)), None)
        if hit:
            return {"status": "failed", "check": "whole-text keyword search", "check_value": hit[:160],
                    "why": "Claude says the posting does not say; this sentence mentions sponsorship or authorization"}
        return {"status": "verified", "check": "whole-text keyword search", "check_value": "no mention of sponsor/visa/authorization",
                "why": ""}
    sent = sentence_with(q, text)
    if sent is None:
        return {"status": "failed", "check": "verbatim lookup", "check_value": "quote not in the posting",
                "why": "the quote is not in the posting text"}
    rule = sponsorship_rule(sent)
    if rule is None:
        return {"status": "failed", "check": "keyword rule", "check_value": "sentence has no sponsor/authoriz",
                "why": f"the quoted sentence does not mention sponsorship: {sent[:120]!r}"}
    ok = claim["value"] == rule
    return {"status": "verified" if ok else "failed", "check": "verbatim lookup + keyword/negation rule",
            "check_value": rule, "why": "" if ok else f"rule over the sentence gives {rule!r}: {sent[:160]!r}"}


def _nums(s: str) -> set:
    return {int(x.replace(",", "")) for x in re.findall(r"\d[\d,]*\d|\d", s or "") if x.replace(",", "").isdigit()}


def check_pay(claim: dict, text: str, posting_raw: dict, ats: str) -> dict:
    lo, hi = claim["min"], claim["max"]
    sr = posting_raw.get("salaryRange") if ats == "lever" else None
    if sr and sr.get("min") is not None:
        want = (sr.get("min"), sr.get("max"))
        ok = (lo, hi) == want
        return {"status": "verified" if ok else "failed", "check": "Lever salaryRange", "check_value": f"{want} {sr.get('currency')}",
                "why": "" if ok else f"Claude read {(lo, hi)}; salaryRange says {want}"}
    if lo is None and hi is None:
        # Reopened 2026-12-06 (PLAN.md section 10, R2): "no pay" used to be cannot_check without reading the text.
        hit = next((s for s in sentences(text) if PAY_PHRASE.search(s) and re.search(r"[$€£]\s?\d[\d,]{2,}", s)), None)
        if hit:
            return {"status": "failed", "check": "whole-text pay-phrase search", "check_value": hit[:160],
                    "why": "Claude says no pay is stated; this sentence states pay"}
        return {"status": "verified", "check": "whole-text pay-phrase search",
                "check_value": "no sentence with a pay phrase and an amount", "why": ""}
    for s in sentences(text):
        if PAY_PHRASE.search(s):
            got = _nums(s)
            if all(int(v) in got for v in (lo, hi) if v is not None):
                return {"status": "verified", "check": "both numbers in a pay-phrase sentence", "check_value": s[:160], "why": ""}
    any_sentence = next((s for s in sentences(text) if all(int(v) in _nums(s) for v in (lo, hi) if v is not None)), None)
    if any_sentence:
        return {"status": "cannot_check", "check": "pay-phrase rule", "check_value": any_sentence[:160],
                "why": "the numbers are in the text, but not in a sentence with a pay phrase"}
    return {"status": "failed", "check": "pay-phrase rule", "check_value": "numbers not in the posting",
            "why": f"Claude read {(lo, hi)}; those numbers are not in the posting text"}


# ---------------------------------------------------------------- S7: recount -----------------------------

def recount(summary: dict, truth: dict) -> list:
    """The S7 -> S8 edge test: every count in the summary must equal the recount from the traces and diffs,
    and every integer in its prose must be one of the true counts. Returns the list of mismatches (empty = pass)."""
    bad = []
    for k, v in (summary.get("counts") or {}).items():
        if k not in truth:
            bad.append({"field": k, "summary": v, "trace": None, "why": "a count the trace does not have"})
        elif v != truth[k]:
            bad.append({"field": k, "summary": v, "trace": truth[k], "why": "summary number differs from the trace"})
    for k in truth:
        if k not in (summary.get("counts") or {}):
            bad.append({"field": k, "summary": None, "trace": truth[k], "why": "count missing from the summary"})
    allowed = set(truth.values())
    for n in sorted(_nums(re.sub(r"\b(19|20)\d\d-\d\d-\d\d\b|\b\d{8}T\d{6}Z\b", " ", summary.get("text") or ""))):
        if n not in allowed:
            bad.append({"field": "text", "summary": n, "trace": None, "why": "a number in the prose that no count equals"})
    return bad
