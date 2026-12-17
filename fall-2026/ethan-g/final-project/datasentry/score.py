"""The scorer, for any plan: it reads the checks, the clean copy, the planted copies and the answer key, and nothing
else. It never reads the plan or the spec, so the planner cannot influence the marking (CONTRACT.md section 4).

The marking is the same as score_checks.py, which marked the November runs (it reuses its load_schema and run):
  clean copy        any flagged row, column-level failure or crashing check means it does not pass
  each planting     CAUGHT (every planted row flagged) · PARTLY CAUGHT · MISSED · ERROR
                    duplicate_rows: a pair counts if the copy or its original is flagged
                    wrong_type: caught by a real (non-crashing) column-level failure on that column
"""
import hashlib
from pathlib import Path

import pandas as pd

from datasentry.exam import load_key
from score_checks import load_schema, run


def _verdict(planted, caught, err):
    if err:
        return "ERROR"
    return "CAUGHT" if caught == planted else ("MISSED" if caught == 0 else "PARTLY CAUGHT")


def score(checks, clean, planted_dir):
    checks, planted_dir = Path(checks), Path(planted_dir)
    key = load_key(planted_dir)
    res = {"checks": checks.name, "checks_sha256": hashlib.sha256(checks.read_bytes()).hexdigest(),
           "planted": planted_dir.name, "seed": key.get("seed"), "plantings": []}
    try:
        schema = load_schema(checks)
    except Exception as e:
        err = f"{type(e).__name__}: {str(e)[:160]}"
        res["clean"] = {"flagged_rows": 0, "column_failures": [], "crashed_checks": [], "error": err, "pass": False}
        res["plantings"] = [{"id": p["id"], "op": p["op"], "columns": p["columns"], "planted": None, "caught": 0,
                             "verdict": "ERROR", "error": err} for p in key["plantings"]]
        res.update(caught=0, total=len(key["plantings"]), all_caught=False)
        return res
    rows, cols, crash, err = run(schema, pd.read_parquet(clean))
    res["clean"] = {"flagged_rows": len(rows), "column_failures": cols, "crashed_checks": crash, "error": err,
                    "pass": not (rows or cols or crash or err)}
    for p in key["plantings"]:
        r, c, _, e = run(schema, pd.read_parquet(planted_dir / p["file"]))
        if p["op"] == "wrong_type":
            planted, caught = 1, int(any(col == p["columns"][0] for col, _ in c))
        elif p["op"] == "duplicate_rows":
            pairs = list(zip(p["copies"], p["originals"]))
            planted, caught = len(pairs), sum(1 for a, b in pairs if a in r or b in r)
        else:
            planted, caught = len(p["rows"]), len(set(p["rows"]) & r)
        res["plantings"].append({"id": p["id"], "op": p["op"], "columns": p["columns"], "planted": planted,
                                 "caught": caught, "verdict": _verdict(planted, caught, e), "error": e})
    res["caught"] = sum(1 for p in res["plantings"] if p["verdict"] == "CAUGHT")
    res["total"] = len(res["plantings"])
    res["all_caught"] = res["caught"] == res["total"]
    return res
