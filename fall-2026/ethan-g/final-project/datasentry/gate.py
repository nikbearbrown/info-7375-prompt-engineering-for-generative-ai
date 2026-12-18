"""The human gate (CONTRACT.md section 14). One gate, at the end of a run that met the pass line.

    .venv/bin/python -m datasentry.gate runs/<run>             # in your own terminal: see everything, then decide
    .venv/bin/python -m datasentry.gate --verify approved/<run>/approval.json   # does an approval still count?

What it shows: the scorecard (development, and yellow October 2026 scored before the gate), the checks and the diff
against the last approved checks, the sources and untraced thresholds, the defect plan with "not applicable" first, the
agreement report, and every rule dropped or loosened during the run with the writer's stated reason.
Added after the runs (2026-12-18): warnings about date windows in the checks and upper limits with no headroom over
the development maximum, the two ways the checks fitted the development month in final-2.

What a decision is bound to: the checks' sha256, the plan's sha256, the data hashes (development clean copy and
plantings, and the yellow October set), the scorer's git commit, the contract's sha256, the two model ids, the run id,
and the sha256 of the exact view that was shown. Any change to any of them means the approval no longer counts.

Only a person can decide: the gate refuses to open without a terminal or inside a Claude Code session, and an approval
needs the first 8 characters of the checks' sha256 typed back. Nothing is applied, sent or published: approved checks
are copied to approved/<run>/ next to the approval record, and every decision goes to approved/gate-log.jsonl.
"""
import argparse
import ast
import datetime as dt
import difflib
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pandas as pd

from datasentry import exam, run
from datasentry.cite import _is_check
from datasentry.score import score

ROOT = run.ROOT
CONTRACT = ROOT / "CONTRACT.md"
APPROVED = ROOT / "approved"
DEV_CLEAN = ROOT / "data" / "clean.parquet"
HELDOUT = ROOT / "data" / "heldout" / run.HELDOUT_BEFORE_GATE
SCORER_FILES = ("datasentry/score.py", "score_checks.py", "datasentry/exam.py", "loop.py")
DECISIONS = ("approve", "refuse", "defer")
PROBE_SEED = 25
TRIES = 3


class GateRefused(Exception):
    pass


def _sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def _rel(p):
    r = Path(p).resolve()
    return str(r.relative_to(ROOT)) if r.is_relative_to(ROOT) else str(p)


def _files(d):
    d = Path(d)
    return {str(f.relative_to(d)): _sha(f) for f in sorted(d.rglob("*")) if f.is_file() and "__pycache__" not in f.parts}


def _heldout_hashes(h):
    h = Path(h)
    out = {"clean.parquet": _sha(h / "clean.parquet")} if (h / "clean.parquet").exists() else {}
    out.update({f"planted/{k}": v for k, v in _files(h / "planted").items()} if (h / "planted").exists() else {})
    return out


def _state(run_dir):
    return json.loads((Path(run_dir) / "state.json").read_text())


def run_clean_copy(run_dir, given=None):
    """The development clean copy to bind to: the one given, else the one the run recorded, else data/clean.parquet."""
    if given:
        return Path(given)
    p = _state(run_dir).get("dev_clean")
    if not p:
        return DEV_CLEAN
    return Path(p) if Path(p).is_absolute() else ROOT / p


def _scored_before_gate(state):
    """Whether this run's table has a held-out set scored before the gate (yellow: October; green: none)."""
    return bool(run.TABLES[state.get("table", "yellow")]["heldout_before_gate"])


def _final_round(state):
    return state.get("final_round") or (state["rounds"][-1]["round"] if state.get("rounds") else None)


def scorer_version():
    """(commit, problem). The scorer is the four files that decide a verdict: score.py, score_checks.py, exam.py
    (the answer-key loader) and loop.py (the code policy, which the scorer applies before running any checks)."""
    try:
        git = lambda *a: subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
        dirty = git("status", "--porcelain", "--", *SCORER_FILES)
        commit = git("log", "-1", "--format=%H", "--", *SCORER_FILES)
    except (OSError, subprocess.CalledProcessError):
        return None, "git is not available, so the scorer's version is unknown"
    if not commit:
        return None, "the scorer files have no commit"
    if dirty:
        return commit, "the scorer has uncommitted changes (" + dirty.replace("\n", ", ") + ")"
    return commit, None


