"""Greenhouse per-ID liveness with a positive control (K1; PLAN.md sections 4, 9, 10)."""

NOT_RUN_CONTROL_FAILED = "not run (control failed)"
NOT_RUN_BUDGET = "not run (budget)"
NOT_RUN_TIME_LIMIT = "not run (time limit)"
NOT_RUN_CONTROL_NOT_RUN = "not run (control not run)"


class LivenessError(Exception):
    """Integrity failure: a per-ID lookup attempted before the control passed."""


def job_url(board, posting_id):
    """Return https://boards-api.greenhouse.io/v1/boards/{board}/jobs/{id} (no query).

    posting_id: an int or a numeric string (PLAN.md v2.3 section 9).
    """
    raise NotImplementedError


def choose_control(day2_listing_ids):
    """Return the lowest posting ID (numeric order) in the board's Day-2 listing, as an int.

    IDs may be ints or numeric strings (PLAN.md v2.3 section 9). Raises
    LivenessError for an empty listing and ValueError for a non-numeric
    (e.g. Ashby) ID: Ashby IDs are never ordered.
    """
    raise NotImplementedError


def choose_lookups(day1_ids, day2_ids, limit=2):
    """Return the `limit` lowest IDs (numeric order) present on Day 1 and absent on Day 2, ascending.

    IDs may be ints or numeric strings and compare by integer value; the
    result is a list of ints. Raises ValueError for a non-numeric ID.
    """
    raise NotImplementedError


def interpret_control(listing_entry, http_status, body):
    """Return {"posting_id", "http_status", "result": "passed"|"failed", "reason"}.

    Passes only for HTTP 200 with the same ID and title as `listing_entry`.
    """
    raise NotImplementedError


def lookup(board, posting_id, control, fetch, date):
    """Run one per-ID lookup and return its record.

    Raises LivenessError without calling `fetch` unless control["result"] is
    "passed". The record has "posting_id", "http_status", "date",
    "control_result", "result" and the section 6 "phrase" for 404 or for 200
    (a posting missing from the listing). Dates are YYYY-MM-DD.
    """
    raise NotImplementedError


def run_board_liveness(board, day1_ids, day2_listing, fetch, date):
    """Run the control, then the fixed lookups, for one Greenhouse board.

    day2_listing: [{"id", "title"}]. fetch(url) -> (http_status, body); it may
    raise policy.BudgetExceeded, recorded as "not run (budget)", or
    policy.RunTimeExceeded, recorded as "not run (time limit)"; neither is
    raised to the caller (PLAN.md v2.3 section 8).
    Returns {"board", "control", "lookups"}; posting IDs in records are ints.
    If the control fails every lookup is recorded as "not run (control failed)";
    if the control itself was not run (budget or time limit) every lookup is
    "not run (control not run)". In both cases no lookup request is made.
    """
    raise NotImplementedError
