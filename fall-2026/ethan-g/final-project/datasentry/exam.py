"""The exam (CONTRACT.md sections 4-6): the fixed defect library, the plan check, and planting from an approved plan.

A plan is the planner's JSON output:
  {"spec": {column: {"meaning": ..., "invalid": ..., "reason": ...}, ...},
   "plantings":      [{"op": <library operation>, "columns": [...], "reason": ...}, ...],
   "not_applicable": [{"op": <baseline operation>, "columns": [...], "reason": ...}, ...]}

The plan check is code and checks only mechanical facts: it cannot judge whether a reading of a column is right. Planting
is deterministic given the plan and a seed. Each planting goes into its own copy of the clean sample, so each copy holds
exactly one defect. The answer key records what was planted where; it carries no reasons, because the scorer reads only
the key, never the plan or the spec.
"""
import hashlib
import json
from itertools import combinations
from pathlib import Path

import numpy as np
import pandas as pd
from pandas.api import types as pdt

LIBRARY = ("negative_value", "order_violation", "missing_value", "duplicate_rows", "wrong_type", "out_of_range")
BASELINE = ("negative_value", "order_violation", "missing_value", "duplicate_rows", "wrong_type")
ROWS = 25
THRESHOLDS = {"min_columns": 3, "min_op_types": 4, "max_copies": 20}


class PlanRefused(Exception):
    def __init__(self, reasons):
        super().__init__("; ".join(reasons))
        self.reasons = reasons


def column_kinds(df):
    """numeric · datetime · text · other, from the table's own types."""
    kinds = {}
    for c, t in df.dtypes.items():
        if pdt.is_bool_dtype(t):
            kinds[c] = "other"
        elif pdt.is_numeric_dtype(t):
            kinds[c] = "numeric"
        elif pdt.is_datetime64_any_dtype(t):
            kinds[c] = "datetime"
        elif pdt.is_object_dtype(t) or pdt.is_string_dtype(t):
            kinds[c] = "text"
        else:
            kinds[c] = "other"
    return kinds


def fitting_units(kinds):
    """Where each operation can mechanically go. A unit is a tuple of columns; () is the whole table."""
    num = [c for c, k in kinds.items() if k == "numeric"]
    dts = [c for c, k in kinds.items() if k == "datetime"]
    return {
        "negative_value": [(c,) for c in num],
        "out_of_range": [(c,) for c in num],
        "missing_value": [(c,) for c in kinds],
        "wrong_type": [(c,) for c, k in kinds.items() if k in ("numeric", "datetime")],
        "order_violation": [tuple(sorted(p)) for p in combinations(dts, 2)],
        "duplicate_rows": [()],
    }


def _unit(op, cols):
    return tuple(sorted(cols)) if op == "order_violation" else tuple(cols)


def _entry_problems(e, where, kinds, allowed_ops):
    """Structural and type problems of one planting or not-applicable entry."""
    if not isinstance(e, dict):
        return [f"{where} is not an object"]
    op, cols, reason = e.get("op"), e.get("columns", []), e.get("reason")
    if op not in LIBRARY:
        return [f"{where}: operation {op!r} is not in the library"]
    if op not in allowed_ops:
        return [f"{where}: 'not applicable' is only for baseline types, not {op}"]
    if not isinstance(cols, list) or not all(isinstance(c, str) for c in cols):
        return [f"{where}: columns must be a list of column names"]
    out = [f"{where}: column {c!r} does not exist" for c in cols if c not in kinds]
    if not isinstance(reason, str) or not reason.strip():
        out.append(f"{where}: {op} on {cols or 'the table'} has no reason")
    if out:
        return out
    k = [kinds[c] for c in cols]
    need = {"negative_value": (1, {"numeric"}), "out_of_range": (1, {"numeric"}),
            "missing_value": (1, {"numeric", "datetime", "text", "other"}), "wrong_type": (1, {"numeric", "datetime"}),
            "order_violation": (2, {"datetime"}), "duplicate_rows": (0, set())}[op]
    if len(cols) != need[0] or (op == "order_violation" and len(set(cols)) != 2):
        return [f"{where}: {op} needs {need[0]} column(s), got {cols}"]
    if any(x not in need[1] for x in k):
        return [f"{where}: {op} on {cols} puts it on a column of the wrong type ({', '.join(k)})"]
    return []


