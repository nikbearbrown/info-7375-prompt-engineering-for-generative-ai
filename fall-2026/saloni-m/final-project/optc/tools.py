"""The agent's tools. Each one checks the permission policy before acting.

Network tools make public GETs to the Greenhouse job-board API (no key, no login). The full
posting text is never saved: only the dated facts the rules need, plus a SHA-256 of the text so
a later run can tell the posting changed.
"""
from __future__ import annotations

import csv
import html
import json
import re
import urllib.error
import urllib.request
from pathlib import Path

from . import common, policy

API = "https://boards-api.greenhouse.io/v1/boards"
UA = "optc/1.0 (INFO 7375 course project; read-only)"
TIMEOUT = 20

# Ported from opt-countdown v0.2 lib.mjs (2026-10-21), unchanged except for Python syntax.
SPONSORSHIP_EXCLUSION_PATTERNS = [
    r"not (?:be )?eligible for (?:any )?(?:immigration |visa |h-?1b )?sponsorship",
    r"(?:unable|not able) to (?:offer|provide|support) (?:any )?(?:immigration |visa |h-?1b )?sponsorship",
    r"(?:(?:does|do|will|can|is|are) not|cannot|can't|won't|don't|doesn't) (?:currently )?(?:offer|provide|support) (?:any )?(?:immigration |visa |h-?1b )?sponsorship",
    r"(?:(?:does|do|will|can|is|are) not|cannot|can't|won't|don't|doesn't|unable to) (?:currently )?sponsor (?:any )?(?:applicants|candidates|employment visas|visas|h-?1b)",
    r"without (?:the )?(?:need|requirement) for (?:current or future |now or in the future )?(?:immigration |visa )?sponsorship",
    r"no (?:immigration |visa |h-?1b )?sponsorship (?:is |will be )?(?:available|offered|provided)",
    r"(?:u\.?s\.? citizenship|us citizen(?:ship)?) (?:is )?required",
    # v1.1 (2026-12-20, dev tuning): Ginkgo dev posting 5152834007 said "We are unable to sponsor or
    # take over sponsorship of H-1B visas", which none of the v0.2 patterns matched.
    r"(?:unable|not able) to sponsor or (?:take over|transfer)",
    r"(?:authorized|authorization) to work in the (?:u\.?s\.?|united states) without (?:the need for |requiring )?(?:employer |visa |current or future )?sponsorship",
]
EXTRACTOR_VERSION = "1.1"
KEEP_RE = r"sponsor|citizen|authori[sz]ed to work|work authori[sz]ation|years?(?: of)?[^.]{0,60}experience"
YEARS_RE = r"(\d{1,2})\s*(?:\+|[-–—]|to)?\s*(?:\d{1,2}\s*)?\+?\s*years?(?: of)?[^.]{0,60}?experience"


def html_to_text(s: str = "") -> str:
    s = html.unescape(html.unescape(s or ""))
    s = re.sub(r"<[^>]+>", " ", s)
    s = s.replace("\u2019", "'").replace("\u2018", "'")
    return re.sub(r"\s+", " ", s).strip()


def _clip(s: str, n: int = 160) -> str:
    return s if len(s) <= n else s[: n - 1] + "…"


def key_sentences(text: str, limit: int = 8) -> list[str]:
    """The few sentences the rules need (sponsorship, citizenship, years). Kept so the facts can be
    re-extracted offline when the extractor changes; the full posting text is never stored."""
    sents = re.split(r"(?<=[.!?])\s+|\s{2,}|•", text)
    return [_clip(x.strip(), 300) for x in sents if re.search(KEEP_RE, x, re.I)][:limit]


def extract_facts(text: str) -> dict:
    excl = None
    for pat in SPONSORSHIP_EXCLUSION_PATTERNS:
        m = re.search(pat, text, re.I)
        if m:
            excl = m
            break
    yrs = re.search(YEARS_RE, text, re.I)
    return {
        "sponsorship_exclusion": {"matched": True, "phrase": _clip(excl.group(0))} if excl else {"matched": False},
        "years_required": {"min": int(yrs.group(1)), "phrase": _clip(yrs.group(0))} if yrs else {"min": None},
        "mentions_sponsorship": bool(re.search(r"sponsor", text, re.I)),
        "extractor_version": EXTRACTOR_VERSION,
    }


def refresh_facts(e: dict | None) -> dict | None:
    """Re-extract the sponsorship refusal from the saved key sentences with the current extractor
    (offline). Years asked are kept from the original full-text extraction: the saved sentences are
    clipped and can lose the years phrase (found 2026-12-20: 8 of 31 open postings lost it)."""
    if not e or e.get("http_status") != 200 or "key_sentences" not in e:
        return e
    fresh = extract_facts(" ".join(e["key_sentences"]))
    old = e.get("facts") or {}
    facts = {**fresh, "years_required": old.get("years_required", fresh["years_required"])}
    return {**e, "facts": facts}


