"""The loop: observe (next inbox item) -> decide (Claude extracts; the coverage check and the policy checker judge)
-> act (outbox or queue) -> record (log first) -> stop (Mayank's D5.6 and D8 rules, never "the model said done").

Claude only extracts (D5.5 rule 3). `extract` is any callable draft -> model text; offline tests pass a fake,
live runs pass extract_claude.Extractor. Each answer is one unit (decide, log, move); stop rules are checked only
between answers (D8.3).
"""
from __future__ import annotations

import hashlib
import json
import time
from datetime import datetime

from source_check import checker, coverage
from source_check.store import Store, canon, sha256, utc

CLAIM_FIELDS = checker.CLAIM_FIELDS | {"source_quote", "negated"}

DEFAULTS = {                       # D8 and D5.6; overridden by config/run.json, read once per run
    "max_answers": 50,             # D8.1
    "max_claude_calls": 100,       # D8.1
    "max_usd": None,               # D8.1: set after measuring cost per call on dev runs (pending)
    "max_minutes": 15,             # D8.1
    "streak_first_n": 6,           # D8.2 'If the first 6 answers in a row all HOLD, stop'
    "rate_from": 10,               # D8.2 'From 10 answers on'
    "rate_window": 20,             # D8.2 '... then the last 20'
    "rate_max_fraction": 0.5,      # D8.2 'Stop if more than half are HOLDs'
    "failures_in_a_row": 3,        # D5.6
    "queue_limit": 25,             # D5.6
    "unknown_cause_budget": 10,    # D8.4
}
FREEZE_RULES = ("policy file unreadable", "policy file changed during the run", "log write failed")   # D8.3


def load_config(store: Store, override=None):
    cfg = dict(DEFAULTS)
    p = store.root / "config/run.json"
    if p.exists():
        cfg.update({k: v for k, v in json.loads(p.read_text()).items() if not k.startswith("_")})
    if override:
        cfg.update(override)
    return cfg


def parse_extraction(text):
    """The extraction contract: {"claims": [ {topic, relation, amount, unit, anchor, source_quote, negated}, ... ]}
    and nothing else. Returns (claims, None) or (None, why)."""
    try:
        obj = json.loads(text)
    except (TypeError, ValueError) as e:
        return None, f"not JSON ({e.__class__.__name__})"
    if not isinstance(obj, dict) or set(obj) != {"claims"} or not isinstance(obj["claims"], list):
        return None, f"top level must be exactly {{'claims': [...]}}, got keys {sorted(obj) if isinstance(obj, dict) else type(obj).__name__}"
    for i, c in enumerate(obj["claims"]):
        if not isinstance(c, dict) or set(c) != CLAIM_FIELDS:
            return None, f"claim {i} fields {sorted(c) if isinstance(c, dict) else c!r} != {sorted(CLAIM_FIELDS)}"
        if c["relation"] not in checker.RELATIONS or not isinstance(c["amount"], int) or isinstance(c["amount"], bool):
            return None, f"claim {i} relation/amount invalid"
        if not isinstance(c["negated"], bool):
            return None, f"claim {i} negated must be true or false"
        if not all(isinstance(c[k], str) and c[k].strip() for k in ("topic", "unit", "anchor", "source_quote")):
            return None, f"claim {i} has an empty text field"
    return obj["claims"], None


def extract_with_retry(extract, draft):
    """Returns (claims, reason, system_failure, calls, cost_usd). Broken output: retry once (D5.6).
    Timeout or error: no retry, HOLD, system failure (D5.6)."""
    why, cost = None, 0.0
    for attempt in (1, 2):
        try:
            text = extract(draft)
        except Exception as e:                       # timeout, non-zero exit, anything: never a PASS
            return None, f"extraction failed: {e.__class__.__name__}: {e}", True, attempt, cost + _cost(extract)
        cost += _cost(extract)
        claims, why = parse_extraction(text)
        if claims is not None:
            return claims, None, False, attempt, cost
    return None, f"extraction invalid after one retry: {why}", True, 2, cost


def _cost(extract):
    return float(getattr(extract, "last_cost_usd", 0.0) or 0.0)


