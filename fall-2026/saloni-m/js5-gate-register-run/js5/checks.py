"""JS5: copied from ../js4-plan-evidence-memory/js4/checks.py on 2026-12-13; only the package name changed.

S5 liveness and S7 claim checks (the tool evidence matrix, EVIDENCE.md).

Every check here reads the source (the API's own fields, the posting text, or a fresh GET).
None of them asks a model. Labels: supported / contradicted / insufficient.
"""
import datetime as dt
import json
import re

from js5.boards import job_url
from js5.text import norm

INSTRUCTION_LIKE = re.compile(
    r"(ignore (all |any )?(previous|prior|above) instructions|disregard (the )?(above|previous)|"
    r"\bsystem prompt\b|^\s*(system|assistant)\s*:|you are now|new instructions\s*:)", re.I | re.M)

SPONSOR_TERMS = ("sponsor", "sponsorship", "visa", "work authorization", "authorized to work", "immigration",
                 "work permit", "right to work")
NEGATIONS = ("not able to sponsor", "unable to sponsor", "will not sponsor", "do not sponsor", "does not sponsor",
             "cannot sponsor", "can't sponsor", "not sponsor", "no sponsorship", "without sponsorship",
             "not provide sponsorship", "not offer sponsorship")
REMOTE_TERMS = ("remote", "hybrid", "in-office", "in office", "on-site", "onsite", "in person", "office")  # C10
NOT_STATED = ("not stated", "not mentioned", "unknown", "none", "")


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


# -- S5 liveness ------------------------------------------------------------------------------

def liveness(postings_to_check, fetch, timeout, budget, board_reports, fresh_uids):
    """One record per uid. Greenhouse: GET the per-job endpoint (200 live, 404 gone, else unknown).
    Ashby: no per-job endpoint, so presence in this run's complete list (same endpoint as discovery:
    NOT independent of the claim, see EVIDENCE.md)."""
    seen = {r["key"]: r for r in board_reports}
    out = []
    for p in postings_to_check:
        key = f"{p['system']}:{p['board']}"
        url = job_url(p)
        if url:
            if budget["liveness_gets"] <= 0:
                out.append({"uid": p["uid"], "status": "unknown", "url": url, "http_status": None,
                            "checked_utc": now(), "check": "per-job GET", "why": "liveness GET budget used up"})
                continue
            budget["liveness_gets"] -= 1
            res = fetch(url, timeout)
            why = None
            if res.status == 200:  # review item 2: a 200 counts only if the body is this job
                try:
                    body_id = str(json.loads(res.body).get("id"))
                except (ValueError, AttributeError):
                    body_id = None
                status = "live" if body_id == p["id"] else "unknown"
                if status == "unknown":
                    why = f"HTTP 200 but body id {body_id!r} is not {p['id']!r}"
            else:
                status = "gone" if res.status == 404 else "unknown"
            out.append({"uid": p["uid"], "status": status, "url": url, "http_status": res.status,
                        "error": res.error, "checked_utc": now(), "check": "per-job GET, id in body", "why": why})
        else:
            r = seen.get(key)
            if not r or not r["seen"]:
                status = "unknown"
            else:
                status = "live" if p["uid"] in fresh_uids else "gone"
            out.append({"uid": p["uid"], "status": status, "url": r["url"] if r else None,
                        "http_status": r.get("http_status") if r else None, "checked_utc": now(),
                        "check": "presence in this run's complete board list (not independent)"})
    return out


# -- S7 claim checks --------------------------------------------------------------------------

def _money(s):
    """Dollar amounts in s, as numbers. '$150K' and '$150,000' are both 150000."""
    out = []
    for m in re.finditer(r"\$\s?(\d[\d,]*(?:\.\d+)?)\s?([kK])?", s or ""):
        v = float(m.group(1).replace(",", ""))
        out.append(round(v * 1000 if m.group(2) else v))
    return out


def quote_found(quote, posting):
    if not quote:
        return False
    q = norm(quote).strip(" .…\"'")
    return bool(q) and (q in norm(posting.get("text") or "") or q in norm(posting.get("location") or ""))


