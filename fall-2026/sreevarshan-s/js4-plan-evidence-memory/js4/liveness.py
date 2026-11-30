"""Step 2 (PLAN.md): check whether each passed posting is still open.

For each posting from js4.load_postings, send one GET to its ATS API endpoint:
  Greenhouse: https://boards-api.greenhouse.io/v1/boards/{board}/jobs/{id}
  Lever:      https://api.lever.co/v0/postings/spotify/{id}

  200 with a JSON body whose id matches -> live
  404                                    -> gone
  anything else, a timeout, or a network error -> wait 2 s and retry once;
      if the retry also fails -> error

A posting is only ever marked live after an HTTP 200 whose body names the same id.
A 200 with a missing or different id (for example a login or error page) is an error.

Limits (PLAN.md Section 5):
  5 s timeout per request, 1 retry per posting, 100 requests per run, 120 s per run.
A new request is only started if it can finish inside the 120 s budget
(elapsed + wait + timeout <= 120). Once that is no longer true the run stops with
time_limit_reached and every posting not yet decided is marked unchecked.

Only https requests to boards-api.greenhouse.io and api.lever.co are allowed.
Redirects are not followed; a 3xx answer counts as an error.

Writes output/liveness_results.json in this repository, nothing else.
"""
from __future__ import annotations

import http.client
import json
import os
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import quote, urlparse

from js4.load_postings import InputError, Posting, load

REPO = Path(__file__).resolve().parents[1]
OUTPUT = REPO / "output" / "liveness_results.json"

TIMEOUT_SECONDS = 5
RETRY_WAIT_SECONDS = 2
MAX_ATTEMPTS = 2           # first try + 1 retry
MAX_REQUESTS = 100
TIME_LIMIT_SECONDS = 120
MAX_BODY_BYTES = 2_000_000

ALLOWED_HOSTS = {"boards-api.greenhouse.io", "api.lever.co"}
LEVER_SITE = "spotify"


class NotAllowed(Exception):
    """Raised before any request to a URL outside PLAN.md's permitted hosts."""


def check_url(posting: Posting) -> str:
    pid = quote(posting.id, safe="")
    if posting.ats == "greenhouse":
        return f"https://boards-api.greenhouse.io/v1/boards/{quote(posting.company, safe='')}/jobs/{pid}"
    if posting.ats == "lever":
        if posting.company != LEVER_SITE:
            raise NotAllowed(f"Lever site {posting.company!r} is not in PLAN.md; only {LEVER_SITE!r}")
        return f"https://api.lever.co/v0/postings/{LEVER_SITE}/{pid}"
    raise NotAllowed(f"unsupported ATS {posting.ats!r}")


def ensure_allowed(url: str) -> None:
    parsed = urlparse(url)
    if parsed.scheme != "https" or parsed.hostname not in ALLOWED_HOSTS or parsed.port not in (None, 443) \
            or parsed.username or parsed.password:
        raise NotAllowed(f"request to {url!r} is not permitted by PLAN.md")


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None  # urllib then raises HTTPError with the 3xx code


_OPENER = urllib.request.build_opener(_NoRedirect)


def http_get(url: str, timeout: float) -> tuple[int, bytes]:
    """Real GET. Returns (status code, body). Raises OSError on timeout or network failure."""
    ensure_allowed(url)
    req = urllib.request.Request(url, headers={"User-Agent": "js4-liveness/0.1",
                                               "Accept": "application/json"})
    try:
        with _OPENER.open(req, timeout=timeout) as resp:
            return resp.status, resp.read(MAX_BODY_BYTES)
    except HTTPError as exc:
        return exc.code, b""


def _attempt(get, url: str, expected_id: str) -> tuple[str | None, int | None, str]:
    """One request. Returns (decided status or None, http code or None, detail)."""
    try:
        code, body = get(url, TIMEOUT_SECONDS)
    except (OSError, http.client.HTTPException) as exc:
        return None, None, f"{type(exc).__name__}: {exc}"
    if code == 200:
        try:
            body_id = json.loads(body).get("id")
        except (ValueError, AttributeError, TypeError):
            return None, 200, "HTTP 200 but body is not a JSON object"
        if str(body_id) != expected_id:
            return None, 200, f"HTTP 200 but body id is {body_id!r}, expected {expected_id!r}"
        return "live", 200, ""
    if code == 404:
        return "gone", 404, ""
    return None, code, f"HTTP {code}"


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def run(postings: list[Posting], output_path: Path = OUTPUT, *, get=http_get,
        clock=time.monotonic, sleep=time.sleep, now=_utc_now) -> dict:
    start = clock()
    started_at = now()
    requests_made = 0
    stop_reason: str | None = None
    results = []

    for posting in postings:
        url = check_url(posting)
        ensure_allowed(url)
        entry = {
            "id": posting.id, "board": posting.company, "ats": posting.ats, "title": posting.title,
            "url": posting.url, "check_url": url, "status": "unchecked", "http_code": None,
            "checked_at": None, "attempts": 0, "detail": "",
        }
        results.append(entry)
        if stop_reason:
            entry["detail"] = f"not checked: {stop_reason}"
            continue

        for attempt in range(1, MAX_ATTEMPTS + 1):
            wait = RETRY_WAIT_SECONDS if attempt > 1 else 0
            if clock() - start + wait + TIMEOUT_SECONDS > TIME_LIMIT_SECONDS:
                stop_reason = "time_limit_reached"
                break
            if requests_made >= MAX_REQUESTS:
                stop_reason = "request_budget_reached"
                break
            if wait:
                sleep(wait)
            requests_made += 1
            status, code, detail = _attempt(get, url, posting.id)
            entry.update(attempts=attempt, http_code=code, checked_at=now(), detail=detail)
            if status is not None:
                entry["status"] = status
                break
        else:
            entry["status"] = "error"  # both attempts failed

        if entry["status"] == "unchecked":
            # Stopped before this posting got its retry (or its first try): not decided.
            entry["detail"] = f"not checked: {stop_reason}" + (f"; last attempt: {entry['detail']}"
                                                                if entry["detail"] else "")

    counts = {s: sum(r["status"] == s for r in results) for s in ("live", "gone", "error", "unchecked")}
    if stop_reason is None and results and counts["error"] == len(results):
        stop_reason = "all_checks_failed"

    report = {
        "run": {
            "started_at": started_at,
            "finished_at": now(),
            "elapsed_seconds": round(clock() - start, 3),
            "requests_made": requests_made,
            "stop_reason": stop_reason,
            "counts": counts,
            "limits": {"timeout_seconds": TIMEOUT_SECONDS, "retry_wait_seconds": RETRY_WAIT_SECONDS,
                       "max_attempts": MAX_ATTEMPTS, "max_requests": MAX_REQUESTS,
                       "time_limit_seconds": TIME_LIMIT_SECONDS},
        },
        "results": results,
    }
    _write_json(Path(output_path), report)
    return report


def _write_json(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def main() -> int:
    try:
        loaded = load()
    except InputError as exc:
        print(json.dumps({"status": "stopped", "code": exc.code, "detail": exc.detail}, indent=2))
        return 1
    report = run(loaded.postings)
    print(json.dumps({"output": str(OUTPUT), **report["run"]}, indent=2))
    return 0 if report["run"]["stop_reason"] is None else 1


if __name__ == "__main__":
    sys.exit(main())
