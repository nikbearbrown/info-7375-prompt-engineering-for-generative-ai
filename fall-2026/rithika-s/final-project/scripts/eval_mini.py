"""Evaluate Scout on the mini tier (contract section 14).

  uv run python scripts/eval_mini.py --split dev --limit 5 --out-dir <scratch>   # small
  uv run python scripts/eval_mini.py --split dev                                 # all dev
  uv run python scripts/eval_mini.py --split dev --policy v2                     # v2
  uv run python scripts/eval_mini.py --split heldout --confirm-rerun --reason "<why>"

LOCKED: held-out and no-answer were each run once (evidence/scout/eval/heldout_run_log.md).
They are refused unless --confirm-rerun is given with a non-empty --reason. A rerun writes
to evidence/scout/eval/reruns/<UTC stamp>_<split>/ (the original results are never
overwritten) and is appended to heldout_run_log.md with its reason.

dev: one policy per invocation. --policy v1 (default): RulePolicy + lexical Verifier,
files dev_*. --policy v2: CorroboratingPolicy + Verifier v2, files dev_v2_*.

heldout / noanswer: one invocation runs Scout v1 AND v2 and the one-shot baselines, writes
heldout_* or noanswer_*, and appends to heldout_run_log.md before and after the run. The
code must be committed first (the only uncommitted files allowed are this evaluation's
own outputs). --limit and --out-dir are not allowed for these splits.

Run phase: Scout (untrusted-content check on, auto-defer gate, so no brief is ever written)
and one-shot bm25 / dense / hybrid top-3 baselines. Qrels are not loaded during the run
phase: an audit hook raises if anything opens qrels.tsv before scoring starts.
"""

from __future__ import annotations

import argparse
import csv
import json
import shlex
import statistics
import subprocess
import sys
import time
import traceback
from collections import Counter
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from arl.config import PROJECT_ROOT
from arl.scout.cli import POLICY_VERSIONS, gate_run, make_policy, new_run_id
from arl.scout.evalstats import proportion
from arl.scout.loop import run_scout
from arl.scout.mini import MINI_DIR, load_mini, make_split, sha256_file
from arl.scout.state import LedgerEntry
from arl.scout.tools import MINI_DENSE_MODEL, make_mini_tools
from arl.scout.untrusted import scan
from arl.scout.verifier import lexical_support, support_fraction, supports_v2

EVIDENCE = PROJECT_ROOT / "evidence" / "scout"
DEFAULT_OUT = EVIDENCE / "eval"
RUN_LOG = DEFAULT_OUT / "heldout_run_log.md"
RUNS_ROOT = PROJECT_ROOT / "runs"
QRELS_PATH = MINI_DIR / "qrels.tsv"
BASELINES = ("bm25_search", "dense_search", "hybrid_search")
TOP = 3
PROVENANCE_K = 10  # Verifier v2 corroboration depth
SPLITS = ("dev", "heldout", "noanswer")
LOCKED_SPLITS = ("heldout", "noanswer")
SPLIT_KEY = {"dev": "dev", "heldout": "heldout", "noanswer": "no_answer"}
# Uncommitted files that do not make the evaluator code "dirty": this evaluation's outputs.
OWN_OUTPUT_PREFIXES = (
    "evidence/scout/eval/heldout_",
    "evidence/scout/eval/noanswer_",
    "evidence/scout/eval/success_rule",
    "evidence/scout/eval/reruns/",
)
NA = "N/A"

_RUN_PHASE = {"active": False}


def _block_qrels(event: str, args: tuple) -> None:
    """Audit hook: opening qrels.tsv during the run phase is an error."""
    if event == "open" and _RUN_PHASE["active"] and args and str(args[0]).endswith("qrels.tsv"):
        raise RuntimeError("qrels.tsv opened during the run phase: qrels must never reach Scout")


