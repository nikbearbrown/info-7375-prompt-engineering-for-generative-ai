"""Per-board completeness gate G1 and run status (PLAN.md sections 4, 6, 8)."""

import hashlib

from agent.checks.reconcile import count_postings

COMPLETE = "complete"
INCOMPLETE = "incomplete"
SUSPECT = "suspect"
BOARD_STATUSES = (COMPLETE, INCOMPLETE, SUSPECT)
HASH_MISMATCH = "integrity: hash mismatch"


def _result(status, reason, count, raw_sha256):
    return {"status": status, "reason": reason, "count": count, "raw_sha256": raw_sha256}


def board_status(mode, fetch_meta, raw_bytes, provider, previous_complete_count):
    """Classify one board's fetch as complete, incomplete or suspect.

    mode: "live" or "replay". fetch_meta: {"http_status": int} in live mode,
    {"hash_match": bool} in replay mode; any count it carries is ignored.
    A refused listing has fetch_meta {"not_run": "not run (budget)" | "not run
    (time limit)"} and raw_bytes None: incomplete with that reason, count and
    raw_sha256 None (PLAN.md v2.3 section 8).
    raw_bytes: the raw response body; the posting count is computed from it.
    previous_complete_count: the board's last complete count, or None.

    incomplete: non-200 / hash mismatch, parse failure, or 0 postings.
    A replay hash mismatch has reason "integrity: hash mismatch" and count None:
    the board's data is not used (PLAN.md v2.2 section 8).
    suspect: count below 50% of previous_complete_count.
    Returns {"status", "reason", "count", "raw_sha256"}.
    """
    if fetch_meta.get("not_run"):
        return _result(INCOMPLETE, fetch_meta["not_run"], None, None)
    raw_sha256 = hashlib.sha256(raw_bytes).hexdigest() if raw_bytes is not None else None
    if mode == "live":
        status = fetch_meta.get("http_status")
        if status != 200:
            return _result(INCOMPLETE, f"HTTP {status}", None, raw_sha256)
    elif mode == "replay":
        if fetch_meta.get("hash_match") is not True:
            return _result(INCOMPLETE, HASH_MISMATCH, None, raw_sha256)
    else:
        raise ValueError(f"unknown mode: {mode!r}")
    if raw_bytes is None:
        return _result(INCOMPLETE, "no response body", None, None)
    try:
        count = count_postings(raw_bytes, provider)
    except ValueError as exc:
        return _result(INCOMPLETE, f"parse failure: {exc}", None, raw_sha256)
    if count == 0:
        return _result(INCOMPLETE, "0 postings", 0, raw_sha256)
    if previous_complete_count is not None and 2 * count < previous_complete_count:
        return _result(SUSPECT, f"{count} postings is below 50% of the previous complete count "
                                f"({previous_complete_count})", count, raw_sha256)
    return _result(COMPLETE, None, count, raw_sha256)


def availability_may_change(status):
    """True only for a complete board."""
    return status == COMPLETE


def run_status(board_statuses, check_results=(), integrity_failure=None, error=None):
    """Return {"status", "integrity_failure", "error"} for a run (PLAN.md v2.3 section 8).

    status: "complete" (every board complete; claim-check failures allowed),
    "partial" (any board incomplete or suspect, including a board whose listing
    was refused for budget or time), "refused" (integrity_failure stopped the
    run before any board was processed, i.e. board_statuses is empty) or
    "failed" (error, an unexpected-error description, or an integrity_failure
    such as a write outside approved directories after boards were processed;
    the reason is recorded).
    """
    unknown = [s for s in board_statuses.values() if s not in BOARD_STATUSES]
    if unknown:
        raise ValueError(f"unknown board status: {unknown!r}")
    if error is not None:
        status = "failed"
    elif integrity_failure is not None:
        status = "failed" if board_statuses else "refused"
    elif not board_statuses:
        raise ValueError("no board was processed and no integrity failure or error was given")
    elif all(s == COMPLETE for s in board_statuses.values()):
        status = "complete"
    else:
        status = "partial"
    return {"status": status, "integrity_failure": integrity_failure, "error": error}


def unresolved_claims(check_results):
    """Return every check result whose "result" is "failed" or "insufficient"."""
    return [r for r in check_results if r.get("result") in ("failed", "insufficient")]
