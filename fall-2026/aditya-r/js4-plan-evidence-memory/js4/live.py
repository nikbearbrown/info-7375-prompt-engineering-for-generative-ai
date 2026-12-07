"""Live acquisition under the approved boundary and budgets (PLAN R2, R3, R5; §6, §7).

Every response body is saved create-only with a sidecar recording url, status, observed time and body sha256,
before anything reads it. Budgets are charged before dispatch. The only retry is one per board after a timeout,
connection reset or 5xx, after the budgeted wait (a changed condition, PLAN §7).
"""
import gzip
import hashlib
import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path

from inherited import net
from inherited.providers import PROVIDERS
from js4 import netpolicy

ROOT = Path(__file__).resolve().parent.parent


class BudgetExhausted(Exception):
    pass


class Budget:
    def __init__(self, limits):
        self.limits, self.used = dict(limits), {}

    def take(self, name):
        if self.used.get(name, 0) >= self.limits[name]:
            raise BudgetExhausted(f"budget {name} = {self.limits[name]} is spent")
        self.used[name] = self.used.get(name, 0) + 1

    def report(self):
        return {k: {"used": self.used.get(k, 0), "limit": v} for k, v in self.limits.items() if isinstance(v, (int, float))}


def load_config(root=ROOT):
    budgets = json.loads((Path(root) / "config" / "budgets.json").read_text())
    boards = json.loads((Path(root) / "config" / "boards.json").read_text())["watchers"]
    raw = (Path(root) / "config" / "budgets.json").read_bytes()
    return budgets, boards, hashlib.sha256(raw).hexdigest()


def allowed_boards(boards_cfg):
    return {(b["provider"], b["board"]) for w in boards_cfg.values() for b in w}


def _utc():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _save(root, rel, body, meta):
    """Create-only: an existing file is never overwritten."""
    path = Path(root) / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    for p, data in ((path, gzip.compress(body, mtime=0)),
                    (Path(root) / (rel + ".meta.json"), (json.dumps(meta, indent=1, sort_keys=True) + "\n").encode())):
        fd = os.open(p, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644)
        with os.fdopen(fd, "wb") as f:
            f.write(data)


def _get(url, budget, budget_name, deadline, budgets, trace, transport):
    """One GET with at most one retry for a transient failure. Returns (status, body, attempts)."""
    attempts = []
    for attempt in (1, 2):
        left = deadline - time.monotonic()
        if left <= 0:
            raise BudgetExhausted("run_wall_clock_s")
        budget.take(budget_name)  # charged immediately before dispatch
        if budget_name == "board_attempts_per_run":
            budget.take("_board_attempts_this_board")
        t = min(budgets["attempt_deadline_s"], left)
        trace("http_attempt", url=url, attempt=attempt, timeout_s=round(t, 2))
        try:
            status, headers, body = transport(url, t, time.monotonic() + t)
        except net.TransportError as e:
            attempts.append({"attempt": attempt, "error": str(e), "kind": e.kind})
            trace("http_result", url=url, attempt=attempt, error=str(e))
            if e.kind in ("timeout", "connection") and attempt == 1:
                time.sleep(budgets["retry_wait_s"])
                continue
            return None, b"", attempts
        attempts.append({"attempt": attempt, "status": status, "bytes": len(body)})
        trace("http_result", url=url, attempt=attempt, status=status, bytes=len(body))
        if 500 <= status < 600 and attempt == 1:
            time.sleep(budgets["retry_wait_s"])
            continue
        if len(body) > budgets["max_body_bytes"]:
            return None, b"", attempts + [{"refused": "body exceeds max_body_bytes"}]
        return status, body, attempts
    return None, b"", attempts


def capture_boards(root, watcher, run_id, trace, *, transport=net.https_get, budget=None, deadline=None):
    """R3: fetch this watcher's boards. Returns the relative paths of the saved captures (one per board that
    produced a response). A board with no response is reported, never saved as an empty capture."""
    budgets, boards_cfg, _ = load_config(root)
    allowed = allowed_boards(boards_cfg)
    budget = budget or Budget(budgets)
    deadline = deadline or time.monotonic() + budgets["run_wall_clock_s"]
    rels, failures = [], []
    for b in boards_cfg[watcher]:
        budget.take("boards_per_run")
        budget.limits["_board_attempts_this_board"] = budgets["board_attempts_per_board"]
        budget.used["_board_attempts_this_board"] = 0
        url = PROVIDERS[b["provider"]].url(b["board"])
        netpolicy.check_request("GET", url, allowed)
        status, body, attempts = _get(url, budget, "board_attempts_per_run", deadline, budgets, trace, transport)
        if status is None:
            failures.append({"board": f"{b['provider']}:{b['board']}", "attempts": attempts})
            continue
        observed = _utc()
        rel = f"raw/live/{run_id}_{watcher}_{b['provider']}_{b['board']}.json.gz"
        _save(root, rel, body, {"file": rel, "provider": b["provider"], "board": b["board"], "observed_utc": observed,
                                "status": status, "body_sha256": hashlib.sha256(body).hexdigest(), "url": url,
                                "origin": f"LIVE by JS4 run {run_id} (watcher {watcher})", "attempts": attempts})
        rels.append(rel)
    return rels, failures, budget


def per_job(root, requests, run_id, trace, *, purpose, transport=net.https_get, budget=None, budget_name):
    """R2/R5: GET each (board, id, posting_key), save body + sidecar, return endpoint observations."""
    budgets, boards_cfg, _ = load_config(root)
    allowed = allowed_boards(boards_cfg)
    budget = budget or Budget(budgets)
    deadline = time.monotonic() + budgets["run_wall_clock_s"]
    out = []
    for i, (board, jid, key) in enumerate(requests):
        if i:
            time.sleep(budgets["per_job_spacing_s"])
        url = f"https://boards-api.greenhouse.io/v1/boards/{board}/jobs/{jid}"
        netpolicy.check_request("GET", url, allowed)
        try:
            budget.take(budget_name)
        except BudgetExhausted:
            trace("budget_exhausted", budget=budget_name, not_checked=len(requests) - i)
            break
        t = min(budgets["attempt_deadline_s"], max(0.1, deadline - time.monotonic()))
        trace("http_attempt", url=url, purpose=purpose)
        try:
            status, _, body = transport(url, t, time.monotonic() + t)
        except net.TransportError as e:
            trace("http_result", url=url, error=str(e))
            continue
        observed = _utc()
        rel = f"raw/live/per_job/{run_id}_{purpose}_{board}_{jid}.json.gz"
        sha = hashlib.sha256(body).hexdigest()
        _save(root, rel, body, {"file": rel, "provider": "greenhouse", "board": board, "posting": key, "url": url,
                                "observed_utc": observed, "status": status, "body_sha256": sha,
                                "origin": f"LIVE by JS4 run {run_id} ({purpose})"})
        trace("http_result", url=url, status=status, body_sha256=sha)
        out.append({"posting": key, "url": url, "status": status, "observed_utc": observed, "body_sha256": sha,
                    "file": rel, "origin": f"LIVE by JS4 run {run_id} ({purpose})"})
    return out, budget