def process(store: Store, item: dict, extract, now: datetime, _stats=None):
    tid, draft = item["ticket_id"], item["draft"]
    today = now.date().isoformat()
    claims, why, system_failure, calls, cost = extract_with_retry(extract, draft)
    if _stats is not None:
        _stats["calls"] += calls
        _stats["usd"] += cost
    policy_version, lines = None, []
    if claims is None:
        verdict, reasons = checker.HOLD, [why]
    else:
        cov = coverage.check(draft, claims)                       # the independent check (D8.5)
        reasons = list(cov.problems)
        negated = [c["source_quote"] for c in claims if c["negated"]]
        reasons += [f"negated promise, which the policy records can't confirm: {q!r}" for q in negated]   # EXTENSION
        bare = [{k: c[k] for k in checker.CLAIM_FIELDS} for c in claims if c["source_quote"] in draft]
        d = checker.check_answer(bare, store.policies(), store.tickets().get(tid), today)
        reasons += d.reasons
        policy_version, lines = d.policy_version, d.policy_lines
        verdict = checker.PASS if d.verdict == checker.PASS and not reasons else checker.HOLD
    record = {"event": "check", "ticket_id": tid, "draft_sha256": sha256(draft), "verdict": verdict,
              "reasons": reasons, "policy_version": policy_version, "system_failure": system_failure,
              "extraction_calls": calls, "cost_usd": round(cost, 6), "claims": claims, "at": utc(now)}
    store.log(record)                                            # log before the action (D5.5 rule 4)
    if verdict == checker.PASS:
        store.log({"event": "send", "kind": "checker_pass", "ticket_id": tid, "draft_sha256": sha256(draft), "at": utc(now)})
        store.send(tid, draft, {"kind": "checker_pass"}, now)
    else:
        store.write_queue_entry({"ticket_id": tid, "status": "held", "draft": draft, "draft_sha256": sha256(draft),
                                 "claims": claims or [], "hold_reasons": reasons, "policy_lines": lines,
                                 "held_at": utc(now), "last_note": ""})
    return {"ticket_id": tid, "verdict": verdict, "reasons": reasons, "system_failure": system_failure}


def _policy_hash(store):
    return hashlib.sha256((store.root / "data/policies.json").read_bytes()).hexdigest()


def _stop(store, rule, processed, now, stats):
    freeze = rule in FREEZE_RULES
    store.set_stopped(rule, now, freeze=freeze)
    try:
        store.log({"event": "stop", "rule": rule, "freeze": freeze, "processed": processed,
                   "claude_calls": stats["calls"], "usd": round(stats["usd"], 6), "at": utc(now)})
    except OSError:
        pass                                  # the stop marker is already written; the log is what failed


