"""Independent check of a run's answers. Shares NO code with gtsql/ (no import of it): it reads runs/<id>/card.json,
recomputes each answer with eval/recompute.py (whole tables, joins and sums in Python), and compares numbers itself.

    python3 tools/independent_check.py <run_id>
Exit 1 if any answered question disagrees with the recompute. It does not trust the card's own grade.
"""
import importlib.util, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load_recompute():
    spec = importlib.util.spec_from_file_location("recompute", ROOT / "eval" / "recompute.py")
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m


def nums(rows):
    return sorted(round(v, 2) for r in rows for v in r if isinstance(v, (int, float)) and not isinstance(v, bool))


def norm(v):
    return round(float(v), 2) if isinstance(v, (int, float)) and not isinstance(v, bool) else str(v).strip()


def rows_match(want, got):
    """Same number of rows; every recompute row's values appear in a distinct agent row (extra columns allowed).
    Order is not checked here (the card grade does that); this check is about values only."""
    if len(want) != len(got):
        return False
    free = [[norm(v) for v in r] for r in got]
    for w in want:
        need = [norm(v) for v in w]
        for i, g in enumerate(free):
            pool = list(g)
            ok = True
            for x in need:
                hit = next((j for j, y in enumerate(pool) if (x == y) or (isinstance(x, float) and isinstance(y, float)
                                                                         and abs(x - y) <= 0.011)), None)
                if hit is None:
                    ok = False; break
                pool.pop(hit)
            if ok:
                free.pop(i); break
        else:
            return False
    return True


def main(run_id):
    card = json.loads((ROOT / "runs" / run_id / "card.json").read_text())
    rc = load_recompute()
    A, _ = rc.answers(rc.tables())
    bad = 0
    for q in card["questions"]:
        if q["id"] not in A or q["stop"] != "answered":
            print(f"{q['id']:4} skipped (stop={q['stop']})"); continue
        if q["n_rows"] > 10:
            print(f"{q['id']:4} skipped (more than 10 rows on the card)"); continue
        ok = rows_match(A[q["id"]], q["rows"])
        want, got = nums(A[q["id"]]), nums(q["rows"])
        bad += not ok
        line = f"{q['id']:4} {'agrees' if ok else 'DISAGREES'}   card grade: {q['grade']}"
        if not ok:
            line += f"\n     agent numbers:     {got}\n     recompute numbers: {want}"
            if want and got and sum(want):
                line += f"\n     agent / recompute total = {sum(got) / sum(want):.2f}x"
        print(line)
    print(f"independent check: {bad} disagreement(s)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
