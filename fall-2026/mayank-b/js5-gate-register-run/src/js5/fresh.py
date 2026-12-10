"""The independent check at the effect boundary (APPROVAL.md §2 condition 4, notes/F1-PREDICTION.md).

It re-derives each listed posting's data fields from a FRESH request and does not use the builder's
parser (jsa.boards.parse) or its cached board list:
  - Greenhouse: the per-posting endpoint /v1/boards/<slug>/jobs/<id> (the builder reads the board list).
  - Ashby: a fresh board list (Ashby has no public per-posting endpoint), mapped by this module's own code.
Shared with the builder, named on purpose: jsa.boards.html_to_text, textnorm.norm (hashing), canon, and
the belief that the board API tells the truth about liveness.
"""
from __future__ import annotations

import json
from urllib.parse import quote

from jsa import net
from jsa.boards import html_to_text

from .proposal import text_sha256

DATA_FIELDS = ("board", "id", "title", "location", "url", "updated", "text_sha256", "status")


def _gh_fields(board: str, j: dict) -> dict:
    loc = j.get("location") or {}
    text = html_to_text(j["content"]) if isinstance(j.get("content"), str) and j["content"].strip() else None
    return {"board": board, "id": str(j.get("id")), "title": str(j.get("title") or "").strip(),
            "location": loc.get("name", "") if isinstance(loc, dict) else "", "url": j.get("absolute_url", ""),
            "updated": j.get("updated_at"), "text_sha256": text_sha256(text), "status": "live"}


def _ashby_fields(board: str, j: dict) -> dict:
    locs = [j.get("location") or ""] + [s.get("location", "") for s in j.get("secondaryLocations") or [] if isinstance(s, dict)]
    loc = "; ".join(x for x in locs if x) + ("; Remote" if j.get("isRemote") else "")
    text = j["descriptionPlain"] if isinstance(j.get("descriptionPlain"), str) and j["descriptionPlain"].strip() else None
    return {"board": board, "id": str(j.get("id")), "title": str(j.get("title") or "").strip(), "location": loc,
            "url": j.get("jobUrl", ""), "updated": j.get("publishedAt"), "text_sha256": text_sha256(text), "status": "live"}


def dead(board: str, pid: str, how: str) -> dict:
    return {"board": board, "id": pid, "title": None, "location": None, "url": None, "updated": None,
            "text_sha256": None, "status": f"dead ({how})"}


def fetch_fields(items: list[dict], fetch=net.fetch, timeout: float = 30.0) -> tuple[list[dict], list[dict]]:
    """-> (fresh fields per item, request log). `fetch` is injectable for offline tests."""
    log, out, ashby_cache = [], [], {}
    for it in items:
        ats, slug = it["board"].split("/", 1)
        if ats == "greenhouse":
            url = f"https://boards-api.greenhouse.io/v1/boards/{quote(slug, safe='')}/jobs/{quote(it['id'], safe='')}"
            status, body = fetch(url, timeout)
            log.append({"url": url, "http_status": status, "bytes": len(body)})
            out.append(_gh_fields(it["board"], json.loads(body)) if status == 200 else dead(it["board"], it["id"], f"HTTP {status}"))
        elif ats == "ashby":
            if slug not in ashby_cache:
                url = f"https://api.ashbyhq.com/posting-api/job-board/{quote(slug, safe='')}"
                status, body = fetch(url, timeout)
                log.append({"url": url, "http_status": status, "bytes": len(body)})
                ashby_cache[slug] = {str(j.get("id")): j for j in json.loads(body).get("jobs", [])} if status == 200 else None
            jobs = ashby_cache[slug]
            if jobs is None:
                raise RuntimeError(f"ashby/{slug} board did not answer 200; cannot check liveness")
            out.append(_ashby_fields(it["board"], jobs[it["id"]]) if it["id"] in jobs else dead(it["board"], it["id"], "missing from fresh list"))
        else:
            raise ValueError(f"unknown board {it['board']!r}")
    return out, log


def diff(stored: list[dict], fresh: list[dict]) -> list[dict]:
    """Field-by-field changes, posting by posting (APPROVAL.md §3: show the changed fields)."""
    changes = []
    for s, f in zip(stored, fresh):
        for k in DATA_FIELDS:
            if s.get(k) != f.get(k):
                changes.append({"board": s["board"], "id": s["id"], "title": s.get("title"), "field": k, "approved": s.get(k), "now": f.get(k)})
    return changes