# ───────────────────────── what a decision is bound to ─────────────────────────

def bindings(run_dir, dev_clean, heldout_dir, contract, checks_file=None):
    run_dir = Path(run_dir)
    state = _state(run_dir)
    rnd = _final_round(state)
    checks = Path(checks_file) if checks_file else run_dir / f"round{rnd}" / "checks.py"
    plan = json.loads((run_dir / "exam" / "plan.json").read_text())
    data = {"dev_clean": _sha(dev_clean), "dev_planted_25": _files(run_dir / "exam" / "planted-25"),
            "dev_planted_99": _files(run_dir / "exam" / "planted-99")}
    if _scored_before_gate(state):
        data["yellow_october"] = _heldout_hashes(heldout_dir)
    return {"run_id": state["run_id"], "final_round": rnd,
            "checks_sha256": _sha(checks) if checks.exists() else None,
            "plan_sha256": exam.plan_sha256(plan),
            "data": data,
            "scorer_commit": scorer_version()[0],
            "contract_sha256": _sha(contract),
            "models": state["models"]}


def preconditions(run_dir, state, b, manifest):
    run_dir = Path(run_dir)
    rnd, why = b["final_round"], []
    frozen = run_dir / f"round{rnd}" / "frozen.json"
    recorded = next((r.get("checks_sha256") for r in state.get("rounds", []) if r.get("round") == rnd), None)
    if not frozen.exists() or json.loads(frozen.read_text()).get("checks_sha256") != b["checks_sha256"] \
            or recorded != b["checks_sha256"]:
        why.append(f"round {rnd}'s checks changed after the round was frozen")
    if state.get("dev_clean_sha256") != b["data"]["dev_clean"]:
        why.append("the development data differs from the data this run used")
    if state.get("plan_sha256") != b["plan_sha256"]:
        why.append("the plan differs from the one this run used")
    if state.get("contract_sha256") != b["contract_sha256"]:
        why.append("the contract changed since this run; rerun under the current contract")
    commit, problem = scorer_version()
    if problem:
        why.append(problem)
    hs = run_dir / f"heldout-{run.HELDOUT_BEFORE_GATE}.json"
    if not _scored_before_gate(state):
        pass                                          # green: nothing is scored before its gate
    elif not hs.exists():
        why.append("the yellow October result is missing from the run")
    elif json.loads(hs.read_text()).get("checks_sha256") != b["checks_sha256"]:
        why.append("the yellow October result was scored with different checks")
    if manifest is not None and _scored_before_gate(state):
        want = {k: v for k, v in manifest.items() if not k.startswith("raw/")}     # what it was scored on
        bad = sorted(k for k in set(want) | set(b["data"]["yellow_october"])
                     if want.get(k) != b["data"]["yellow_october"].get(k))
        if bad:
            why.append("the frozen yellow October set differs from heldout/MANIFEST.json: " + ", ".join(bad))
    return why


# ───────────────────────── the agreement report ─────────────────────────

def _verdict_word(v):
    return {"CAUGHT": "flags it", "PARTLY CAUGHT": "partly", "MISSED": "allows it"}.get(v, "error")


def _probe_columns(df, op, unit):
    if op == "order_violation":                                  # start column first: the one that is usually earlier
        a, b = unit
        return [a, b] if (df[a] <= df[b]).mean() >= 0.5 else [b, a]
    return list(unit)