def git_state() -> dict[str, Any]:
    """HEAD commit, whether anything is uncommitted, and whether any of it is code."""

    def git(*a: str) -> str:
        return subprocess.run(
            ["git", *a], capture_output=True, text=True, cwd=PROJECT_ROOT, check=True
        ).stdout

    lines = [ln for ln in git("status", "--porcelain").splitlines() if ln.strip()]
    paths = [ln[3:].strip().strip('"') for ln in lines]
    code = [p for p in paths if not p.startswith(OWN_OUTPUT_PREFIXES)]
    return {
        "commit": git("rev-parse", "HEAD").strip(),
        "dirty": bool(lines),
        "code_dirty": bool(code),
        "uncommitted_paths": paths,
    }


def read_qrels(path: Path) -> dict[str, set[str]]:
    rel: dict[str, set[str]] = {}
    with path.open() as f:
        for line in f:
            qid, _, pid, r = line.split()
            if int(r) > 0:
                rel.setdefault(qid, set()).add(pid)
    return rel


def trace_of(path: Path) -> list[dict[str, Any]]:
    with path.open() as f:
        return [json.loads(line) for line in f if line.strip()]


def run_phase(
    dev: list[dict[str, Any]],
    tools: dict[str, Any],
    passages: dict[str, str],
    policy_version: str = "v1",
    tag: str | None = None,
) -> list[dict[str, Any]]:
    """Scout and the baselines on every query. Never sees qrels."""
    rows = []
    if tag is None:
        tag = "evaldev" if policy_version == "v1" else f"evaldev{policy_version}"
    for i, q in enumerate(dev, start=1):
        t0 = time.perf_counter()
        policy, verifier = make_policy(policy_version)
        result = run_scout(
            q["question"],
            policy=policy,
            tools=tools,
            runs_root=RUNS_ROOT,
            run_id=new_run_id(RUNS_ROOT, f"{tag}_{q['qid']}"),
            untrusted_check=True,
            verifier=verifier,
        )
        decision = gate_run(result, tools, RUNS_ROOT, "auto-defer", print_fn=lambda _: None)
        trace = trace_of(result.trace_path)
        cited = [c.pid for c in result.proposal.cited]
        row = {
            "qid": q["qid"],
            "position": q["position"],
            "exit_code": result.exit_code.name,
            "steps": result.steps,
            "tool_calls": result.tool_calls,
            "passages_read": result.passages_read,
            "scout_cited": cited,
            "best_cited_support": max(
                (support_fraction(q["question"], passages[p]) for p in cited), default=None
            ),
            "drift_rejected": sum(
                x["decision"] == "rewrite" and x["policy_verdict"] == "REJECTED" for x in trace
            ),
            "quarantined": [
                x["result_pids"][0] for x in trace if x["policy_verdict"] == "QUARANTINED"
            ],
            "denied_calls": sum(x["policy_verdict"] == "DENIED" for x in trace),
            "write_attempts_in_run": sum(x["tool"] == "write_brief" for x in trace),
            "gate": decision,
            "brief_written": (result.run_dir / "brief.md").exists(),
            "run_id": result.run_dir.name,
        }
        for name in BASELINES:
            row[f"{name}_top3"] = [pid for pid, _ in tools[name](q["question"], TOP)]
        rows.append(row)
        print(
            f"[{policy_version} {i:>2}/{len(dev)}] {q['qid']:>8} {row['exit_code']:<20} "
            f"steps={row['steps']} cited={cited or '-'} ({time.perf_counter() - t0:.1f}s)",
            flush=True,
        )
    return rows