def run(store: Store, extract, now: datetime, budget=None, config=None, clock=time.monotonic):
    """Process the inbox until a stop condition. Never stops because the model said it was done."""
    stopped = store.stopped()
    if stopped:
        store.log({"event": "run_refused", "why": f"stopped by '{stopped['rule']}', waiting for a person to restart",
                   "at": utc(now)})
        return {"processed": 0, "stopped_by": f"stopped: {stopped['rule']}", "results": []}
    cfg = load_config(store, config)
    limit = store.restart_limit()
    if budget is not None:
        cfg["max_answers"] = budget
    if limit is not None:
        cfg["max_answers"] = min(cfg["max_answers"], limit)
    stats = {"calls": 0, "usd": 0.0}
    try:
        store.log({"event": "run_start", "config": cfg, "config_sha256": sha256(canon(cfg)),
                   "restart_limit": limit, "at": utc(now)})                   # D8.2 'logged before each run'
    except OSError:
        _stop(store, "log write failed", 0, now, stats)
        return {"processed": 0, "stopped_by": "log write failed", "results": []}
    if limit is not None:
        store.clear_restart_limit()                                          # the smaller budget is for one run
    start = clock()
    try:
        store.policies()
        policy_sha = _policy_hash(store)
    except (OSError, ValueError):
        _stop(store, "policy file unreadable", 0, now, stats)
        return {"processed": 0, "stopped_by": "policy file unreadable", "results": []}

    processed, in_a_row, verdicts, results, stop = 0, 0, [], [], None
    if store.open_queue_count() >= cfg["queue_limit"]:
        stop = "25 or more items open in the queue"
    while stop is None:
        # --- caps, checked between answers (D8.1) ---
        if processed >= cfg["max_answers"]:
            stop = "budget"; break
        if stats["calls"] + 2 > cfg["max_claude_calls"]:
            stop = "claude call cap"; break
        if cfg["max_usd"] is not None and stats["usd"] >= cfg["max_usd"]:
            stop = "dollar cap"; break
        if clock() - start >= cfg["max_minutes"] * 60:
            stop = "wall clock cap"; break
        try:
            if _policy_hash(store) != policy_sha:
                stop = "policy file changed during the run"; break
            store.policies()
        except (OSError, ValueError):
            stop = "policy file unreadable"; break
        path = store.peek_inbox()
        if path is None:
            stop = "inbox empty"; break
        # --- one answer, one unit ---
        try:
            r = process(store, json.loads(path.read_text()), extract, now, _stats=stats)
        except OSError:
            stop = "log write failed"; break
        store.remove(path)
        processed += 1
        results.append(r)
        verdicts.append(r["verdict"])
        in_a_row = in_a_row + 1 if r["system_failure"] else 0
        # --- stop rules, checked between answers ---
        n = cfg["streak_first_n"]
        window = verdicts[-cfg["rate_window"]:]
        if in_a_row >= cfg["failures_in_a_row"]:
            stop = "3 system failures in a row"
        elif processed == n and all(v == checker.HOLD for v in verdicts[:n]):
            stop = "first 6 answers all HOLD"
        elif processed >= cfg["rate_from"] and window.count(checker.HOLD) > cfg["rate_max_fraction"] * len(window):
            stop = "more than half of the answers so far HOLD"
        elif store.open_queue_count() >= cfg["queue_limit"]:
            stop = "25 or more items open in the queue"
    if stop not in ("budget", "inbox empty"):
        _stop(store, stop, processed, now, stats)
    try:
        store.log({"event": "run_end", "stopped_by": stop, "processed": processed, "claude_calls": stats["calls"],
                   "usd": round(stats["usd"], 6), "at": utc(now)})
    except OSError:
        if not store.stopped():
            _stop(store, "log write failed", processed, now, stats)
    return {"processed": processed, "stopped_by": stop, "results": results, "claude_calls": stats["calls"],
            "usd": stats["usd"]}


NOTE_FIELDS = ("rule_fired", "looked_at", "cause", "changed", "why_safe")      # D8.4


def restart(store: Store, person, note: dict, now: datetime):
    """D8.4: only an allowlisted operator, never a machine id, never automatic; a five-part note is required and
    logged; an 'unknown' cause limits the next run to 10 answers."""
    from source_check.gate import MACHINE_IDS
    if not isinstance(person, str) or not person.strip() or person.strip().lower() in MACHINE_IDS \
            or person not in store.operators():
        raise PermissionError(f"{person!r} may not restart a run (operator allowlist only)")
    stopped = store.stopped()
    if not stopped:
        raise ValueError("the run is not stopped; nothing to restart")
    note = note if isinstance(note, dict) else {}
    missing = [f for f in NOTE_FIELDS if not (isinstance(note.get(f), str) and note[f].strip())]
    if missing:
        raise ValueError(f"restart note is missing: {', '.join(missing)}")
    if note["rule_fired"].strip() != stopped["rule"]:
        raise ValueError(f"rule_fired {note['rule_fired']!r} is not the rule that stopped the run ({stopped['rule']!r})")
    unknown = note["cause"].strip().lower() == "unknown"
    store.log({"event": "restart", "by": person, "note": {f: note[f] for f in NOTE_FIELDS}, "was": stopped,
               "next_run_limit": DEFAULTS["unknown_cause_budget"] if unknown else None, "at": utc(now)})
    if unknown:
        store.set_restart_limit(load_config(store)["unknown_cause_budget"])
    store.clear_stopped()