def check_plan(plan, kinds, thresholds=THRESHOLDS):
    """The reasons a plan is refused ([] = it passes). Never raises on a malformed plan."""
    if not isinstance(plan, dict):
        return ["the plan is not a JSON object"]
    plantings, na, spec = plan.get("plantings"), plan.get("not_applicable", []), plan.get("spec")
    if not isinstance(plantings, list) or not isinstance(na, list):
        return ["the plan needs a list of plantings and a list of not_applicable entries"]
    out = []
    if not isinstance(spec, dict):
        out.append("the plan has no spec (the planner's reading of each column)")
        spec = {}
    for c in kinds:
        r = spec.get(c)
        if not isinstance(r, dict) or not isinstance(r.get("reason"), str) or not r["reason"].strip():
            out.append(f"the spec has no reading with a reason for column {c!r}")
    planted, skipped = {}, {}
    for i, e in enumerate(plantings, 1):
        p = _entry_problems(e, f"planting {i}", kinds, LIBRARY)
        out += p
        if not p:
            u = (e["op"], _unit(e["op"], e["columns"]))
            if u in planted:
                out.append(f"planting {i}: {e['op']} on {e['columns'] or 'the table'} is planted twice")
            planted[u] = e
    for i, e in enumerate(na, 1):
        p = _entry_problems(e, f"not_applicable {i}", kinds, BASELINE)
        out += p
        if not p:
            u = (e["op"], _unit(e["op"], e["columns"]))
            if u in planted:
                out.append(f"{e['op']} on {e['columns'] or 'the table'} is both planted and marked not applicable")
            skipped[u] = e
    units = fitting_units(kinds)
    for op in BASELINE:
        for u in units[op]:
            if (op, u) not in planted and (op, u) not in skipped:
                out.append(f"{op} on {list(u) or 'the table'}: a fitting column neither planted nor marked not applicable")
    dropped = [op for op in BASELINE if units[op] and not any(o == op for o, _ in planted)]
    if len(dropped) > 1:
        out.append(f"the plan drops more than one baseline type entirely: {dropped}")
    cols = {c for _, u in planted for c in u}
    if len(cols) < thresholds["min_columns"]:
        out.append(f"planted defects must touch at least 3 distinct columns (this plan: {len(cols)})")
    if len({o for o, _ in planted}) < thresholds["min_op_types"]:
        out.append(f"at least 4 operation types must be planted (this plan: {len({o for o, _ in planted})})")
    if len(plantings) > thresholds["max_copies"]:
        out.append(f"at most 20 planted copies per seed (this plan: {len(plantings)})")
    return out