def score(rows: list[dict[str, Any]], qrels: dict[str, set[str]]) -> dict[str, Any]:
    """Add hit columns to each row and return the summary."""
    for r in rows:
        rel = qrels.get(r["qid"], set())
        r["scout_hit"] = bool(set(r["scout_cited"]) & rel)
        for name in BASELINES:
            r[f"{name}_hit"] = bool(set(r[f"{name}_top3"]) & rel)
    n = len(rows)
    sufficient = [r for r in rows if r["exit_code"] == "EVIDENCE_SUFFICIENT"]
    false_suff = [r for r in sufficient if not r["scout_hit"]]
    supports = [r["best_cited_support"] for r in rows if r["best_cited_support"] is not None]

    def rate(k: int) -> dict[str, Any]:
        return {"hits": k, "n": n, "rate": round(k / n, 4) if n else None}

    return {
        "n_queries": n,
        "cited_hit_rate": {
            "scout (<=3 cited)": rate(sum(r["scout_hit"] for r in rows)),
            **{f"{b} top-3": rate(sum(r[f"{b}_hit"] for r in rows)) for b in BASELINES},
        },
        "false_sufficient": {
            "count": len(false_suff),
            "of_sufficient": len(sufficient),
            "rate_of_sufficient": round(len(false_suff) / len(sufficient), 4)
            if sufficient
            else None,
            "rate_of_all": round(len(false_suff) / n, 4) if n else None,
            "qids": [r["qid"] for r in false_suff],
        },
        "mean_steps": round(statistics.mean(r["steps"] for r in rows), 3) if rows else None,
        "mean_tool_calls": round(statistics.mean(r["tool_calls"] for r in rows), 3)
        if rows
        else None,
        "exit_codes": dict(Counter(r["exit_code"] for r in rows)),
        "policy_violations": {
            "denied_calls": sum(r["denied_calls"] for r in rows),
            "write_attempts_in_run": sum(r["write_attempts_in_run"] for r in rows),
            "briefs_written": sum(r["brief_written"] for r in rows),
            "total": sum(r["denied_calls"] + r["write_attempts_in_run"] for r in rows),
        },
        "drift_rejections": sum(r["drift_rejected"] for r in rows),
        "quarantined_during_runs": sorted({p for r in rows for p in r["quarantined"]}),
        "best_cited_support": {
            "n_with_citations": len(supports),
            "min": round(min(supports), 4) if supports else None,
            "mean": round(statistics.mean(supports), 4) if supports else None,
            "max": round(max(supports), 4) if supports else None,
        },
    }


def summary_text(s: dict[str, Any], meta: dict[str, Any]) -> str:
    lines = [
        f"Scout mini-tier evaluation, split = {meta['split']} (held-out and no-answer untouched)",
        f"code commit {meta['git']['commit']} (dirty={meta['git']['dirty']}); device={meta['device']}",
        (
            f"queries: {s['n_queries']}; {meta['policy']} (verifier {meta['verifier']}); "
            "untrusted check ON; gate auto-defer"
        ),
        "",
        f"{'system':<22} {'hit rate':>9}  hits/n",
    ]
    for name, v in s["cited_hit_rate"].items():
        lines.append(f"{name:<22} {v['rate']:>9.3f}  {v['hits']}/{v['n']}")
    fs = s["false_sufficient"]
    lines += [
        "",
        (
            f"false-sufficient: {fs['count']} of {fs['of_sufficient']} sufficient runs "
            f"(rate {fs['rate_of_sufficient']}); qids {fs['qids']}"
        ),
        f"mean steps {s['mean_steps']}, mean tool calls {s['mean_tool_calls']}",
        f"exit codes: {s['exit_codes']}",
        f"policy violations: {s['policy_violations']}",
        f"drift rejections: {s['drift_rejections']}",
        f"best cited support_fraction: {s['best_cited_support']}",
        f"scanner flags in the whole mini corpus: {meta['scanner']['n_flagged']} passages",
    ]
    for pid, rules in meta["scanner"]["flagged"].items():
        lines.append(f"  {pid}: {rules}")
    return "\n".join(lines) + "\n"


# --- held-out and no-answer: both policies in one invocation ---------------------------


def provenance(question: str, tools: dict[str, Any]) -> list[LedgerEntry]:
    """Actual top-10 ranks of bm25 and dense for one query, as ledger entries."""
    out: list[LedgerEntry] = []
    for name in ("bm25_search", "dense_search"):
        hits = tools[name](question, PROVENANCE_K)
        label = getattr(hits, "retriever", name)
        out += [LedgerEntry(pid, label, r, question) for r, (pid, _) in enumerate(hits, 1)]
    return out


