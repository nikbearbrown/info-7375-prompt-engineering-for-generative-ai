"""The live re-check at apply (CONTRACT-FINAL.md item 1, Nishant U, 2026-12-17).

Before an approval takes effect, every posting in the approved batch is checked again: Greenhouse by a
per-job GET, Ashby by re-fetching the board's list once. If any posting is gone, changed, or could not be
verified, apply refuses: "The approved batch is no longer valid. Require a fresh review and approval."

- gone: Greenhouse 404 or 410; Ashby: absent from a list that returned 200 with a jobs list.
- changed: the live title or location differs from the approved entry, or the live text differs from the
  text in the run's saved raw body (when that body is saved; otherwise "text not compared" is recorded).
- unverified: anything else (3xx, 403, 429, a 5xx or timeout after the one allowed retry, a request the
  budget or the permission policy refuses, an unreadable body).

Permissions: agent4.policy (default purpose). Budgets: config/budgets.json via agent4.budget (refused unless
equal to PLAN.md). Per-job GETs count as W-GH "check", the Ashby list as W-ASHBY "list". Writes nothing.
"""
import json
from pathlib import Path

from agent3.filter import make_posting
from agent4 import budget as budget_mod
from agent4.policy import Policy, PolicyRefused

MESSAGE = "The approved batch is no longer valid. Require a fresh review and approval."
GH_JOB = "https://boards-api.greenhouse.io/v1/boards/{}/jobs/{}"
ASHBY_LIST = "https://api.ashbyhq.com/posting-api/job-board/{}"
REASONS = {"gone": "recheck_gone", "changed": "recheck_changed", "unverified": "recheck_unverified"}


def saved_postings(run_dir):
    """{key: posting} from the run's saved 200 raw list bodies (agent3.filter.make_posting form)."""
    out = {}
    for meta_path in sorted(Path(run_dir).glob("W-*/raw/*.meta.json")):
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        body = meta_path.with_name(meta_path.name[:-len(".meta.json")] + ".body")
        if meta.get("http_status") != 200 or not body.exists():
            continue
        system, board = meta_path.name.split("-", 1)[1][:-len(".meta.json")].split("-", 1)
        try:
            jobs = json.loads(body.read_bytes()).get("jobs") or []
        except (ValueError, AttributeError):
            continue
        for job in jobs:
            out[f"{system}:{board}:{job.get('id')}"] = make_posting(system, board, job)
    return out


def _get(get, url, worker, kind, budget):
    """(status or None, body or None, attempts, error). One retry for a 5xx or timeout, if the budget allows."""
    budget.request(worker, kind)
    attempts = 0
    while True:
        attempts += 1
        try:
            status, body = get(url, budget.timeout_for())
            error = None
        except TimeoutError as exc:
            status, body, error = None, None, f"timeout: {exc}"
        except ConnectionError as exc:
            return None, None, attempts, f"connection: {exc}"
        retryable = (status is None and error) or (status is not None and status >= 500)
        if not retryable:
            return status, body, attempts, error
        try:
            budget.request(worker, "retry")
        except budget_mod.BudgetRefused:
            return status, body, attempts, error or f"HTTP {status}"


def _norm(value):
    """Whitespace-only differences are not changes: memory keeps the board's raw title (a trailing space,
    say) while make_posting strips it (fix 2026-12-18). Case and every other character still count."""
    return " ".join(value.split()) or None if isinstance(value, str) else value


def _compare(entry, live, saved):
    changed = []
    if _norm(live.get("title")) != _norm(entry.get("title")):
        changed.append("title")
    if entry.get("location") is not None and _norm(live.get("location")) != _norm(entry.get("location")):
        changed.append("location")
    if saved is None:
        return changed, "text not compared (no saved raw body for this posting)"
    if live.get("text") != saved.get("text"):
        changed.append("text")
    return changed, None


def recheck(root, batch, run_dir, get, clock):
    root = Path(root)
    results = []
    try:
        config = budget_mod.load(root / "config" / "budgets.json", root / "PLAN.md")
    except (OSError, ValueError) as exc:
        for e in batch["entries"]:
            results.append({"key": e["key"], "result": "unverified", "detail": f"budget config: {exc}", "attempts": 0})
        return _summary(results, None)
    budget = budget_mod.Budget(config, clock)
    policy = Policy(root, "apply-recheck")
    saved = saved_postings(run_dir)
    lists = {}                                                  # Ashby board -> (status, jobs or None, attempts, error)
    for e in batch["entries"]:
        system, board, jid = e["key"].split(":", 2)
        r = {"key": e["key"], "result": None, "attempts": 0}
        try:
            if system == "greenhouse":
                url = GH_JOB.format(board, jid)
                policy.authorize_fetch(url)
                status, body, attempts, error = _get(get, url, "W-GH", "check", budget)
                r.update(url=url, http_status=status, attempts=attempts)
                job = None
                if status in (404, 410):
                    r.update(result="gone")
                elif status == 200:
                    try:
                        job = json.loads(body)
                    except (ValueError, TypeError):
                        r.update(result="unverified", detail="the 200 body is not JSON")
                else:
                    r.update(result="unverified", detail=error or f"HTTP {status}")
            else:
                url = ASHBY_LIST.format(board)
                policy.authorize_fetch(url)
                if board not in lists:
                    status, body, attempts, error = _get(get, url, "W-ASHBY", "list", budget)
                    jobs = None
                    if status == 200:
                        try:
                            jobs = json.loads(body).get("jobs")
                        except (ValueError, TypeError, AttributeError):
                            jobs = None
                    lists[board] = (status, jobs if isinstance(jobs, list) else None, attempts, error)
                    r["attempts"] = attempts
                status, jobs, _, error = lists[board]
                r.update(url=url, http_status=status)
                job = None
                if jobs is None:
                    r.update(result="unverified", detail=error or f"HTTP {status}, no jobs list")
                else:
                    job = next((j for j in jobs if str(j.get("id")) == jid), None)
                    if job is None:
                        r.update(result="gone", detail="not in the board's published list")
            if job is not None:
                changed, note = _compare(e, make_posting(system, board, job), saved.get(e["key"]))
                r.update(result="changed" if changed else "same", changed=changed)
                if note:
                    r["note"] = note
        except budget_mod.BudgetRefused as exc:
            r.update(result="unverified", detail=f"budget: {exc}")
        except PolicyRefused as exc:
            r.update(result="unverified", detail=f"policy: {exc}")
        results.append(r)
    return _summary(results, budget.summary())


def _summary(results, budget):
    reasons = []
    for kind in ("gone", "changed", "unverified"):
        if any(r["result"] == kind for r in results) and REASONS[kind] not in reasons:
            reasons.append(REASONS[kind])
    return {"ok": not reasons, "reasons": reasons, "message": None if not reasons else MESSAGE,
            "entries": results, "budget": budget}
