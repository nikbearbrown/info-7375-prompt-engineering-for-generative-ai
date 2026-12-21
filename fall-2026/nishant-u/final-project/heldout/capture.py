"""Capture raw board lists for the held-out sample (heldout/RULES.md "Captures"). Lists only: no per-job
request, no filter, no evaluation, no write to memory/ or notes/.

    python -m heldout.capture --capture C1 --run-id 2026-12-17-heldout-c1 --live
    python -m heldout.capture --capture C2 --run-id 2026-12-17-heldout-c2 --live

Without --live it sends nothing. Permissions come from agent4.policy (C2 uses purpose "heldout-transfer").
Budgets come from config/budgets.json, which agent4.budget refuses unless it equals PLAN.md. Every
URL is authorized before the first request. One retry, only for a 5xx or a timeout, where the worker's
budget allows. Email addresses are replaced by "[email removed]" before a body is saved (REDACTION.md),
and the meta records both hashes.
"""
import argparse
import hashlib
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from agent4 import budget as budget_mod
from agent4.http import live_get
from agent4.notes import EMAIL, EMAIL_REMOVED
from agent4.policy import Policy

ROOT = Path(__file__).resolve().parent.parent
URLS = {"greenhouse": "https://boards-api.greenhouse.io/v1/boards/{}/jobs?content=true",
        "ashby": "https://api.ashbyhq.com/posting-api/job-board/{}"}
WORKERS = {"greenhouse": "W-GH", "ashby": "W-ASHBY"}


class CaptureRefused(Exception):
    pass


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _redact_strings(value):
    """(value with every address in every string replaced, count)."""
    if isinstance(value, str):
        return EMAIL.subn(EMAIL_REMOVED, value)
    if isinstance(value, list):
        out, n = [], 0
        for item in value:
            item, k = _redact_strings(item)
            out.append(item)
            n += k
        return out, n
    if isinstance(value, dict):
        out, n = {}, 0
        for key, item in value.items():
            item, k = _redact_strings(item)
            out[key] = item
            n += k
        return out, n
    return value, 0


def redact(body):
    """(saved bytes, addresses removed). Replaces addresses in the text; if the parsed JSON still holds
    one (e.g. behind a \\u0040 escape), re-serializes the redacted structure."""
    text = body.decode("utf-8", errors="surrogateescape")
    text, removed = EMAIL.subn(EMAIL_REMOVED, text)
    try:
        parsed = json.loads(text)
    except ValueError:
        return text.encode("utf-8", errors="surrogateescape"), removed
    cleaned, more = _redact_strings(parsed)
    if more:
        return json.dumps(cleaned, ensure_ascii=False).encode("utf-8"), removed + more
    return text.encode("utf-8", errors="surrogateescape"), removed


def jobs_of(body):
    """The jobs list, or None if the body is not JSON with a jobs list."""
    try:
        data = json.loads(body)
    except ValueError:
        return None
    jobs = data.get("jobs") if isinstance(data, dict) else None
    return jobs if isinstance(jobs, list) else None


def _attempt(get, url, budget, now):
    try:
        status, body = get(url, budget.timeout_for())
        return {"status": status, "at": now()}, body
    except TimeoutError as exc:
        return {"status": None, "error": f"timeout: {exc}", "at": now()}, None
    except ConnectionError as exc:
        return {"status": None, "error": f"connection: {exc}", "at": now()}, None


def _retryable(attempt):
    status = attempt["status"]
    return (status is None and attempt.get("error", "").startswith("timeout")) or (status is not None and status >= 500)


