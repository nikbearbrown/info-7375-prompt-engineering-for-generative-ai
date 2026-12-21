"""The three public job-board APIs: URLs, classification of a probe, and the postings in a saved response."""
import html
import json
import re

from sponsorscout import names

PROBE = {
    "greenhouse": "https://boards-api.greenhouse.io/v1/boards/{slug}",
    "lever": "https://api.lever.co/v0/postings/{slug}?mode=json",
    "ashby": "https://api.ashbyhq.com/posting-api/job-board/{slug}",
}
GREENHOUSE_JOBS = "https://boards-api.greenhouse.io/v1/boards/{slug}/jobs?content=true"
HUMAN = {
    "greenhouse": "https://boards.greenhouse.io/{slug}",
    "lever": "https://jobs.lever.co/{slug}",
    "ashby": "https://jobs.ashbyhq.com/{slug}",
}
ATS_ORDER = ("greenhouse", "lever", "ashby")
STRONG = {"name-match", "exists-no-name"}


def _json(body: bytes):
    return json.loads(body.decode("utf-8", errors="replace"))


def classify(ats: str, company: str | None, status, body: bytes) -> dict:
    if status == 404:
        return {"outcome": "not-found"}
    if status != 200:
        return {"outcome": "error", "detail": f"HTTP {status}"}
    try:
        data = _json(body)
    except ValueError:
        return {"outcome": "error", "detail": "malformed-json"}
    if ats == "greenhouse":
        name = data.get("name") if isinstance(data, dict) else None
        if not name:
            return {"outcome": "error", "detail": "malformed-json"}
        return {"outcome": names.board_name_match(company, name) if company else "exists-no-name",
                "api_company_name": name}
    jobs = data if ats == "lever" else (data.get("jobs") if isinstance(data, dict) else None)
    if not isinstance(jobs, list):
        return {"outcome": "error", "detail": "malformed-json"}
    return {"outcome": "exists-no-name" if jobs else "exists-empty", "posting_count": len(jobs)}


def canary_shape_ok(ats: str, status, body: bytes) -> bool:
    """CONTRACT §8: 200 with the expected JSON structure, even if the list is empty."""
    if status != 200:
        return False
    try:
        data = _json(body)
    except ValueError:
        return False
    if ats == "lever":
        return isinstance(data, list)
    return isinstance(data, dict) and isinstance(data.get("jobs"), list)


TAG = re.compile(r"<[^>]+>")
BLOCK = re.compile(r"</?(p|div|br|li|ul|ol|h\d|tr)[^>]*>", re.I)


def html_to_text(s: str) -> str:
    t = html.unescape(html.unescape(s or ""))        # Greenhouse content arrives entity-escaped
    t = BLOCK.sub("\n", t)
    t = TAG.sub(" ", t)
    t = re.sub(r"[ \t\r\f\v]+", " ", t)
    return re.sub(r"\n\s*\n+", "\n", t).strip()


def postings(ats: str, body: bytes) -> list:
    """[{id, title, location, text, url}] from a saved postings response. Raises ValueError on a bad shape."""
    data = _json(body)
    out = []
    if ats == "greenhouse":
        for j in data["jobs"]:
            out.append({"id": str(j.get("id")), "title": j.get("title") or "",
                        "location": (j.get("location") or {}).get("name") or "",
                        "text": html_to_text(j.get("content") or ""), "url": j.get("absolute_url") or ""})
    elif ats == "lever":
        for j in data:
            parts = [j.get("descriptionPlain") or html_to_text(j.get("description") or "")]
            for l in j.get("lists") or []:
                parts.append((l.get("text") or "") + "\n" + html_to_text(l.get("content") or ""))
            parts.append(j.get("additionalPlain") or html_to_text(j.get("additional") or ""))
            out.append({"id": str(j.get("id")), "title": j.get("text") or "",
                        "location": (j.get("categories") or {}).get("location") or "",
                        "text": "\n".join(p for p in parts if p), "url": j.get("hostedUrl") or ""})
    elif ats == "ashby":
        for j in data["jobs"]:
            if j.get("isListed") is False:
                continue
            out.append({"id": str(j.get("id")), "title": j.get("title") or "",
                        "location": j.get("location") or "",
                        "text": j.get("descriptionPlain") or html_to_text(j.get("descriptionHtml") or ""),
                        "url": j.get("jobUrl") or ""})
    else:
        raise ValueError(f"unknown ATS {ats}")
    return out
