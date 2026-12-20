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
from source_check.store import Store, canon, parse_utc, sha256, utc, valid_ticket_id

CLAIM_FIELDS = checker.CLAIM_FIELDS | {"source_quote", "negated"}

DEFAULTS = {                       # D8 and D5.6; overridden by config/run.json, read once per run
    "max_answers": 50,             # D8.1
    "max_claude_calls": 100,       # D8.1
    "max_usd": 10,                 # D8.1; Mayank D14 #12: '$10 per run from the measured cost of about $0.18 a call'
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
# D14 #12: 'Hitting a cap is a normal end, not a fault, so it shouldn't need an operator restart': no STOPPED marker.
NORMAL_ENDS = ("budget", "claude call cap", "dollar cap", "wall clock cap", "inbox empty")
WHOLE_NUMBERS = ("max_answers", "max_claude_calls", "streak_first_n", "rate_from", "rate_window", "failures_in_a_row",
                 "queue_limit", "unknown_cause_budget")


def load_config(store: Store, override=None):
    cfg = dict(DEFAULTS)
    p = store.root / "config/run.json"
    if p.exists():
        cfg.update({k: v for k, v in json.loads(p.read_text()).items() if not k.startswith("_")})
    if override:
        cfg.update(override)
    return cfg


def validate_config(cfg):
    """D14 #12/#13 MECHANISM: a run refuses to start on a config it can't trust (an unset cap is no cap at all)."""
    probs = []
    for k in WHOLE_NUMBERS:
        v = cfg.get(k)
        if not isinstance(v, int) or isinstance(v, bool) or v < 1:
            probs.append(f"{k} must be a whole number of at least 1, got {v!r}")
    for k in ("max_usd", "max_minutes"):
        v = cfg.get(k)
        if not isinstance(v, (int, float)) or isinstance(v, bool) or not v > 0:
            probs.append(f"{k} must be a number above 0, got {v!r}")
    f = cfg.get("rate_max_fraction")
    if not isinstance(f, (int, float)) or isinstance(f, bool) or not 0 < f <= 1:
        probs.append(f"rate_max_fraction must be above 0 and at most 1, got {f!r}")
    return probs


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
        if not isinstance(c["relation"], str) or c["relation"] not in checker.RELATIONS \
                or not isinstance(c["amount"], int) or isinstance(c["amount"], bool):           # D14 #8: types first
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


def _held_since(item, now):
    """D14 #10: an edited draft keeps its original hold time. Anything unreadable or in the future counts from now."""
    try:
        t = parse_utc(item.get("held_since"))
    except (TypeError, ValueError):
        return utc(now)
    return utc(t) if t <= now else utc(now)


def process(store: Store, item: dict, extract, now: datetime, _stats=None):
    tid = item.get("ticket_id")
    if not valid_ticket_id(tid):
        raise ValueError(f"refused ticket id {tid!r}")                 # run() quarantines these before this point
    draft = item.get("draft") if isinstance(item.get("draft"), str) else ""
    today = now.date().isoformat()
    claims, system_failure, calls, cost, passed = None, False, 0, 0.0, False
    policy_version, lines, reasons = None, [], []
    try:
        if not draft.strip():                                         # D14 #8: HOLD with a reason, the run moves on
            reasons.append("the inbox item has no readable draft, so there is nothing to check")
        else:
            claims, why, system_failure, calls, cost = extract_with_retry(extract, draft)
            if _stats is not None:
                _stats["calls"] += calls
                _stats["usd"] += cost
            hidden = coverage.hidden_characters(draft)                # D14 #6
            if hidden:
                reasons.append(f"draft has hidden control characters ({', '.join(hidden)}); the reviewer's screen "
                               f"shows them escaped")
            if claims is None:
                reasons.append(why)
            else:
                cov = coverage.check(draft, claims)                   # the independent check (D8.5)
                reasons += cov.problems
                negated = [c["source_quote"] for c in claims if c["negated"]]
                reasons += [f"negated promise, which the policy records can't confirm: {q!r}" for q in negated]  # EXTENSION
                bare = [{k: c[k] for k in checker.CLAIM_FIELDS} for c in claims if c["source_quote"] in draft]
                d = checker.check_answer(bare, store.policies(), store.ticket(tid), today)
                reasons += d.reasons
                policy_version, lines = d.policy_version, d.policy_lines
                passed = d.verdict == checker.PASS
    except Exception as e:                                            # D14 #8: never a crash, never a PASS
        passed, system_failure = False, True
        reasons.append(f"unexpected error while checking ({e.__class__.__name__}: {e}); held for a person")
    verdict = checker.PASS if passed and not reasons else checker.HOLD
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
                                 "held_at": _held_since(item, now), "last_note": ""})
    return {"ticket_id": tid, "verdict": verdict, "reasons": reasons, "system_failure": system_failure}