def capture(root, name, run_id, get=live_get, clock=time.monotonic, now=_now):
    root = Path(root)
    rules_bytes = (root / "heldout" / "rules.json").read_bytes()
    rules = json.loads(rules_bytes)
    if name not in rules["captures"]:
        raise CaptureRefused(f"refused: unknown capture {name!r}; rules.json has {sorted(rules['captures'])}")
    spec = rules["captures"][name]
    boards = [tuple(b) for b in spec["boards"]]
    config = budget_mod.load(root / "config" / "budgets.json", root / "PLAN.md")
    if len(boards) > config["boards"]:
        raise CaptureRefused(f"refused: {len(boards)} boards in {name}; the budget allows {config['boards']}")
    run = root / "runs" / run_id
    if run.exists():
        raise CaptureRefused(f"refused: {run} already exists; one capture per run folder")
    policy = Policy(root, run_id, purpose=spec["purpose"])
    urls = [URLS[system].format(board) for system, board in boards]
    for url in urls:                                   # every URL is authorized before the first request
        policy.authorize_fetch(url)

    state = {p: sha256((root / p).read_bytes()) for p in ("memory/memory.json", "notes/notes.jsonl")}
    budget = budget_mod.Budget(config, clock)
    started = now()
    results = []
    for n, ((system, board), url) in enumerate(zip(boards, urls), 1):
        worker = WORKERS[system]
        entry = {"system": system, "board": board, "url": url, "worker": worker, "attempts": []}
        body = None
        try:
            budget.request(worker, "list")
            attempt, body = _attempt(get, url, budget, now)
            entry["attempts"].append(attempt)
            while _retryable(attempt):
                try:
                    budget.request(worker, "retry")
                except budget_mod.BudgetRefused as exc:
                    entry["retry_refused"] = str(exc)
                    break
                attempt, body = _attempt(get, url, budget, now)
                entry["attempts"].append(attempt)
        except budget_mod.BudgetRefused as exc:
            entry["refused"] = str(exc)
        last = entry["attempts"][-1] if entry["attempts"] else {"status": None}
        entry["status"] = last["status"]
        entry["parsed"] = False
        if body is not None:
            saved, removed = redact(body)
            jobs = jobs_of(saved) if last["status"] == 200 else None
            entry.update(parsed=jobs is not None, jobs=len(jobs) if jobs is not None else None)
            stem = f"raw/{n:02d}-{system}-{board}"
            policy.authorize_write(f"runs/{run_id}/{stem}.body").parent.mkdir(parents=True, exist_ok=True)
            policy.authorize_write(f"runs/{run_id}/{stem}.body").write_bytes(saved)
            meta = {"capture": name, "url": url, "status": last["status"], "fetched_at": last.get("at"),
                    "attempts": entry["attempts"], "fetched_sha256": sha256(body), "sha256": sha256(saved),
                    "bytes": len(saved), "emails_removed": removed, "parsed": entry["parsed"], "jobs": entry["jobs"]}
            policy.authorize_write(f"runs/{run_id}/{stem}.meta.json").write_text(
                json.dumps(meta, indent=1) + "\n", encoding="utf-8")
            entry.update(body=f"{stem}.body", emails_removed=removed, sha256=meta["sha256"])
        results.append(entry)

    after = {p: sha256((root / p).read_bytes()) for p in state}
    if after != state:
        raise CaptureRefused(f"memory or notes changed during the capture: {state} -> {after}")
    result = {"capture": name, "run_id": run_id, "purpose": spec["purpose"], "started_at": started,
              "finished_at": now(), "rules_sha256": sha256(rules_bytes),
              "budgets_sha256": sha256((root / "config" / "budgets.json").read_bytes()),
              "budget": budget.summary(), "boards": results, "state_unchanged": state}
    out = policy.authorize_write(f"runs/{run_id}/capture.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
    return result


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--root", default=str(ROOT))
    p.add_argument("--capture", required=True)
    p.add_argument("--run-id", required=True)
    p.add_argument("--live", action="store_true", help="send the GET requests (otherwise nothing is sent)")
    args = p.parse_args(argv)
    if not args.live:
        raise SystemExit("refused: a capture sends live GET requests; pass --live to send them")
    result = capture(args.root, args.capture, args.run_id)
    for b in result["boards"]:
        print(f"{b['system']}:{b['board']}: status {b['status']}, parsed {b['parsed']}, jobs {b.get('jobs')}, "
              f"attempts {len(b['attempts'])}, emails removed {b.get('emails_removed', 0)}")
    print(f"requests used {result['budget']['requests_used']}; memory and notes unchanged")


if __name__ == "__main__":
    sys.exit(main())
