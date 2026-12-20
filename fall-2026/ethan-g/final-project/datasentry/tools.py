"""The two agents' tools (CONTRACT.md sections 3, 10, 11, 15). Plain functions behind one gate, so every rule is enforced
in code and tested without a model; datasentry/server.py exposes them as MCP tools.

Every call passes the gate in this order, and is written to trace.jsonl either way:
  1. the tool must be one of this agent's tools;
  2. it is counted (a refused call still counts) and refused once its own limit or the total is used up;
  3. no argument (other than a plan or checks code, which have their own checks) may name a held-out, planted,
     answer-key or exam path, or a path outside the run; a word that is exactly one of the table's own column names is
     not held against it (a column called planted_area is a column, not a path);
  4. the tool's own rule.
The writer's configuration has no exam path, so no writer tool can reach the plan, the spec or the answer key.
"""
import hashlib
import json
import re
import sys
import time
import warnings
from pathlib import Path

import pandas as pd
from pandas.api import types as pdt

from datasentry import exam
from datasentry.feedback import clean_flags, io_guard

# pandera's own deprecation notices (a pandas concat inside its error formatter) are noise in the run, gate and tool
# processes, which all import this module. The scorer files never silence anything.
warnings.filterwarnings("ignore", category=FutureWarning, module=r"pandera(\.|$)")

TOOLS = {"planner": ("read_schema", "profile_column", "search_docs", "submit_plan"),
         "writer": ("profile_column", "search_docs", "write_checks", "run_dev_scorer", "read_dev_report",
                    "submit_for_review")}
LIMITS = {"planner": {"read_schema": 2, "profile_column": 10, "search_docs": 10, "submit_plan": 1, "_total": 25},
          "writer": {"profile_column": 20, "search_docs": 10, "write_checks": 3, "run_dev_scorer": 3,
                     "read_dev_report": 3, "submit_for_review": 1, "_total": 40}}
FORBIDDEN = re.compile(r"held[-_ ]?out|planted|answer[-_ ]?key|(^|[\\/])exam([\\/]|$)|\.\.[\\/]|^\s*[/~]", re.I)
UNCHECKED_ARGS = {"plan", "code"}       # checked by the plan check and the code policy instead


class ToolRefused(Exception):
    pass


def _strings(x):
    if isinstance(x, str):
        yield x
    elif isinstance(x, dict):
        for v in x.values():
            yield from _strings(v)
    elif isinstance(x, (list, tuple)):
        for v in x:
            yield from _strings(v)


def _args(args):
    """Every argument, whole (the trace used to cut them at 300 characters)."""
    return json.dumps(args, default=str)


def _guarded(s, columns):
    """Whether the guard words or paths appear in s once words that are exactly a column name are set aside.
    columns is called only when a guard word appears."""
    if not FORBIDDEN.search(s):
        return False
    cols = columns()
    return bool(FORBIDDEN.search(" ".join(w for w in re.split(r"[\s,]+", s) if w not in cols)))


def _sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


SEARCH_VERSIONS = (1, 2)
_STEMMER = []


def tokens(text, version=1):
    """The words search_docs compares.
    version 1: lowercase runs of letters and digits.
    version 2: the same, plus a joined form of each hyphenated or underscored word (drop-off, drop_off -> dropoff),
               then the standard Snowball English stemmer on every word (reports, reported -> report)."""
    t = text.lower()
    if version == 1:
        return re.findall(r"[a-z0-9]+", t)
    if version != 2:
        raise ValueError(f"unknown search version {version!r}; there are {SEARCH_VERSIONS}")
    words = []
    for w in re.findall(r"[a-z0-9]+(?:[-_][a-z0-9]+)*", t):
        parts = re.split(r"[-_]", w)
        words += parts + (["".join(parts)] if len(parts) > 1 else [])
    if not _STEMMER:
        import snowballstemmer
        _STEMMER.append(snowballstemmer.stemmer("english"))
    return [_STEMMER[0].stemWord(w) for w in words]


