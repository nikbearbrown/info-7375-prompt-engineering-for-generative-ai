"""Board adapters (from JS2/JS3 `ats.py`), with the exact URLs of PLAN.md §6 and the extra fields JS4's claims need.

Common shape: id, title, content (HTML or text), location (str), remote_field, published, pay_field, url.
A parser raises ParseError on a body with the wrong shape. It never fills in a missing value.
"""

import json
import urllib.parse


class ParseError(ValueError):
    pass


def _q(board):
    return urllib.parse.quote(board, safe="")


def load_jobs(raw):
    try:
        obj = json.loads(raw)
    except (ValueError, UnicodeDecodeError) as e:
        raise ParseError(f"body is not JSON: {e}") from None
    if not isinstance(obj, dict) or not isinstance(obj.get("jobs"), list):
        raise ParseError("body has no 'jobs' list")
    return obj["jobs"]


def _need(item, *keys):
    for k in keys:
        if item.get(k) in (None, ""):
            raise ParseError(f"posting missing '{k}': {str(item)[:120]}")


def greenhouse_url(board):
    return f"https://boards-api.greenhouse.io/v1/boards/{_q(board)}/jobs?content=true"


def greenhouse_job_url(board, job_id):
    """PLAN.md §6: the per-posting lookup C-LIVE uses."""
    return f"https://boards-api.greenhouse.io/v1/boards/{_q(board)}/jobs/{_q(str(job_id))}"


def greenhouse_parse(raw):
    out = []
    for j in load_jobs(raw):
        _need(j, "id", "title")
        out.append({"id": str(j["id"]), "title": j["title"], "content": j.get("content") or "",
                    "location": (j.get("location") or {}).get("name") or "", "remote_field": None,
                    "published": j.get("first_published"), "pay_field": None,
                    "url": j.get("absolute_url") or ""})
    return out


def ashby_url(board):
    return f"https://api.ashbyhq.com/posting-api/job-board/{_q(board)}?includeCompensation=true"


def ashby_locations(j):
    """Primary + secondary locations, as one string. Shared by the parser and by C-LOC's raw re-read."""
    places = [j.get("location") or ""] + [s.get("location") or "" for s in j.get("secondaryLocations") or []]
    return "; ".join(p for p in places if p)


def ashby_pay(j):
    comp = j.get("compensation") or {}
    for c in comp.get("summaryComponents") or []:
        if c.get("compensationType") == "Salary" and c.get("minValue") is not None:
            return {"min": c.get("minValue"), "max": c.get("maxValue"), "currency": c.get("currencyCode"),
                    "interval": c.get("interval"), "summary": comp.get("compensationTierSummary")}
    return None


def ashby_parse(raw):
    out = []
    for j in load_jobs(raw):
        _need(j, "id", "title")
        out.append({"id": str(j["id"]), "title": j["title"],
                    "content": j.get("descriptionHtml") or j.get("descriptionPlain") or "",
                    "location": ashby_locations(j),
                    "remote_field": {"isRemote": j.get("isRemote"), "workplaceType": j.get("workplaceType")},
                    "published": j.get("publishedAt"), "pay_field": ashby_pay(j),
                    "url": j.get("jobUrl") or ""})
    return out


SYSTEMS = {"greenhouse": (greenhouse_url, greenhouse_parse), "ashby": (ashby_url, ashby_parse)}
