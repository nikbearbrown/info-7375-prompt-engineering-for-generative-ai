"""S5 liveness: ask each posting's own API page whether it still exists.

This is a different request from the board list (S2): a different URL, made
later, answered by the posting's own record. A board list that omits a posting
is a hint; this is the check.

    200 and the body's id equals the requested id  -> live
    404                                            -> gone
    anything else (5xx, timeout, other 4xx, id mismatch, not JSON) -> unknown (never gone)
"""

from __future__ import annotations

import json
import time
from datetime import datetime, timezone

GREENHOUSE = "https://boards-api.greenhouse.io/v1/boards/{board}/jobs/{id}"
LEVER = "https://api.lever.co/v0/postings/{board}/{id}"


def posting_url(ats: str, board: str, pid: str) -> str:
    if ats == "greenhouse":
        return GREENHOUSE.format(board=board, id=pid)
    if ats == "lever":
        return LEVER.format(board=board, id=pid)
    raise ValueError(f"unknown ats {ats!r}")


def classify(pid: str, status: int | None, body: str | None) -> tuple[str, str]:
    """(result, why) for one response."""
    if status is None:
        return "unknown", "timeout or transport error"
    if status == 404:
        return "gone", "HTTP 404"
    if status != 200:
        return "unknown", f"HTTP {status}"
    try:
        data = json.loads(body or "")
    except ValueError:
        return "unknown", "200 but not JSON"
    got = str(data.get("id")) if isinstance(data, dict) else None
    if got != str(pid):
        return "unknown", f"200 but body id {got!r} != requested {pid!r}"
    return "live", "HTTP 200, body id matches"


def check(targets, fetch, policy, max_requests: int, pause: float, sleep=time.sleep):
    """targets: [{'uid','ats','board','id','why_checked'}]. Returns (rows, not_checked).

    Each target gets one GET (no retry: a failed liveness check is recorded as
    unknown, not retried). Stops when max_requests is spent; the rest are
    returned as not_checked so the report can say so.
    """
    rows, not_checked = [], []
    for n, t in enumerate(targets):
        if n >= max_requests:
            not_checked = targets[n:]
            break
        url = posting_url(t["ats"], t["board"], t["id"])
        policy.check_request("GET", url)
        at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        try:
            resp = fetch(url, 10)
            status, body = resp.status, resp.body
        except TimeoutError:
            status, body = None, None
        result, why = classify(t["id"], status, body)
        rows.append({"uid": t["uid"], "url": url, "http": status, "result": result, "why": why,
                     "at": at, "why_checked": t.get("why_checked", "")})
        if n + 1 < len(targets) and n + 1 < max_requests:
            sleep(pause)
    return rows, not_checked