def rank(chunks, query, k=5, version=1):
    """BM25 ranking behind search_docs; datasentry/recall.py measures this same function."""
    from rank_bm25 import BM25Okapi
    if version not in SEARCH_VERSIONS:
        raise ValueError(f"unknown search version {version!r}; there are {SEARCH_VERSIONS}")
    tok = lambda t: tokens(t, version)
    scores = BM25Okapi([tok(c["text"]) for c in chunks]).get_scores(tok(query))
    best = sorted(range(len(chunks)), key=lambda i: -scores[i])[:k]
    return [{"id": chunks[i]["id"], "source": chunks[i]["source"], "text": chunks[i]["text"],
             "score": round(float(scores[i]), 3)} for i in best if scores[i] > 0]


def profile(df, name):
    """profile_column's result; datasentry/cite.py recomputes what the writer received with this same function."""
    if name not in df.columns:
        raise ToolRefused(f"column {name!r} is not in the schema")
    s = df[name]
    p = {"column": name, "type": str(s.dtype), "rows_in_sample": int(len(s)), "nulls": int(s.isna().sum()),
         "distinct": int(s.nunique())}
    if pdt.is_numeric_dtype(s) or pdt.is_datetime64_any_dtype(s):
        q = s.dropna().quantile([0.0, 0.01, 0.25, 0.5, 0.75, 0.99, 1.0])
        fmt = (lambda v: str(v)) if pdt.is_datetime64_any_dtype(s) else (lambda v: round(float(v), 4))
        p.update(min=fmt(q.iloc[0]), max=fmt(q.iloc[-1]),
                 quantiles={str(k): fmt(v) for k, v in q.iloc[1:-1].items()})
    else:
        p.update(min=None, max=None, quantiles={})
    p["top_values"] = [{"value": str(v), "count": int(n)} for v, n in s.value_counts().head(5).items()]
    return p


