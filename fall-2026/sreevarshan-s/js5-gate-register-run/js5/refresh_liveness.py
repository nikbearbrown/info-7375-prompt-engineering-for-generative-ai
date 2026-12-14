"""Liveness refresh: the only JS5 module allowed to use the network (APPROVAL.md 9, REGISTER.md).

    python3 -m js5.refresh_liveness            dry run: lists the 47 GETs it would send, sends nothing
    python3 -m js5.refresh_liveness --live     sends them; ONLY on the author's explicit yes

Adapted from JS4's js4/liveness.py (same rules, limits and host allow-list; JS4 is not modified
or imported). Differences: the posting list is read from the bundled inputs/js4/liveness_results.json
rather than from JS2/JS3; the result is written to output/refresh/<UTC stamp>/liveness_results.json
(never over the bundled file); the --live flag is required to send anything.

Rules: one GET per posting to its ATS API endpoint; 200 with a JSON body naming the same id -> live;
404 -> gone; anything else, a timeout or a network error -> wait 2 s, retry once, then error.
5 s timeout, 100 requests and 120 s per run, https to boards-api.greenhouse.io and api.lever.co
only, no redirects. A posting that cannot be decided is unchecked, never live.

Use the result with:  python3 -m js5.offline_run --liveness output/refresh/<stamp>/liveness_results.json
Claude has never run this with --live.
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

REPO = Path(__file__).resolve().parents[1]
BUNDLED = REPO / "inputs" / "js4" / "liveness_results.json"
OUT_DIR = REPO / "output" / "refresh"

TIMEOUT_SECONDS = 5
RETRY_WAIT_SECONDS = 2
MAX_ATTEMPTS = 2
MAX_REQUESTS = 100
TIME_LIMIT_SECONDS = 120
MAX_BODY_BYTES = 2_000_000
ALLOWED_HOSTS = {"boards-api.greenhouse.io", "api.lever.co"}
GREENHOUSE_BOARDS = {"databricks", "stripe"}
LEVER_SITE = "spotify"


class NotAllowed(Exception):
    """Raised before any request to a URL outside the allow-list."""


def postings(path: Path = BUNDLED) -> list[dict]:
    rows = json.loads(Path(path).read_text(encoding="utf-8"))["results"]
    return [{k: str(r[k]) for k in ("id", "board", "ats", "title", "url")} for r in rows]


def check_url(p: dict) -> str:
    pid = quote(p["id"], safe="")
    if p["ats"] == "greenhouse" and p["board"] in GREENHOUSE_BOARDS:
        return f"https://boards-api.greenhouse.io/v1/boards/{p['board']}/jobs/{pid}"
    if p["ats"] == "lever" and p["board"] == LEVER_SITE:
        return f"https://api.lever.co/v0/postings/{LEVER_SITE}/{pid}"
    raise NotAllowed(f"board {p['board']!r} / ats {p['ats']!r} is not allowed")


def ensure_allowed(url: str) -> None:
    u = urlparse(url)
    if u.scheme != "https" or u.hostname not in ALLOWED_HOSTS or u.port not in (None, 443) or u.username or u.password:
        raise NotAllowed(f"request to {url!r} is not allowed")


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def http_get(url: str, timeout: float) -> tuple[int, bytes]:
    ensure_allowed(url)
    req = urllib.request.Request(url, headers={"User-Agent": "js5-liveness/0.1", "Accept": "application/json"})
    try:
        with urllib.request.build_opener(_NoRedirect).open(req, timeout=timeout) as resp:
            return resp.status, resp.read(MAX_BODY_BYTES)
    except HTTPError as exc:
        return exc.code, b""


def _attempt(get, url, expected_id):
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


def run(items: list[dict], output_path: Path, *, get, clock=time.monotonic, sleep=time.sleep, now=_utc_now) -> dict:
    """`get` is required: production passes http_get, tests pass a fake. Writes output_path only."""
    start, started_at, made, stop, results = clock(), now(), 0, None, []
    for p in items:
        url = check_url(p)
        ensure_allowed(url)
        e = {**p, "check_url": url, "status": "unchecked", "http_code": None, "checked_at": None,
             "attempts": 0, "detail": ""}
        results.append(e)
        if stop:
            e["detail"] = f"not checked: {stop}"
            continue
        for attempt in range(1, MAX_ATTEMPTS + 1):
            wait = RETRY_WAIT_SECONDS if attempt > 1 else 0
            if clock() - start + wait + TIMEOUT_SECONDS > TIME_LIMIT_SECONDS:
                stop = "time_limit_reached"
                break
            if made >= MAX_REQUESTS:
                stop = "request_budget_reached"
                break
            if wait:
                sleep(wait)
            made += 1
            status, code, detail = _attempt(get, url, p["id"])
            e.update(attempts=attempt, http_code=code, checked_at=now(), detail=detail)
            if status is not None:
                e["status"] = status
                break
        else:
            e["status"] = "error"
        if e["status"] == "unchecked":
            e["detail"] = f"not checked: {stop}" + (f"; last attempt: {e['detail']}" if e["detail"] else "")
    counts = {s: sum(r["status"] == s for r in results) for s in ("live", "gone", "error", "unchecked")}
    if stop is None and results and counts["error"] == len(results):
        stop = "all_checks_failed"
    report = {"run": {"started_at": started_at, "finished_at": now(), "elapsed_seconds": round(clock() - start, 3),
                      "requests_made": made, "stop_reason": stop, "counts": counts,
                      "source": "js5.refresh_liveness (adapted from JS4 js4/liveness.py)",
                      "limits": {"timeout_seconds": TIMEOUT_SECONDS, "retry_wait_seconds": RETRY_WAIT_SECONDS,
                                 "max_attempts": MAX_ATTEMPTS, "max_requests": MAX_REQUESTS,
                                 "time_limit_seconds": TIME_LIMIT_SECONDS}},
              "results": results}
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = output_path.with_name(output_path.name + ".tmp")
    tmp.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    os.replace(tmp, output_path)
    return report


def main(argv=None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if args not in ([], ["--live"]):
        print("usage: python3 -m js5.refresh_liveness [--live]", file=sys.stderr)
        return 2
    items = postings()
    if not args:
        for p in items:
            print("would GET", check_url(p))
        print(f"DRY RUN: {len(items)} requests listed, none sent. Add --live only on the author's explicit yes.")
        return 0
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out = OUT_DIR / stamp / "liveness_results.json"
    report = run(items, out, get=http_get)
    print(json.dumps({"output": str(out.relative_to(REPO)), **report["run"]}, indent=2))
    return 0 if report["run"]["stop_reason"] is None else 1


if __name__ == "__main__":
    sys.exit(main())