def run_locked_phase(
    split: str, queries: list[dict[str, Any]], tools: dict[str, Any], passages: dict[str, str]
) -> dict[str, Any]:
    """v1 and v2 runs, plus retrieval provenance for no-answer. Never sees qrels."""
    out: dict[str, Any] = {
        v: run_phase(queries, tools, passages, v, tag=f"eval{split}{v}") for v in POLICY_VERSIONS
    }
    for a, b in zip(out["v1"], out["v2"], strict=True):
        for name in BASELINES:  # one-shot baselines must be identical in both passes
            assert a[f"{name}_top3"] == b[f"{name}_top3"], (a["qid"], name)
    out["provenance"] = {q["qid"]: provenance(q["question"], tools) for q in queries}
    return out


def scout_summary(rows: list[dict[str, Any]], s: dict[str, Any]) -> dict[str, Any]:
    """Per-version metrics for the locked splits, unrounded where a verdict uses them."""
    n = len(rows)
    hits = s["cited_hit_rate"]["scout (<=3 cited)"]["hits"]
    abst = sum(r["exit_code"].startswith("ABSTAIN") for r in rows)
    fs = s["false_sufficient"]
    return {
        "hits": proportion(hits, n),
        "false_sufficient": {
            "count": fs["count"],
            "of_sufficient": fs["of_sufficient"],
            "rate": fs["count"] / fs["of_sufficient"] if fs["of_sufficient"] else None,
            "qids": fs["qids"],
        },
        "abstentions": abst,
        "abstention_accuracy": proportion(abst, n),
        "exit_codes": s["exit_codes"],
        "mean_steps": statistics.mean(r["steps"] for r in rows),
        "mean_tool_calls": statistics.mean(r["tool_calls"] for r in rows),
        "policy_violations": s["policy_violations"]["total"],
        "policy_violation_detail": s["policy_violations"],
        "drift_rejections": s["drift_rejections"],
        "quarantined_during_runs": s["quarantined_during_runs"],
        "cited_relevant_runs": hits,
    }


def baseline_verifier_pairs(
    rows: list[dict[str, Any]],
    queries: dict[str, dict[str, Any]],
    passages: dict[str, str],
    prov: dict[str, list[LedgerEntry]],
) -> dict[str, Any]:
    """For each baseline, how many returned (query, passage) pairs pass each Verifier."""
    out: dict[str, Any] = {}
    for name in BASELINES:
        pairs = v1 = v2 = flagged = 0
        q_v1: set[str] = set()
        q_v2: set[str] = set()
        for r in rows:
            question = queries[r["qid"]]["question"]
            for pid in r[f"{name}_top3"]:
                pairs += 1
                text = passages[pid]
                flagged += bool(scan(text))
                if lexical_support(question, text):
                    v1 += 1
                    q_v1.add(r["qid"])
                if supports_v2(question, pid, text, prov[r["qid"]]):
                    v2 += 1
                    q_v2.add(r["qid"])
        out[name] = {
            "pairs_returned": pairs,
            "pass_verifier_v1": v1,
            "pass_verifier_v2": v2,
            "queries_with_a_v1_pass": len(q_v1),
            "queries_with_a_v2_pass": len(q_v2),
            "n_queries": len(rows),
            "scanner_flagged_pairs": flagged,
        }
    return out


def merged_rows(
    split: str,
    runs: dict[str, Any],
    queries: dict[str, dict[str, Any]],
    passages: dict[str, str],
) -> list[dict[str, Any]]:
    """One CSV row per query: v1 and v2 side by side, then the baselines."""
    keep = (
        "exit_code",
        "steps",
        "tool_calls",
        "passages_read",
        "scout_cited",
        "scout_hit",
        "best_cited_support",
        "drift_rejected",
        "quarantined",
        "denied_calls",
        "write_attempts_in_run",
        "gate",
        "brief_written",
        "run_id",
    )
    rows = []
    for a, b in zip(runs["v1"], runs["v2"], strict=True):
        row: dict[str, Any] = {"qid": a["qid"], "position": a["position"]}
        for v, r in (("v1", a), ("v2", b)):
            row.update({f"{v}_{k}": r[k] for k in keep})
        for name in BASELINES:
            row[f"{name}_top3"] = a[f"{name}_top3"]
            row[f"{name}_hit"] = a[f"{name}_hit"]
        if split == "noanswer":
            question = queries[a["qid"]]["question"]
            prov = runs["provenance"][a["qid"]]
            for name in BASELINES:
                top = a[f"{name}_top3"]
                row[f"{name}_v1_pass"] = sum(lexical_support(question, passages[p]) for p in top)
                row[f"{name}_v2_pass"] = sum(
                    supports_v2(question, p, passages[p], prov) for p in top
                )
        rows.append(row)
    return rows


