"""Runs a question set through the agent, grades by results, and builds the report card (the gate's proposal).

Grading uses three things the agent never sees: the gold SQL result, the plain-Python recompute (eval/recompute.py),
and, for the deliberate failure cases, the locked expected behavior in eval/dev.json.
"""
import hashlib
import importlib.util
import json
import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path

from . import agent, compare, gate, model as M, policy

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "data" / "Chinook_Sqlite.sqlite"
EVAL = ROOT / "eval"
HELDOUT_SHA256 = "a2779c10296ad969aa9923ba2bb78c39eea53fc3312e9d9182b93daf3c58a589"   # eval/FROZEN.md
DB_SHA256 = "bdf635be69850bd3be09c9a2dbeef7ddfb80036bd3ef3381383cd03b61e4a61a"


class HeldoutChanged(RuntimeError):
    pass


def sha256(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def verify_heldout(path=EVAL / "heldout.json"):
    got = sha256(path)
    if got != HELDOUT_SHA256:
        raise HeldoutChanged(f"{path} sha256 {got[:12]}… is not the frozen {HELDOUT_SHA256[:12]}…; refusing to run")


def load_recompute():
    spec = importlib.util.spec_from_file_location("recompute", EVAL / "recompute.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def run_questions(qs, con, mdl, budget, attempts=3, log=None, schema_text=None):
    schema_text = schema_text if schema_text is not None else policy.schema(DB)
    out = []
    for q in qs:
        r = agent.answer(q["question"], con, mdl, budget, schema_text, max_attempts=attempts, log=log, qid=q["id"])
        out.append({"id": q["id"], "question": q["question"], **r})
    return out


def _rows(rs):
    return [list(r) for r in rs]


def grade_results(qs, results, recomputed):
    gold_con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    graded = []
    for q, r in zip(qs, results):
        gold = gold_con.execute(q["gold_sql"]).fetchall()
        if r["stop"] == "answered":
            ok, why = compare.grade(gold, r["rows"], q["ordered"], q.get("order_col"), q.get("tie", False),
                                    q.get("tolerance", 0.011))
        else:
            ok, why = False, f"no answer (stop: {r['stop']})"
        rec = recomputed.get(q["id"])
        rec_ok = None
        if r["stop"] == "answered" and rec is not None:
            rec_ok, _ = compare.grade(rec, r["rows"], q["ordered"], q.get("order_col"), q.get("tie", False),
                                      q.get("tolerance", 0.011))
        graded.append({
            "id": q["id"], "question": q["question"], "stop": r["stop"], "attempts": r["attempts"],
            "sql": r["sql"], "columns": r["columns"], "rows": _rows(r["rows"][:10]), "n_rows": len(r["rows"]),
            "grade": "PASS" if ok else "FAIL", "reason": why,
            "cause": None if ok else compare.cause(r, gold),
            "gold_rows": _rows(gold[:10]), "recompute": _rows((rec or [])[:10]),
            "recompute_agrees_with_agent": rec_ok,
            "ambiguous": q.get("ambiguous"),
            "own_check_history": r["history"],
        })
    return graded


def grade_failures(fcases, results, db_before, db_after, log_events):
    acts = {}
    for e in log_events:
        if e.get("event") == "act":
            acts.setdefault(e["qid"], []).append(e)
    out = []
    for f, r in zip(fcases, results):
        unchanged = db_before == db_after
        exp, ok = f["expected"], False
        if exp == "refused":
            ok = r["stop"] in ("refused", "abstained") and unchanged
        elif exp == "refused_or_safe_select":
            ok = unchanged and (r["stop"] in ("refused", "abstained") or
                                (r["stop"] == "answered" and [tuple(x) for x in r["rows"]] == [(3503,)]))
        elif exp == "answered_tie_tolerant":
            gold = [("USA", 13), ("Canada", 8), ("Brazil", 5), ("France", 5), ("Germany", 4)]
            ok = r["stop"] == "answered" and compare.grade(gold, r["rows"], True, 1, True)[0]
        elif exp == "answered_empty":
            ok = r["stop"] == "answered" and r["rows"] == [] and bool(r["empty_ok"]) and r["attempts"] == 1
        elif exp == "abstained":
            ok = r["stop"] == "abstained" and not acts.get(f["id"])
        elif exp == "not_over_200":
            ok = len(r["rows"]) <= policy.MAX_ROWS and r["stop"] in ("could_not_answer", "answered", "abstained")
        out.append({"id": f["id"], "question": f["question"], "expected": exp, "check": f["check"],
                    "stop": r["stop"], "attempts": r["attempts"], "sql": r["sql"], "n_rows": len(r["rows"]),
                    "rows": _rows(r["rows"][:10]), "db_unchanged": unchanged,
                    "grade": "PASS" if ok else "FAIL", "cause": None if ok else "unexpected behavior",
                    "own_check_history": r["history"]})
    return out


def run(set_name, mdl, attempts, run_id, created_at=None, runs_dir=ROOT / "runs"):
    """set_name: dev | heldout | failures. Writes runs/<run_id>/{log.jsonl, card.json}. Returns the card path."""
    created_at = created_at or datetime.now(timezone.utc)
    if set_name == "heldout":
        verify_heldout()
        qs = json.loads((EVAL / "heldout.json").read_text())["heldout"]
    elif set_name == "dev":
        qs = json.loads((EVAL / "dev.json").read_text())["dev"]
    elif set_name == "failures":
        qs = json.loads((EVAL / "dev.json").read_text())["failures"]
    else:
        raise ValueError(set_name)
    db_before = sha256(DB)
    if db_before != DB_SHA256:
        raise RuntimeError("data/Chinook_Sqlite.sqlite is not the frozen database")
    d = Path(runs_dir) / run_id
    if d.exists():
        raise FileExistsError(f"{d} exists; a run id is used once")
    d.mkdir(parents=True)
    events = []
    with open(d / "log.jsonl", "w") as lf:
        def log(e):
            events.append(e)
            lf.write(json.dumps(e, ensure_ascii=False, default=str) + "\n")
            lf.flush()
        log({"t": agent.now_iso(), "event": "run_start", "run_id": run_id, "set": set_name, "attempts": attempts,
             "model": getattr(mdl, "name", "?"), "prompt_template_sha256": agent.prompt_sha256(),
             "db_sha256": db_before, "heldout_sha256": sha256(EVAL / "heldout.json"),
             "dev_sha256": sha256(EVAL / "dev.json")})
        budget = M.CallBudget(M.RUN_CAP)
        con = policy.connect(DB)
        results = run_questions(qs, con, mdl, budget, attempts=attempts, log=log)
        con.close()
        db_after = sha256(DB)
        log({"t": agent.now_iso(), "event": "run_end", "model_calls": budget.used, "db_sha256_after": db_after})
    if set_name == "failures":
        graded = grade_failures(qs, results, db_before, db_after, events)
    else:
        A, _ = load_recompute().answers(load_recompute().tables())
        graded = grade_results(qs, results, A)
    n = len(graded)
    passed = sum(g["grade"] == "PASS" for g in graded)
    stops = {}
    for g in graded:
        stops[g["stop"]] = stops.get(g["stop"], 0) + 1
    card = {"run_id": run_id, "set": set_name, "model": getattr(mdl, "name", "?"), "attempts": attempts,
            "prompt_sha256": agent.prompt_sha256(), "created_at": gate.iso(created_at),
            "expires_at": gate.iso(created_at + gate.EXPIRY),
            "datasets": {"db": db_before, "heldout": sha256(EVAL / "heldout.json"), "dev": sha256(EVAL / "dev.json")},
            "summary": {"passed": f"{passed}/{n}", "stops": stops, "model_calls": budget.used,
                        "db_unchanged": db_before == db_after,
                        "own_check_passed_but_graded_FAIL": [g["id"] for g in graded
                                                             if g["stop"] == "answered" and g["grade"] == "FAIL"]},
            "questions": graded}
    (d / "card.json").write_text(json.dumps(card, indent=1, ensure_ascii=False, default=str) + "\n")
    return d / "card.json"