def plan_sha256(plan):
    return hashlib.sha256(json.dumps(plan, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def _rows(rng, n):
    return sorted(int(r) for r in rng.choice(n, ROWS, replace=False))


def plant(df, plan, seed, out):
    """Plant every planting of an approved plan into its own copy; write the copies and answer_key.json to `out`.
    A refused plan raises PlanRefused before anything is written."""
    reasons = check_plan(plan, column_kinds(df))
    if reasons:
        raise PlanRefused(reasons)
    return plant_units(df, plan["plantings"], seed, out, plan_sha256(plan))


def plant_units(df, plantings, seed, out, plan_sha=None):
    """The planting itself, with no plan check: plant() after its check, and the gate's probes of units the plan did
    not plant (the agreement report). A probe's key has plan_sha256 None."""
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(int(seed))
    n, key = len(df), []
    for i, p in enumerate(plantings, 1):
        op, cols = p["op"], p["columns"]
        pid = f"p{i:02d}_{op}__{'__'.join(cols) or 'table'}"
        k = {"id": pid, "op": op, "columns": list(cols), "file": f"{pid}.parquet"}
        b = df.copy()
        if op == "negative_value":
            r = _rows(rng, n); c = cols[0]
            b.loc[r, c] = -(b.loc[r, c].abs() + 1)
            k["rows"] = r
        elif op == "out_of_range":
            r = _rows(rng, n); c = cols[0]
            big = (df[c].abs().max() + 1) * 1000
            b.loc[r, c] = int(big) if pdt.is_integer_dtype(df[c]) else float(big)
            k["rows"] = r
        elif op == "missing_value":
            r = _rows(rng, n); c = cols[0]
            if pdt.is_integer_dtype(b[c]):        # a missing value cannot live in an int64 column: pandas makes it float
                b[c] = b[c].astype("float64")
            b.loc[r, c] = None
            k["rows"] = r
        elif op == "order_violation":
            r = _rows(rng, n); start, end = cols
            mins = pd.to_timedelta(rng.integers(5, 60, size=ROWS), unit="m")
            b.loc[r, end] = b.loc[r, start].values - mins.values
            k["rows"] = r
        elif op == "duplicate_rows":
            src = _rows(rng, n)
            b = pd.concat([df, df.loc[src]], ignore_index=True)
            k["copies"], k["originals"] = list(range(n, n + ROWS)), src
        elif op == "wrong_type":
            c = cols[0]
            if pdt.is_datetime64_any_dtype(b[c]):
                b[c] = b[c].map(lambda v: v.isoformat() if pd.notna(v) else None).astype(object)
            elif pdt.is_integer_dtype(b[c]):
                b[c] = b[c].map(lambda v: str(int(v))).astype(object)
            else:
                b[c] = b[c].map(lambda v: f"{v:.2f}").astype(object)
            k["rows"] = "whole column"
        b.to_parquet(out / k["file"], index=False)
        key.append(k)
    answer = {"seed": int(seed), "rows_per_planting": ROWS, "plan_sha256": plan_sha, "plantings": key}
    (out / "answer_key.json").write_text(json.dumps(answer, indent=1) + "\n")
    return answer


def key_from_plant_five(old, pickup="tpep_pickup_datetime", dropoff="tpep_dropoff_datetime"):
    """Read a key written by plant_five.py (the frozen held-out sets, and the November plantings) as plantings, without
    changing any file, so the frozen hashes stay valid."""
    k = old["key"]
    return {"seed": old.get("seed"), "rows_per_planting": old.get("per_type"), "format": "plant_five", "plantings": [
        {"id": "negative_fare", "op": "negative_value", "columns": ["fare_amount"], "file": "negative_fare.parquet",
         "rows": k["negative_fare"]},
        {"id": "dropoff_before_pickup", "op": "order_violation", "columns": [pickup, dropoff],
         "file": "dropoff_before_pickup.parquet", "rows": k["dropoff_before_pickup"]},
        {"id": "missing_value", "op": "missing_value", "columns": ["trip_distance"], "file": "missing_value.parquet",
         "rows": k["missing_value"]},
        {"id": "duplicate_rows", "op": "duplicate_rows", "columns": [], "file": "duplicate_rows.parquet",
         "copies": k["duplicate_rows"]["copies"], "originals": k["duplicate_rows"]["originals"]},
        {"id": "wrong_type", "op": "wrong_type", "columns": [k["wrong_type"]["column"]], "file": "wrong_type.parquet",
         "rows": "whole column"},
    ]}


def load_key(planted_dir):
    """The answer key of a planted folder, in the plantings form, whichever planter wrote it."""
    planted_dir = Path(planted_dir)
    old = json.loads((planted_dir / "answer_key.json").read_text())
    if "plantings" in old:
        return old
    import pyarrow.parquet as pq
    names = pq.read_schema(planted_dir / "negative_fare.parquet").names
    pick = next(c for c in names if c.endswith("_pickup_datetime"))
    return key_from_plant_five(old, pickup=pick, dropoff=pick.replace("pickup", "dropoff"))