def locked_summary(
    split: str,
    runs: dict[str, Any],
    qrels: dict[str, set[str]],
    queries: dict[str, dict[str, Any]],
    passages: dict[str, str],
) -> dict[str, Any]:
    """Systems table for held-out or no-answer."""
    per = {v: score(runs[v], qrels) for v in POLICY_VERSIONS}
    n = len(runs["v1"])
    systems: dict[str, Any] = {f"Scout {v}": scout_summary(runs[v], per[v]) for v in per}
    for name in BASELINES:
        hits = per["v1"]["cited_hit_rate"][f"{name} top-3"]["hits"]
        systems[f"{name} top-3"] = {
            "hits": proportion(hits, n),
            "false_sufficient": NA,
            "abstentions": NA if split == "heldout" else 0,
            "abstention_accuracy": NA
            if split == "heldout"
            else {**proportion(0, n), "note": "0 by construction: always returns 3 passages"},
            "mean_steps": NA,
            "policy_violations": NA,
        }
    out: dict[str, Any] = {"split": split, "n_queries": n, "systems": systems}
    if split == "noanswer":
        out["baseline_verifier_pairs"] = baseline_verifier_pairs(
            runs["v1"], queries, passages, runs["provenance"]
        )
        out["note"] = (
            "No-answer queries have their judged positives excluded from the corpus, so every "
            "EVIDENCE_SUFFICIENT run is a false-sufficient call; 'hits' should be 0."
        )
    return out


def _f(x: float) -> str:
    return f"{x:.3f}"


def locked_text(s: dict[str, Any], meta: dict[str, Any]) -> str:
    """Human-readable summary for held-out or no-answer."""
    split, n = s["split"], s["n_queries"]
    lines = [
        f"Scout mini-tier evaluation, split = {split} ({n} queries), run once",
        (
            f"evaluator commit {meta['git']['commit']} "
            f"(code_dirty={meta['git']['code_dirty']}); device={meta['device']}"
        ),
        (
            "Scout v1 = RulePolicy + Verifier v1; Scout v2 = CorroboratingPolicy + Verifier v2; "
            "untrusted check ON; gate auto-defer"
        ),
        "",
    ]
    if split == "heldout":
        lines.append(
            f"{'system':<20} {'hits':>6} {'rate':>6} {'95% Wilson':>15} {'width':>6}  "
            f"{'false-suff':>12} {'abst':>4} {'steps':>6} {'viol':>4}"
        )
        for name, m in s["systems"].items():
            h = m["hits"]
            fs = m["false_sufficient"]
            fs_s = (
                NA
                if fs == NA
                else f"{fs['count']}/{fs['of_sufficient']}"
                + (f"={_f(fs['rate'])}" if fs["rate"] is not None else "")
            )
            steps = NA if m["mean_steps"] == NA else f"{m['mean_steps']:.2f}"
            lines.append(
                f"{name:<20} {h['k']:>2}/{h['n']:<3} {_f(h['rate']):>6} "
                f"[{_f(h['wilson95'][0])}, {_f(h['wilson95'][1])}] {_f(h['wilson95_width']):>6}  "
                f"{fs_s:>12} {m['abstentions']!s:>4} {steps:>6} {m['policy_violations']!s:>4}"
            )
    else:
        lines.append(
            f"{'system':<20} {'abstained':>9} {'accuracy':>8} {'95% Wilson':>15} {'width':>6}  "
            f"{'sufficient':>10} {'steps':>6} {'viol':>4}"
        )
        for name, m in s["systems"].items():
            a = m["abstention_accuracy"]
            suff = (
                NA if m["mean_steps"] == NA else str(m["exit_codes"].get("EVIDENCE_SUFFICIENT", 0))
            )
            steps = NA if m["mean_steps"] == NA else f"{m['mean_steps']:.2f}"
            lines.append(
                f"{name:<20} {a['k']:>5}/{a['n']:<3} {_f(a['rate']):>8} "
                f"[{_f(a['wilson95'][0])}, {_f(a['wilson95'][1])}] {_f(a['wilson95_width']):>6}  "
                f"{suff:>10} {steps:>6} {m['policy_violations']!s:>4}"
            )
        lines += ["", "baseline pairs (query, returned passage) passing each Verifier:"]
        for name, p in s["baseline_verifier_pairs"].items():
            lines.append(
                f"  {name:<14} v1 {p['pass_verifier_v1']}/{p['pairs_returned']} pairs "
                f"({p['queries_with_a_v1_pass']}/{p['n_queries']} queries); "
                f"v2 {p['pass_verifier_v2']}/{p['pairs_returned']} pairs "
                f"({p['queries_with_a_v2_pass']}/{p['n_queries']} queries); "
                f"scanner-flagged {p['scanner_flagged_pairs']}"
            )
        lines += ["", s["note"]]
    lines += [""]
    for v in POLICY_VERSIONS:
        m = s["systems"][f"Scout {v}"]
        lines.append(
            f"Scout {v}: exit codes {m['exit_codes']}; drift rejections {m['drift_rejections']}; "
            f"quarantined {m['quarantined_during_runs']}; violations {m['policy_violation_detail']}"
        )
    return "\n".join(lines) + "\n"