def agreement(run_dir, dev_clean):
    """For every place the library fits: did the planner call it a defect, and do the writer's final checks flag it?
    Planted units use the harness's seed-25 score; the rest are probed with plantings made only for this report, in
    gate/, never in the exam. Read together with the frozen October result, never on its own (section 16)."""
    run_dir = Path(run_dir)
    state = _state(run_dir)
    rnd = _final_round(state)
    checks = run_dir / f"round{rnd}" / "checks.py"
    plan = json.loads((run_dir / "exam" / "plan.json").read_text())
    df = pd.read_parquet(dev_clean)
    fits = exam.fitting_units(exam.column_kinds(df))
    planted = {(p["op"], exam._unit(p["op"], p["columns"])): p.get("reason") for p in plan["plantings"]}
    na = {(e["op"], exam._unit(e["op"], e["columns"])): e.get("reason") for e in plan.get("not_applicable", [])}
    harness = json.loads((run_dir / f"round{rnd}" / "harness-score-25.json").read_text())
    seen = {(p["op"], exam._unit(p["op"], p["columns"])): p["verdict"] for p in harness["plantings"]}

    probes = [(op, tuple(u)) for op, us in fits.items() for u in us if (op, tuple(u)) not in planted]
    probed = {}
    if probes:
        pdir = run_dir / "gate" / f"probe-{PROBE_SEED}"
        if pdir.exists():
            shutil.rmtree(pdir)
        exam.plant_units(df, [{"op": op, "columns": _probe_columns(df, op, u)} for op, u in probes], PROBE_SEED, pdir)
        res = score(checks, dev_clean, pdir)
        probed = {(p["op"], exam._unit(p["op"], p["columns"])): p["verdict"] for p in res["plantings"]}

    units = []
    for op, us in fits.items():
        for u in us:
            key = (op, tuple(u))
            if key in planted:
                who, why, v, src = "a defect", planted[key], seen.get(key), "development planting, seed 25"
            else:
                who = "not a defect" if key in na else "not mentioned"
                why, v, src = na.get(key), probed.get(key), f"probe, seed {PROBE_SEED}"
            w = _verdict_word(v)
            agree = None if who == "not mentioned" else (w == "flags it") == (who == "a defect") and w != "partly"
            units.append({"op": op, "columns": list(u), "planner": who, "planner_reason": why, "writer": w,
                          "source": src, "agree": agree})

    cols = {}
    for x in units:
        for c in x["columns"] or ["table"]:
            s = cols.setdefault(c, {"decided": 0, "agree": 0})
            if x["agree"] is not None:
                s["decided"] += 1
                s["agree"] += int(x["agree"])
    hs = run_dir / f"heldout-{run.HELDOUT_BEFORE_GATE}.json"
    misses = {}
    if hs.exists():
        for p in json.loads(hs.read_text())["plantings"]:
            if p["verdict"] != "CAUGHT":
                for c in p["columns"] or ["table"]:
                    misses.setdefault(c, []).append(p["id"])
    warnings = []
    for c, ids in misses.items():
        both = [x for x in units if (x["columns"] or ["table"]).count(c) and x["planner"] == "not a defect"
                and x["writer"] == "allows it"]
        if both:
            warnings.append({"column": c, "frozen_misses": ids,
                             "both_said_not_a_defect": [f"{x['op']} on {', '.join(x['columns']) or 'table'}" for x in both]})
    out = {"final_round": rnd, "units": units, "columns": cols, "frozen_misses": misses, "warnings": warnings}
    (run_dir / "gate").mkdir(exist_ok=True)
    (run_dir / "gate" / "agreement.json").write_text(json.dumps(out, indent=1) + "\n")
    return out


# ───────────────────────── dropped or loosened rules ─────────────────────────

FLOORS = {"ge", "gt", "greater_than", "greater_than_or_equal_to"}
CEILINGS = {"le", "lt", "less_than", "less_than_or_equal_to"}
SKIP_KW = {"name", "error", "title", "description", "ignore_na", "raise_warning", "element_wise"}


def _lit(n):
    try:
        return ast.literal_eval(n)
    except (ValueError, SyntaxError, TypeError):
        return ("code", ast.unparse(n))


def rules(code):
    """{rule: {...}} for one checks file. Value rules are keyed '<column>: <method>' ('<column>: <name>' for a custom
    check, 'table' for whole-table ones); each column also gets its nullable and unique settings (pandera's defaults are
    False when not written)."""
    tree = ast.parse(code)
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


def _bound(r, pos, names):
    v = r["args"][pos] if len(r["args"]) > pos else next((r["kwargs"][n] for n in names if n in r["kwargs"]), None)
    return _num(v)


