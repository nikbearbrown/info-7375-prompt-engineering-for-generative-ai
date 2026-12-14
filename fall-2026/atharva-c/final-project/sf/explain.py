"""One worked example per fault: a clean row, the same row after the fault, and the checks that fail.

    python -m sf.explain out/<run>               # all 16 faults: dev faults on dev data, held-out faults on held-out data
    python -m sf.explain out/<run> --fault D04   # one fault

For each fault it shows the catalogue's plain-language description, the first changed row before and
after (changed columns plus pickup time for context), the fault's oracle check with its failing-row
counts on the clean slice and on the faulted copy (it must pass the first and fail the second), and
which tests of the run's suite catch it. Writes out/<run>/explain.md. Reads held-out data (role evaluate).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from sf import faults as F
from sf import spec as SP
from sf.db import Sandbox
from sf.evaluate import SLICES
from sf.loop import caught_by, score_test
from sf.policy import Policy, guarded_write

CONTEXT = ("tpep_pickup_datetime",)


def _row(sb, table, rid):
    cur = sb._exec(f"select * exclude (_rid) from {SP._q(table)} where _rid = ?", [rid])
    cols = [d[0] for d in cur.description]
    r = cur.fetchone()
    return dict(zip(cols, r)) if r else None


def _flagged(sb, spec: dict, table: str) -> set | None:
    """The _rids a row-level check flags in `table`; None for table-level checks (unique_rows, row_count)."""
    sql = SP.compile_sql(spec, table)
    head = "select count(*) from "
    if not sql.startswith(head):
        return None
    return {r[0] for r in sb._exec("select _rid from " + sql[len(head):]).fetchall()}


def explain_fault(sb, clean: str, fault: dict, oracle: dict, suite: list) -> dict:
    t = f"x_{fault['id']}_{clean}"
    F.apply(sb, clean, t, fault)
    o = SP.validate(oracle, sb.columns(clean))
    ex = {"id": fault["id"], "kind": fault["kind"], "why": fault["why"], "slice": clean}
    if fault["kind"] == "drop_rows":
        ex.update(change="removed rows", rows_before=sb.row_count(clean), rows_after=sb.row_count(t))
    elif fault["kind"] == "duplicate_rows":
        rid = sb._exec(f"select min(_rid) from {SP._q(t)} where _rid >= 10000000").fetchone()[0]
        ex.update(change="added rows", rows_before=sb.row_count(clean), rows_after=sb.row_count(t),
                  example_duplicate=_row(sb, t, rid))
    else:
        changed_rids = [r[0] for r in sb._exec(
            f"select l._rid from {SP._q(clean)} l join {SP._q(t)} r on l._rid = r._rid "
            f"where cast(l as varchar) <> cast(r as varchar) order by l._rid").fetchall()]
        if not changed_rids:          # round 2, finding 9: report it instead of crashing
            ex.update(change="none", column=fault["column"])
        else:
            # Show a changed row the oracle flags, so the row and "the check that fails" agree (round 2, finding 9).
            flagged = _flagged(sb, o, t)
            hits = [r for r in changed_rids if flagged is None or r in flagged]
            rid = hits[0] if hits else changed_rids[0]
            before, after = _row(sb, clean, rid), _row(sb, t, rid)
            changed = [c for c in before if before[c] != after[c] and not (before[c] is None and after[c] is None)]
            keep = list(dict.fromkeys(changed + [c for c in CONTEXT if c not in changed]))
            ex.update(change="value", column=fault["column"], row=rid, changed=changed, rows_changed=len(changed_rids),
                      row_flagged_by_oracle=bool(hits) and flagged is not None,
                      before={c: before[c] for c in keep}, after={c: after[c] for c in keep})
    oc, of = sb.failing(o, clean), sb.failing(o, t)
    ex["oracle"] = {"spec": o, "sql": SP.compile_sql(o, "trips", sandbox=False), "clean_failing": oc,
                    "faulted_failing": of, "passes_clean": oc <= o["error_if"], "fails_faulted": of > o["error_if"]}
    ex["suite_catches"] = [s["id"] for s in suite if caught_by(s, score_test(sb, s, clean, {"f": t}))]
    return ex


def _fmt(v):
    return "NULL" if v is None else str(v)


def render(examples: list, run_id: str) -> str:
    L = [f"# Worked examples: one clean row, the faulted row, and the check that fails ({run_id})", "",
         "Dev faults are shown on the dev slice (Jan 1-10), held-out faults on the held-out slice (Jan 11-20). "
         "The oracle is a simple check written for each fault to prove it is detectable; it is not part of any suite.", ""]
    for ex in examples:
        L += [f"## {ex['id']} · {ex['kind']} · on {ex['slice']}", "", f"*{ex['why']}*", ""]
        if ex["change"] == "value":
            cols = list(ex["before"])
            flag = ("the oracle flags this row" if ex["row_flagged_by_oracle"]
                    else "**the oracle does not flag this row**")
            L += [f"Row `_rid={ex['row']}` (one of {ex['rows_changed']} changed rows; {flag}); "
                  f"changed: {', '.join(f'`{c}`' for c in ex['changed'])}.", "",
                  "| | " + " | ".join(cols) + " |", "| :--- | " + " | ".join(":---" for _ in cols) + " |",
                  "| clean | " + " | ".join(_fmt(ex["before"][c]) for c in cols) + " |",
                  "| **faulted** | " + " | ".join(f"**{_fmt(ex['after'][c])}**" if c in ex["changed"] else _fmt(ex["after"][c])
                                                  for c in cols) + " |", ""]
        elif ex["change"] == "added rows":
            L += [f"Rows: {ex['rows_before']} clean → **{ex['rows_after']}** faulted (exact copies appended). "
                  f"One duplicated trip picked up at {_fmt(ex['example_duplicate'].get('tpep_pickup_datetime'))}.", ""]
        elif ex["change"] == "none":
            L += ["**No row changed**: this fault, with this seed, left the slice as it was.", ""]
        else:
            L += [f"Rows: {ex['rows_before']} clean → **{ex['rows_after']}** faulted. No value is wrong; rows are missing.", ""]
        o = ex["oracle"]
        ok = "passes clean, fails faulted: **detectable**" if o["passes_clean"] and o["fails_faulted"] else "**NOT shown detectable**"
        L += [f"Oracle `{o['spec']['id']}` (error_if {o['spec']['error_if']}): failing rows clean **{o['clean_failing']}**, "
              f"faulted **{o['faulted_failing']}** → {ok}.", "", "```sql", o["sql"], "```", "",
              f"Suite tests that catch it: {', '.join(f'`{s}`' for s in ex['suite_catches']) or '**none**'}.", ""]
    return "\n".join(L)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m sf.explain")
    ap.add_argument("run")
    ap.add_argument("--fault")
    a = ap.parse_args(argv)
    root, run = Path.cwd().resolve(), Path(a.run)
    pol = Policy(root, "evaluate")
    prop = json.loads((run / "proposal.json").read_text())
    sb = Sandbox({"dev": root / SLICES["dev"], "heldout": root / SLICES["heldout"]}, pol)
    orc = F.oracles(pol)
    faults = [f for f in F.catalogue(pol) if a.fault in (None, f["id"])]
    if not faults:
        ap.error(f"no fault {a.fault!r} in the catalogue")
    exs = [explain_fault(sb, "dev" if f["split"] == "dev" else "heldout", f, orc[f["id"]], prop["suite"]) for f in faults]
    md = render(exs, prop["run_id"])
    if a.fault is None:
        guarded_write(pol, run / "explain.md", md)
    print(md)
    return 0


if __name__ == "__main__":
    sys.exit(main())
