"""What the source itself says about a posting: the structured fields, read straight from the saved response.

The JS3 parser (agent/ats.py) keeps only id, title, location, text and URL. The checks in JS4 need the fields the
board itself fills in (dates, workplace type, pay), so they are read here from the same saved bytes.
"""
import json
import re
from datetime import datetime, timezone

from agent import ats

LIST_URLS = {
    "greenhouse": "https://boards-api.greenhouse.io/v1/boards/{board}/jobs?content=true",
    "lever": "https://api.lever.co/v0/postings/{board}?mode=json",
    "ashby": "https://api.ashbyhq.com/posting-api/job-board/{board}?includeCompensation=true",
}
LOOKUP_URLS = {  # PLAN.md S5; Ashby has no per-posting URL in its public API
    "greenhouse": "https://boards-api.greenhouse.io/v1/boards/{board}/jobs/{id}?pay_transparency=true",
    "lever": "https://api.lever.co/v0/postings/{board}/{id}?mode=json",
}


def list_url(system, board):
    return LIST_URLS[system].format(board=board)


def lookup_url(system, board, job_id):
    template = LOOKUP_URLS.get(system)
    return template.format(board=board, id=job_id) if template else None


def raw_items(system, body):
    """The board's own records, by id, in list order (Ashby's unlisted ones dropped, as in JS3)."""
    data = json.loads(body)
    items = data if system == "lever" else data["jobs"]
    if system == "ashby":
        items = [j for j in items if j.get("isListed") is not False]
    return {str(j["id"]): j for j in items}


def parse_list(system, body):
    """(jobs, raw_by_id): jobs in the JS3 shape the filter reads, and the raw records for the checks."""
    jobs = ats.parse(system, body)
    return jobs, raw_items(system, body)


def _iso(value):
    if value in (None, ""):
        return None
    if isinstance(value, (int, float)):  # Lever: milliseconds since 1970
        return datetime.fromtimestamp(value / 1000, timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    try:
        dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None
    return dt.astimezone(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def published_at(system, raw):
    """(time, field name) from the source: Greenhouse first_published, Lever createdAt, Ashby publishedAt."""
    name = {"greenhouse": "first_published", "lever": "createdAt", "ashby": "publishedAt"}[system]
    return _iso(raw.get(name)), name


WORKPLACE = {"remote": "remote", "hybrid": "hybrid", "onsite": "on-site", "on-site": "on-site", "on site": "on-site",
             "in-office": "on-site", "inoffice": "on-site"}


def workplace(system, raw, location):
    """What the source's structured fields say about remote work: (value or None, the fields read, disagreement or None).

    Lever and Ashby have workplaceType. Greenhouse has none, so only a location string that says Remote counts.
    Ashby also has isRemote; when it says remote and workplaceType says otherwise, the fields disagree (PLAN.md C3).
    """
    if system == "greenhouse":
        if re.search(r"\bremote\b", location or "", re.IGNORECASE):
            return "remote", "location contains Remote", None
        return None, "Greenhouse has no workplace field", None
    raw_type = (raw.get("workplaceType") or "").strip().lower()
    value = WORKPLACE.get(raw_type)
    read = f"workplaceType {raw.get('workplaceType')!r}"
    if system == "ashby" and "isRemote" in raw:
        read += f", isRemote {raw.get('isRemote')!r}"
        if raw.get("isRemote") is True and value not in (None, "remote"):
            return None, read, f"workplaceType says {value} but isRemote is true"
    return value, read, None


PERIODS = {"1 YEAR": "year", "1 HOUR": "hour", "1 MONTH": "month", "per-year-salary": "year",
           "per-hour-wage": "hour", "per-month-salary": "month", "per-week-salary": "week"}


def structured_pay(system, raw, lookup_body=None):
    """The board's own pay fields as a list of {min, max, currency, period, field}. Empty when the board states none.

    Ashby: compensation.summaryComponents of type Salary (the list must be fetched with includeCompensation=true).
    Lever: salaryRange. Greenhouse: pay_input_ranges, only in the per-posting lookup with pay_transparency=true.
    """
    out = []
    if system == "ashby":
        comp = raw.get("compensation") or {}
        for c in comp.get("summaryComponents") or []:
            if c.get("compensationType") == "Salary" and c.get("minValue") is not None:
                out.append({"min": c.get("minValue"), "max": c.get("maxValue"), "currency": c.get("currencyCode"),
                            "period": PERIODS.get(c.get("interval")), "field": "compensation.summaryComponents"})
    elif system == "lever":
        s = raw.get("salaryRange") or {}
        if s.get("min") is not None:
            out.append({"min": s.get("min"), "max": s.get("max"), "currency": s.get("currency"),
                        "period": PERIODS.get(s.get("interval")), "field": "salaryRange"})
    elif system == "greenhouse" and lookup_body:
        try:
            ranges = json.loads(lookup_body).get("pay_input_ranges") or []
        except (ValueError, AttributeError):
            ranges = []
        for r in ranges:
            if r.get("min_cents") is not None:
                title = (r.get("title") or "").lower()
                out.append({"min": r["min_cents"] / 100, "max": (r.get("max_cents") or r["min_cents"]) / 100,
                            "currency": r.get("currency_type"), "period": "hour" if "hour" in title else "year",
                            "field": "pay_input_ranges"})
    return out
