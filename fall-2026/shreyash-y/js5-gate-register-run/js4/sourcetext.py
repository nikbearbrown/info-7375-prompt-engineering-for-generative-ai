"""The checks' own reading of the saved bytes (PLAN.md section 9, v2 F6).

It imports nothing from the code that produces the claims (jsagent/posting.py, jsagent/providers.py,
js3/). The producing route strips HTML with a regular expression; this module reads HTML with
Python's html.parser, so the two fail in different ways: a "<" inside an attribute or a comment
breaks the regex, not the parser. Both read the same bytes, so a sentence the employer never wrote is
not in either; that is what the checks rely on."""
import datetime
import html
import json
import re
import unicodedata
from html.parser import HTMLParser

BLOCK = {"p", "div", "li", "ul", "ol", "br", "tr", "td", "th", "h1", "h2", "h3", "h4", "h5", "h6", "section",
         "table", "span", "strong", "b", "em", "i", "a"}
QUOTES = str.maketrans({"‘": "'", "’": "'", "“": '"', "”": '"', " ": " "})


class _Text(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []

    def handle_starttag(self, tag, attrs):
        if tag in BLOCK:
            self.parts.append(" ")

    def handle_endtag(self, tag):
        if tag in BLOCK:
            self.parts.append(" ")

    def handle_data(self, data):
        self.parts.append(data)


def squash(s):
    return re.sub(r"\s+", " ", s or "").strip()


def html_text(markup):
    p = _Text()
    p.feed(markup or "")
    p.close()
    return squash("".join(p.parts))


def norm(s):
    """What 'the same text' means for a quote: Unicode compatibility form, straight quotes, single
    spaces. Case and punctuation are kept."""
    return squash(unicodedata.normalize("NFKC", s or "").translate(QUOTES))


def contains(haystack, needle):
    n = norm(needle)
    return bool(n) and n in norm(haystack)


def jobs(ats, raw_bytes):
    data = json.loads(raw_bytes)
    if ats == "lever":
        return data if isinstance(data, list) else []
    return data.get("jobs", []) if isinstance(data, dict) else []


def find(ats, raw_bytes, posting_id):
    for job in jobs(ats, raw_bytes):
        if isinstance(job, dict) and str(job.get("id")) == str(posting_id):
            return job
    return None


def text(ats, job):
    """The ad text, as the employer published it."""
    if ats == "greenhouse":
        return html_text(html.unescape(job.get("content") or ""))
    if ats == "lever":
        lists = " ".join(f"{l.get('text', '')}: {html_text(l.get('content'))}" for l in job.get("lists") or [])
        return squash(" ".join(x for x in (job.get("descriptionPlain"), lists, job.get("additionalPlain")) if x))
    if ats == "ashby":
        return squash(job.get("descriptionPlain") or html_text(job.get("descriptionHtml")))
    raise ValueError(f"unknown ats {ats!r}")


def everything(ats, job):
    """Every string in the posting's JSON, HTML decoded: the widest search there is."""
    out = []

    def walk(v):
        if isinstance(v, str):
            out.append(html_text(html.unescape(v)) if "<" in v or "&lt;" in v or "&amp;" in v else v)
        elif isinstance(v, dict):
            for x in v.values():
                walk(x)
        elif isinstance(v, list):
            for x in v:
                walk(x)
    walk(job)
    return squash(" ".join(out))


def _ms(v):
    try:
        return datetime.datetime.fromtimestamp(int(v) / 1000, datetime.timezone.utc).isoformat(timespec="seconds")
    except (TypeError, ValueError):
        return None


def fields(ats, job):
    """The board's structured fields: the location and workplace the employer set in the board's form,
    and the board's own dates."""
    if ats == "greenhouse":
        return {"title": job.get("title"), "location": (job.get("location") or {}).get("name"),
                "other_locations": [o.get("name") for o in job.get("offices") or [] if o.get("name")],
                "workplace": None, "is_remote": None, "employment": None,
                "dates": {k: job.get(k) for k in ("first_published", "updated_at") if job.get(k)}}
    if ats == "lever":
        c = job.get("categories") or {}
        return {"title": job.get("text"), "location": c.get("location"), "other_locations": list(c.get("allLocations") or []),
                "workplace": job.get("workplaceType"), "is_remote": None, "employment": c.get("commitment"),
                "dates": {"createdAt": _ms(job.get("createdAt"))} if job.get("createdAt") else {}}
    if ats == "ashby":
        return {"title": job.get("title"), "location": job.get("location"),
                "other_locations": [s.get("location") for s in job.get("secondaryLocations") or [] if s.get("location")],
                "workplace": job.get("workplaceType"), "is_remote": job.get("isRemote"),
                "employment": job.get("employmentType"),
                "dates": {"publishedAt": job.get("publishedAt")} if job.get("publishedAt") else {}}
    raise ValueError(f"unknown ats {ats!r}")
