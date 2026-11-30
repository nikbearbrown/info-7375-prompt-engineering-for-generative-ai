"""S1 collect + S2 normalise. Started from ../js3-filter-tool-score/jsagent3/collect.py (same boards, same allow-list).

Changes from JS3: keeps the structured fields the checks need (workplace type, isListed, updated/published dates),
keeps a pointer back to the raw job (`raw_ref`) so a check can re-read the source instead of the agent's copy,
and adds a single-posting URL for the liveness check. GET only; every request goes through `fetch()`.
"""
import gzip
import html
import json
import re
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ALLOWED_HOSTS = {"boards-api.greenhouse.io", "api.ashbyhq.com"}

BOARDS = {
    "stripe": ("greenhouse", "https://boards-api.greenhouse.io/v1/boards/stripe/jobs?content=true"),
    "figma": ("greenhouse", "https://boards-api.greenhouse.io/v1/boards/figma/jobs?content=true"),
    "notion": ("ashby", "https://api.ashbyhq.com/posting-api/job-board/notion"),
}
USER_AGENT = "info7375-js4-student-agent"


class Budget:
    """Counts network requests. Raises before the request that would go over the limit."""

    def __init__(self, max_requests):
        self.max_requests = max_requests
        self.used = 0

    def spend(self, what):
        if self.used >= self.max_requests:
            raise BudgetExceeded(f"request budget {self.max_requests} used up before: {what}")
        self.used += 1


class BudgetExceeded(RuntimeError):
    pass


def fetch(url, budget=None, timeout=30):
    """Returns (status, bytes). 404 is returned, not raised: for liveness, 'gone' is an answer, not an error."""
    host = urllib.parse.urlparse(url).hostname
    if host not in ALLOWED_HOSTS:
        raise PermissionError(f"host not on allow-list: {host}")
    if budget is not None:
        budget.spend(url)
    req = urllib.request.Request(url, method="GET", headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return 404, b""
        raise


def job_url(board, posting_id):
    """Single-posting endpoint used by the liveness check (Greenhouse only; Ashby has no public single-job API)."""
    kind = BOARDS[board][0]
    if kind == "greenhouse":
        return f"https://boards-api.greenhouse.io/v1/boards/{board}/jobs/{posting_id}"
    return BOARDS[board][1]


def html_to_text(s):
    s = html.unescape(s or "")
    s = re.sub(r"(?i)<\s*(br|/p|/li|/h[1-6]|/div|/ul|/ol)\s*/?>", "\n", s)
    s = re.sub(r"(?i)<\s*li[^>]*>", "\n- ", s)
    s = re.sub(r"<[^>]+>", " ", s)
    s = html.unescape(s)
    s = re.sub(r"[ \t\xa0]+", " ", s)
    s = re.sub(r"\n\s*\n+", "\n", s)
    return s.strip()


REQUIRED = ("id", "title", "board", "url")  # PLAN s3 (S2 -> S3); a posting missing one is rejected and reported


def normalise(board, kind, raw):
    out = []
    for j in raw.get("jobs", []):
        if kind == "greenhouse":
            body = html_to_text(j.get("content"))
            loc = (j.get("location") or {}).get("name") or ""
            rec = {"url": j.get("absolute_url"), "updated": j.get("updated_at"),
                   "published": j.get("first_published"), "workplace": None, "listed": True}
        else:
            body = (j.get("descriptionPlain") or "").strip()
            locs = [j.get("location") or ""] + [x.get("location", "") for x in (j.get("secondaryLocations") or [])]
            addr = ((j.get("address") or {}).get("postalAddress") or {}).get("addressCountry") or ""
            loc = "; ".join(x for x in locs if x) + (f" ({addr})" if addr else "")
            rec = {"url": j.get("jobUrl"), "updated": None, "published": j.get("publishedAt"),
                   "workplace": j.get("workplaceType") or ("Remote" if j.get("isRemote") else None),
                   "listed": bool(j.get("isListed", True))}
        out.append({"id": f"{board}:{j.get('id')}" if j.get("id") not in (None, "") else "", "board": board, "title": (j.get("title") or "").strip(),
                     "location": loc, "body": body, "has_body": bool(body), **rec})
    return out


def load_raw(raw_dir: Path, board):
    return json.loads(gzip.decompress((Path(raw_dir) / f"{board}.json.gz").read_bytes()))


def raw_job(raw_dir: Path, posting_id):
    """The untouched source record for one posting. Checks read this, never the normalised copy."""
    board, pid = posting_id.split(":", 1)
    for j in load_raw(raw_dir, board).get("jobs", []):
        if str(j.get("id")) == pid:
            return j
    return None


def collect(raw_dir: Path, offline=False, budget=None, boards=None):
    """Returns (postings, report). offline=True reads saved files only (a SEEDED run)."""
    raw_dir = Path(raw_dir)
    raw_dir.mkdir(parents=True, exist_ok=True)
    postings, report = [], {}
    for board, (kind, url) in BOARDS.items():
        if boards and board not in boards:
            continue
        path = raw_dir / f"{board}.json.gz"
        try:
            if not offline:
                status, body = fetch(url, budget)
                if status != 200:
                    raise RuntimeError(f"HTTP {status}")
                path.write_bytes(gzip.compress(body))
            raw = load_raw(raw_dir, board)  # invalid JSON raises -> board rejected with the reason (PLAN s4)
            if not isinstance(raw, dict) or not isinstance(raw.get("jobs"), list):
                raise ValueError("response has no 'jobs' list (required structure missing)")
            items = normalise(board, kind, raw)
            ok = [p for p in items if all((p.get(k) or "").strip() for k in REQUIRED)]
            rejected = [{"id": p.get("id"), "missing": [k for k in REQUIRED if not (p.get(k) or "").strip()]}
                        for p in items if p not in ok]
            report[board] = {"status": "ok", "postings": len(ok), "rejected_postings": rejected,
                             "body_missing": sum(1 for p in ok if not p["has_body"])}
            postings += ok
        except BudgetExceeded:
            raise
        except Exception as e:  # say which board failed and why, never "0 relevant"; no identical retry (PLAN s4)
            report[board] = {"status": "error", "error": f"{type(e).__name__}: {e}", "retried": False}
    return postings, report
