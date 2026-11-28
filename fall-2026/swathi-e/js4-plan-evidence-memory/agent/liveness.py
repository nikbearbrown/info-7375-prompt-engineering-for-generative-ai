"""Greenhouse per-ID liveness with a positive control (K1; PLAN.md sections 4, 9, 10)."""

import re

from agent import policy
from agent.formats import check_date, greenhouse_id

NOT_RUN_CONTROL_FAILED = "not run (control failed)"
NOT_RUN_BUDGET = "not run (budget)"
NOT_RUN_TIME_LIMIT = "not run (time limit)"
NOT_RUN_CONTROL_NOT_RUN = "not run (control not run)"

PHRASE_404 = ("Direct posting lookup returned HTTP 404 on {date}; "
              "this board's positive control returned 200 on the same day.")
PHRASE_200 = ("Not present in the latest complete board response; direct posting lookup returned HTTP 200 "
              "on {date}. It may be unlisted but reachable by direct link.")
_BOARD = re.compile(r"[A-Za-z0-9_-]+", re.ASCII)


class LivenessError(Exception):
    """Integrity failure: a per-ID lookup attempted before the control passed."""


def job_url(board, posting_id):
    """Return https://boards-api.greenhouse.io/v1/boards/{board}/jobs/{id} (no query).

    posting_id: an int or a numeric string (PLAN.md v2.3 section 9).
    """
    if not isinstance(board, str) or not _BOARD.fullmatch(board):
        raise ValueError(f"not a board name: {board!r}")
    return f"https://{policy.GREENHOUSE_HOST}/v1/boards/{board}/jobs/{greenhouse_id(posting_id)}"


def choose_control(day2_listing_ids):
    """Return the lowest posting ID (numeric order) in the board's Day-2 listing, as an int.

    IDs may be ints or numeric strings (PLAN.md v2.3 section 9). Raises
    LivenessError for an empty listing and ValueError for a non-numeric
    (e.g. Ashby) ID: Ashby IDs are never ordered.
    """
    ids = [greenhouse_id(i) for i in day2_listing_ids]
    if not ids:
        raise LivenessError("no positive control: the Day-2 listing is empty")
    return min(ids)


def choose_lookups(day1_ids, day2_ids, limit=2):
    """Return the `limit` lowest IDs (numeric order) present on Day 1 and absent on Day 2, ascending.

    IDs may be ints or numeric strings and compare by integer value; the
    result is a list of ints. Raises ValueError for a non-numeric ID.
    """
    day1 = {greenhouse_id(i) for i in day1_ids}
    day2 = {greenhouse_id(i) for i in day2_ids}
    return sorted(day1 - day2)[:limit]


def interpret_control(listing_entry, http_status, body):
    """Return {"posting_id", "http_status", "result": "passed"|"failed", "reason"}.

    Passes only for HTTP 200 with the same ID and title as `listing_entry`.
    """
    posting_id = greenhouse_id(listing_entry["id"])
    record = {"posting_id": posting_id, "http_status": http_status}
    if http_status != 200:
        return {**record, "result": "failed", "reason": f"HTTP {http_status}"}
    if not isinstance(body, dict):
        return {**record, "result": "failed", "reason": "response body is not a posting"}
    try:
        same_id = greenhouse_id(body.get("id")) == posting_id
    except ValueError:
        same_id = False
    if not same_id:
        return {**record, "result": "failed", "reason": f"returned ID {body.get('id')!r} differs from the listing"}
    if body.get("title") != listing_entry["title"]:
        return {**record, "result": "failed", "reason": "returned title differs from the listing"}
    return {**record, "result": "passed", "reason": "HTTP 200 with the same ID and title as the listing"}


def _refusal(exc):
    if isinstance(exc, policy.RunTimeExceeded):
        return NOT_RUN_TIME_LIMIT
    return NOT_RUN_BUDGET


def lookup(board, posting_id, control, fetch, date):
    """Run one per-ID lookup and return its record.

    Raises LivenessError without calling `fetch` unless control["result"] is
    "passed". The record has "posting_id", "http_status", "date",
    "control_result", "result" and the section 6 "phrase" for 404 or for 200
    (a posting missing from the listing). Dates are YYYY-MM-DD.
    """
    if not control or control.get("result") != "passed":
        raise LivenessError(f"lookup of {posting_id} refused: this board's positive control has not passed")
    check_date(date)
    posting_id = greenhouse_id(posting_id)
    record = {"posting_id": posting_id, "http_status": None, "date": date, "control_result": "passed"}
    try:
        http_status, _ = fetch(job_url(board, posting_id))
    except (policy.BudgetExceeded, policy.RunTimeExceeded) as exc:
        return {**record, "result": _refusal(exc), "phrase": None}
    record["http_status"] = http_status
    if http_status == 404:
        return {**record, "result": "failed", "phrase": PHRASE_404.format(date=date)}
    if http_status == 200:
        return {**record, "result": "passed", "phrase": PHRASE_200.format(date=date)}
    return {**record, "result": "insufficient", "phrase": None}


def _not_run(posting_ids, date, control_result, result):
    return [{"posting_id": i, "http_status": None, "date": date, "control_result": control_result,
             "result": result, "phrase": None} for i in posting_ids]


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
    check_date(date)
    control_id = choose_control([entry["id"] for entry in day2_listing])
    entry = next(e for e in day2_listing if greenhouse_id(e["id"]) == control_id)
    lookup_ids = choose_lookups(day1_ids, [e["id"] for e in day2_listing])
    try:
        http_status, body = fetch(job_url(board, control_id))
    except (policy.BudgetExceeded, policy.RunTimeExceeded) as exc:
        control = {"posting_id": control_id, "http_status": None, "result": _refusal(exc),
                   "reason": "control request refused", "date": date}
        return {"board": board, "control": control,
                "lookups": _not_run(lookup_ids, date, control["result"], NOT_RUN_CONTROL_NOT_RUN)}
    control = {**interpret_control(entry, http_status, body), "date": date}
    if control["result"] != "passed":
        return {"board": board, "control": control,
                "lookups": _not_run(lookup_ids, date, control["result"], NOT_RUN_CONTROL_FAILED)}
    return {"board": board, "control": control,
            "lookups": [lookup(board, i, control, fetch, date) for i in lookup_ids]}
