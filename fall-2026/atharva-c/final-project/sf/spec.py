"""Test specs: validation and the only SQL compiler (CONTRACT.md > Test specs).

A spec never carries SQL. Identifiers are checked against the table's columns,
literals by type, and expressions token by token against a small allow-list.
"""

from __future__ import annotations

import math
import re

TYPES = ("not_null", "unique_rows", "accepted_values", "range", "expression", "row_count")
ID_RE = re.compile(r"^[a-z0-9_]{1,48}$")
TS_RE = re.compile(r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}$")
STR_RE = re.compile(r"^[A-Za-z0-9 _.\-]{0,32}$")
NUMERIC = ("INTEGER", "BIGINT", "DOUBLE", "FLOAT", "DECIMAL", "SMALLINT", "TINYINT", "HUGEINT", "REAL")
FUNCS = {"abs", "coalesce", "epoch"}
WORDS = {"and", "or", "not", "is", "null"}
TOKEN = re.compile(r"\s*(?:(?P<num>\d+(?:\.\d+)?)|(?P<word>[A-Za-z_][A-Za-z0-9_]*)|(?P<op><=|>=|<>|!=|[-+*/()<>=,]))")


class SpecError(ValueError):
    pass


def _is_num(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def _literal(v, col_type: str):
    t = col_type.upper()
    if t.startswith("TIMESTAMP") or t == "DATE":
        if not isinstance(v, str) or not TS_RE.match(v):
            raise SpecError(f"timestamp literal must be 'YYYY-MM-DD HH:MM:SS', got {v!r}")
        return v
    if any(t.startswith(n) for n in NUMERIC):
        if not _is_num(v):
            raise SpecError(f"numeric literal must be a finite number, got {v!r}")
        return v
    if not isinstance(v, str) or not STR_RE.match(v):
        raise SpecError(f"string literal must match {STR_RE.pattern}, got {v!r}")
    return v


def _check_expr(expr: str, columns: dict) -> None:
    if not isinstance(expr, str) or not expr.strip() or len(expr) > 300:
        raise SpecError("expr must be a non-empty string of at most 300 characters")
    pos, depth = 0, 0
    while pos < len(expr):
        m = TOKEN.match(expr, pos)
        if not m or m.end() == pos:
            rest = expr[pos:].strip()
            if not rest:
                break
            raise SpecError(f"expr: character not allowed near {rest[:12]!r}")
        if m.group("word"):
            w = m.group("word")
            lw = w.lower()
            if w not in columns and lw not in WORDS and lw not in FUNCS:
                raise SpecError(f"expr: word {w!r} is not a column, keyword or allowed function")
        op = m.group("op")
        if op in ("-", "/", "*") and expr[m.end():m.end() + 1] in ("-", "*", "/") and op + expr[m.end()] in ("--", "/*", "*/"):
            raise SpecError("expr: comments are not allowed")
        if op == "(":
            depth += 1
        elif op == ")":
            depth -= 1
            if depth < 0:                                          # review finding 6: cannot close the template
                raise SpecError("expr: unbalanced parentheses")
        pos = m.end()
    if depth != 0:
        raise SpecError("expr: unbalanced parentheses")


def validate(spec: dict, columns: dict) -> dict:
    """Return a normalised copy, or raise SpecError naming the problem."""
    if not isinstance(spec, dict):
        raise SpecError("spec must be an object")
    s = dict(spec)
    if not isinstance(s.get("id"), str) or not ID_RE.match(s["id"]):
        raise SpecError(f"id must match {ID_RE.pattern}, got {s.get('id')!r}")
    t = s.get("type")
    if t not in TYPES:
        raise SpecError(f"type must be one of {TYPES}, got {t!r}")
    e = s.get("error_if", 0)
    if not isinstance(e, int) or isinstance(e, bool) or e < 0:
        raise SpecError(f"error_if must be an int >= 0, got {e!r}")
    s["error_if"] = e
    r = s.get("rationale", "")
    if not isinstance(r, str) or len(r) > 300:
        raise SpecError("rationale must be a string of at most 300 characters")
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in r):          # review finding 1: no newlines/escapes
        raise SpecError("rationale must not contain newlines or control characters")
    s["rationale"] = r
    keep = {"id", "type", "error_if", "rationale"}

    def col(key="column"):
        c = s.get(key)
        if c not in columns:
            raise SpecError(f"{key} {c!r} is not a column of the table")
        return c

    if t == "not_null":
        col(); keep |= {"column"}
    elif t == "unique_rows":
        cs = s.get("columns")
        if cs is not None:
            if not isinstance(cs, list) or not cs or any(c not in columns for c in cs):
                raise SpecError("columns must be a non-empty list of table columns")
            keep |= {"columns"}
    elif t == "accepted_values":
        c = col()
        vals = s.get("values")
        if not isinstance(vals, list) or not 1 <= len(vals) <= 64:
            raise SpecError("values must be a list of 1 to 64 literals")
        s["values"] = [_literal(v, columns[c]) for v in vals]
        keep |= {"column", "values"}
    elif t == "range":
        c = col()
        if s.get("min") is None and s.get("max") is None:
            raise SpecError("range needs min and/or max")
        for k in ("min", "max"):
            if s.get(k) is not None:
                s[k] = _literal(s[k], columns[c])
                keep.add(k)
        keep.add("column")
    elif t == "expression":
        _check_expr(s.get("expr"), columns)
        keep |= {"expr"}
    elif t == "row_count":
        if s.get("min") is None and s.get("max") is None:
            raise SpecError("row_count needs min and/or max")
        for k in ("min", "max"):
            if s.get(k) is not None:
                if not isinstance(s[k], int) or isinstance(s[k], bool) or s[k] < 0:
                    raise SpecError(f"row_count {k} must be an int >= 0")
                keep.add(k)
    return {k: s[k] for k in sorted(keep) if k in s}


