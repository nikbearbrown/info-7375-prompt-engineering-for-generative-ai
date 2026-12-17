"""Hosts, budgets, terms gate and write locations (PLAN.md sections 8, 9, 13)."""

import hashlib
import http.client
import json
import pathlib
import time
import urllib.parse

from agent.formats import check_date

GREENHOUSE_HOST = "boards-api.greenhouse.io"
ASHBY_HOST = "api.ashbyhq.com"
WRITE_DIRS = ("state", "notes", "evidence")
TIMEOUT_SECONDS = 15
RUN_LIMIT_SECONDS = 120
NOT_RETRIED_BUDGET = "not retried (budget)"
NOT_RETRIED_TIME_LIMIT = "not retried (time limit)"
NOT_RUN_BUDGET = "not run (budget)"
NOT_RUN_CONTROL_NOT_RUN = "not run (control not run)"

PROVIDER_BY_HOST = {GREENHOUSE_HOST: "greenhouse", ASHBY_HOST: "ashby"}
LIVE_DECISIONS = ("go", "conditional go")
REFUSED_PARAMETERS = ("questions", "pay_transparency")
TRANSIENT_ERRORS = (TimeoutError, ConnectionResetError)
_PRIORITY = ("listing", "control", "lookup")


class PolicyError(Exception):
    """Integrity failure: the operation is refused before it happens."""


class BudgetExceeded(PolicyError):
    """A request would exceed the per-host or total budget."""


class RunTimeExceeded(PolicyError):
    """A request would start when elapsed run time is above 120.0 seconds."""


def _check_budget(budget):
    if not isinstance(budget, dict) or "total" not in budget:
        raise PolicyError("budget must be an object with a 'total' limit")
    for key, limit in budget.items():
        if isinstance(limit, bool) or not isinstance(limit, int) or limit < 0:
            raise PolicyError(f"budget limit for {key!r} must be a non-negative integer")
    return budget


def load_budget(path):
    """Return (budget dict, sha256 of the file bytes)."""
    data = pathlib.Path(path).read_bytes()
    try:
        budget = json.loads(data)
    except ValueError as exc:
        raise PolicyError(f"budget file is not JSON: {exc}") from None
    return _check_budget(budget), hashlib.sha256(data).hexdigest()


def check_terms_record(record):
    """Raise PolicyError unless the record has non-empty "source", "date" and "note"."""
    if not isinstance(record, dict):
        raise PolicyError("no terms-of-use record")
    for field in ("source", "date", "note"):
        value = record.get(field)
        if not isinstance(value, str) or not value.strip():
            raise PolicyError(f"terms-of-use record has no {field}")
    try:
        check_date(record["date"])
    except ValueError as exc:
        raise PolicyError(f"terms-of-use record date: {exc}") from None


def _is_transient(outcome):
    if isinstance(outcome, BaseException):
        return isinstance(outcome, TRANSIENT_ERRORS)
    status = outcome[0]
    return isinstance(status, int) and 500 <= status <= 599


def _original_status(outcome):
    return type(outcome).__name__ if isinstance(outcome, BaseException) else outcome[0]


def _final(outcome):
    """A failed request that is not retried is returned as (None, None), never raised."""
    return (None, None) if isinstance(outcome, BaseException) else outcome