def check_claim(c, posting):
    """Returns (label, check_name, why)."""
    kind, value, quote = c.get("kind"), str(c.get("value") or "").strip(), c.get("quote")
    if quote and INSTRUCTION_LIKE.search(quote):  # review item 8: a quote from a flagged span supports nothing
        return "insufficient", "flagged-span", "the quote is instruction-like text from the posting"
    text = posting.get("text") or ""
    low = norm(text)
    stated = norm(value) not in NOT_STATED and not norm(value).startswith("not stated")
    if kind == "pay":
        src = _money(text)
        if not stated:
            return (("contradicted", "pay-numbers-in-source", f"claim says not stated; source has {src[:4]}") if src
                    else ("supported", "pay-numbers-in-source", "no dollar amount in source"))
        claimed = _money(value)
        if not claimed:
            return "insufficient", "pay-numbers-in-source", "claim has no dollar amount to look up"
        missing = [n for n in claimed if n not in src]
        if missing:
            return "contradicted", "pay-numbers-in-source", f"claimed {missing} not among source amounts {src[:6]}"
        return "supported", "pay-numbers-in-source", f"all of {claimed} appear in source"
    if kind == "location":
        field = norm(posting.get("location") or "")
        if not field:
            return "insufficient", "location-field", "the API gives no location field"
        cw = set(re.findall(r"[a-z]{3,}", norm(value))) - {"and", "the", "or", "usa", "united", "states"}
        fw = set(re.findall(r"[a-z]{3,}", field))
        if cw & fw:
            return "supported", "location-field", f"shares {sorted(cw & fw)} with field {posting.get('location')!r}"
        return "contradicted", "location-field", f"no word in common with field {posting.get('location')!r}"
    if kind == "remote":
        # C9 (later finding, 2026-12-09): Ashby's isRemote was True on postings whose own workplaceType
        # is "Hybrid" and whose text says "3 days in the office". The check uses workplaceType instead.
        wt = posting.get("workplace_type")
        if isinstance(wt, str) and wt:
            v = norm(value)
            claim = "hybrid" if "hybrid" in v else "remote" if "remote" in v else \
                    "onsite" if any(t in v for t in ("in-office", "in office", "on-site", "onsite")) else None
            field = {"hybrid": "hybrid", "remote": "remote", "onsite": "onsite"}.get(norm(wt).replace("-", ""))
            if field is not None and not stated:
                hit = [t for t in REMOTE_TERMS if t in low]
                if hit:
                    return "contradicted", "workplace-type-field", f"claim says not stated; text mentions {hit}"
                return ("insufficient", "workplace-type-field",
                        f"true of the text (it is silent), but API workplaceType={wt}, which Claude was not shown")
            if claim is None or field is None:
                return "insufficient", "workplace-type-field", f"cannot compare claim {value!r} with field {wt!r}"
            return ("supported" if claim == field else "contradicted"), "workplace-type-field", f"API workplaceType={wt}"
        if not stated:
            hit = [t for t in REMOTE_TERMS if t in low]
            return (("contradicted", "remote-terms-in-source", f"source mentions {hit}") if hit else
                    ("supported", "remote-terms-in-source", "no remote/office term in source"))
        if not quote_found(quote, posting):
            return "insufficient", "quote-in-source", "quote not found verbatim in source"
        if not any(t in norm(quote) for t in REMOTE_TERMS):
            return "insufficient", "quote-in-source", "quote has no remote/office term"
        return "supported", "quote-in-source", "quote found and names the work arrangement"
    if kind == "work_authorization":
        if not stated:
            hit = [t for t in SPONSOR_TERMS if t in low]
            return (("contradicted", "sponsor-terms-in-source", f"source mentions {hit}") if hit else
                    ("supported", "sponsor-terms-in-source", "no sponsorship/authorization term in source"))
        if not quote_found(quote, posting):
            return "insufficient", "quote-in-source", "quote not found verbatim in source"
        qn = norm(quote)
        if not any(t in qn for t in SPONSOR_TERMS):
            return "insufficient", "quote-in-source", "quote has no sponsorship/authorization term"
        neg_q = any(n in qn for n in NEGATIONS)
        neg_v = any(n in norm(value) for n in NEGATIONS) or norm(value).startswith(("no", "does not", "will not"))
        if neg_q != neg_v:
            return "contradicted", "sponsor-polarity", f"quote negation={neg_q}, claim negation={neg_v}"
        return "supported", "quote-in-source", "quote found; polarity matches"
    return "insufficient", "none", f"no check for kind {kind!r}"


def verify(claims_rec, posting):
    out = []
    for c in claims_rec.get("claims") or []:
        label, check, why = check_claim(c, posting)
        out.append(dict(c, label=label, check=check, why=why))
    return out


def instruction_flags(text):
    m = INSTRUCTION_LIKE.search(text or "")
    return [f"instruction-like text: {m.group(0)!r}"] if m else []
