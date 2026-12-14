"""One HTTP budget shared by both watcher threads (PLAN.md v0.2 section 4).

reserve() checks and takes one attempt under a lock, before the transport is called, so two
threads together can never exceed MAX_HTTP_ATTEMPTS. A refusal names the limit: "attempts",
"deadline" (the 115-second network window), or "stop-requested" (the supervisor asked the
controller to stop). The first limit hit is kept for the summary.
"""

import threading
import time

from . import js4limits as L


class SharedBudget:
    def __init__(self, clock=time.monotonic, sleep=time.sleep, *, network_seconds=L.NETWORK_STOP_SECONDS,
                 max_attempts=L.MAX_HTTP_ATTEMPTS, stop_event=None):
        if network_seconds > L.NETWORK_STOP_SECONDS or max_attempts > L.MAX_HTTP_ATTEMPTS:
            raise ValueError("JS4 limits cannot be raised by a caller")
        self.clock = clock
        self.sleep = sleep
        self.start = clock()
        self.network_deadline = self.start + network_seconds
        self.max_attempts = max_attempts
        self.stop_event = stop_event or threading.Event()
        self.lock = threading.Lock()
        self.attempts_used = 0
        self.refusals: list[dict] = []
        self.limit_hit: str | None = None

    def elapsed(self) -> float:
        return self.clock() - self.start

    def network_remaining(self) -> float:
        return self.network_deadline - self.clock()

    def _blocked(self, min_remaining: float) -> str | None:
        if self.stop_event.is_set():
            return "stop-requested"
        if self.attempts_used >= self.max_attempts:
            return "attempts"
        if self.network_remaining() <= 0 or self.network_remaining() < min_remaining:
            return "deadline"
        return None

    def reserve(self, target: str, *, retry: bool = False) -> tuple[int | None, float | None, str | None]:
        """(attempt number in the run, timeout, None) or (None, None, limit name)."""
        with self.lock:
            limit = self._blocked(L.RETRY_MIN_ATTEMPT_SECONDS if retry else 0)
            if limit:
                self.refusals.append({"target": target, "limit": limit, "retry": retry,
                                      "attempts_used": self.attempts_used})
                self.limit_hit = self.limit_hit or limit
                return None, None, limit
            self.attempts_used += 1
            timeout = max(0.0, min(L.ATTEMPT_CAP_SECONDS, self.network_remaining()))
            return self.attempts_used, timeout, None

    def retry_wait_blocked(self, target: str = "") -> str | None:
        """Before the 1-second wait: an attempt must remain and 2 s of network time."""
        with self.lock:
            limit = self._blocked(L.RETRY_MIN_NETWORK_SECONDS)
            if limit:
                self.refusals.append({"target": target, "limit": limit, "retry": True,
                                      "attempts_used": self.attempts_used, "when": "before the retry wait"})
                self.limit_hit = self.limit_hit or limit
            return limit

    def wait_for_retry(self) -> None:
        self.sleep(L.RETRY_WAIT_SECONDS)
