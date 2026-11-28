"""Hosts, budgets, terms gate and write locations (PLAN.md sections 8, 9, 13)."""

GREENHOUSE_HOST = "boards-api.greenhouse.io"
ASHBY_HOST = "api.ashbyhq.com"
WRITE_DIRS = ("state", "notes", "evidence")
TIMEOUT_SECONDS = 15
RUN_LIMIT_SECONDS = 120
NOT_RETRIED_BUDGET = "not retried (budget)"
NOT_RUN_BUDGET = "not run (budget)"
NOT_RUN_CONTROL_NOT_RUN = "not run (control not run)"


class PolicyError(Exception):
    """Integrity failure: the operation is refused before it happens."""


class BudgetExceeded(PolicyError):
    """A request would exceed the per-host or total budget."""


class RunTimeExceeded(PolicyError):
    """A request would start when elapsed run time is above 120.0 seconds."""


def load_budget(path):
    """Return (budget dict, sha256 of the file bytes)."""
    raise NotImplementedError


def check_terms_record(record):
    """Raise PolicyError unless the record has non-empty "source", "date" and "note"."""
    raise NotImplementedError


class Policy:
    """mode: "live" or "replay"; budget: {host: limit, "total": limit};
    terms: {provider: record with "decision"}; js4_root: the JS4 folder;
    clock: a monotonic seconds function (default time.monotonic), read once at
    construction as the run start."""

    def __init__(self, mode, js4_root, budget, terms, clock=None):
        raise NotImplementedError

    def authorize_request(self, url, method="GET"):
        """Refuse unless: live mode, GET, https, exact allow-listed host, terms
        gate passed for that provider, not Ashby, no "questions" or
        "pay_transparency" parameter (whatever its value), within per-host and
        total budget, and elapsed time since the run start at most
        RUN_LIMIT_SECONDS (exactly 120.0 is allowed; else RunTimeExceeded).
        On success the request is counted."""
        raise NotImplementedError

    def requests_made(self):
        """Return {host: count, "total": count}."""
        raise NotImplementedError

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
        raise NotImplementedError

    def retry_notes(self):
        """Return [{"url", "note", "original_status"}] for refused retries.

    original_status is the HTTP status, or the exception class name (e.g.
    "TimeoutError") for a transport exception.
    """
        raise NotImplementedError

    def check_write(self, path):
        """Return the resolved path if it is inside state/, notes/ or evidence/; else PolicyError."""
        raise NotImplementedError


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
    raise NotImplementedError