def _policy_hash(store):
    return hashlib.sha256((store.root / "data/policies.json").read_bytes()).hexdigest()


def _policy_problems(store):
    """[] if the policy file reads and every record is valid (D14 #8, #9); otherwise what is wrong."""
    try:
        return checker.validate_policies(store.policies())
    except (OSError, ValueError) as e:
        return [f"policy file could not be read ({e.__class__.__name__})"]


def _stop(store, rule, processed, now, stats, detail=None):
    freeze = rule in FREEZE_RULES
    store.set_stopped(rule, now, freeze=freeze)
    try:
        store.log({"event": "stop", "rule": rule, "freeze": freeze, "processed": processed, "detail": detail,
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
    problems = validate_config(cfg)
    for allowlist in (store.reviewers, store.operators):                    # D14 #13
        try:
            allowlist()
        except (OSError, ValueError, KeyError) as e:
            problems.append(str(e))
    if problems:
        why = "config invalid: " + "; ".join(problems)
        store.log({"event": "run_refused", "why": why, "at": utc(now)})
        return {"processed": 0, "stopped_by": why, "results": [], "claude_calls": 0, "usd": 0.0}
    try:
        policy_sha = _policy_hash(store)
    except OSError:
        policy_sha = None
    try:
        store.log({"event": "run_start", "config": cfg, "config_sha256": sha256(canon(cfg)),
                   "policies_sha256": policy_sha,                            # D14 #3: every run observes the policy
                   "restart_limit": limit, "at": utc(now)})                   # D8.2 'logged before each run'
    except OSError:
        _stop(store, "log write failed", 0, now, stats)
        return {"processed": 0, "stopped_by": "log write failed", "results": []}
    if limit is not None:
        store.clear_restart_limit()                                          # the smaller budget is for one run
    start = clock()
    bad = _policy_problems(store) if policy_sha else ["policy file could not be read"]
    if bad:                                                                  # D14 #9: any bad date refuses to start
        _stop(store, "policy file unreadable", 0, now, stats, detail=bad)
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
        except OSError:
            stop = "policy file unreadable"; break
        bad = _policy_problems(store)
        if bad:
            stop = "policy file unreadable"; break
        path = store.peek_inbox()
        if path is None:
            stop = "inbox empty"; break
        try:
            item = json.loads(path.read_text())
        except (OSError, ValueError):
            item = None
        if not isinstance(item, dict) or not valid_ticket_id(item.get("ticket_id")):     # D14 #1
            why = ("inbox file is not a readable item" if not isinstance(item, dict)
                   else f"ticket id {item.get('ticket_id')!r} is not letters, digits and hyphens")
            try:
                store.quarantine(path, why, now)
            except OSError:
                stop = "log write failed"; break
            continue
        # --- one answer, one unit ---
        try:
            r = process(store, item, extract, now, _stats=stats)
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
    if stop not in NORMAL_ENDS:
        _stop(store, stop, processed, now, stats, detail=bad if stop == "policy file unreadable" else None)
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