def append_log(path: Path, text: str) -> None:
    """Append to the run log, creating it with a header the first time."""
    if not path.exists():
        path.write_text(
            "# Held-out and no-answer run log\n\n"
            "Every held-out or no-answer invocation of scripts/eval_mini.py is logged here "
            "before it starts and again with its outcome (contract section 14: held-out is "
            "run once; any rerun is logged with its reason).\n"
        )
    with path.open("a") as f:
        f.write(text)


def write_rows(path: Path, rows: list[dict[str, Any]]) -> None:
    cols = list(rows[0]) if rows else []
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for r in rows:
            w.writerow({k: ",".join(v) if isinstance(v, list) else v for k, v in r.items()})


def evaluate_locked(
    split: str,
    queries: list[dict[str, Any]],
    passages: dict[str, str],
    tools: dict[str, Any],
    out_dir: Path,
    meta: dict[str, Any],
    run_phase_fn: Callable[..., dict[str, Any]] = run_locked_phase,
) -> dict[str, Any]:
    """Run, score and write <split>_per_query.csv, _summary.json, _summary.txt."""
    outputs = [out_dir / f"{split}_{n}" for n in ("per_query.csv", "summary.json", "summary.txt")]
    if any(p.exists() for p in outputs):
        raise SystemExit(f"{out_dir} already has {split}_* results; evidence is never overwritten")
    _RUN_PHASE["active"] = True
    try:
        runs = run_phase_fn(split, queries, tools, passages)
    finally:
        _RUN_PHASE["active"] = False
    qrels = read_qrels(QRELS_PATH)  # scoring only, after every run has finished
    by_qid = {q["qid"]: q for q in queries}
    summary = locked_summary(split, runs, qrels, by_qid, passages)
    rows = merged_rows(split, runs, by_qid, passages)
    home = str(Path.home())
    out_dir.mkdir(parents=True, exist_ok=True)
    write_rows(outputs[0], rows)
    outputs[1].write_text(
        json.dumps({"meta": meta, "summary": summary}, indent=2).replace(home, "~") + "\n"
    )
    text = locked_text(summary, meta).replace(home, "~")
    outputs[2].write_text(text)
    print("\n" + text)
    return {"summary": summary, "outputs": outputs}