def _q(name: str) -> str:
    return '"' + name.replace('"', '""') + '"'


def _lit_sql(v) -> str:
    if isinstance(v, str):
        if TS_RE.match(v):
            return f"TIMESTAMP '{v}'"
        return "'" + v + "'"          # STR_RE already excludes quotes
    return repr(float(v)) if isinstance(v, float) else str(int(v))


def compile_sql(s: dict, table: str, sandbox: bool = True) -> str:
    """SQL that returns one integer: the number of failing rows. Only called on validated specs.
    sandbox=False: for dbt and for display; `table` is used as written (e.g. {{ ref('trips') }}) and there is no _rid."""
    t = s["type"]
    T = _q(table) if sandbox else table
    if t == "not_null":
        return f"select count(*) from {T} where {_q(s['column'])} is null"
    if t == "unique_rows":
        cols = s.get("columns")
        sel = ", ".join(_q(c) for c in cols) if cols else ("* exclude (_rid)" if sandbox else "*")
        return f"select (select count(*) from {T}) - (select count(*) from (select distinct {sel} from {T}) as d)"
    if t == "accepted_values":
        vals = ", ".join(_lit_sql(v) for v in s["values"])
        c = _q(s["column"])
        return f"select count(*) from {T} where {c} is not null and {c} not in ({vals})"
    if t == "range":
        c = _q(s["column"])
        conds = []
        if "min" in s:
            conds.append(f"{c} < {_lit_sql(s['min'])}")
        if "max" in s:
            conds.append(f"{c} > {_lit_sql(s['max'])}")
        return f"select count(*) from {T} where {c} is not null and ({' or '.join(conds)})"
    if t == "expression":
        return f"select count(*) from {T} where not coalesce(({s['expr']}), true)"
    if t == "row_count":
        conds = []
        if "min" in s:
            conds.append(f"count(*) < {int(s['min'])}")
        if "max" in s:
            conds.append(f"count(*) > {int(s['max'])}")
        return f"select case when {' or '.join(conds)} then 1 else 0 end from {T}"
    raise SpecError(f"cannot compile type {t!r}")