def _change(a, b):
    """'loosened', 'changed', or None (the same, or tighter)."""
    if a == b:
        return None
    m = a["method"]
    if m != b["method"]:
        return "changed"
    if m == "nullable":
        return "loosened" if (not a["args"][0]) and b["args"][0] else None
    if m == "unique":
        return "loosened" if a["args"][0] and not b["args"][0] else None
    if m in FLOORS or m in CEILINGS:
        x, y = _bound(a, 0, ("min_value", "max_value", "value")), _bound(b, 0, ("min_value", "max_value", "value"))
        if x is None or y is None:
            return "changed"
        return "loosened" if (y < x if m in FLOORS else y > x) else None
    if m == "in_range":
        lo = (_bound(a, 0, ("min_value",)), _bound(b, 0, ("min_value",)))
        hi = (_bound(a, 1, ("max_value",)), _bound(b, 1, ("max_value",)))
        if None in lo + hi:
            return "changed"
        wider, narrower = lo[1] < lo[0] or hi[1] > hi[0], lo[1] > lo[0] or hi[1] < hi[0]
        return "changed" if wider and narrower else ("loosened" if wider else None)
    if m in ("isin", "notin"):
        try:
            x, y = set(a["args"][0]), set(b["args"][0])
        except (TypeError, IndexError):
            return "changed"
        if m == "isin":
            return "loosened" if y > x else (None if y < x else "changed")
        return "loosened" if y < x else (None if y > x else "changed")
    return "changed"


# ───────────────────────── fitted to the development month? ─────────────────────────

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


def _reply(run_dir, rnd):
    f = Path(run_dir) / f"writer-round{rnd}-stream.jsonl"
    if f.exists():
        for line in reversed(f.read_text().splitlines()):
            if line.strip().startswith("{"):
                e = json.loads(line)
                if e.get("type") == "result" and e.get("result"):
                    return e["result"][:1500]
    sf = Path(run_dir) / "state.json"
    if sf.exists():
        for c in json.loads(sf.read_text()).get("calls", []):
            if c.get("role") == "writer" and c.get("round") == rnd and c.get("reply"):
                return c["reply"]
    return "no reply was recorded for this round"


def rule_changes(run_dir):
    run_dir = Path(run_dir)
    rounds = sorted(int(p.name[5:]) for p in run_dir.glob("round*") if p.name[5:].isdigit()
                    and (p / "checks.py").exists())
    out = []
    for prev, cur in zip(rounds, rounds[1:]):
        try:
            a = rules((run_dir / f"round{prev}" / "checks.py").read_text())
            b = rules((run_dir / f"round{cur}" / "checks.py").read_text())
        except SyntaxError:
            continue
        for key, r in a.items():
            ch = "dropped" if key not in b else _change(r, b[key])
            if ch:
                out.append({"round": cur, "rule": key, "change": ch, "before": _show(r), "after": _show(b.get(key)),
                            "reason": _reply(run_dir, cur)})
    return out


def _show(r):
    if r is None:
        return None
    if r.get("src"):
        return r["src"]
    args = [repr(x) if not (isinstance(x, tuple) and x[:1] == ("code",)) else x[1] for x in r["args"]]
    args += [f"{k}={v!r}" for k, v in r["kwargs"].items()]
    return f"{r['method']}({', '.join(args)})"


# ───────────────────────── the view ─────────────────────────

def _last_approved(approved_dir, columns, run_id):
    f = Path(approved_dir) / "gate-log.jsonl"
    if not f.exists():
        return None
    for line in reversed(f.read_text().splitlines()):
        r = json.loads(line)
        if r.get("decision") == "approve" and r.get("table_columns") == columns and r["run_id"] != run_id:
            c = Path(approved_dir) / r["run_id"] / "checks.py"
            if c.exists():
                return r["run_id"], c.read_text()
    return None


def _score_lines(s):
    c = s["clean"]
    return [f"caught {s['caught']}/{s['total']}; clean copy: {'pass' if c['pass'] else 'FAIL'} "
            f"({c['flagged_rows']} good rows flagged, {len(c['column_failures'])} column failures, "
            f"{len(c['crashed_checks'])} crashed checks{', error: ' + c['error'] if c.get('error') else ''})"] + \
           [f"  - {p['verdict']}: {p['op']} on {', '.join(p['columns']) or 'the table'}" for p in s["plantings"]
            if p["verdict"] != "CAUGHT"]