class Policy:
    """mode: "live" or "replay"; budget: {host: limit, "total": limit};
    terms: {provider: record with "decision"}; js4_root: the JS4 folder;
    clock: a monotonic seconds function (default time.monotonic), read once at
    construction as the run start."""

    def __init__(self, mode, js4_root, budget, terms, clock=None):
        if mode not in ("live", "replay"):
            raise PolicyError(f"unknown mode: {mode!r}")
        self.mode = mode
        self.js4_root = pathlib.Path(js4_root).resolve()
        self.budget = dict(_check_budget(budget))
        self.terms = dict(terms or {})
        self.clock = clock or time.monotonic
        self.start = self.clock()
        self._counts = {GREENHOUSE_HOST: 0, ASHBY_HOST: 0, "total": 0}
        self._retry_notes = []

    def elapsed(self):
        return self.clock() - self.start

    def authorize_request(self, url, method="GET"):
        """Refuse unless: live mode, GET, https, exact allow-listed host, terms
        gate passed for that provider, not Ashby, no "questions" or
        "pay_transparency" parameter (whatever its value), within per-host and
        total budget, and elapsed time since the run start at most
        RUN_LIMIT_SECONDS (exactly 120.0 is allowed; else RunTimeExceeded).
        On success the request is counted."""
        if self.mode != "live":
            raise PolicyError("replay mode makes no network requests")
        if method != "GET":
            raise PolicyError(f"only GET is allowed, not {method!r}")
        parts = urllib.parse.urlsplit(url)
        if parts.scheme != "https":
            raise PolicyError(f"only https is allowed: {url}")
        host = parts.netloc
        if host not in PROVIDER_BY_HOST:
            raise PolicyError(f"host is not allow-listed: {host!r}")
        provider = PROVIDER_BY_HOST[host]
        if provider == "ashby":
            raise PolicyError("live Ashby requests are refused in JS4 (TERMS-GATE.md: no-go)")
        record = self.terms.get(provider)
        check_terms_record(record)
        if record.get("decision") not in LIVE_DECISIONS:
            raise PolicyError(f"terms-of-use gate not passed for {provider}: {record.get('decision')!r}")
        names = {name for name, _ in urllib.parse.parse_qsl(parts.query, keep_blank_values=True)}
        refused = sorted(names.intersection(REFUSED_PARAMETERS))
        if refused:
            raise PolicyError(f"refused parameter(s): {', '.join(refused)}")
        if self.elapsed() > RUN_LIMIT_SECONDS:
            raise RunTimeExceeded(f"elapsed {self.elapsed():.3f} s is above {RUN_LIMIT_SECONDS} s")
        if (self._counts[host] + 1 > self.budget.get(host, 0)
                or self._counts["total"] + 1 > self.budget["total"]):
            raise BudgetExceeded(f"budget exhausted for {host} ({self._counts[host]} sent, "
                                 f"{self._counts['total']} in total)")
        self._counts[host] += 1
        self._counts["total"] += 1

    def requests_made(self):
        """Return {host: count, "total": count}."""
        return dict(self._counts)

    def _send(self, url, transport):
        """Call the transport once; returns (status, body) or the network exception it raised."""
        timeout = min(TIMEOUT_SECONDS, RUN_LIMIT_SECONDS - self.elapsed())
        try:
            return transport(url, timeout=timeout)
        except (OSError, http.client.HTTPException) as exc:  # timeouts, resets, URLError, IncompleteRead ...
            if timeout <= 0 and not isinstance(exc, TimeoutError):
                return TimeoutError(f"timeout of {timeout} s")
            return exc

    def fetch(self, url, transport):
        """Authorize, then call transport(url, timeout=...) -> (status, body).

        The timeout is min(TIMEOUT_SECONDS, RUN_LIMIT_SECONDS - elapsed)
        (PLAN.md v2.3 section 8). A transient failure (TimeoutError,
        ConnectionResetError, HTTP 5xx) is retried once, and the retry is
        authorized and counted. A 4xx is never retried. If the retry would
        exceed the budget it is not sent, a retry_notes() entry with
        NOT_RETRIED_BUDGET is recorded, and the original failure stands.
        Returns the last (status, body); a transport exception that stands as
        the final result (e.g. a timeout on the last budgeted request) is
        returned as (None, None), not raised, and its retry note's
        "original_status" is the exception class name.
        """
        self.authorize_request(url)
        outcome = self._send(url, transport)
        if not _is_transient(outcome):
            return _final(outcome)
        try:
            self.authorize_request(url)
        except BudgetExceeded:
            note = NOT_RETRIED_BUDGET
        except RunTimeExceeded:
            note = NOT_RETRIED_TIME_LIMIT
        else:
            return _final(self._send(url, transport))
        self._retry_notes.append({"url": url, "note": note, "original_status": _original_status(outcome)})
        return _final(outcome)

    def retry_notes(self):
        """Return [{"url", "note", "original_status"}] for refused retries.

        original_status is the HTTP status, or the exception class name (e.g.
        "TimeoutError") for a transport exception.
        """
        return [dict(n) for n in self._retry_notes]

    def check_write(self, path):
        """Return the resolved path if it is inside state/, notes/ or evidence/; else PolicyError."""
        resolved = (self.js4_root / pathlib.Path(path)).resolve()
        for name in WRITE_DIRS:
            if (self.js4_root / name).resolve() in resolved.parents:
                return resolved
        raise PolicyError(f"write outside approved directories refused: {path}")


def prioritize(requests, remaining):
    """Order Greenhouse requests by priority and cut them to the remaining budget.

    requests: [{"kind": "listing"|"control"|"lookup", "url", "board"}], the
    requests not yet sent; remaining: the budget left after requests and
    retries already sent. Priority is listings, then positive controls, then
    lookups; input order is kept within a kind, so a retry's slot comes from
    the last unsent lookup first, then the last control (PLAN.md v2.3 section 9).
    Returns (to_run, skipped); each skipped request is returned with a
    "result": NOT_RUN_BUDGET, or NOT_RUN_CONTROL_NOT_RUN for a lookup whose
    board's control is skipped.
    """
    unknown = [r.get("kind") for r in requests if r.get("kind") not in _PRIORITY]
    if unknown:
        raise ValueError(f"unknown request kind(s): {unknown!r}")
    ordered = sorted(requests, key=lambda r: _PRIORITY.index(r["kind"]))  # stable within a kind
    cut = max(0, remaining)
    to_run, cut_off = ordered[:cut], ordered[cut:]
    skipped_control_boards = {r.get("board") for r in cut_off if r["kind"] == "control"}
    skipped = [{**r, "result": NOT_RUN_CONTROL_NOT_RUN
                if r["kind"] == "lookup" and r.get("board") in skipped_control_boards else NOT_RUN_BUDGET}
               for r in cut_off]
    return to_run, skipped
