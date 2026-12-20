"""Liveness checks and their raw evidence (CONTRACT.md section 10, C11.5, N2).

NEW module, written by Claude Code on 2026-12-16. Its logic is adapted from two earlier files:
  * the check itself (listing first, then an Anthropic single-posting lookup) from JS5
    js5-gate-register-run/gate.py check_liveness (commit 48ac7b53), without JS5's retry and suspicious-drop
    rules (an empty or unparsable listing is simply inconclusive here);
  * the HTTP client from JS4 js4-plan-evidence-memory/watcher.py live_get (commit ec1850c4).

Results (C10.1):
  live          the posting is in the fresh listing, or the Anthropic lookup answers 200
  removed       the Anthropic lookup answers 404
  inconclusive  a timeout, an error, a 429, a 5xx, a redirect, a listing that does not parse, an OpenAI posting
                missing from its listing, or the request budget used up. NEVER reported as removed.

Rules enforced in code, for every request, whichever transport answers it (C10.2, C11.5):
  * policy.check_request("GET", url): HTTPS GET to the two allow-listed hosts only;
  * at most MAX_GETS_PER_CHECK = 14 requests per check;
  * the real client refuses every redirect (policy.RefuseRedirects).
Every response of a check is saved create-only in liveness/<check-id>/, with its SHA-256, and the check is
summarised in liveness/<check-id>/check.json (C10.3, fixes JS5 F8).

Transports (each is a function url -> {"status": int | None | "redirect", "body": bytes, "error": str}):
  live_get()           the real network (urllib). Used only by a live run.
  fixture_get(folder)  SIMULATED mode (C10.4): saved listings only, no lookups. Never treated as live.
"""
import hashlib
import json
import socket
import urllib.error
import urllib.request
from pathlib import Path

import policy

LISTING_URLS = {"anthropic": "https://boards-api.greenhouse.io/v1/boards/anthropic/jobs?content=true",
                "openai": "https://api.ashbyhq.com/posting-api/job-board/openai?includeCompensation=true"}
LISTING_FILES = {"anthropic": "greenhouse-anthropic.json", "openai": "ashby-openai.json"}
LOOKUP_URL = "https://boards-api.greenhouse.io/v1/boards/anthropic/jobs/{id}"
MAX_GETS_PER_CHECK = 14
TIMEOUT_SECONDS = 20
USER_AGENT = "final-project job-search agent (INFO 7375 coursework)"


def live_get(timeout=TIMEOUT_SECONDS):
    """The real network client: policy first (GET, HTTPS, two hosts), no redirects."""
    def get(url):
        policy.check_request("GET", url)
        opener = urllib.request.build_opener(policy.RefuseRedirects)
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT}, method="GET")
        try:
            with opener.open(req, timeout=timeout) as r:
                return {"status": r.status, "body": r.read()}
        except policy.PolicyViolation as e:
            if "redirect" in str(e):
                return {"status": "redirect", "error": str(e)}
            raise
        except urllib.error.HTTPError as e:
            try:
                body = e.read()
            except Exception:
                body = b""
            return {"status": e.code, "body": body}
        except (socket.timeout, TimeoutError) as e:
            return {"status": None, "error": f"timeout: {e}"}
        except urllib.error.URLError as e:
            return {"status": None, "error": f"network error: {e.reason}"}
    return get


def fixture_get(folder):
    """SIMULATED mode: answers the two listing URLs from saved files in `folder`, and nothing else."""
    folder = Path(folder)

    def get(url):
        policy.check_request("GET", url)
        for board, u in LISTING_URLS.items():
            if u == url:
                p = folder / LISTING_FILES[board]
                if p.is_file():
                    return {"status": 200, "body": p.read_bytes()}
                return {"status": None, "error": f"no saved fixture {p.name}"}
        return {"status": None, "error": "SIMULATED mode: single-posting lookups are not answered"}
    return get