def view(run_dir, dev_clean, heldout_dir, contract, approved_dir):
    run_dir = Path(run_dir)
    state = _state(run_dir)
    rnd = _final_round(state)
    rdir = run_dir / f"round{rnd}"
    code = (rdir / "checks.py").read_text()
    plan = json.loads((run_dir / "exam" / "plan.json").read_text())
    columns = list(pd.read_parquet(dev_clean).columns)
    b = bindings(run_dir, dev_clean, heldout_dir, contract)
    L = [f"# Gate: {state['run_id']}", "",
         f"Stopped: {state.get('stop_reason')}. Models: planner {state['models']['planner']}, writer "
         f"{state['models']['writer']}. Final round: {rnd} of {state.get('max_writer_rounds')}.",
         f"Development clean copy: {_rel(dev_clean)} (sha256 {b['data']['dev_clean'][:12]}…).", ""]

    L += ["## Scorecard", "", f"Development, round {rnd}:"]
    for seed in run.SEEDS:
        f = rdir / f"harness-score-{seed}.json"
        L += [f"- seed {seed}: " + "\n".join(_score_lines(json.loads(f.read_text())))] if f.exists() else \
             [f"- seed {seed}: not scored"]
    hs = run_dir / f"heldout-{run.HELDOUT_BEFORE_GATE}.json"
    if not _scored_before_gate(state):
        L += ["", "Frozen green October 2026 is scored only after approval (contract section 16), so no held-out "
                  "result is shown at this gate: development results only."]
    else:
        L += ["", "Frozen yellow October 2026, scored before this gate. It is not unseen: it is shown here and may be "
                  "used to refuse."]
        L += ["- " + "\n".join(_score_lines(json.loads(hs.read_text())))] if hs.exists() else \
             ["- not scored: the pass line was not met"]

    L += ["", f"## The checks (round {rnd}, sha256 {b['checks_sha256']})", "", "```python", code.rstrip(), "```", ""]
    last = _last_approved(approved_dir, columns, state["run_id"])
    if last:
        diff = difflib.unified_diff(last[1].splitlines(), code.splitlines(), f"approved/{last[0]}/checks.py",
                                    f"round{rnd}/checks.py", lineterm="")
        L += [f"Diff against the last approved checks ({last[0]}):", "", "```diff", *diff, "```", ""]
    else:
        L += ["No earlier approved checks for this table, so there is no diff.", ""]

    L += ["## Sources and untraced thresholds", ""]
    cf = rdir / "citations.json"
    if cf.exists():
        c = json.loads(cf.read_text())
        cited = sorted({p for r in c.get("rules", []) for p in r.get("cited", [])})
        L += [f"- passages cited: {', '.join(cited) or 'none'}",
              f"- passages the writer retrieved: {', '.join(c.get('retrieved', [])) or 'none'}",
              f"- columns the writer profiled: {', '.join(c.get('profiles_received', [])) or 'none'}"]
        traced = [(r["line"], n["value"], n["traced_by"]) for r in c.get("rules", []) for n in r["numbers"] if n["traced_by"]]
        L += [f"- traced: line {ln}: {v} from {t}" for ln, v, t in traced]
        L += [f"- UNTRACED (judge these yourself): line {u['line']}: {u['value']} in {u['rule']}" for u in c["untraced"]] \
            or ["- untraced thresholds: none"]
        L += [f"- problem: line {p['line']}: {p['problem']}" for p in c.get("problems", [])]
    else:
        L += ["- no citation record for this round"]

    L += ["", "## Date windows and limits with no headroom (added after the runs)", "",
          "Computed by code from the final checks and the development clean copy. A date window or a limit at the "
          "development maximum fits this month and may flag a normal later month. Judge each one."]
    L += [f"- WARNING: {w['text']}" for w in fit_warnings(code, pd.read_parquet(dev_clean))] or \
         ["- none: no date bound and every upper limit has headroom"]

    L += ["", f"## The defect plan (sha256 {b['plan_sha256']})", "", f"### Not applicable ({len(plan.get('not_applicable', []))})"]
    L += [f"- {e['op']} on {', '.join(e['columns']) or 'the table'}: {e.get('reason')}" for e in plan.get("not_applicable", [])] \
        or ["- none"]
    by_op = {}
    for p in plan["plantings"]:
        by_op.setdefault(p["op"], []).append(", ".join(p["columns"]) or "the table")
    L += ["", f"### Planted ({len(plan['plantings'])}), by defect type"] + [f"- {op}: {'; '.join(cs)}" for op, cs in by_op.items()]
    L += ["", "### The planner's reading of each column"] + \
         [f"- {c}: {s.get('meaning')}. Invalid: {s.get('invalid')}." for c, s in plan.get("spec", {}).items()]

    a = agreement(run_dir, dev_clean)
    L += ["", "## Agreement report", "",
          "Computed by code. High agreement is not a success on its own; a frozen miss on a column where both agents "
          "said 'not a defect' is a warning (a shared blind spot).", "",
          "| defect | columns | planner | writer's checks | agree | from |", "|---|---|---|---|---|---|"]
    L += [f"| {x['op']} | {', '.join(x['columns']) or 'table'} | {x['planner']} | {x['writer']} | "
          f"{'-' if x['agree'] is None else ('yes' if x['agree'] else 'NO')} | {x['source']} |" for x in a["units"]]
    L += ["", "By column: " + "; ".join(f"{c} {s['agree']}/{s['decided']}" for c, s in a["columns"].items())]
    L += [f"- WARNING: {w['column']}: frozen miss ({', '.join(w['frozen_misses'])}) and both agents said not a defect: "
          f"{'; '.join(w['both_said_not_a_defect'])}" for w in a["warnings"]] or ["- no shared-blind-spot warning"]

    L += ["", "## Dropped or loosened rules", ""]
    ch = rule_changes(run_dir)
    L += [f"- round {c['round']}: {c['rule']} {c['change'].upper()}: {c['before']} -> {c['after'] or 'removed'}\n"
          f"  writer's stated reason: {c['reason']}" for c in ch] or ["- none during this run"]
    try:
        final = rules(code)
        covers = lambda c, k, v: (k.startswith(f"{c}: ") and v["method"] not in ("nullable", "unique")) or \
            (k.startswith("table: ") and v["method"] == "custom" and (f'"{c}"' in (v["src"] or "") or f"'{c}'" in (v["src"] or "")))
        bare = [c for c in columns if not any(covers(c, k, v) for k, v in final.items())]
    except SyntaxError:
        bare = []
    L += [f"- columns with no value rule in the final checks: {', '.join(bare) or 'none'}"]

    L += ["", "## What your decision will be bound to", "", "```json", json.dumps(b, indent=1), "```", ""]
    return "\n".join(L)