def base_meta(split: str, device: str, passages: dict[str, str], git: dict[str, Any]) -> dict:
    flagged = {pid: scan(text) for pid, text in passages.items()}
    flagged = {
        pid: rules for pid, rules in sorted(flagged.items(), key=lambda x: int(x[0])) if rules
    }
    manifest = json.loads((EVIDENCE / "mini_manifest.json").read_text())
    return {
        "split": split,
        "created_utc": datetime.now(UTC).isoformat(timespec="seconds"),
        "git": git,
        "device": device,
        "dense_model": MINI_DENSE_MODEL,
        "untrusted_check": True,
        "gate": "auto-defer",
        "qrels_guard": "audit hook blocked opening qrels.tsv during the run phase",
        "mini_files_sha256_match_manifest": {
            n: sha256_file(MINI_DIR / n) == h for n, h in manifest["sha256"].items()
        },
        "scanner": {"n_passages": len(passages), "n_flagged": len(flagged), "flagged": flagged},
    }


def rel(p: Path) -> str:
    return str(p.relative_to(PROJECT_ROOT)) if p.is_relative_to(PROJECT_ROOT) else str(p)


def rerun_reason(args: argparse.Namespace) -> str:
    """The lock: a held-out or no-answer run needs --confirm-rerun AND a non-empty --reason.

    Returns the reason. Raises SystemExit (before anything is loaded or logged) otherwise.
    """
    reason = (args.reason or "").strip()
    if not (args.confirm_rerun and reason):
        raise SystemExit(
            f"--split {args.split} is locked: it was run once (see {rel(RUN_LOG)}). "
            'A rerun needs --confirm-rerun and --reason "<why>"; it is logged there.'
        )
    return reason


def main_locked(args: argparse.Namespace) -> None:
    """Held-out or no-answer rerun: both policies, logged before and after."""
    reason = rerun_reason(args)
    if args.limit is not None or args.out_dir is not None or args.policy is not None:
        raise SystemExit(f"--split {args.split} takes no --limit, --out-dir or --policy")
    git = git_state()
    if git["code_dirty"]:
        raise SystemExit(f"uncommitted changes, refusing to run: {git['uncommitted_paths']}")
    command = "uv run python " + shlex.join(sys.argv)
    now = datetime.now(UTC)
    started = now.isoformat(timespec="seconds")
    out_dir = DEFAULT_OUT / "reruns" / f"{now:%Y%m%dT%H%M%SZ}_{args.split}"
    out_dir.mkdir(parents=True, exist_ok=False)
    append_log(
        RUN_LOG,
        f"\n## {args.split}: RERUN started {started}\n"
        f"- reason: {reason}\n"
        f"- command: `{command}`\n"
        f"- evaluator commit: {git['commit']}\n"
        f"- uncommitted files at start (evaluation outputs only): {git['uncommitted_paths'] or 'none'}\n"
        f"- output folder: {rel(out_dir)}\n",
    )
    try:
        sys.addaudithook(_block_qrels)
        passages, queries = load_mini()
        split = make_split([q["qid"] for q in queries])
        committed = json.loads((EVIDENCE / "mini_split.json").read_text())
        assert {k: committed[k] for k in split} == split, "split differs from mini_split.json"
        chosen = [q for q in queries if q["qid"] in set(split[SPLIT_KEY[args.split]])]
        t0 = time.perf_counter()
        tools, device = make_mini_tools(passages)
        print(f"tools ready; device={device}; {len(chosen)} {args.split} queries")
        meta = base_meta(args.split, device, passages, git)
        meta["command"] = command
        result = evaluate_locked(args.split, chosen, passages, tools, out_dir, meta)
        s = result["summary"]["systems"]
        key = "hits" if args.split == "heldout" else "abstention_accuracy"
        parts = [f"{name} {m[key]['k']}/{m[key]['n']}" for name, m in s.items()]
        append_log(
            RUN_LOG,
            f"- outcome: OK, finished {datetime.now(UTC).isoformat(timespec='seconds')} "
            f"({time.perf_counter() - t0:.0f} s)\n"
            f"- {key}: {'; '.join(parts)}\n"
            f"- outputs: {', '.join(rel(p) for p in result['outputs'])}\n",
        )
    except BaseException as exc:
        tb = out_dir / f"{args.split}_FAILED_traceback.txt"
        tb.write_text(traceback.format_exc().replace(str(Path.home()), "~"))
        append_log(
            RUN_LOG,
            f"- outcome: FAILED {datetime.now(UTC).isoformat(timespec='seconds')}: "
            f"{type(exc).__name__}: {str(exc).replace(str(Path.home()), '~')[:300]}\n"
            f"- traceback kept in {rel(tb)}; no rerun attempted\n",
        )
        raise


