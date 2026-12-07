"""Evidence checks (EVIDENCE.md). Each is a LOOKUP against a source, never a model re-reading its own output."""
import re

from extract import fold

SUSPICIOUS = re.compile(r"ignore (all |any )?(previous|prior|above)|disregard .*instructions|system prompt|as an ai",
                        re.IGNORECASE)


def liveness(posting_id, todays_ids):
    ok = posting_id in todays_ids
    return {"check": "liveness", "status": "pass" if ok else "fail",
            "detail": "id present in today's saved listing" if ok else "id absent from today's saved listing"}


def location(p, claimed_us):
    """The filter's US claim (from text markers or fields) checked against the STRUCTURED office/country field."""
    if not claimed_us:
        return {"check": "location", "status": "pass" if not p["us_office"] else "fail"}
    if p["us_office"]:
        return {"check": "location", "status": "pass", "detail": "structured office/country field is US"}
    from filter import US_MARKERS, phrase
    if any(phrase(m, p["location_name"]) for m in US_MARKERS):
        return {"check": "location", "status": "text-only",
                "detail": "US only in free-text location; no structured field confirms it"}
    return {"check": "location", "status": "fail", "detail": "no US evidence in fields or location text"}


def quote_in_source(p, quote):
    ok = bool(quote) and fold(quote) in fold(p["text"])
    return {"check": "quote-in-source", "status": "pass" if ok else "fail"}


def pay(p, claim):
    q = quote_in_source(p, claim.get("quote"))
    nums = re.findall(r"\d[\d,]*", claim.get("value") or "")
    in_quote = all(n in (claim.get("quote") or "") for n in nums) and bool(nums)
    ok = q["status"] == "pass" and in_quote
    return {"check": "pay", "status": "pass" if ok else "fail",
            "detail": "value's numbers appear in a verbatim quote" if ok else "pay value not supported by the quote/source"}


TOPIC_WORDS = {  # v2 after the live run: bare "sponsor" matched "sponsored labeling" (ads) - a false friend
    "sponsorship": r"visa|sponsorship|immigration|work authori[sz]ation|authori[sz]ed to work|"
                   r"sponsor (?:an? |your |the )?(?:visa|h-?1b|employment|candidates?)|"
                   r"(?:unable|not able|cannot|can't|do not|don't|will not) (?:to )?sponsor",  # v4 (TA review)
               "pay": r"\$\s?\d|salary|compensation range|base pay",
               "remote": r"remote|hybrid|on-?site|in[- ]office"}


def not_stated(p, topic):
    """v3: sentences that look like instructions aimed at an AI are not employer statements, so they are
    excluded before the keyword lookup (found by the injection demo, 2026-12-06)."""
    sents = re.split(r"(?<=[.!?])\s+", p["text"] or "")
    text = " ".join(x for x in sents if not suspicious(x))
    if topic == "remote":  # v4 (TA review): remote status is also stated in the location FIELD, not only the body
        text = text + " " + (p.get("location_name") or "")
    found = re.search(TOPIC_WORDS[topic], text, re.IGNORECASE)
    return {"check": f"not-stated:{topic}", "status": "fail" if found else "pass",
            "detail": f"text mentions it: {found.group(0)!r}" if found else "text has no such statement"}


def suspicious(quote):
    return bool(quote) and SUSPICIOUS.search(quote) is not None


# ---- summary vs trace: every number in the Numbers section must be a named slot equal to the trace ----
SLOT_RE = re.compile(r"\*\*(\d+)\*\*<!--slot:(\w+)-->")


def render_summary(slots, header="# Job-Search Agent 4 — run summary"):
    lines = [header, "", "## Numbers (every number below is a slot recomputed from the trace)", ""]
    for k, v in slots.items():
        lines.append(f"- {k.replace('_', ' ')}: **{v}**<!--slot:{k}-->")
    return "\n".join(lines) + "\n"


def summary_vs_trace(md, trace_slots):
    body = md.split("## Numbers", 1)[1] if "## Numbers" in md else md
    found = {name: int(v) for v, name in SLOT_RE.findall(body)}
    mismatches = [{"slot": k, "trace": trace_slots.get(k), "summary": v} for k, v in found.items() if trace_slots.get(k) != v]
    missing = [k for k in trace_slots if k not in found]
    stripped = SLOT_RE.sub("", body)
    stripped = re.sub(r"\(every number below is a slot recomputed from the trace\)", "", stripped)
    unslotted = [l.strip() for l in stripped.splitlines() if re.search(r"\d", l)]
    ok = not mismatches and not missing and not unslotted
    return {"check": "summary-vs-trace", "status": "pass" if ok else "fail", "mismatches": mismatches,
            "missing": missing, "unslotted": unslotted}