# ───────────────────────── deciding ─────────────────────────

def _ask(ask, prompt, ok):
    for _ in range(TRIES):
        a = (ask(prompt) or "").strip()
        if ok(a):
            return a
    raise GateRefused(f"refused: no usable answer after {TRIES} tries; nothing was recorded")


def open_gate(run_dir, ask, is_tty, env, out, dev_clean=None, heldout_dir=HELDOUT, manifest=None,
              contract=CONTRACT, approved_dir=APPROVED):
    if not is_tty:
        raise GateRefused("refused: the gate runs only in your own terminal, typed by you (no terminal is attached)")
    if env.get("CLAUDECODE") or env.get("CLAUDE_CODE_ENTRYPOINT"):
        raise GateRefused("refused: this is a Claude Code session; the gate runs only in your own terminal, so no "
                          "agent can approve its own work")
    run_dir, approved_dir = Path(run_dir), Path(approved_dir)
    state = _state(run_dir)
    dev_clean = run_clean_copy(run_dir, dev_clean)
    if state.get("stop_reason") != "pass line met":
        raise GateRefused(f"refused: nothing to approve: this run stopped with '{state.get('stop_reason')}'; the gate is "
                          f"only for a run that met the pass line")
    b = bindings(run_dir, dev_clean, heldout_dir, contract)
    why = preconditions(run_dir, state, b, manifest)
    if why:
        raise GateRefused("refused: " + "; ".join(why))
    text = view(run_dir, dev_clean, heldout_dir, contract, approved_dir)
    stamp = dt.datetime.now().strftime("%Y-%m-%d_%H%M%S")
    vf = run_dir / "gate" / f"view-{stamp}.md"
    vf.parent.mkdir(exist_ok=True)
    vf.write_text(text)
    out(text)
    out(f"\n(this view is saved as {vf})\n")

    decision = _ask(ask, "Decision (approve / refuse / defer): ", lambda a: a.lower() in DECISIONS).lower()
    reason = _ask(ask, "Your reason, in your own words: ", bool)
    influenced = None
    if decision == "approve":
        typed = (ask(f"Type the first 8 characters of the checks' sha256 ({b['checks_sha256'][:8]}) to confirm: ")
                 or "").strip()
        if typed != b["checks_sha256"][:8]:
            raise GateRefused("refused: the characters typed don't match the checks' sha256; nothing was recorded")
    elif _scored_before_gate(state):
        yn = _ask(ask, "Did the yellow October result influence this decision? (y/n): ",
                  lambda a: a.lower() in ("y", "n", "yes", "no"))
        influenced = yn.lower().startswith("y")

    rec = {"time": dt.datetime.now().astimezone().isoformat(timespec="seconds"), "run_id": state["run_id"],
           "run_dir": _rel(run_dir), "decision": decision, "reason": reason, "yellow_october_influenced": influenced,
           "bound_to": b, "view_file": _rel(vf), "view_sha256": _sha(vf), "table_columns": list(pd.read_parquet(dev_clean).columns),
           "decided_in": "a terminal, not a Claude Code session"}
    approved_dir.mkdir(parents=True, exist_ok=True)
    with open(approved_dir / "gate-log.jsonl", "a") as f:
        f.write(json.dumps(rec) + "\n")
    if decision == "approve":
        d = approved_dir / state["run_id"]
        d.mkdir(exist_ok=True)
        shutil.copyfile(run_dir / f"round{b['final_round']}" / "checks.py", d / "checks.py")
        (d / "approval.json").write_text(json.dumps(rec, indent=1) + "\n")
    out(f"recorded: {decision} for {state['run_id']} in {approved_dir / 'gate-log.jsonl'}")
    return rec


