"""P4 liveness check (PLAN.md v2 P4 and the P4 -> P7 edge). Greenhouse only, at most 6, least
recently checked first. Every outcome is named; only 404/410 means gone."""
import time

from agent4.budget import BudgetRefused

GH_JOB = "https://boards-api.greenhouse.io/v1/boards/{board}/jobs/{id}"


def outcome(http_status):
    if http_status == 200:
        return "absent_from_list"
    if http_status in (404, 410):
        return "gone"
    if http_status is None or 500 <= http_status <= 599:
        return "retry"
    return "unconfirmed"  # 3xx (not followed), 403, 429, anything else


def candidates(gone_from_list, snapshot, limit=6):
    postings = snapshot["postings"]
    gh = [k for k in gone_from_list if k.startswith("greenhouse:")]
    gh.sort(key=lambda k: (postings.get(k, {}).get("last_checked") is not None,
                           postings.get(k, {}).get("last_checked") or "", k))
    return gh[:limit]


def url_for(job_key):
    _system, board, job_id = job_key.split(":", 2)
    return GH_JOB.format(board=board, id=job_id)


def check_all(candidates, client, budget, run_id, worker="W-GH", policy=None, sleep=time.sleep,
              now=None, trace=None):
    """One per-job GET per candidate; one retry for 5xx/timeout if the budget allows."""
    checks = []
    for job_key in candidates:
        url = url_for(job_key)
        rec = {"key": job_key, "run_id": run_id, "url": url, "worker": worker, "http_status": None,
               "outcome": None, "attempts": 0, "reason": None, "checked_at": None}
        if policy is not None:
            policy.authorize_fetch(url)
        kind = "check"
        while True:
            try:
                budget.request(worker, kind)
            except BudgetRefused as exc:
                rec["outcome"] = "unconfirmed" if rec["attempts"] else "unchecked"
                rec["reason"] = f"budget: {exc}"
                rec["budget_refused"] = True
                break
            rec["attempts"] += 1
            try:
                status, _body = client(url, budget.timeout_for())
                rec["http_status"], rec["reason"] = status, None
            except (TimeoutError, ConnectionError, OSError) as exc:
                status = None
                rec["http_status"], rec["reason"] = None, f"transient: {type(exc).__name__}"
            rec["checked_at"] = now() if now else None
            if trace is not None:
                trace({"event": "request", "worker": worker, "kind": kind, "url": url,
                       "http_status": status, "key": job_key})
            out = outcome(status)
            if out == "retry" and kind == "check":
                kind = "retry"
                sleep(budget.config["retry_wait_seconds"])
                continue
            rec["outcome"] = "unconfirmed" if out == "retry" else out
            break
        checks.append(rec)
    return checks
