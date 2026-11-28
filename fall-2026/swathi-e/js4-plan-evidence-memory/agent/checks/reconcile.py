"""K4 reconciliation recomputed from raw response bytes (EVIDENCE-MATRIX.md C2, C7)."""


def extract_ids(raw_bytes, provider):
    """Return the set of posting IDs (as strings) in a raw listing response."""
    raise NotImplementedError


def count_postings(raw_bytes, provider):
    """Return the number of postings in a raw listing response."""
    raise NotImplementedError


def reconcile_counts(raw_by_board, provider_by_board, summary_counts):
    """Compare summary counts with counts recomputed from raw bytes.

    Returns {"check": "K4", "claim": "C7", "result": "passed"|"failed",
    "mismatches": [{"board", "summary", "recomputed"}]}. Never raises on a
    mismatch: it is a claim-check failure, not an integrity failure.
    """
    raise NotImplementedError


def set_diff(day1_raw, day2_raw, provider, day1_status, day2_status):
    """Return {"compared": True, "both", "new", "first_only"} as ID sets.

    If either status is not complete, return {"compared": False, "reason"}.
    """
    raise NotImplementedError


def compare_diff(memory_diff, recomputed):
    """Return {"check": "K4", "claim": "C2", "result": "passed"|"failed", "differences"}."""
    raise NotImplementedError