class Tools:
    def __init__(self, cfg):
        self.cfg = dict(cfg)
        self.role = cfg["role"]
        if self.role not in TOOLS:
            raise ValueError(f"unknown role {self.role!r}")
        lower = cfg.get("limits") or {}              # a configuration may tighten the contract's budget, never raise it
        self.limits = {k: min(v, lower.get(k, v)) for k, v in LIMITS[self.role].items()}
        self.run_dir = Path(cfg["run_dir"])
        rnd = cfg.get("round", 0)
        self.usage_file = self.run_dir / (f"usage-writer-round{rnd}.json" if self.role == "writer" else "usage-planner.json")

    # the gate
    def call(self, tool, args=None):
        args = dict(args or {})
        entry = {"time": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "role": self.role, "round": self.cfg.get("round", 0),
                 "tool": tool, "args": _args(args)}
        refused, result = None, None
        usage = json.loads(self.usage_file.read_text()) if self.usage_file.exists() else {}
        usage["_total"] = usage.get("_total", 0) + 1
        if tool not in TOOLS[self.role]:
            refused = f"tool {tool!r} is not allowed for the {self.role}"
        elif tool == "search_docs" and self.cfg.get("ablation"):
            refused = "search_docs is switched off for the ablation run"
        else:
            usage[tool] = usage.get(tool, 0) + 1
            if usage[tool] > self.limits[tool]:
                refused = f"budget: {tool} may be called {self.limits[tool]} times, and that is used up"
            elif usage["_total"] > self.limits["_total"]:
                refused = f"budget: the {self.limits['_total']} tool calls allowed are used up"
            elif any(_guarded(s, self._columns) for k, v in args.items() if k not in UNCHECKED_ARGS
                     for s in _strings(v)):
                refused = "forbidden: an argument names a held-out, planted, answer-key, exam or outside path"
        self.usage_file.parent.mkdir(parents=True, exist_ok=True)
        self.usage_file.write_text(json.dumps(usage) + "\n")
        if not refused:
            try:
                result = getattr(self, "_" + tool)(**args)
            except ToolRefused as e:
                refused = str(e)
            except TypeError as e:
                refused = f"bad arguments: {e}"
            except Exception as e:                   # a harness error: recorded, counted, never hidden
                error = f"{type(e).__name__}: {str(e)[:200]}"
                entry.update(decision="error", reason=error, result_bytes=0)
                with open(self.cfg["trace"], "a") as f:
                    f.write(json.dumps(entry) + "\n")
                return {"ok": False, "error": "the tool failed; the failure is recorded for the person running this "
                                              "system"}
        entry.update(decision="refused" if refused else "allowed", reason=refused,
                     result_bytes=0 if refused else len(json.dumps(result, default=str)))
        with open(self.cfg["trace"], "a") as f:
            f.write(json.dumps(entry) + "\n")
        return {"ok": False, "refused": refused} if refused else {"ok": True, "result": result}

    def _columns(self):
        """The development table's column names, read from the file's schema only when the guard needs them."""
        if not hasattr(self, "_cols"):
            try:
                import pyarrow.parquet as pq
                self._cols = set(pq.read_schema(self.cfg["dev_clean"]).names)
            except (KeyError, OSError):
                self._cols = set()
        return self._cols

    # shared reading tools
    def _dev(self):
        return pd.read_parquet(self.cfg["dev_clean"])

    def _read_schema(self):
        return {c: str(t) for c, t in self._dev().dtypes.items()}

    def _profile_column(self, name):
        return profile(self._dev(), name)

    def _search_docs(self, query, k=5):
        if not isinstance(k, int) or not 1 <= k <= 5:
            raise ToolRefused("k must be a whole number from 1 to 5")
        idx = Path(self.cfg.get("docs_index", ""))
        if not idx.is_file():
            raise ToolRefused("there is no documentation index for this table")
        return rank(json.loads(idx.read_text()), query, k, version=self.cfg.get("search_version", 1))

    # the planner
    def _submit_plan(self, plan):
        d = Path(self.cfg["exam_dir"])
        d.mkdir(parents=True, exist_ok=True)
        if self.cfg.get("plan_kind") == "extras":
            from datasentry.extras import check_extras
            reasons = check_extras(plan, exam.column_kinds(self._dev()))
        else:
            reasons = exam.check_plan(plan, exam.column_kinds(self._dev()))
        (d / "plan.json").write_text(json.dumps(plan, indent=1) + "\n")
        (d / "plan-check.json").write_text(json.dumps(
            {"accepted": not reasons, "reasons": reasons, "plan_sha256": exam.plan_sha256(plan)}, indent=1) + "\n")
        return {"accepted": not reasons, "reasons": reasons}

    # the writer
    def _round(self):
        d = Path(self.cfg["round_dir"])
        d.mkdir(parents=True, exist_ok=True)
        return d

    def _write_checks(self, code):
        d = self._round()
        if (d / "frozen.json").exists():
            raise ToolRefused("this round's checks were submitted for review and are frozen")
        sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
        from loop import check_policy
        v = check_policy(code)
        if v:
            raise ToolRefused("refused by the code policy: " + "; ".join(v))
        g = io_guard(code)                             # the review's finding 1: file, network and process calls
        if g:
            raise ToolRefused("refused by the file-access guard: " + "; ".join(g))
        if self.cfg.get("version", 1) >= 2:            # version 2's rules (CONTRACT.md section 12)
            from datasentry import limits
            bare = limits.uncommented(code)
            if bare:
                raise ToolRefused("refused: every rule needs a comment saying what it protects against; no comment "
                                  "for the rule on line " + ", ".join(map(str, bare)))
            bad = limits.violations(code, self._dev())
            if bad:
                raise ToolRefused("refused by the headroom and date rule: " + "; ".join(
                    f"{b['kind']}: {b['text']}" for b in bad))
        (d / "checks.py").write_text(code)
        return {"written": "checks.py", "sha256": _sha(d / "checks.py")}

    def _run_dev_scorer(self):
        d = self._round()
        if not (d / "checks.py").exists():
            raise ToolRefused("no checks have been written this round")
        rep = clean_flags(d / "checks.py", self.cfg["dev_clean"])
        rep["checks_sha256"] = _sha(d / "checks.py")
        (d / "dev-report.json").write_text(json.dumps(rep, indent=1) + "\n")
        return {"distinct_rows_flagged": rep["distinct_rows_flagged"], "rules_that_flagged": len(rep["per_rule"]),
                "column_level_failures": len(rep["column_level"])}

    def _read_dev_report(self):
        f = self._round() / "dev-report.json"
        if not f.exists():
            raise ToolRefused("run the development scorer first")
        rep = json.loads(f.read_text())
        return {k: rep[k] for k in ("distinct_rows_flagged", "per_rule", "column_level")}

    def _submit_for_review(self):
        d = self._round()
        if not (d / "checks.py").exists():
            raise ToolRefused("no checks have been written this round")
        sha = _sha(d / "checks.py")
        (d / "frozen.json").write_text(json.dumps({"checks_sha256": sha}) + "\n")
        return {"checks_sha256": sha}
