"""The citation check (CONTRACT.md section 12). Every threshold in a rule must come from a column profile or a cited doc
passage. Code checks what it can: a number counts as traced if it appears in a passage the rule's comment cites, or in a
profile result the writer received for a column the rule touches. Everything else is listed as untraced, for the gate,
because code can't tell whether a number was actually reasoned from its source.

What the writer received is recomputed, not trusted: the trace says which columns it profiled and what it searched for,
and tools.profile and tools.rank are deterministic, so the same calls give the same results.
"""
import ast
import hashlib
import io
import json
import math
import re
import tokenize
from pathlib import Path

import pandas as pd

from datasentry.tools import profile, rank

ROOT = Path(__file__).resolve().parent.parent
ID_SHAPE = re.compile(r"(?<![\w-])(?:yellow-dd|green-dd|guide|pandera)-[A-Za-z0-9_-]*[A-Za-z0-9_]")
NUMBER = re.compile(r"(?<![\w.])-?\d+(?:\.\d+)?(?![\w])")
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}")


def _sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def _same(a, b):
    return math.isclose(float(a), float(b), rel_tol=1e-9, abs_tol=1e-9)


def _numbers_in(text):
    return [float(x) for x in NUMBER.findall(re.sub(r"(?<=\d),(?=\d{3})", "", text))]


def _is_check(call):
    f = call.func
    if isinstance(f, ast.Attribute) and isinstance(f.value, ast.Attribute) and f.value.attr == "Check":
        return True                                     # pa.Check.ge(...)
    if isinstance(f, ast.Attribute) and isinstance(f.value, ast.Name) and f.value.id == "Check":
        return True                                     # Check.ge(...)
    return (isinstance(f, ast.Attribute) and f.attr == "Check") or (isinstance(f, ast.Name) and f.id == "Check")


def constants(tree):
    """{name: value node} for top-level assignments (DATE_LOWER = pd.Timestamp("2025-01-01")), so a limit written as a
    constant is read as if its value were written in the check (found in yellow-v2-2, 2026-12-18)."""
    out = {}
    for n in getattr(tree, "body", []):
        if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name):
            out[n.targets[0].id] = n.value
        elif isinstance(n, ast.AnnAssign) and isinstance(n.target, ast.Name) and n.value is not None:
            out[n.target.id] = n.value
    return out


def _thresholds(call, consts=None):
    """Numbers (and date strings) written inside one rule, or in a top-level constant it uses; a rule's name or error
    text is not a threshold."""
    vals, seen = [], set()

    def visit(n):
        if isinstance(n, ast.Name) and consts and n.id in consts and n.id not in seen:
            seen.add(n.id)
            visit(consts[n.id])
            return
        if isinstance(n, ast.keyword):
            if n.arg not in ("name", "error", "title", "description"):
                visit(n.value)
            return
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, ast.USub) and isinstance(n.operand, ast.Constant) \
                and type(n.operand.value) in (int, float):
            vals.append(-n.operand.value)
            return
        if isinstance(n, ast.Constant):
            if type(n.value) in (int, float) or (isinstance(n.value, str) and DATE.match(n.value)):
                vals.append(n.value)
            return
        for c in ast.iter_child_nodes(n):
            visit(c)

    visit(call)
    return vals


def _comments(code):
    lines = {}
    try:
        for t in tokenize.generate_tokens(io.StringIO(code).readline):
            if t.type == tokenize.COMMENT:
                lines[t.start[0]] = t.string.lstrip("#").strip()
    except (tokenize.TokenError, IndentationError):
        pass
    return lines


def _comment_for(line, comments, src_lines):
    got = [comments[line]] if line in comments else []
    above, i = [], line - 1
    while i >= 1 and src_lines[i - 1].strip().startswith("#"):
        above.insert(0, comments.get(i, ""))
        i -= 1
    return " ".join(above + got).strip()


def _sources(profiles, columns):
    for c in columns:
        p = profiles.get(c)
        if not p:
            continue
        for k in ("min", "max"):
            if p.get(k) is not None:
                yield f"profile {c} {k}", p[k]
        for q, v in (p.get("quantiles") or {}).items():
            yield f"profile {c} quantile {q}", v
        for tv in p.get("top_values") or []:
            yield f"profile {c} top value", tv.get("value")


def _trace(value, cited, by_id, profiles, columns):
    for pid in cited:
        text = by_id[pid]["text"]
        if isinstance(value, str):
            if value[:10] in text:
                return f"passage {pid}"
        elif any(_same(value, n) for n in _numbers_in(text)):
            return f"passage {pid}"
    for label, v in _sources(profiles, columns):
        if v is None:
            continue
        if isinstance(value, str):
            if str(v)[:10] == value[:10]:
                return label
        else:
            try:
                if _same(value, v):
                    return label
            except (TypeError, ValueError):
                continue
    return None


