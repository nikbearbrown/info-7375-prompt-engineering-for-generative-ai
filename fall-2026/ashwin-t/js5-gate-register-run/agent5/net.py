"""One coordinator owns every network attempt and the run deadline (PLAN.md section 6).

Each request names a budget category (collection, liveness, historical). A category has `initial` first
attempts and a shared pool of `retries`. All attempts count toward max_attempts. A transient failure
(transport error, 429 or 5xx) may be retried once after retry_delay if the category still has a retry and the
deadline allows; the retry is recorded as a transport retry, never as fresh evidence. Nothing is extended
automatically. Every attempt is written to the run trace with its raw response saved byte-for-byte.
"""
from __future__ import annotations

import threading
import time
from pathlib import Path
from typing import Callable, Optional

from .canon import append_jsonl, bytes_hash, utc_now
from .config import check_allowed
from .fetch import Response, TransportFailure


class BudgetExhausted(RuntimeError):
    pass


def transient(result) -> bool:
    if isinstance(result, TransportFailure):
        return True
    return result.status == 429 or 500 <= result.status <= 599


class Coordinator:
    def __init__(self, budgets: dict, boards, run_dir: Path, transport: Callable, mode: str,
                 clock: Callable = time.monotonic, sleep: Callable = time.sleep):
        self.b = budgets
        self.boards = tuple(boards)
        self.run_dir = Path(run_dir)
        self.transport = transport
        self.mode = mode
        self.clock, self.sleep = clock, sleep
        self.start = clock()
        self.deadline = self.start + budgets["wall_seconds"]
        self.used = {c: {"initial": 0, "retries": 0} for c in ("collection", "liveness", "historical")}
        self.total = 0
        self._lock = threading.Lock()
        self.trace = self.run_dir / "trace.jsonl"

    def remaining(self) -> float:
        return self.deadline - self.clock()

    def log(self, event: dict) -> None:
        event = dict(event, t=round(self.clock() - self.start, 3), utc=utc_now())
        with self._lock:
            append_jsonl(self.trace, event)

    def _reserve(self, category: str, kind: str) -> None:
        with self._lock:
            limit = self.b[category][kind]
            if self.used[category][kind] >= limit:
                raise BudgetExhausted(f"{category} {kind} budget ({limit}) used up")
            if self.total >= self.b["max_attempts"]:
                raise BudgetExhausted(f"max_attempts ({self.b['max_attempts']}) used up")
            if self.remaining() <= 0:
                raise BudgetExhausted("wall-time budget used up")
            self.used[category][kind] += 1
            self.total += 1

    def get(self, url: str, category: str, label: str) -> dict:
        """GET with at most one retry. Returns a record: status or failure, raw path, sha256, attempts."""
        check_allowed(url, self.boards)  # raises ConfigError before any network use
        attempts = []
        for attempt in (1, 2):
            kind = "initial" if attempt == 1 else "retries"
            try:
                self._reserve(category, kind)
            except BudgetExhausted as exc:
                if attempt == 1:
                    self.log({"event": "budget-refused", "url": url, "category": category, "why": str(exc)})
                    return {"url": url, "outcome": "budget-exhausted", "why": str(exc), "attempts": attempts}
                self.log({"event": "no-retry", "url": url, "category": category, "why": str(exc)})
                break
            timeout = min(self.b["request_timeout_seconds"], max(0.001, self.remaining()))
            try:
                result = self.transport(url, timeout)
            except TransportFailure as exc:
                result = exc
            rec = {"attempt": attempt, "category": category, "kind": kind}
            if isinstance(result, TransportFailure):
                rec.update(outcome="transport-failure", failure=result.kind, message=result.message)
            else:
                raw_rel = f"raw/{label}__attempt-{attempt}.json"
                path = self.run_dir / raw_rel
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(result.body)
                rec.update(outcome="http", status=result.status, raw=raw_rel, sha256=bytes_hash(result.body),
                           bytes=len(result.body), content_type=result.headers.get("content-type"))
            attempts.append(rec)
            self.log(dict(rec, event="attempt", url=url, label=label, mode=self.mode))
            if not transient(result):
                break
            if attempt == 1 and self.remaining() > self.b["retry_delay_seconds"]:
                self.sleep(self.b["retry_delay_seconds"])
        last = attempts[-1]
        return {"url": url, "outcome": last["outcome"], "status": last.get("status"), "raw": last.get("raw"),
                "sha256": last.get("sha256"), "failure": last.get("failure"), "attempts": attempts,
                "retried": len(attempts) > 1}

    def usage(self) -> dict:
        return {"total": self.total, "max_attempts": self.b["max_attempts"], "by_category": self.used,
                "elapsed_seconds": round(self.clock() - self.start, 3), "wall_seconds": self.b["wall_seconds"]}


def live_transport(url: str, timeout: float) -> Response:
    from .fetch import https_get
    return https_get(url, timeout)


class ReplayTransport:
    """SEEDED: serves saved bytes for URLs. Unknown URLs fail as no response (never an invented 404) unless a test asks."""

    def __init__(self, table: dict, default_404: bool = False):
        self.table = table  # url -> (status, bytes)
        self.default_404 = default_404
        self.calls = []

    def __call__(self, url: str, timeout: float) -> Response:
        self.calls.append(url)
        if url in self.table:
            entry = self.table[url]
            if isinstance(entry, Exception):
                raise entry
            status, body = entry
            return Response(status, {"content-type": "application/json"}, body)
        if self.default_404:
            return Response(404, {"content-type": "application/json"}, b'{"status":404,"error":"Job not found"}')
        raise TransportFailure("connection-error", f"no seeded response for {url}")
