"""Clean-copy feedback (CONTRACT.md section 8, option A): which of the checks' rules flag rows of the development clean
copy, and how many (each rule named by its column and check, since two columns can share a check name), plus
column-level failures and crashes. Counts only, never row numbers, and nothing about planted
defects. The same content explain_clean.py gave the November runs, for any clean copy.
"""
import ast
import importlib.util
import re
import sys
from pathlib import Path

import pandas as pd
from pandera.errors import SchemaErrors

# ───────────────────────── the file-access guard (added after the independent review) ─────────────────────────
# Finding 1 of the review (2026-12-20, packet/09-audit-note.md): check_policy (loop.py) refuses a fixed list of names,
# so numpy and pandas functions it doesn't list (np.fromfile, np.save, .tofile, pd.io.common.os.*, ...) could read or
# write files, or reach the network, from inside the writer's tool server. loop.py is a scorer file an approval is
# bound to, so it stays as it is; this second guard runs after it, wherever the writer's code enters (write_checks)
# or is run for feedback (clean_flags). It is an allow-list: a module may only be used as module.<allowed name>.

PANDAS = {"Timestamp", "Timedelta", "NaT", "NA", "isna", "isnull", "notna", "notnull", "to_datetime", "to_numeric",
          "to_timedelta", "Series", "DataFrame", "Index", "api", "DatetimeTZDtype", "CategoricalDtype", "Int64Dtype",
          "Int32Dtype", "Float64Dtype", "StringDtype", "BooleanDtype", "Interval", "Period", "Categorical"}
NUMPY = {"isfinite", "isnan", "isinf", "isnat", "nan", "inf", "pi", "e", "abs", "absolute", "where", "isin", "all",
         "any", "logical_and", "logical_or", "logical_not", "floor", "ceil", "round", "rint", "sign", "clip", "maximum",
         "minimum", "isclose", "allclose", "number", "integer", "floating", "bool_", "int8", "int16", "int32", "int64",
         "uint8", "uint16", "uint32", "uint64", "float16", "float32", "float64", "datetime64", "timedelta64", "dtype",
         "issubdtype", "array", "asarray", "diff", "unique", "mod", "log", "log10", "sqrt", "exp", "max", "min", "sum",
         "mean", "median", "std", "nanmax", "nanmin"}
PANDERA = {"Check", "Column", "DataFrameSchema", "SeriesSchema", "Index", "MultiIndex", "Field", "DataFrameModel",
           "errors", "dtypes", "Bool", "Category", "Date", "DateTime", "Decimal", "Float", "Float16", "Float32",
           "Float64", "Int", "Int8", "Int16", "Int32", "Int64", "UInt8", "UInt16", "UInt32", "UInt64", "String",
           "Timedelta", "Object", "Complex", "Complex64", "Complex128"}
ALLOWED = {"pandas": PANDAS, "numpy": NUMPY, "pandera": PANDERA, "pandera.pandas": PANDERA,
           "re": None, "math": None, "datetime": None, "typing": None}       # None: any name the next two rules allow
IO_WORDS = re.compile(r"file|load|save|dump|read|write|open|spawn|exec|fork|system|popen|unlink|remove|rename|mkdir|"
                      r"rmdir|listdir|scandir|walk|glob|chdir|chmod|chown|symlink|kill|environ|getenv|putenv|socket|"
                      r"connect|url|request|pickle|marshal|subprocess|shutil|pathlib|builtins|importlib|ctypes", re.I)
IO_NAMES = {"io", "os", "sys", "path", "common", "lib", "core", "compat", "testing"}
FORBIDDEN_BARE = {"help", "memoryview"}


def _io_name(name):
    return name in IO_NAMES or bool(IO_WORDS.search(name))


def io_guard(code):
    """Violations of the file-access guard ([] = allowed). Run after check_policy, which already refuses syntax
    errors, other imports, open/eval/getattr and friends, dunder attributes, read_*/to_* calls and a few os names."""
    try:
        tree = ast.parse(code)
    except SyntaxError as e:
        return [f"syntax error: {e.msg} (line {e.lineno})"]
    v, alias = [], {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                alias[a.asname or a.name.split(".")[0]] = a.name if a.asname else a.name.split(".")[0]
        elif isinstance(node, ast.ImportFrom):
            mod = node.module or ""
            for a in node.names:
                allowed = ALLOWED.get(mod, set())
                if a.name == "*":
                    v.append(f"from {mod} import * is not allowed")
                elif _io_name(a.name) or (allowed is not None and a.name not in allowed):
                    v.append(f"from {mod} import {a.name} is not allowed")
    roots = {id(n.value) for n in ast.walk(tree) if isinstance(n, ast.Attribute)}
    for node in ast.walk(tree):
        if isinstance(node, ast.Name):
            if node.id.startswith("__") and node.id.endswith("__"):
                v.append(f"{node.id} is not allowed")
            elif node.id in FORBIDDEN_BARE:
                v.append(f"{node.id}() is not allowed")
            elif node.id in alias and id(node) not in roots:
                v.append(f"the module {node.id} may only be used as {node.id}.<name>, not passed around or stored")
        elif isinstance(node, ast.Attribute):
            if _io_name(node.attr):
                v.append(f".{node.attr} (file, network or process access) is not allowed")
            if id(node) in roots:                # an inner part of a longer chain: the outermost node checks it
                continue
            chain, n = [], node
            while isinstance(n, ast.Attribute):
                chain.append(n.attr)
                n = n.value
            if isinstance(n, ast.Name) and n.id in alias:
                chain.reverse()
                allowed = ALLOWED.get(alias[n.id], set())
                if not isinstance(node.ctx, ast.Load):
                    v.append(f"changing {n.id}.{'.'.join(chain)} is not allowed")
                elif allowed is not None and chain[0] not in allowed:
                    v.append(f"{n.id}.{chain[0]} is not on the allowed list")
                elif alias[n.id] == "pandas" and chain[0] == "api" and chain[1:2] != ["types"]:
                    v.append(f"{n.id}.api.{'.'.join(chain[1:2])} is not allowed (only {n.id}.api.types)")
    return sorted(set(v))


def clean_flags(checks, clean):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from loop import check_policy
    code = Path(checks).read_text()
    broken = check_policy(code)
    if broken:                                   # never run code that breaks the code policy (CONTRACT.md section 15)
        return {"distinct_rows_flagged": 0, "per_rule": [],
                "column_level": [{"column": "-", "check": "the code policy",
                                  "failure": "not run: " + "; ".join(broken)[:200]}]}
    guarded = io_guard(code)
    if guarded:                                  # nor code the file-access guard refuses (the review's finding 1)
        return {"distinct_rows_flagged": 0, "per_rule": [],
                "column_level": [{"column": "-", "check": "the file-access guard",
                                  "failure": "not run: refused by the file-access guard: " + "; ".join(guarded)[:200]}]}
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