def check(code, corpus, profiles, retrieved):
    """corpus: the run's passages; profiles: {column: profile result the writer received}; retrieved: passage ids
    search_docs returned to the writer."""
    try:
        tree = ast.parse(code)
    except SyntaxError as e:
        return {"error": f"checks.py does not parse: {e.msg} (line {e.lineno})", "rules": [], "untraced": []}
    by_id = {c["id"]: c for c in corpus or []}
    ids_longest_first = sorted(by_id, key=len, reverse=True)
    known_id = re.compile("|".join(rf"(?<![\w-]){re.escape(i)}(?![\w-])" for i in ids_longest_first)) \
        if by_id else None
    comments, src_lines = _comments(code), code.splitlines()
    consts = constants(tree)

    owner = {}                                          # a Check call inside a {"column": ...} entry belongs to it
    for d in ast.walk(tree):
        if isinstance(d, ast.Dict):
            for k, v in zip(d.keys, d.values):
                if isinstance(k, ast.Constant) and isinstance(k.value, str):
                    for n in ast.walk(v):
                        if isinstance(n, ast.Call):
                            owner[id(n)] = k.value
    known_cols = set(owner.values()) | set(profiles)

    rules, untraced = [], []
    for call in sorted((n for n in ast.walk(tree) if isinstance(n, ast.Call) and _is_check(n)),
                       key=lambda n: (n.lineno, n.col_offset)):
        if id(call) in owner:
            columns = [owner[id(call)]]
        else:
            columns = sorted({n.value for n in ast.walk(call) if isinstance(n, ast.Constant)
                              and isinstance(n.value, str) and n.value in known_cols})
        comment = _comment_for(call.lineno, comments, src_lines)
        cited = []
        if known_id:
            for m in known_id.findall(comment):
                if m not in cited:
                    cited.append(m)
        problems = []
        if not comment:
            problems.append("no comment saying what it protects against")
        for m in ID_SHAPE.findall(comment):
            if m not in by_id and f"cites {m}, which is not in the docs" not in problems:
                problems.append(f"cites {m}, which is not in the docs")
        for pid in cited:
            if pid not in retrieved:
                problems.append(f"cites {pid}, which the writer never retrieved")
        nums = []
        for v in _thresholds(call, consts):
            t = _trace(v, cited, by_id, profiles, columns)
            nums.append({"value": v, "traced_by": t})
            if t is None:
                untraced.append({"line": call.lineno, "rule": (ast.get_source_segment(code, call) or "")[:160],
                                 "column": columns[0] if len(columns) == 1 else (", ".join(columns) or None),
                                 "value": v})
        rules.append({"line": call.lineno, "rule": (ast.get_source_segment(code, call) or "")[:160],
                      "columns": columns, "comment": comment, "cited": cited, "numbers": nums, "problems": problems})
    return {"error": None, "rules": rules, "untraced": untraced,
            "problems": [{"line": r["line"], "problem": p} for r in rules for p in r["problems"]]}


def received(trace, upto_round, role="writer"):
    """Columns the writer profiled and searches it ran, in order, from rounds 1..upto_round (its session is resumed, so
    earlier rounds' results are still in front of it). Refused calls returned nothing and don't count."""
    cols, searches = [], []
    for e in trace:
        if e.get("role") != role or e.get("decision") != "allowed" or e.get("round", 0) > upto_round \
                or e.get("tool") not in ("profile_column", "search_docs"):
            continue
        try:                                            # older traces cut long arguments (plans, code), not these
            args = json.loads(e["args"]) if isinstance(e.get("args"), str) else (e.get("args") or {})
        except json.JSONDecodeError:
            continue
        if e["tool"] == "profile_column" and args.get("name") not in cols:
            cols.append(args.get("name"))
        elif e["tool"] == "search_docs":
            searches.append({"query": args.get("query", ""), "k": args.get("k", 5)})
    return cols, searches


def retrieved_ids(corpus, searches, version=1):
    got = []
    for s in searches:
        for r in rank(corpus, s["query"], s["k"], version=version):
            if r["id"] not in got:
                got.append(r["id"])
    return got


def for_round(run_dir, rnd, dev_clean, docs_index):
    run_dir = Path(run_dir)
    rdir = run_dir / f"round{rnd}"
    tf = run_dir / "trace.jsonl"
    trace = [json.loads(l) for l in tf.read_text().splitlines() if l.strip()] if tf.exists() else []
    cols, searches = received(trace, rnd)
    docs_index = Path(docs_index) if docs_index else None
    corpus = json.loads(docs_index.read_text()) if docs_index and docs_index.is_file() else []
    df = pd.read_parquet(dev_clean)
    profiles = {c: profile(df, c) for c in cols if c in df.columns}
    st = run_dir / "state.json"
    version = json.loads(st.read_text()).get("search_version", 1) if st.exists() else 1
    got = retrieved_ids(corpus, searches, version)
    rep = check((rdir / "checks.py").read_text(), corpus, profiles, set(got))
    idx = None
    if docs_index and docs_index.is_file():
        r = docs_index.resolve()
        idx = str(r.relative_to(ROOT)) if r.is_relative_to(ROOT) else docs_index.name
    out = {"round": rnd, "checks_sha256": _sha(rdir / "checks.py"), "docs_index": idx,
           "profiles_received": cols, "retrieved": got, **rep}
    (rdir / "citations.json").write_text(json.dumps(out, indent=1, default=str) + "\n")
    return out