class _Recorder:
    """Makes every request of one check, within the budget, and saves each response create-only."""

    def __init__(self, store, at, mode):
        self.store = Path(store)
        self.at, self.mode, self.requests = at, mode, []
        stamp = at.replace("-", "").replace(":", "")
        base = self.store / "liveness"
        base.mkdir(parents=True, exist_ok=True)
        n = 1
        while True:
            self.check_id = f"chk-{stamp}-{n:03d}"
            try:
                (base / self.check_id).mkdir()
                break
            except FileExistsError:
                n += 1
        self.folder = base / self.check_id

    @property
    def used(self):
        return len(self.requests)

    def get(self, transport, url, label):
        if self.used >= MAX_GETS_PER_CHECK:
            raise RuntimeError("request budget used up")      # callers check first; this is the backstop
        policy.check_request("GET", url)
        try:
            r = transport(url)
        except policy.PolicyViolation:
            raise
        except Exception as e:                                 # any transport failure is inconclusive
            r = {"status": None, "error": f"{type(e).__name__}: {e}"}
        body = r.get("body") or b""
        entry = {"n": self.used + 1, "url": url, "status": r.get("status"), "error": r.get("error"),
                 "bytes": len(body), "body_sha256": hashlib.sha256(body).hexdigest(), "body_file": None}
        if body:
            name = f"{entry['n']:02d}-{label}.body"
            with open(self.folder / name, "xb") as f:
                f.write(body)
            entry["body_file"] = f"liveness/{self.check_id}/{name}"
        self.requests.append(entry)
        return dict(r, body=body)

    def finish(self, keys, results):
        doc = {"record": "liveness_check", "check_id": self.check_id, "at": self.at, "mode": self.mode,
               "max_requests": MAX_GETS_PER_CHECK, "requests_used": self.used, "keys": list(keys),
               "requests": self.requests,
               "results": {k: {"status": v["status"], "detail": v["detail"]} for k, v in results.items()}}
        data = (json.dumps(doc, indent=1, sort_keys=True, ensure_ascii=False) + "\n").encode("utf-8")
        with open(self.folder / "check.json", "xb") as f:
            f.write(data)
        return f"liveness/{self.check_id}/check.json", hashlib.sha256(data).hexdigest()


def _describe(r):
    st = r.get("status")
    if st == 429:
        return "HTTP 429"
    if st == "redirect":
        return "a redirect"
    if st is None:
        return r.get("error") or "no response"
    return f"HTTP {st}"


def check(keys, transport, store, at, mode):
    """One liveness check of `keys` (posting keys such as "anthropic:123").

    Returns (results, check_file, check_sha256). results[key] = {"status": live|removed|inconclusive,
    "detail": str, "job": the posting as the board serves it now (live only), "budget_exhausted": bool}."""
    rec = _Recorder(store, at, mode)
    listed = {}
    for board in sorted({k.split(":", 1)[0] for k in keys}):
        if board not in LISTING_URLS:
            listed[board] = (None, f"unknown board {board!r}", False)
            continue
        if rec.used >= MAX_GETS_PER_CHECK:
            listed[board] = (None, "request budget used up", True)
            continue
        r = rec.get(transport, LISTING_URLS[board], f"listing-{board}")
        if r.get("status") != 200:
            listed[board] = (None, _describe(r), False)
            continue
        try:
            jobs = {str(j["id"]): j for j in json.loads(r["body"])["jobs"]}
        except (ValueError, KeyError, TypeError):
            listed[board] = (None, "the listing does not parse", False)
            continue
        listed[board] = (jobs, "", False) if jobs else (None, "the listing is empty", False)

    results = {}
    for key in keys:
        board, pid = key.split(":", 1)
        jobs, why, exhausted = listed[board]
        if jobs is not None and pid in jobs:
            results[key] = {"status": "live", "detail": "in the fresh listing", "job": jobs[pid], "budget_exhausted": False}
            continue
        why = "not in the fresh listing" if jobs is not None else f"listing inconclusive ({why})"
        if board != "anthropic":
            results[key] = {"status": "inconclusive", "detail": f"{why}; OpenAI has no lookup endpoint on the allow-list",
                            "budget_exhausted": exhausted}
            continue
        if rec.used >= MAX_GETS_PER_CHECK:
            results[key] = {"status": "inconclusive", "detail": f"{why}; request budget used up", "budget_exhausted": True}
            continue
        r = rec.get(transport, LOOKUP_URL.format(id=pid), f"lookup-{pid}")
        st = r.get("status")
        if st == 200:
            try:
                job = json.loads(r["body"])
                if str(job.get("id")) != pid:
                    raise ValueError("the lookup answered a different posting")
            except (ValueError, AttributeError) as e:
                results[key] = {"status": "inconclusive", "detail": f"{why}; the lookup answered 200 but {e}",
                                "budget_exhausted": False}
                continue
            results[key] = {"status": "live", "detail": f"{why}, but the single-posting lookup answered 200", "job": job,
                            "budget_exhausted": False}
        elif st == 404:
            results[key] = {"status": "removed", "detail": f"{why}, and the single-posting lookup answered 404",
                            "budget_exhausted": False}
        else:
            results[key] = {"status": "inconclusive", "detail": f"{why}; lookup: {_describe(r)}", "budget_exhausted": False}
    check_file, check_sha = rec.finish(keys, results)
    return results, check_file, check_sha