def _flat(d, pre=""):
    out = {}
    for k, v in d.items():
        if isinstance(v, dict) and k != "models":
            out.update(_flat(v, f"{pre}{k}."))
        else:
            out[f"{pre}{k}"] = v
    return out


def verify(record, dev_clean=None, heldout_dir=HELDOUT, contract=CONTRACT, approved_dir=APPROVED, manifest=None):
    """What has changed since this approval ([] = it still counts)."""
    if record.get("decision") != "approve":
        return ["this record is not an approval"]
    b = record["bound_to"]
    run_dir = Path(record["run_dir"]) if Path(record["run_dir"]).is_absolute() else ROOT / record["run_dir"]
    copy = Path(approved_dir) / record["run_id"] / "checks.py"
    if not copy.exists():
        return ["checks_sha256: the approved copy of the checks is missing"]
    now = bindings(run_dir, run_clean_copy(run_dir, dev_clean), heldout_dir, contract, checks_file=copy)
    was, cur = _flat(b), _flat(now)
    short = lambda v: (v[:12] + "…") if isinstance(v, str) and len(v) > 12 else v
    changes = [f"{k}: approved with {short(was.get(k))}, now {short(cur.get(k))}"
               for k in sorted(set(was) | set(cur)) if was.get(k) != cur.get(k)]
    problem = scorer_version()[1]
    if problem:
        changes.append(f"scorer: {problem}")
    if manifest is not None and "yellow_october" in now["data"]:
        bad = [k for k, v in now["data"]["yellow_october"].items() if manifest.get(k) != v]
        changes += [f"data.yellow_october.{k}: differs from heldout/MANIFEST.json" for k in bad]
    return changes


def live_manifest():
    m = json.loads((ROOT / "heldout" / "MANIFEST.json").read_text())
    s = next(x for x in m["sets"] if x["name"] == run.HELDOUT_BEFORE_GATE)
    return {k: v for k, v in s["sha256"].items() if not k.startswith("raw/")}


def main(argv=None):
    ap = argparse.ArgumentParser(description="The human gate. Run it yourself, in your own terminal.")
    ap.add_argument("run_dir", nargs="?")
    ap.add_argument("--verify", help="an approval.json: does that approval still count?")
    a = ap.parse_args(argv)
    try:
        if a.verify:
            ch = verify(json.loads(Path(a.verify).read_text()), manifest=live_manifest())
            print("the approval still counts" if not ch else "the approval no longer counts:\n- " + "\n- ".join(ch))
            return 0 if not ch else 1
        if not a.run_dir:
            ap.error("give a run folder, or --verify approved/<run>/approval.json")
        open_gate(a.run_dir, ask=input, is_tty=sys.stdin.isatty() and sys.stdout.isatty(), env=os.environ, out=print,
                  manifest=live_manifest())
        return 0
    except GateRefused as e:
        print(e)
        return 1


if __name__ == "__main__":
    sys.exit(main())
