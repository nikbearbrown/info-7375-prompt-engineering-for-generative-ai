"""The loop: observe (next inbox item) -> decide (Claude extracts, the checker judges) -> act (outbox or queue)
-> record (log first) -> stop (budget, empty inbox, or one of Mayank's stop rules, D5.6).

Claude only extracts (D5.5 rule 3). `extract` is any callable draft -> model text; offline tests pass a fake,
live runs pass extract_claude.extract. A reply that is not exactly the contract is retried once, then HOLDs.
"""
from __future__ import annotations

import json
from datetime import datetime

from source_check import checker
from source_check.store import Store, sha256, utc

CLAIM_FIELDS = checker.CLAIM_FIELDS | {"source_quote"}

STOP_FAILURES = 3          # D5.6 '3 system failures in a row'
HOLD_WINDOW = 20           # D5.6 'More than half of the last 20 answers HOLD'
QUEUE_LIMIT = 25           # D5.6 '25 or more items are open in the queue'


def parse_extraction(text):
    """The extraction contract: {"claims": [ {topic, relation, amount, unit, anchor, source_quote}, ... ]} and
    nothing else. Returns (claims, None) or (None, why)."""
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
        if not all(isinstance(c[k], str) and c[k].strip() for k in ("topic", "unit", "anchor", "source_quote")):
            return None, f"claim {i} has an empty text field"
    return obj["claims"], None


def extract_with_retry(extract, draft):
    """Returns (claims, reason, system_failure, attempts). Broken output: retry once (D5.6).
    Timeout or error: no retry, HOLD, system failure (D5.6)."""
    why = None
    for attempt in (1, 2):
        try:
            text = extract(draft)
        except Exception as e:                       # timeout, non-zero exit, anything: never a PASS
            return None, f"extraction failed: {e.__class__.__name__}: {e}", True, attempt
        claims, why = parse_extraction(text)
        if claims is not None:
            return claims, None, False, attempt
    return None, f"extraction invalid after one retry: {why}", True, 2


def process(store: Store, item: dict, extract, now: datetime):
    tid, draft = item["ticket_id"], item["draft"]
    today = now.date().isoformat()
    claims, why, system_failure, attempts = extract_with_retry(extract, draft)
    policy_version, lines = None, []
    if claims is None:
        verdict, reasons = checker.HOLD, [why]
    else:
        missing = [c["source_quote"] for c in claims if c["source_quote"] not in draft]
        if missing:
            verdict, reasons = checker.HOLD, [f"source_quote not found in the draft: {q!r}" for q in missing]
        else:
            bare = [{k: c[k] for k in checker.CLAIM_FIELDS} for c in claims]
            d = checker.check_answer(bare, store.policies(), store.tickets().get(tid), today)
            verdict, reasons, policy_version, lines = d.verdict, d.reasons, d.policy_version, d.policy_lines
    record = {"event": "check", "ticket_id": tid, "draft_sha256": sha256(draft), "verdict": verdict,
              "reasons": reasons, "policy_version": policy_version, "system_failure": system_failure,
              "extraction_attempts": attempts, "claims": claims, "at": utc(now)}
    store.log(record)                                            # log before the action (D5.5 rule 4)
    if verdict == checker.PASS:
        store.log({"event": "send", "kind": "checker_pass", "ticket_id": tid, "draft_sha256": sha256(draft), "at": utc(now)})
        store.send(tid, draft, {"kind": "checker_pass"}, now)
    else:
        store.write_queue_entry({"ticket_id": tid, "status": "held", "draft": draft, "draft_sha256": sha256(draft),
                                 "claims": claims or [], "hold_reasons": reasons, "policy_lines": lines,
                                 "held_at": utc(now), "last_note": ""})
    return {"ticket_id": tid, "verdict": verdict, "reasons": reasons, "system_failure": system_failure}


def run(store: Store, extract, now: datetime, budget: int):
    """Process the inbox until a stop condition. Never stops because the model said it was done."""
    if store.stopped():
        rule = store.stopped()["rule"]
        store.log({"event": "run_refused", "why": f"stopped by '{rule}', waiting for a person to restart", "at": utc(now)})
        return {"processed": 0, "stopped_by": f"stopped: {rule}", "results": []}
    processed, in_a_row, recent, results, stop = 0, 0, [], [], None
    if store.open_queue_count() >= QUEUE_LIMIT:
        stop = "25 or more items open in the queue"
    while stop is None:
        if processed >= budget:
            stop = "budget"; break
        path = store.peek_inbox()
        if path is None:
            stop = "inbox empty"; break
        r = process(store, json.loads(path.read_text()), extract, now)
        store.remove(path)
        processed += 1
        results.append(r)
        in_a_row = in_a_row + 1 if r["system_failure"] else 0
        recent = (recent + [r["verdict"]])[-HOLD_WINDOW:]
        if in_a_row >= STOP_FAILURES:
            stop = "3 system failures in a row"
        elif len(recent) == HOLD_WINDOW and recent.count(checker.HOLD) * 2 > HOLD_WINDOW:
            stop = "more than half of the last 20 answers HOLD"
        elif store.open_queue_count() >= QUEUE_LIMIT:
            stop = "25 or more items open in the queue"
    if stop not in ("budget", "inbox empty"):
        store.log({"event": "stop", "rule": stop, "processed": processed, "at": utc(now)})
        store.set_stopped(stop, now)
    store.log({"event": "run_end", "stopped_by": stop, "processed": processed, "at": utc(now)})
    return {"processed": processed, "stopped_by": stop, "results": results}


def restart(store: Store, person: str, reason: str, now: datetime):
    """A person clears a stop. Who may restart is still Mayank's to decide (pending); a person id and a reason
    are required and logged."""
    if not (isinstance(person, str) and person.strip() and isinstance(reason, str) and reason.strip()):
        raise ValueError("restart needs a person id and a reason")
    store.log({"event": "restart", "by": person, "reason": reason, "was": store.stopped(), "at": utc(now)})
    store.clear_stopped()
