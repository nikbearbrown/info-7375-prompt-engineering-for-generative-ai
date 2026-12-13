"""S4 check. Each check answers pass / fail / unknown for one claim, and names itself.

Rule for this file: a check may NOT read the agent's normalised posting or reuse claims.py's regexes.
It reads the raw source record (or makes a new request), so it fails differently from the generator.
"""
import html
import json
import re
from html.parser import HTMLParser

from . import collect


class _Text(HTMLParser):
    """Different extraction route from collect.html_to_text (a real parser, not regex substitution)."""

    def __init__(self):
        super().__init__()
        self.parts = []

    def handle_data(self, d):
        self.parts.append(d)


def raw_text(job):
    """Plain text of a raw job record, extracted independently of collect.normalise."""
    if job is None:
        return ""
    if "descriptionPlain" in job:
        return job.get("descriptionPlain") or ""
    p = _Text()
    p.feed(html.unescape(job.get("content") or ""))
    return " ".join(p.parts)


def _squash(s):
    return re.sub(r"\s+", " ", (s or "").replace("\xa0", " ")).strip().lower()


def result(claim, check, verdict, detail):
    return {"posting": claim["posting"], "kind": claim["kind"], "claim": claim.get("value"),
            "check": check, "verdict": verdict, "detail": detail}


def check_quote(claim, job):
    """C-QUOTE: the quoted text must occur in the raw source. Catches invented or paraphrased evidence."""
    q = claim.get("quote")
    if not q:
        return result(claim, "C-QUOTE", "unknown", "claim carries no quote")
    ok = _squash(q) in _squash(raw_text(job)) or _squash(q) in _squash(json.dumps(job, ensure_ascii=False))
    return result(claim, "C-QUOTE", "pass" if ok else "fail",
                  "quote found in raw source" if ok else f"quote not in raw source: {q[:80]!r}")


DOLLARS = re.compile(r"\$\s?([\d,]+(?:\.\d+)?)\s?([kK])?")


def check_pay(claim, job):
    """C-PAY: recompute every dollar amount in the raw text; the claim's min and max must both be among them.
    Catches a pay number the generator mis-parsed or a summary that changed it."""
    if claim.get("value") == "unknown":
        return result(claim, "C-PAY", "unknown", "claim is unknown (no posting text); nothing to recompute")
    if claim.get("value") is None:
        found = DOLLARS.findall(raw_text(job))
        return result(claim, "C-PAY", "pass" if not found else "fail",
                      "no $ amount in source" if not found else f"source has $ amounts the claim missed: {found[:3]}")
    amounts = set()
    for num, k in DOLLARS.findall(raw_text(job)):
        v = float(num.replace(",", "") or 0)
        amounts.add(int(v * 1000) if k else int(v))
    lo, hi = claim["value"]["min"], claim["value"]["max"]
    ok = lo in amounts and hi in amounts
    return result(claim, "C-PAY", "pass" if ok else "fail",
                  f"min {lo} and max {hi} both in source" if ok else f"claim {lo}-{hi}; source amounts {sorted(amounts)[:6]}")


def check_remote(claim, job):
    """C-REMOTE: compare against the structured field (Ashby workplaceType / isRemote; Greenhouse office list),
    not the location string the generator read. Greenhouse has no workplace field, so a text-only claim is 'unknown'."""
    if job is None:
        return result(claim, "C-REMOTE", "unknown", "no raw record")
    if "workplaceType" in job or "isRemote" in job:
        src = (job.get("workplaceType") or "").lower() == "remote" or bool(job.get("isRemote"))
        return result(claim, "C-REMOTE", "pass" if src == claim["value"] else "fail",
                      f"workplaceType={job.get('workplaceType')!r} isRemote={job.get('isRemote')!r}")
    offices = " ".join(o.get("name", "") for o in (job.get("offices") or []))
    if not offices:
        return result(claim, "C-REMOTE", "unknown", "Greenhouse record has no workplace field and no offices")
    src = "remote" in offices.lower()
    return result(claim, "C-REMOTE", "pass" if src == claim["value"] else "fail", f"offices={offices[:80]!r}")


# C-SILENT vocabulary: deliberately broader than the generator's WORK_AUTH regex (claims.py), and read through
# checks.raw_text (own parser) plus every non-description JSON field. Acronyms are case-sensitive.
SILENT_TERMS = [
    ("H-1B", re.compile(r"\bH-?1B\b")), ("OPT", re.compile(r"\b(?:STEM )?OPT\b")), ("CPT", re.compile(r"\bCPT\b")),
    ("ITAR/EAR", re.compile(r"\bITAR\b|\bEAR\b")),
    # 'sponsor' only in its immigration sense: 'executive sponsor', 'BIN sponsorship', event sponsorships do not count
    ("visa sponsorship", re.compile(r"(?i)(?:employer|visa|immigration|work|employment)[- ]sponsor|"
                                    r"sponsor(?:ship|s|ed|ing)?\s+(?:for\s+|of\s+)?(?:an?\s+)?(?:visa|work|employment|"
                                    r"immigration|H-?1B)|without\s+(?:employer\s+)?sponsorship|sponsorship\s+now")),
    ("visa", re.compile(r"(?i)\bvisas?\b")),  # card-network 'Visa' filtered in _auth_hits
    ("work authorization", re.compile(r"(?i)work authori[sz]ation|authori[sz](?:ed|ation) to work|right to work|"
                                      r"work permit|employment eligibility")),
    ("eligible to work", re.compile(r"(?i)(?:eligible|legally authori[sz]ed|lawfully permitted) to work|e-?verify")),
    ("green card", re.compile(r"(?i)green card|permanent residen")),
    ("U.S. citizen / person", re.compile(r"(?i)\bU\.?S\.? (?:citizen|person)s?\b")),
    ("export control", re.compile(r"(?i)export control")), ("security clearance", re.compile(r"(?i)security clearance")),
    ("immigration", re.compile(r"(?i)immigration")), ("citizenship", re.compile(r"(?i)citizenship")),
]
EEO_CUES = ("regard to", "race", "religion", "national origin", "discriminat", "equal opportunity", "protected")
EEO_ONLY = {"citizenship", "immigration"}  # these two words alone are a non-discrimination list, not a sponsorship stance
TEXT_FIELDS = {"content", "descriptionPlain", "descriptionHtml"}


