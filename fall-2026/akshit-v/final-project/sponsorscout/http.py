"""CONTRACT §6 and §8: the only way SponsorScout touches the network.

Order on every request: allow-list check (before anything is sent), budget, rate limit, GET, one retry after a
back-off on 5xx / 429 / timeout, and the upstream-errors stop after 5 consecutive failures from one host.
Request headers are never logged (the SEC contact lives only in SEC_USER_AGENT).
"""
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass

from sponsorscout import policy
from sponsorscout.budget import StopRun

JOB_BOARD_UA = "sponsorscout/1.0 (coursework; read-only)"   # Ashby answers 403 without a User-Agent
MIN_INTERVAL = {"job": 1.0, "sec": 0.1}                      # >= 1 s per job-board host; <= 10/s across both SEC hosts
BACKOFF_SECONDS = 2.0
MAX_CONSECUTIVE_ERRORS = 5
TIMEOUT = 20


@dataclass
class Response:
    url: str
    status: int | None
    body: bytes
    error: str | None = None

    @property
    def ok(self) -> bool:
        return self.status is not None and self.status < 500 and self.status != 429


class LiveTransport:
    label = "live"

    def __call__(self, url: str, headers: dict) -> Response:
        req = urllib.request.Request(url, headers=headers, method="GET")
        try:
            with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
                return Response(url, r.status, r.read())
        except urllib.error.HTTPError as e:
            return Response(url, e.code, e.read() or b"", f"HTTP {e.code}")
        except Exception as e:                      # timeout, DNS, connection reset
            return Response(url, None, b"", f"{type(e).__name__}: {e}")


class Http:
    def __init__(self, stage, transport, budget, log, clock, sec_user_agent=None):
        self.stage, self.transport, self.budget, self.log, self.clock = stage, transport, budget, log, clock
        self.sec_user_agent = sec_user_agent
        self.errors = {}          # host -> consecutive failures (after the retry)
        self.last = {}            # rate-limit key -> mono time of the last request
        self.sent = 0

    def _key(self, host):
        return "sec" if host in policy.SEC_HOSTS else host

    def _wait(self, host):
        key = self._key(host)
        gap = MIN_INTERVAL["sec" if key == "sec" else "job"]
        if key in self.last:
            wait = gap - (self.clock.mono() - self.last[key])
            if wait > 0:
                self.clock.sleep(wait)
        self.last[key] = self.clock.mono()

    def _headers(self, host):
        if host in policy.SEC_HOSTS:
            if not self.sec_user_agent:
                raise policy.PermissionDenied("SEC request without SEC_USER_AGENT")
            return {"User-Agent": self.sec_user_agent, "Accept-Encoding": "identity"}
        return {"User-Agent": JOB_BOARD_UA}

    def request(self, method: str, url: str) -> Response:
        try:
            policy.check_request(self.stage, method, url)
            host = urllib.parse.urlsplit(url).hostname.lower()
            headers = self._headers(host)
        except policy.PermissionDenied as e:
            self.log("permission-denied", method=method, url=url, why=str(e))
            raise StopRun("permission-denied", str(e))
        resp = None
        for attempt in (1, 2):
            self.budget.charge_request()
            self._wait(host)
            resp = self.transport(url, headers)
            self.sent += 1
            self.log("request", method="GET", url=url, status=resp.status, error=resp.error, attempt=attempt)
            if resp.ok:
                self.errors[host] = 0
                return resp
            if attempt == 1:
                self.clock.sleep(BACKOFF_SECONDS)
        self.errors[host] = self.errors.get(host, 0) + 1
        if self.errors[host] >= MAX_CONSECUTIVE_ERRORS:
            raise StopRun("upstream-errors", f"{host}: {self.errors[host]} failures in a row")
        return resp

    def get(self, url: str) -> Response:
        return self.request("GET", url)
