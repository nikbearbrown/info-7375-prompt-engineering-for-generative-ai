"""The headroom and date rule (CONTRACT.md section 12, version 2), and the rule reader the gate and write_checks share.

violations(code, dev_clean): what in a checks file breaks the version 2 rules ([] = allowed), one problem per rule:
  - headroom: an upper limit on a column, including the largest value in a list of allowed values, less than 25% above
    the largest value in the development clean copy;
  - date window: a date limit that is neither at least 365 days before the earliest date nor at least 365 days after
    the latest date in the development clean copy.
Limits inside custom checks are not examined by code; the gate shows them to Ethan. Lower limits are not affected.
uncommented(code): the lines of rules with no comment saying what they protect against.
fit_warnings(code, dev_clean): the gate's warnings section (added after the version 1 runs).
"""
import ast
import re

import pandas as pd

from datasentry.cite import _comment_for, _comments, _is_check, constants

FLOORS = {"ge", "gt", "greater_than", "greater_than_or_equal_to"}
CEILINGS = {"le", "lt", "less_than", "less_than_or_equal_to"}
SKIP_KW = {"name", "error", "title", "description", "ignore_na", "raise_warning", "element_wise"}


def _literal(n):
    try:
        return ast.literal_eval(n)
    except (ValueError, SyntaxError, TypeError):
        return ("code", ast.unparse(n))


_lit = _literal                            # the gate's name for it


def rules(code):
    """{rule: {...}} for one checks file. Value rules are keyed '<column>: <method>' ('<column>: <name>' for a custom
    check, 'table' for whole-table ones); each column also gets its nullable and unique settings (pandera's defaults are
    False when not written)."""
    tree = ast.parse(code)
    consts = constants(tree)              # a limit in a top-level constant counts as written in the check

    def _lit(n):
        return _literal(consts[n.id] if isinstance(n, ast.Name) and n.id in consts else n)

    owner, out = {}, {}
    for d in ast.walk(tree):
        if isinstance(d, ast.Dict):
            for k, v in zip(d.keys, d.values):
                if isinstance(k, ast.Constant) and isinstance(k.value, str):
                    for n in ast.walk(v):
                        if isinstance(n, ast.Call):
                            owner.setdefault(id(n), k.value)
                    if isinstance(v, ast.Call) and getattr(v.func, "attr", getattr(v.func, "id", "")) == "Column":
                        kw = {x.arg: _lit(x.value) for x in v.keywords}
                        out[f"{k.value}: nullable"] = {"method": "nullable", "args": [kw.get("nullable", False)], "kwargs": {}}
                        out[f"{k.value}: unique"] = {"method": "unique", "args": [kw.get("unique", False)], "kwargs": {}}
    for n in ast.walk(tree):
        if isinstance(n, ast.Call) and getattr(n.func, "attr", getattr(n.func, "id", "")) == "DataFrameSchema":
            for x in n.keywords:
                if x.arg == "unique":
                    out["table: unique"] = {"method": "table_unique", "args": [_lit(x.value)], "kwargs": {}}
    for call in sorted((n for n in ast.walk(tree) if isinstance(n, ast.Call) and _is_check(n)),
                       key=lambda n: (n.lineno, n.col_offset)):
        col = owner.get(id(call), "table")
        f = call.func
        custom = not (isinstance(f, ast.Attribute) and (getattr(f.value, "attr", None) == "Check"
                                                        or getattr(f.value, "id", None) == "Check"))
        if custom:
            nm = next((x.value.value for x in call.keywords if x.arg == "name" and isinstance(x.value, ast.Constant)), None)
            method, label = "custom", nm or ast.unparse(call)[:80]
        else:
            method = label = f.attr
        key, i = f"{col}: {label}", 2
        while key in out:
            key, i = f"{col}: {label} #{i}", i + 1
        out[key] = {"method": method, "args": [_lit(a) for a in call.args],
                    "kwargs": {x.arg: _lit(x.value) for x in call.keywords if x.arg not in SKIP_KW},
                    "src": ast.unparse(call) if custom else None}
    return out


def _num(x):
    return x if isinstance(x, (int, float)) and not isinstance(x, bool) else None


HEADROOM = 0.05          # a ceiling less than 5% above the development maximum has no real headroom
FITTED_DAYS = 31         # a date bound within a month of the development data's own dates is fitted to it
RANGE = {"in_range", "between"}


def _when(x):
    """A date bound as a Timestamp: pd.Timestamp("..."), Timestamp("...") or a plain date string; else None."""
    if isinstance(x, tuple) and x[:1] == ("code",):
        m = re.search(r"Timestamp\(\s*['\"]([^'\"]+)['\"]", x[1])
        x = m.group(1) if m else None
    if not isinstance(x, str):
        return None
    try:
        return pd.Timestamp(x)
    except (ValueError, TypeError):
        return None


def _arg(r, pos, names):
    return r["args"][pos] if len(r["args"]) > pos else next((r["kwargs"][n] for n in names if n in r["kwargs"]), None)