CARD_CUES = ("mastercard", "card", "amex", "american express", "issuer", "network", "discover")


def _auth_hits(s):
    """(term, snippet) for work-authorization language in s, skipping non-discrimination-only words and card-network Visa.
    Returns (hits, eeo_count)."""
    hits, eeo = [], 0
    for name, rx in SILENT_TERMS:
        for m in rx.finditer(s):
            ctx = s[max(0, m.start() - 200):m.end() + 50].lower()
            if name in EEO_ONLY and any(c in ctx for c in EEO_CUES):
                eeo += 1
                continue
            if name == "visa" and any(c in s[max(0, m.start() - 60):m.end() + 60].lower() for c in CARD_CUES):
                continue
            hits.append((name, s[max(0, m.start() - 60):m.end() + 40].strip()))
            break
    return hits, eeo


def check_mentions(claim, job):
    """C-MENTIONS: a work_auth claim of 'mentions' must quote work-authorization language in its immigration sense.
    Catches the generator's regex matching 'executive sponsor', 'BIN sponsorship' or 'Visa, Mastercard'."""
    if claim.get("value") != "mentions":
        return result(claim, "C-MENTIONS", "unknown", "not a 'mentions' claim")
    hits, _ = _auth_hits(claim.get("quote") or "")
    if hits:
        return result(claim, "C-MENTIONS", "pass", f"quote has {hits[0][0]!r} in its work-authorization sense")
    return result(claim, "C-MENTIONS", "fail", f"quote has no work-authorization sense (business 'sponsor' or card "
                                              f"'Visa'?): {(claim.get('quote') or '')[:100]!r}")


def check_silent(claim, job):
    """C-SILENT: a work_auth claim of 'silent' must have NO work-authorization or sponsorship language anywhere in the
    raw record. Catches the generator's narrow regex missing e.g. 'H-1B' or 'U.S. citizen', or a structured field.
    'citizenship'/'immigration' inside a non-discrimination list do not count (noted in the detail)."""
    if claim.get("value") != "silent":
        return result(claim, "C-SILENT", "unknown", "not a 'silent' claim; C-QUOTE checks claims that carry a quote")
    if job is None:
        return result(claim, "C-SILENT", "unknown", "raw record missing")
    text = raw_text(job)
    other = json.dumps({k: v for k, v in job.items() if k not in TEXT_FIELDS}, ensure_ascii=False)
    found, eeo = [], 0
    for where, s in (("text", text), ("other JSON fields", other)):
        hits, e = _auth_hits(s)
        eeo += e
        found += [f"{name!r} in {where}: ...{snip}..." for name, snip in hits]
    if found:
        return result(claim, "C-SILENT", "fail", "claim says silent, raw record has: " + " | ".join(found[:3]))
    note = f"; {eeo} citizenship/immigration mention(s) only inside a non-discrimination list" if eeo else ""
    return result(claim, "C-SILENT", "pass", "no work-authorization language in raw text or other fields" + note)


def check_live(claim, fetcher=None, budget=None):
    """C-LIVE: a NEW request at check time, not the snapshot the claim came from.
    Greenhouse: single-posting endpoint (200 live / 404 gone). Ashby: refetch the board, look for id + isListed.
    `fetcher(url) -> (status, bytes)`; defaults to collect.fetch (allow-listed GET)."""
    fetcher = fetcher or (lambda u: collect.fetch(u, budget))
    board, pid = claim["posting"].split(":", 1)
    url = collect.job_url(board, pid)
    try:
        status, body = fetcher(url)
    except collect.BudgetExceeded:
        raise
    except Exception as e:
        return result(claim, "C-LIVE", "unknown", f"request failed: {type(e).__name__}: {e}")
    if collect.BOARDS[board][0] == "greenhouse":
        live = status == 200
    else:
        jobs = json.loads(body or b"{}").get("jobs", []) if status == 200 else []
        live = any(str(j.get("id")) == pid and j.get("isListed", True) for j in jobs)
    verdict = "pass" if live == claim["value"] else "fail"
    return result(claim, "C-LIVE", verdict, f"GET {url} -> {status}; live now = {live}")


NUM_LINE = re.compile(r"<!--\s*key:([\w.-]+)\s*-->\s*.*?(\d[\d,]*)")


def check_summary(summary_md, trace):
    """C-SUMMARY: every number tagged `<!-- key:NAME -->` in the summary must equal trace[NAME].
    Catches the '42 in the trace, 99 in the claim' error. Untagged numbers are reported, not trusted."""
    out = []
    for line in summary_md.splitlines():
        m = NUM_LINE.search(line)
        if not m:
            continue
        key, shown = m.group(1), int(m.group(2).replace(",", ""))
        if key not in trace:
            out.append({"key": key, "shown": shown, "trace": None, "verdict": "fail", "detail": "no such key in trace"})
            continue
        ok = shown == trace[key]
        out.append({"key": key, "shown": shown, "trace": trace[key], "verdict": "pass" if ok else "fail",
                    "detail": "matches trace" if ok else f"summary says {shown}, trace says {trace[key]}"})
    return out
