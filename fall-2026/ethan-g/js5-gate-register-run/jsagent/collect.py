"""JS4: network actions for S2 (collect Day 2) and S6 (liveness lookups). PLAN.md sections 5 and 10.

- JS2's retry rule (GATE.md section 4): timeout, connection error, 502/503/504 at most twice (waits 2 s, 4 s); 500 once; 429 once only
  if Retry-After <= 10 s; never 404, other 4xx, TLS or redirect-limit failures.
- Every attempt counts against the request budget, and so does every redirect hop.
- The deadline rule: an action starts only if its worst case (51 s) plus the offline reserve still fits the run's time ceiling.
- URLs are built only from fixed templates; an ID that is not the provider's ID shape is refused.
"""
import gzip
import hashlib
import json
import re
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Optional
from zoneinfo import ZoneInfo

from . import net, providers

ET = ZoneInfo("America/New_York")
LEVER_ID_RE = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")
TRANSIENT = {502, 503, 504}


def now():
    return datetime.now(ET).isoformat(timespec="seconds")


class Counter:
    def __init__(self, max_requests):
        self.max, self.used = max_requests, 0

    def can(self, n=1):
        return self.used + n <= self.max


class Deadline:
    def __init__(self, clock, max_seconds, worst_case_s, reserve_s):
        self.clock, self.max, self.worst, self.reserve = clock, max_seconds, worst_case_s, reserve_s
        self.start = clock()

    def can_start(self):
        return (self.clock() - self.start) + self.worst + self.reserve <= self.max


@dataclass
class Result:
    response: Optional[net.Response]
    attempts: list = field(default_factory=list)
    budget_exhausted: bool = False


def _label(r):
    return str(r.status) if r.status is not None else (r.kind or "error")


def get_with_retries(fetcher, url, timeout, sleep, counter, max_retries=None):
    """One action: the first attempt plus JS2's retries. max_retries (optional) caps the retries this action may use."""
    res, transient_retries, done_500, done_429 = Result(None), 0, False, False
    while True:
        if not counter.can(1):
            res.budget_exhausted = True
            return res
        r = fetcher.get(url, timeout)
        counter.used += 1 + (r.hops or 0)
        res.response = r
        res.attempts.append({"at": now(), "outcome": _label(r), "hops": r.hops or 0})
        retries_used = len(res.attempts) - 1
        if max_retries is not None and retries_used >= max_retries:
            return res
        if r.status is not None and r.status not in TRANSIENT and r.status not in (500, 429):
            return res
        if r.status == 429:
            if done_429 or r.retry_after is None or r.retry_after > 10:
                return res
            done_429 = True
            sleep(r.retry_after)
        elif r.status == 500:
            if done_500:
                return res
            done_500 = True
            sleep(2)
        elif r.status in TRANSIENT or r.kind in ("timeout", "connection"):
            if transient_retries >= 2:
                return res
            transient_retries += 1
            sleep(2 if transient_retries == 1 else 4)
        else:
            return res


def collect(boards, out, fetcher, timeout, sleep, max_requests, deadline, what="JS4 Day 2 (PLAN.md S2)"):
    """S2: one list request per board (plus JS2 retries) into a NEW snapshot folder. Returns the manifest."""
    out = Path(out)
    if out.exists():
        raise FileExistsError(f"{out} already exists; a snapshot is never overwritten (a re-collection needs <date>-b and approval)")
    (out / "raw").mkdir(parents=True)
    counter, rows, started, stopped = Counter(max_requests), [], now(), False
    for b in boards:
        provider, board = b["provider"], b["board"]
        url = providers.snapshot_url(provider, board)
        row = {"provider": provider, "board": board, "url": url, "fetched_at": None, "status": None, "error": None,
               "redirect_hops": 0, "file": None, "sha256": None, "bytes": None, "postings": None, "outcome": None, "attempts": []}
        if not counter.can(1):
            row["outcome"], stopped = "not observed (budget)", True
        elif not deadline.can_start():
            row["outcome"], stopped = "not observed (time budget)", True
        else:
            row["fetched_at"] = now()
            res = get_with_retries(fetcher, url, timeout, sleep, counter)
            r = res.response
            row["attempts"] = res.attempts
            if r is not None:
                row.update(status=r.status, error=r.error, redirect_hops=r.hops)
                if r.body is not None:
                    path = out / "raw" / f"{provider}__{board}.json.gz"
                    gz = gzip.compress(r.body, mtime=0)
                    path.write_bytes(gz)
                    row.update(file=str(path.relative_to(out)), sha256=hashlib.sha256(r.body).hexdigest(), bytes=len(r.body),
                               gz_sha256=hashlib.sha256(gz).hexdigest())
            if r is not None and r.status == 200:
                try:
                    postings = providers.parse_list(provider, r.body, board)
                    row["postings"] = len(postings)
                    row["outcome"] = "observed" if postings else "0 postings, needs review"
                except providers.ShapeError as e:
                    row.update(outcome="not observed (bad shape)", error=str(e))
            elif res.budget_exhausted:
                row["outcome"], stopped = "not observed (budget)", True
            else:
                row["outcome"] = "not observed"
        rows.append(row)
    status = ("budget-exhausted" if stopped else
              "finished" if all(r["outcome"] in ("observed", "0 postings, needs review") for r in rows) else "incomplete")
    manifest = {"what": what, "started": started, "finished": now(), "requests": counter.used, "max_requests": max_requests,
                "status": status, "user_agent": net.USER_AGENT, "boards": rows}
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    return manifest


def liveness_url(provider, board, posting_id):
    """The fixed detail templates. Greenhouse: digits only. Lever: a UUID only. Anything else is refused."""
    providers.validate(provider, board)
    pid = str(posting_id)
    if provider == providers.GREENHOUSE:
        if not providers.GH_ID_RE.match(pid):
            raise ValueError(f"bad Greenhouse id: {pid!r}")
        return f"https://boards-api.greenhouse.io/v1/boards/{board}/jobs/{pid}"
    if not LEVER_ID_RE.match(pid):
        raise ValueError(f"bad Lever id: {pid!r}")
    return f"https://api.lever.co/v0/postings/{board}/{pid}"
