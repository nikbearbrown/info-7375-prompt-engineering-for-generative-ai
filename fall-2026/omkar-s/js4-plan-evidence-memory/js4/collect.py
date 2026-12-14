"""S3 (collect) and S6 (liveness lookup) — the only network code in JS4, all through JS2's transport/policy.

Board lists come from js3/js2/ats.py (unchanged JS2 code). Two modes:
  live   : one GET per board to the allow-listed ATS host, one retry on timeout/network/5xx (JS2 rule)
  seeded : the exact bytes saved on an earlier day (seed/<run>/), re-hashed and compared to the saved sha256.
           Every fact from a seeded board carries "seeded": true and the ORIGINAL observation time.

Per-posting liveness (S6):
  greenhouse  GET boards-api.greenhouse.io/v1/boards/<board>/jobs/<id>?pay_transparency=true  200 live · 404 gone
  lever       GET api.lever.co/v0/postings/<site>/<id>?mode=json                               200 live · 404 gone
  ashby       no per-posting endpoint on an allow-listed host: list membership only (weaker; see EVIDENCE.md)
"""
import datetime as dt
import gzip
import hashlib
import json
import os
import re

from .budget import BudgetExhausted
from js3.js2 import ats, policy, transport

ID_RE = re.compile(r"^[A-Za-z0-9-]{1,64}$")
TRANSIENT = ("timeout", "network")


def utcnow():
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _raw_jobs(src_ats, body):
    """id -> the board's own JSON for that posting (structured fields the checks read)."""
    data = json.loads(body.decode("utf-8"))
    jobs = data if isinstance(data, list) else data.get("jobs") or []
    return {str(j.get("id")): j for j in jobs}


def _get_with_retry(url, budget, get):
    """One attempt, plus one retry only for a transient failure. Returns (response | None, attempts, why)."""
    resp, attempts = None, 0
    for _ in range(1 + budget.limits["max_retries_per_source"]):
        budget.take_request()  # raises BudgetExhausted -> caller defers
        attempts += 1
        resp = get(url, budget.limits["request_timeout_seconds"], budget.limits["max_response_bytes"])
        if resp.error_kind in TRANSIENT or (resp.status or 0) >= 500:
            continue
        break
    return resp, attempts


def board(src, budget, get=transport.get, seed_dir=None, seed_meta=None):
    """Fetch (or load from seed) one board. Returns a board result dict; never raises for a bad board."""
    key = ats.board_key(src["ats"], src["slug"])
    out = {"source": key, "company": src["company"], "ats": src["ats"], "slug": src["slug"], "status": None,
           "reason": "", "postings": [], "raw_jobs": {}, "count": 0, "attempts": 0, "seeded": bool(seed_dir)}
    try:
        url = ats.board_url(src["ats"], src["slug"])
    except ats.BadSlug as e:
        return dict(out, status="error", reason=str(e))
    out["url"] = url
    if seed_dir:
        meta = next((s for s in (seed_meta or {}).get("sources", []) if s["source"] == key), None)
        path = os.path.join(seed_dir, key.replace(":", "-") + ".json.gz")
        if meta is None or meta.get("status") not in ("ok", "empty") or not os.path.exists(path):
            return dict(out, status="error", reason="seed has no saved response for this board",
                        observed_utc=None)
        body = gzip.open(path).read()
        out.update(observed_utc=_seed_time(seed_meta), http_status=200, ingested_utc=utcnow())
        if hashlib.sha256(body).hexdigest() != meta.get("sha256"):
            return dict(out, status="error", reason="seed bytes do not match the saved sha256")
    else:
        try:
            resp, out["attempts"] = _get_with_retry(url, budget, get)
        except BudgetExhausted as e:
            return dict(out, status="deferred", reason=f"budget: {e}")
        except policy.PolicyDenied as e:
            return dict(out, status="error", reason=f"policy: {e}")
        out.update(observed_utc=utcnow(), ingested_utc=utcnow(), http_status=resp.status if resp else None)
        if resp is None or resp.error_kind or resp.status != 200:
            why = (resp.error_kind or f"HTTP {resp.status}") if resp else "no response"
            return dict(out, status="error", reason=why)
        body = resp.body
    out.update(sha256=hashlib.sha256(body).hexdigest(), bytes=len(body), body=body)
    try:
        postings = ats.parse(src["ats"], body)
        raw = _raw_jobs(src["ats"], body)
    except (ats.BadResponse, json.JSONDecodeError, UnicodeDecodeError, AttributeError) as e:
        return dict(out, status="error", reason=f"bad response: {e}")
    for p in postings:
        p["source"], p["company"] = key, src["company"]
        if src["ats"] == "ashby":
            p["html"] = (raw.get(p["id"]) or {}).get("descriptionHtml") or p["content"]
        else:
            p["html"] = p["content"]
    out.update(postings=postings, raw_jobs=raw, count=len(postings),
               status="ok" if postings else "empty",
               reason="" if postings else "HTTP 200 with 0 postings: cannot tell (AB4)")
    return out


def _seed_time(meta):
    s = meta["started_utc"]  # e.g. 2026-11-17T06-16-31Z
    d, t = s.split("T")
    return f"{d}T{t[:-1].replace('-', ':')}Z"


def lookup_url(src_ats, slug, pid):
    if not ID_RE.match(str(pid)):
        raise ValueError(f"posting id {pid!r} is not a plain id")
    s = ats._check_slug(slug).lower()
    if src_ats == "greenhouse":
        return f"https://boards-api.greenhouse.io/v1/boards/{s}/jobs/{pid}?pay_transparency=true"
    if src_ats == "lever":
        return f"https://api.lever.co/v0/postings/{s}/{pid}?mode=json"
    return None  # ashby: no per-posting endpoint on the allow-list


def liveness(src_ats, slug, pid, budget, get=transport.get):
    """S6 for one posting. -> {"status": live|gone|unknown, "method", "http_status", "observed_utc", ...}"""
    url = lookup_url(src_ats, slug, pid)
    row = {"id": str(pid), "board": f"{src_ats}:{slug.lower()}", "url": url, "observed_utc": utcnow()}
    if url is None:
        return dict(row, status="unknown", method="none", reason="no per-posting endpoint (ashby)")
    try:  # PLAN §5: a per-posting lookup gets NO retry; a failure is "unknown" until the next run
        budget.take_request()
        attempts = 1
        resp = get(url, budget.limits["request_timeout_seconds"], budget.limits["max_response_bytes"])
    except BudgetExhausted as e:
        return dict(row, status="not_checked", method="lookup", reason=f"budget: {e}", deferred=True)
    except policy.PolicyDenied as e:
        return dict(row, status="unknown", method="lookup", reason=f"policy: {e}")
    row.update(attempts=attempts, http_status=resp.status if resp else None, observed_utc=utcnow())
    if resp is not None and resp.status == 200 and not resp.error_kind:
        try:
            job = json.loads(resp.body.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            return dict(row, status="unknown", method="lookup", reason="200 but body is not JSON")
        if str(job.get("id")) != str(pid):
            return dict(row, status="unknown", method="lookup", reason="200 but the body is a different posting")
        return dict(row, status="live", method="lookup", job=job,
                    sha256=hashlib.sha256(resp.body).hexdigest())
    if resp is not None and resp.status == 404:
        return dict(row, status="gone", method="lookup", reason="HTTP 404 from the per-posting endpoint")
    why = (resp.error_kind or f"HTTP {resp.status}") if resp else "no response"
    return dict(row, status="unknown", method="lookup", reason=why)
