"""Clean-copy feedback (CONTRACT.md section 8, option A): which of the checks' rules flag rows of the development clean
copy, and how many (each rule named by its column and check, since two columns can share a check name), plus
column-level failures and crashes. Counts only, never row numbers, and nothing about planted
defects. The same content explain_clean.py gave the November runs, for any clean copy.
"""
import importlib.util
import sys
from pathlib import Path

import pandas as pd
from pandera.errors import SchemaErrors


def clean_flags(checks, clean):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from loop import check_policy
    broken = check_policy(Path(checks).read_text())
    if broken:                                   # never run code that breaks the code policy (CONTRACT.md section 15)
        return {"distinct_rows_flagged": 0, "per_rule": [],
                "column_level": [{"column": "-", "check": "the code policy",
                                  "failure": "not run: " + "; ".join(broken)[:200]}]}
    try:
        spec = importlib.util.spec_from_file_location("checks_under_test", str(checks))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        schema = mod.schema
    except Exception as e:
        return {"distinct_rows_flagged": 0, "per_rule": [],
                "column_level": [{"column": "-", "check": "loading the checks", "failure": f"{type(e).__name__}: {str(e)[:160]}"}]}
    df = pd.read_parquet(clean)
    try:
        schema.validate(df, lazy=True)
        return {"distinct_rows_flagged": 0, "per_rule": [], "column_level": []}
    except SchemaErrors as e:
        fc = e.failure_cases
        rows = fc[fc["index"].notna()]
        rows = rows.assign(column=rows["column"].where(rows["column"].notna() & (rows["schema_context"] == "Column"),
                                                       "the whole table"))
        per = rows.groupby(["column", "check"])["index"].nunique().sort_values(ascending=False)
        col = fc[fc["index"].isna()]
        return {"distinct_rows_flagged": int(rows["index"].nunique()),
                "per_rule": [{"column": str(c), "check": str(k), "rows": int(n)} for (c, k), n in per.items()],
                "column_level": [{"column": str(r["column"]), "check": str(r["check"]), "failure": str(r["failure_case"])[:200]}
                                 for _, r in col.iterrows()]}
    except Exception as e:
        return {"distinct_rows_flagged": 0, "per_rule": [],
                "column_level": [{"column": "-", "check": "running the checks", "failure": f"{type(e).__name__}: {str(e)[:160]}"}]}
