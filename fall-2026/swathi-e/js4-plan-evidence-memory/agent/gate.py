"""Per-board completeness gate G1 and run status (PLAN.md sections 4, 6, 8)."""

COMPLETE = "complete"
INCOMPLETE = "incomplete"
SUSPECT = "suspect"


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
    raise NotImplementedError


def availability_may_change(status):
    """True only for a complete board."""
    raise NotImplementedError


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
    raise NotImplementedError


def unresolved_claims(check_results):
    """Return every check result whose "result" is "failed" or "insufficient"."""
    raise NotImplementedError
