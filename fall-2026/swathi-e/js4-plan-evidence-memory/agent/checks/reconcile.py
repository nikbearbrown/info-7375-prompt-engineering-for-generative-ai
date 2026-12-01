"""K4 reconciliation recomputed from raw response bytes (EVIDENCE-MATRIX.md C2, C7)."""

import json

_PROVIDERS = ("greenhouse", "ashby")
_DIFF_KEYS = ("both", "new", "first_only")


def _jobs(raw_bytes, provider):
    """The "jobs" list of a raw listing response; ValueError if the bytes are not one."""
    if provider not in _PROVIDERS:
        raise ValueError(f"unknown provider: {provider!r}")
    data = json.loads(raw_bytes)  # JSONDecodeError and UnicodeDecodeError are ValueErrors
    if not isinstance(data, dict) or not isinstance(data.get("jobs"), list):
        raise ValueError(f"{provider}: expected an object with a 'jobs' list")
    return data["jobs"]


def _id(job, index):
    job_id = job.get("id") if isinstance(job, dict) else None
    if isinstance(job_id, bool) or not isinstance(job_id, (int, str)) or str(job_id) == "":
        raise ValueError(f"jobs[{index}] has no id")
    return str(job_id)


def extract_ids(raw_bytes, provider):
    """Return the set of posting IDs (as strings) in a raw listing response."""
    return {_id(job, i) for i, job in enumerate(_jobs(raw_bytes, provider))}


def count_postings(raw_bytes, provider):
    """Return the number of postings in a raw listing response."""
    jobs = _jobs(raw_bytes, provider)
    for i, job in enumerate(jobs):
        _id(job, i)
    return len(jobs)


def reconcile_counts(raw_by_board, provider_by_board, summary_counts):
    """Compare summary counts with counts recomputed from raw bytes.

    Returns {"check": "K4", "claim": "C7", "result": "passed"|"failed",
    "mismatches": [{"board", "summary", "recomputed"}]}. Never raises on a
    mismatch: it is a claim-check failure, not an integrity failure.
    """
    mismatches = []
    for board in sorted(set(raw_by_board) | set(summary_counts)):
        recomputed = (count_postings(raw_by_board[board], provider_by_board[board])
                      if board in raw_by_board else None)
        summary = summary_counts.get(board)
        if summary != recomputed:
            mismatches.append({"board": board, "summary": summary, "recomputed": recomputed})
    return {"check": "K4", "claim": "C7", "result": "failed" if mismatches else "passed", "mismatches": mismatches}


def set_diff(day1_raw, day2_raw, provider, day1_status, day2_status):
    """Return {"compared": True, "both", "new", "first_only"} as ID sets.

    If either status is not complete, return {"compared": False, "reason"}.
    """
    if day1_status != "complete" or day2_status != "complete":
        return {"compared": False,
                "reason": f"not complete on both dates (first date: {day1_status}; second date: {day2_status})"}
    day1, day2 = extract_ids(day1_raw, provider), extract_ids(day2_raw, provider)
    return {"compared": True, "both": day1 & day2, "new": day2 - day1, "first_only": day1 - day2}


def compare_diff(memory_diff, recomputed):
    """Return {"check": "K4", "claim": "C2", "result": "passed"|"failed", "differences"}."""
    if not recomputed.get("compared"):
        return {"check": "K4", "claim": "C2", "result": "insufficient",
                "differences": {"reason": recomputed.get("reason")}}
    differences = {}
    for key in _DIFF_KEYS:
        memory = {str(i) for i in memory_diff.get(key, ())}
        raw = {str(i) for i in recomputed[key]}
        if memory != raw:
            differences[key] = {"memory_only": sorted(memory - raw), "raw_only": sorted(raw - memory)}
    return {"check": "K4", "claim": "C2", "result": "failed" if differences else "passed",
            "differences": differences}