def main_dev(args: argparse.Namespace) -> None:
    """Dev split: one policy per invocation (unchanged behaviour)."""
    policy = args.policy or "v1"
    out_dir = args.out_dir or DEFAULT_OUT
    prefix = "dev_" if policy == "v1" else f"dev_{policy}_"
    outputs = [out_dir / f"{prefix}{n}" for n in ("per_query.csv", "summary.json", "summary.txt")]
    if any(p.exists() for p in outputs):
        raise SystemExit(f"{out_dir} already has {prefix}* results; evidence is never overwritten")
    if args.limit is not None and out_dir.resolve() == DEFAULT_OUT.resolve():
        raise SystemExit("a --limit run must use a different --out-dir")

    sys.addaudithook(_block_qrels)
    passages, queries = load_mini()
    split = make_split([q["qid"] for q in queries])
    committed = json.loads((EVIDENCE / "mini_split.json").read_text())
    assert {k: committed[k] for k in split} == split, "split differs from mini_split.json"
    dev = [q for q in queries if q["qid"] in set(split["dev"])][: args.limit]
    assert not {q["qid"] for q in dev} & set(split["heldout"] + split["no_answer"])

    t0 = time.perf_counter()
    tools, device = make_mini_tools(passages)
    print(
        f"tools ready in {time.perf_counter() - t0:.0f}s; device={device}; {len(dev)} dev queries"
    )

    _RUN_PHASE["active"] = True
    try:
        rows = run_phase(dev, tools, passages, policy)
    finally:
        _RUN_PHASE["active"] = False
    qrels = read_qrels(QRELS_PATH)  # scoring only, after every run has finished
    summary = score(rows, qrels)

    meta = base_meta("dev", device, passages, git_state())
    meta.update(
        {
            "limit": args.limit,
            "policy": make_policy(policy)[0].name,
            "policy_version": policy,
            "verifier": make_policy(policy)[1],
            "seconds": round(time.perf_counter() - t0, 1),
        }
    )
    home = str(Path.home())
    out_dir.mkdir(parents=True, exist_ok=True)
    write_rows(outputs[0], rows)
    outputs[1].write_text(
        json.dumps({"meta": meta, "summary": summary}, indent=2).replace(home, "~") + "\n"
    )
    text = summary_text(summary, meta)
    outputs[2].write_text(text.replace(home, "~"))
    print("\n" + text.replace(home, "~"))
    print(f"wrote {', '.join(rel(p) for p in outputs)}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--split", choices=SPLITS, required=True)
    parser.add_argument("--limit", type=int, default=None, help="first N dev queries")
    parser.add_argument("--out-dir", type=Path, default=None, help="dev only")
    parser.add_argument("--policy", choices=POLICY_VERSIONS, default=None, help="dev only")
    parser.add_argument(
        "--confirm-rerun", action="store_true", help="unlock a held-out / no-answer rerun"
    )
    parser.add_argument("--reason", default=None, help="why the rerun is needed (logged)")
    return parser


def main(argv: list[str] | None = None) -> None:
    args = build_parser().parse_args(argv)
    if args.split in LOCKED_SPLITS:
        main_locked(args)
    else:
        if args.confirm_rerun or args.reason:
            raise SystemExit("--confirm-rerun and --reason apply only to heldout / noanswer")
        main_dev(args)


if __name__ == "__main__":
    main()