def _get(tool: str, url: str) -> tuple[int, dict | None]:
    policy.check(tool, url=url, method="GET")
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"}, method="GET")
    try:
        with urllib.request.build_opener(_PolicyRedirects(tool)).open(req, timeout=TIMEOUT) as r:
            return r.status, json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        return e.code, None


def fetch_posting(board: str, job_id: str) -> dict:
    """Observe one posting. Returns dated evidence; never the full text."""
    url = f"{API}/{board}/jobs/{job_id}"
    status, body = _get("fetch_posting", url)
    ev = {"uid": f"greenhouse:{board}:{job_id}", "board": board, "job_id": str(job_id),
          "checked_at": common.iso(), "http_status": status, "source": common.SRC_RECORD, "api_url": url}
    if status == 200 and body:
        text = html_to_text(body.get("content", ""))
        ev.update({
            "title": body.get("title"),
            "location": (body.get("location") or {}).get("name"),
            "company_name": body.get("company_name"),
            "first_published": body.get("first_published"),
            "updated_at": body.get("updated_at"),
            "absolute_url": body.get("absolute_url"),
            "content_sha256": common.sha256_text(text),
            "key_sentences": key_sentences(text),
            "extractor_version": EXTRACTOR_VERSION,
            "facts": extract_facts(text),
        })
    return ev


def observe(board: str, job_id: str, *, page_check: bool = False) -> tuple[dict, int]:
    """The loop's observe step: API evidence, plus the page check when enabled. Returns (evidence, requests)."""
    ev = fetch_posting(board, job_id)
    if page_check and ev.get("http_status") == 200 and ev.get("absolute_url"):
        ev["page_check"] = check_page(ev["absolute_url"], job_id)
        return ev, 2
    return ev, 1


FILLED_RE = re.compile(r"has been filled|no longer (?:available|accepting applications|open)|position (?:is |has been )?closed"
                       r"|job (?:posting )?(?:is )?not found|this job (?:posting )?(?:has )?expired|job you are looking for", re.I)


class _PolicyRedirects(urllib.request.HTTPRedirectHandler):
    """Every redirect hop must pass the same policy as the first request."""
    def __init__(self, tool: str):
        self.tool = tool

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        policy.check(self.tool, url=newurl, method="GET")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def check_page(url: str, job_id: str) -> dict:
    """Second liveness source (v1.2): GET the posting's own public page. Records whether the final
    URL still names the job and whether the page shows a 'filled / no longer available' banner.
    Stores no page text."""
    policy.check("check_page", url=url, method="GET")
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (" + UA + ")"}, method="GET")
    opener = urllib.request.build_opener(_PolicyRedirects("check_page"))
    try:
        with opener.open(req, timeout=TIMEOUT) as r:
            final, status, body = r.geturl(), r.status, r.read(2_000_000).decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        final, status, body = url, e.code, ""
    except policy.PolicyRefused as e:
        return {"checked_at": common.iso(), "url": url, "final_url": None, "status": 0, "job_id_in_final_url": False,
                "filled_banner": None, "refused_redirect": str(e), "source": common.SRC_RECORD}
    m = FILLED_RE.search(body)
    return {"checked_at": common.iso(), "url": url, "final_url": final, "status": status,
            "job_id_in_final_url": str(job_id) in final, "filled_banner": m.group(0) if m else None,
            "source": common.SRC_RECORD}


def page_conflict(pc: dict | None) -> str | None:
    """Why the posting's own page disagrees with an open API status, or None if it agrees."""
    if not pc:
        return None
    if pc.get("refused_redirect"):
        return "page redirected to a host outside the policy"
    if pc.get("status", 200) >= 400:
        return f"page returned {pc['status']}"
    if pc.get("filled_banner"):
        return f"page says: {pc['filled_banner']}"
    if not pc.get("job_id_in_final_url"):
        return f"page redirected away from the job ({pc.get('final_url')})"
    return None


def list_board(board: str) -> list[dict]:
    status, body = _get("list_board", f"{API}/{board}/jobs")
    if status != 200 or not body:
        return []
    return [{"job_id": str(j["id"]), "title": j.get("title"), "location": (j.get("location") or {}).get("name"),
             "absolute_url": j.get("absolute_url")} for j in body.get("jobs", [])]


_SPONSORS: dict | None = None


def lookup_sponsor(name: str) -> dict | None:
    """Exact-name lookup in the MA H-1B extract. No fuzzy matching: a miss means a person checks."""
    global _SPONSORS
    p = common.DATA / "sponsors-ma.csv"
    policy.check("lookup_sponsor", path=p)
    if _SPONSORS is None:
        with p.open(encoding="utf-8") as f:
            _SPONSORS = {r["company_name"].strip().upper(): r for r in csv.DictReader(f)}
    return _SPONSORS.get(name.strip().upper())


def read_json(path: Path | str):
    policy.check("read_file", path=path)
    return common.load_json(path)


def write_text(path: Path | str, text: str, *, append: bool = False, tool: str = "write_file") -> Path:
    p = Path(path)
    policy.check(tool, path=p)
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("a" if append else "w", encoding="utf-8") as f:
        f.write(text)
    return p
