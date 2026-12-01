"""P3 parse and diff (PLAN.md v2). Only a 200 with valid JSON and a non-empty jobs list is
"parsed"; an empty or failed board contributes no IDs."""
import json

# Amendment 2026-11-29 (after R0-R4): unconfirmed postings are checked again and can reappear.
DROP_STATUSES = ("gone", "absent_from_list", "unconfirmed")
CANDIDATE_STATUSES = ("live", "unconfirmed")


def key(system, board, job_id):
    return f"{system}:{board}:{job_id}"


def parse_board(system, board, http_status, body):
    out = {"system": system, "board": board, "http_status": http_status, "outcome": "failed",
           "ids": [], "jobs": {}, "count": None, "reason": None}
    if http_status != 200:
        out["reason"] = f"HTTP {http_status}"
        return out
    try:
        data = json.loads(body)
    except (ValueError, TypeError) as exc:
        out["reason"] = f"invalid JSON: {exc}"
        return out
    jobs = data.get("jobs") if isinstance(data, dict) else None
    if not isinstance(jobs, list):
        out["reason"] = "no jobs list"
        return out
    if not jobs:
        out.update(outcome="empty", count=0, reason="200 with an empty jobs list")
        return out
    for job in jobs:
        k = key(system, board, job.get("id"))
        out["jobs"][k] = job
        out["ids"].append(k)
    out.update(outcome="parsed", count=len(out["ids"]))
    return out


def diff(boards, snapshot):
    """new = listed − memory (any status); reappeared = listed ∩ memory[gone|absent_from_list|unconfirmed];
    gone_from_list = memory[live|unconfirmed] − listed (amendment 2026-11-29). Only boards parsed in this run take part."""
    postings = snapshot["postings"]
    new, reappeared, gone = [], [], []
    for b in boards:
        if b["outcome"] != "parsed":
            continue
        prefix = f"{b['system']}:{b['board']}:"
        listed = set(b["ids"])
        mine = {k: r for k, r in postings.items() if k.startswith(prefix)}
        new += sorted(listed - mine.keys())
        reappeared += sorted(k for k in listed & mine.keys() if mine[k]["status"] in DROP_STATUSES)
        gone += sorted(k for k, r in mine.items() if r["status"] in CANDIDATE_STATUSES and k not in listed)
    return {"new": new, "reappeared": reappeared, "gone_from_list": gone}