def _limits(r):
    """(floor, ceiling) of one rule, either one None."""
    m = r["method"]
    if m in RANGE:
        return _arg(r, 0, ("min_value",)), _arg(r, 1, ("max_value",))
    if m in FLOORS:
        return _arg(r, 0, ("min_value", "value")), None
    if m in CEILINGS:
        return None, _arg(r, 0, ("max_value", "value"))
    return None, None


def fit_warnings(code, df):
    """Two things in the checks that tie them to the development month, for the person at the gate to judge:
    - a date window: any date bound on a date column (a later month's table falls outside it); called fitted when a
      bound is within FITTED_DAYS of the development data's own first or last date;
    - no headroom: an upper limit on a number column that is less than HEADROOM above the development maximum.
    Custom checks are not examined. Unreadable code gives no warnings (the citation check reports it)."""
    try:
        found = rules(code)
    except SyntaxError:
        return []
    out = []
    for key, r in found.items():
        col = key.split(": ", 1)[0]
        if col not in df.columns or r["method"] == "custom":
            continue
        s = df[col].dropna()
        lo, hi = _limits(r)
        if pd.api.types.is_datetime64_any_dtype(s) and len(s):
            a, b = _when(lo), _when(hi)
            if a is None and b is None:
                continue
            first, last = s.min(), s.max()
            gaps = ([(first - a).days] if a is not None else []) + ([(b - last).days] if b is not None else [])
            fitted = any(g <= FITTED_DAYS for g in gaps)
            window = f"{a.date() if a is not None else 'any time'} to {b.date() if b is not None else 'any time'}"
            after = f"; a table from after {b.date()} will be flagged ({(b - last).days} days after the development " \
                    f"data ends)" if b is not None else ""
            out.append({"kind": "date window", "column": col, "rule": key, "fitted": fitted,
                        "text": f"{key}: dates must fall from {window}; the development data runs {first} to {last}"
                                f"{after}" + (". FITTED to the development month" if fitted else "")})
        elif pd.api.types.is_numeric_dtype(s) and len(s) and _num(hi) is not None:
            top = float(s.max())
            if hi < top + HEADROOM * abs(top) or hi <= top:
                out.append({"kind": "no headroom", "column": col, "rule": key, "limit": hi, "development_max": top,
                            "text": f"{key}: the upper limit {hi} is {'below' if hi < top else 'at or just above'} the "
                                    f"largest value in the development clean copy ({top}); a normal later month can "
                                    f"go past it"})
    return out


# ───────────────────────── version 2's rule ─────────────────────────

HEADROOM_RULE = 0.25     # every upper limit at least 25% above the development maximum (Ethan, 2026-12-18)
DATE_DAYS = 365          # every date limit at least 365 days outside the development data's dates (Ethan, 2026-12-18)


def _upper(r):
    if r["method"] == "isin":
        vals = r["args"][0] if r["args"] else r["kwargs"].get("allowed_values")
        nums = [v for v in vals if _num(v) is not None] if isinstance(vals, (list, tuple, set)) else []
        return max(nums) if nums else None
    return _limits(r)[1]


def violations(code, df):
    try:
        found = rules(code)
    except SyntaxError:
        return []
    dts = [c for c in df.columns if pd.api.types.is_datetime64_any_dtype(df[c]) and df[c].notna().any()]
    first = min(df[c].min() for c in dts) if dts else None
    last = max(df[c].max() for c in dts) if dts else None
    gap = pd.Timedelta(days=DATE_DAYS)
    out = []
    for key, r in found.items():
        col = key.split(": ", 1)[0]
        if col not in df.columns or r["method"] in ("custom", "nullable", "unique", "table_unique"):
            continue
        s = df[col].dropna()
        if not len(s):
            continue
        if pd.api.types.is_datetime64_any_dtype(s):
            bounds = [b for b in map(_when, _limits(r)) if b is not None]
            try:
                bad = [b for b in bounds if not (b <= first - gap or b >= last + gap)]
            except TypeError:                     # a time zone the data doesn't have: shown to Ethan instead
                bad = []
            if bad:
                out.append({"kind": "date window", "column": col, "rule": key,
                            "text": f"{key}: the date limit {bad[0]} is within {DATE_DAYS} days of the development "
                                    f"data ({first} to {last}); a date limit must be at least {DATE_DAYS} days before "
                                    f"the earliest date or at least {DATE_DAYS} days after the latest"})
        elif pd.api.types.is_numeric_dtype(s):
            hi = _upper(r)
            if _num(hi) is None:
                continue
            top = float(s.max())
            need = top + HEADROOM_RULE * abs(top)
            if hi < need:
                out.append({"kind": "headroom", "column": col, "rule": key, "limit": hi, "development_max": top,
                            "text": f"{key}: the upper limit {hi} is less than 25% above the largest value in the "
                                    f"development clean copy ({top}); it must be at least {round(need, 4)}"})
    return out


def uncommented(code):
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return []
    comments, src = _comments(code), code.splitlines()
    return sorted({n.lineno for n in ast.walk(tree)
                   if isinstance(n, ast.Call) and _is_check(n) and not _comment_for(n.lineno, comments, src)})
