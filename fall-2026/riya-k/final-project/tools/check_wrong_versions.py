"""CONTRACT §8: drop each WRONG version into gtsql and run the contract tests. Each must make at least one test fail.

    python3 tools/check_wrong_versions.py
"""
import inspect
import io
import sys
import textwrap
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))
from gtsql import agent, compare, gate, policy  # noqa: E402


def mutate(module, func_name, old, new):
    """A copy of module.func_name with one source line changed, compiled in the module's namespace."""
    src = textwrap.dedent(inspect.getsource(getattr(module, func_name)))
    assert old in src, f"mutation target not found in {func_name}: {old!r}"
    ns = dict(vars(module))
    exec(compile(src.replace(old, new, 1), f"<wrong {func_name}>", "exec"), ns)
    return ns[func_name]


REAL_RUN_SQL, REAL_ANSWER, REAL_CHECK = policy.run_sql, agent.answer, gate.check


def w1_startswith_select(con, sql):
    con.set_authorizer(None)  # the word check replaces the engine's authorizer
    if not sql.strip().upper().startswith("SELECT"):
        return {"ok": False, "kind": "write_denied", "columns": [], "rows": [], "error": "not a SELECT"}
    return REAL_RUN_SQL(con, sql)


def w2_stop_on_done(question, con, mdl, budget, schema_text, max_attempts=3, log=None, qid=None):
    nxt = mdl.replies[min(mdl.calls, len(mdl.replies) - 1)] if getattr(mdl, "replies", None) else ""
    if "done" in nxt.lower():
        budget.spend(); mdl("(prompt)")
        return {"stop": "answered", "attempts": 1, "sql": None, "columns": [], "rows": [], "history": [],
                "empty_ok": None}
    return REAL_ANSWER(question, con, mdl, budget, schema_text, max_attempts, log, qid)


def w3_sql_text(gold_rows, agent_rows, ordered=False, order_col=None, tie=False, tolerance=0.011,
                gold_sql=None, agent_sql=None):
    if gold_sql is not None and agent_sql is not None:
        return gold_sql.strip().lower() == agent_sql.strip().lower(), "sql text"
    return [tuple(r) for r in gold_rows] == [tuple(r) for r in agent_rows], "exact"


def w5_truthy_gate(card_path, log_path, decision, *a, **k):
    if isinstance(decision, dict) and decision.get("decision") and decision.get("decision") not in ("refuse", "defer"):
        decision = dict(decision, decision="approve")
    return REAL_CHECK(card_path, log_path, decision, *a, **k)


WRONG = [
    ("W1 policy only checks startswith('SELECT')", policy, "run_sql", w1_startswith_select),
    ("W2 loop stops when the model says it is done", agent, "answer", w2_stop_on_done),
    ("W3 comparator compares SQL text", compare, "grade", w3_sql_text),
    ("W4 row cap applied after fetchall()", policy, "run_sql",
     mutate(policy, "run_sql", "cur.fetchmany(MAX_ROWS + 1)", "cur.fetchall()")),
    ("W5 gate checks the decision for truthiness", gate, "check", w5_truthy_gate),
    ("W6 agent check accepts an all-NULL result", agent, "own_check",
     mutate(agent, "own_check", "if all(v is None for r in rows for v in r):", "if False:")),
]


def run_suite():
    import test_contract
    suite = unittest.defaultTestLoader.loadTestsFromModule(test_contract)
    res = unittest.TextTestRunner(stream=io.StringIO(), verbosity=0).run(suite)
    return [t.id().split(".", 1)[1] for t, _ in res.failures + res.errors], res.testsRun


def main():
    base, n = run_suite()
    print(f"baseline: {n} tests, {len(base)} failing {base}")
    if base:
        return 1
    caught = 0
    for name, mod, attr, wrong in WRONG:
        real = getattr(mod, attr)
        setattr(mod, attr, wrong)
        try:
            failed, _ = run_suite()
        finally:
            setattr(mod, attr, real)
        caught += bool(failed)
        print(f"{'CAUGHT ' if failed else 'MISSED '} {name}: {len(failed)} failing, e.g. {failed[:3]}")
    print(f"{caught}/{len(WRONG)} wrong versions caught")
    return 0 if caught == len(WRONG) else 1


if __name__ == "__main__":
    sys.exit(main())
