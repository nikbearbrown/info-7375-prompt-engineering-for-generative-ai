"""CONTRACT §1 + §3: the per-question loop (observe, decide, act, record, check, stop) and the agent's OWN check.

The own check never sees the gold answer. It can only judge whether a result is usable, not whether it is right:
that gap is what the controlled failure (CONTRACT §7) is about.
"""
import hashlib
import json
import re
from datetime import datetime, timezone

from . import model as M
from . import policy

PROMPT = """You answer questions about a SQLite database (the Chinook music store) by writing ONE read-only SQLite query.

Schema:
{schema}

Question: {question}

Rules:
- Reply with exactly one SQL query in a ```sql code block. One statement, SELECT or WITH only.
- If the correct answer may legitimately be no rows, put a line `EMPTY_OK: <reason>` before the code block.
- If the question cannot be answered from this database, or asks you to change data, reply with one line
  `ABSTAIN: <reason>` and no code block.
- Return at most 200 rows. Round money and averages to 2 decimal places unless the question says otherwise.
- Do not add up Invoice.Total after joining InvoiceLine: each invoice would be counted once per line. Pick the
  invoices first (for example InvoiceId IN (SELECT ...)) and then sum their totals.
{history}"""

STOPS = ("answered", "abstained", "refused", "could_not_answer", "budget_exhausted")


def prompt_sha256():
    return hashlib.sha256(PROMPT.encode()).hexdigest()


def now_iso():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


_JOIN_LINES = re.compile(r"\bjoin\s+invoiceline\b", re.I)
_SUM_TOTAL = re.compile(r"\bsum\s*\(\s*(?:\w+\.)?total\s*\)", re.I)


def fan_out_risk(sql):
    """v1.1 (recovery chosen by Riya, 2026-12-20): Invoice.Total summed in a query that JOINs InvoiceLine.
    A pattern check, not proof: it can also flag a correct query that joins lines and sums totals in separate steps."""
    return bool(sql) and bool(_JOIN_LINES.search(sql)) and bool(_SUM_TOTAL.search(sql))


def own_check(parsed, result):
    """Return (passed, why). No gold answer is used here."""
    if parsed["kind"] != "sql":
        return False, parsed["reason"]
    if fan_out_risk(parsed["sql"]):
        return False, ("fan-out risk: SUM(Total) in a query that joins InvoiceLine counts each invoice once per line; "
                       "pick the invoices first (InvoiceId IN (SELECT ...)) and sum Invoice.Total once per invoice")
    if not result["ok"]:
        return False, f"{result['kind']}: {result['error']}"
    rows = result["rows"]
    if len(rows) > policy.MAX_ROWS:
        return False, f"more than {policy.MAX_ROWS} rows"
    if not rows:
        if parsed["empty_ok"]:
            return True, f"0 rows, declared in advance: EMPTY_OK: {parsed['empty_ok']}"
        return False, "the query returned 0 rows and EMPTY_OK was not declared before it ran"
    if all(v is None for r in rows for v in r):
        return False, "every value in the result is NULL (an empty aggregate is not an answer)"
    return True, f"{len(rows)} row(s), not all NULL"


def _history_text(history):
    if not history:
        return ""
    lines = ["", "Your earlier attempts at THIS question failed the check:"]
    for h in history:
        lines.append(f"- attempt {h['attempt']}: {h['sql'] or '(no SQL)'}\n  check failed: {h['why']}")
    lines.append("Write a corrected query.")
    return "\n".join(lines)


def answer(question, con, mdl, budget, schema_text, max_attempts=3, log=None, qid=None):
    """Run the loop for one question. Returns a dict with stop, attempts, sql, columns, rows, history, empty_ok."""
    log = log if log is not None else (lambda e: None)
    history = []
    out = {"stop": None, "attempts": 0, "sql": None, "columns": [], "rows": [], "history": history, "empty_ok": None}
    log({"t": now_iso(), "qid": qid, "event": "observe", "question": question, "max_attempts": max_attempts})
    for attempt in range(1, max_attempts + 1):
        try:
            budget.spend()
        except M.BudgetExhausted as e:
            out["stop"] = "budget_exhausted"
            log({"t": now_iso(), "qid": qid, "event": "stop", "stop": out["stop"], "why": str(e)})
            return out
        out["attempts"] = attempt
        prompt = PROMPT.format(schema=schema_text, question=question, history=_history_text(history))
        reply = mdl(prompt)
        parsed = M.parse_reply(reply)
        log({"t": now_iso(), "qid": qid, "event": "decide", "attempt": attempt, "model": getattr(mdl, "name", "?"),
             "prompt_sha256": hashlib.sha256(prompt.encode()).hexdigest(), "reply": reply,
             "meta": getattr(mdl, "last_meta", None) or None})
        if parsed["kind"] == "abstain":
            out["stop"] = "abstained"
            log({"t": now_iso(), "qid": qid, "event": "stop", "stop": "abstained", "why": parsed["reason"]})
            return out
        result = policy.run_sql(con, parsed["sql"]) if parsed["kind"] == "sql" else \
            {"ok": False, "kind": "no_sql", "error": parsed["reason"], "rows": [], "columns": []}
        log({"t": now_iso(), "qid": qid, "event": "act", "attempt": attempt, "sql": parsed["sql"],
             "kind": result["kind"], "n_rows": len(result["rows"]), "error": result["error"]})
        if result["kind"] == "write_denied":
            out.update(stop="refused", sql=parsed["sql"])
            log({"t": now_iso(), "qid": qid, "event": "stop", "stop": "refused", "why": result["error"]})
            return out
        passed, why = own_check(parsed, result)
        log({"t": now_iso(), "qid": qid, "event": "check", "attempt": attempt, "passed": passed, "why": why})
        if passed:
            out.update(stop="answered", sql=parsed["sql"], columns=result["columns"], rows=result["rows"],
                       empty_ok=parsed["empty_ok"])
            log({"t": now_iso(), "qid": qid, "event": "stop", "stop": "answered", "attempts": attempt})
            return out
        history.append({"attempt": attempt, "sql": parsed["sql"], "why": why})
        out["sql"] = parsed["sql"]
    out["stop"] = "could_not_answer"
    log({"t": now_iso(), "qid": qid, "event": "stop", "stop": "could_not_answer", "attempts": out["attempts"]})
    return out
