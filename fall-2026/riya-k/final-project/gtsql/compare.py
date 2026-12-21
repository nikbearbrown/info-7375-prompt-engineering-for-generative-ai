"""CONTRACT §5 grading: compare RESULTS, never SQL text.

- floats within `tolerance` (default 0.011, i.e. equal at 2 decimal places allowing rounding at the boundary)
- order only when the question asks for one; with `tie`, rows sharing the ordering value may come in any order
- columns matched by VALUES: every gold column must appear somewhere in the answer; extra columns are fine
"""
from itertools import permutations

MAX_COLS = 8


def _eq(a, b, tol):
    if isinstance(a, bool) or isinstance(b, bool):
        return a == b
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return abs(a - b) <= tol
    if isinstance(a, str) and isinstance(b, str):
        return a.strip() == b.strip()
    return a == b


def _key(v):
    return (0, round(v, 2)) if isinstance(v, (int, float)) and not isinstance(v, bool) else (1, str(v))


def _rows_equal(gold, got, ordered, order_col, tie, tol):
    if len(gold) != len(got):
        return False
    if not ordered:
        gold, got = sorted(gold, key=lambda r: [_key(v) for v in r]), sorted(got, key=lambda r: [_key(v) for v in r])
        return all(_eq(a, b, tol) for ra, rb in zip(gold, got) for a, b in zip(ra, rb))
    if not tie:
        return all(_eq(a, b, tol) for ra, rb in zip(gold, got) for a, b in zip(ra, rb))
    # tie: the ordering column must match position by position; the full rows must match as a multiset
    if order_col is None or not all(_eq(ra[order_col], rb[order_col], tol) for ra, rb in zip(gold, got)):
        return False
    return _rows_equal(gold, got, False, None, False, tol)


def grade(gold_rows, agent_rows, ordered=False, order_col=None, tie=False, tolerance=0.011,
          gold_sql=None, agent_sql=None):
    """Return (passed, reason). gold_sql/agent_sql are accepted only to show they are ignored."""
    gold = [tuple(r) for r in gold_rows]
    got = [tuple(r) for r in agent_rows]
    if not gold and not got:
        return True, "both empty"
    if len(gold) != len(got):
        return False, f"row count {len(got)} != gold {len(gold)}"
    k = len(gold[0])
    m = len(got[0]) if got else 0
    if m < k:
        return False, f"{m} column(s) but the gold answer has {k}"
    if m > MAX_COLS:
        return False, f"{m} columns is more than the comparator tries ({MAX_COLS})"
    for cols in permutations(range(m), k):
        proj = [tuple(r[c] for c in cols) for r in got]
        if _rows_equal(gold, proj, ordered, order_col, tie, tolerance):
            extra = "" if m == k else f" (extra column(s) ignored: {m - k})"
            return True, f"rows match{' in order' if ordered else ''}{' (tied rows in any order)' if tie else ''}{extra}"
    return False, "values differ from the gold answer" + (" or order differs" if ordered else "")


def cause(entry, gold_rows):
    """A first-guess cause for a miss; Riya can override it on the review page. One of the CONTRACT §5 labels."""
    stop = entry["stop"]
    if stop in ("refused", "abstained"):
        return stop
    if stop in ("could_not_answer", "budget_exhausted"):
        return "budget"
    rows = entry["rows"]
    if not rows:
        return "empty"
    if any(v is None for r in rows for v in r) and not any(v is None for r in gold_rows for v in r):
        return "NULL handling"
    sql = (entry.get("sql") or "").lower()
    nums = lambda rs: [v for r in rs for v in r if isinstance(v, (int, float)) and not isinstance(v, bool)]
    g, a = nums(gold_rows), nums(rows)
    if "invoiceline" in sql and "total" in sql and g and a and sum(a) > sum(g) * 1.05:
        return "fan-out"
    if len(rows) != len(gold_rows):
        return "wrong filter" if len(rows) < len(gold_rows) else "wrong grouping"
    if sorted(map(str, a)) == sorted(map(str, g)):
        return "tie/ordering"
    return "wrong join"
