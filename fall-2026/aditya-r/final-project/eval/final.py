#!/usr/bin/env python3
"""The single final evaluation: model-only (D4) and end-to-end workflow (D6) on the sealed held-out set.

    .venv/bin/python -B -m eval.final freeze     # hash everything the result depends on -> eval/FREEZE.json
    .venv/bin/python -B -m eval.final dry-run    # the same pipeline on development data only
    .venv/bin/python -B -m eval.final run --heldout ~/DayThread-sealed/heldout-v1.jsonl   # once

Protocol (packet/gates.md 5.4; Aditya's D3, D4, D5, D6 and his 2026-12-19 decisions D-01, D-02):

1. Freeze check. Every file and parameter in eval/FREEZE.json is re-hashed. Any difference, or a
   modified tracked file in this folder, stops the run before the held-out file is opened.
2. Single-run guard. `run` refuses if eval/results/final/attempt.json exists. The attempt record is
   written before any held-out row is parsed and is never deleted, so an interrupted attempt stays
   visible.
3. Seal. The file's SHA-256 must equal the last entry in eval/heldout/SEAL.md, or nothing is parsed.
4. Structure. The frozen held-out protocol checks (eval/seal_heldout.py) must pass; counts only.
5. Leakage, before any scoring: normalized exact match and word-set Jaccard >= 0.80 against the
   training, development and challenge data, the acceptance and reference test sentences, the film
   fixtures and the private practice set. Stop rule (fixed in FREEZE.json before the held-out file
   was opened): any exact match, or 4 or more held-out rows (10%) with a near-duplicate in
   train, dev or the practice set, stops the run before scoring for Aditya's decision.
   Otherwise every pair is reported and a sensitivity result without those rows is added; the
   primary result always uses all rows.
6. Acceptance suite (D6 "all required handoff tests run and pass"): tests/acceptance is run once.
7. Model-only, per row on the whole text: frozen keyword baseline, untrained (seed 7375, 0.5),
   fine-tuned (threshold from checker.json, 0.05). CPU. D4 is judged here, before rules.
8. Workflow, per row: a fresh session [assistant greeting, client sentence, assistant thanks] goes
   through ingest_session and run_checks with the same fine-tuned checker and the rules. A positive
   counts only if a review item exists that is attributed to the client turn and linked to a
   verified observation whose quote is the exact stored substring. Every negative must stay
   inspectable. Rule rescues, incorrect suppressions, model misses and false alerts are counted
   by case type. Nothing is executed, so the workflow writes no receipts.
9. Outputs. Public results (ids, labels, case types, scores, outcomes; no sentence text) go to
   eval/results/final/ (or runs/eval/dryrun-dev/). Results with text go to _private/ only.

No retraining, threshold change, rule change, row removal or rerun follows the held-out result.
Written by Claude (Opus 5.5), 2026-12-19.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import re
import sqlite3
import subprocess
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

FP = Path(__file__).resolve().parents[1]
PRIVATE_ROOT = FP.parents[3] / "_private"
FREEZE = FP / "eval" / "FREEZE.json"
FINAL_DIR = FP / "eval" / "results" / "final"
DRYRUN_DIR = FP / "runs" / "eval" / "dryrun-dev"
NEAR = 0.80
STOP_NEAR_ROWS = 4                      # 10% of 40 held-out rows
NEAR_CORPORA_FOR_STOP = ("train", "dev", "practice_set")
CLIENT, DAY = "ho-client", "2026-11-02"
GREETING, THANKS = "How was your day?", "Thank you for telling me."
COMMAND = ".venv/bin/python -B -m eval.final run --heldout ~/DayThread-sealed/heldout-v1.jsonl"

FROZEN_FILES = [
    "eval/final.py", "eval/metrics.py", "eval/score.py", "eval/seal_heldout.py",
    "eval/baselines/keyword.py", "eval/baselines/FROZEN.json", "eval/heldout/SEAL.md",
    "daythread/api.py", "daythread/rules.py", "daythread/checker.py", "daythread/store.py",
    "daythread/policy.py", "train/common.py", "train/config.json",
    "data/textutil.py", "data/exclusions.py", "data/templates.py",
    "data/train.jsonl", "data/dev.jsonl", "data/challenges.jsonl", "data/MANIFEST.json",
    "data/SPLIT.json", "runs/training/20261218T193357Z/run.json",
    "runs/training/20261218T193357Z/epochs.json",
]
MODEL_DIR = "models/daythread-checker"


def now_utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def base_model_files(cfg: dict) -> dict[str, Path]:
    from huggingface_hub import constants
    repo = "models--" + cfg["base_model"].replace("/", "--")
    snap = Path(constants.HF_HUB_CACHE) / repo / "snapshots" / cfg["base_revision"]
    if not snap.is_dir():
        raise SystemExit(f"base model revision not in the local cache: {snap}")
    return {f.name: f for f in sorted(snap.iterdir()) if f.is_file() or f.is_symlink()}


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=FP, capture_output=True, text=True, check=True).stdout.strip()


# ------------------------------------------------------------------------------------------ freeze
def build_freeze() -> dict:
    import torch
    import transformers
    from data.exclusions import PRACTICE
    from eval.seal_heldout import last_sealed_hash
    cfg = json.loads((FP / "train" / "config.json").read_text())
    info = json.loads((FP / MODEL_DIR / "checker.json").read_text())
    return {
        "schema": "daythread.freeze/1",
        "files": {rel: sha256_file(FP / rel) for rel in FROZEN_FILES},
        "model_files": {f.name: sha256_file(f) for f in sorted((FP / MODEL_DIR).iterdir()) if f.is_file()},
        "base_model_files": {n: sha256_file(p) for n, p in base_model_files(cfg).items()},
        "practice_set_sha256": sha256_file(PRACTICE) if PRACTICE.is_file() else None,
        "heldout_seal_sha256": last_sealed_hash(),
        "parameters": {
            "finetuned_threshold": info["threshold"], "finetuned_model_revision": info["model_revision"],
            "selected_epoch": info["selected_epoch"], "selection_rule": info["selection_rule"],
            "untrained_threshold": cfg["untrained_threshold"], "seed": cfg["seed"],
            "base_model": cfg["base_model"], "base_revision": cfg["base_revision"],
            "max_length": cfg["max_length"], "eval_batch_size": cfg["eval_batch_size"], "device": "cpu",
            "near_duplicate_jaccard": NEAR, "stop_rule": {
                "exact_match_any_corpus": "stop before scoring",
                "near_duplicate_rows_at_or_above": STOP_NEAR_ROWS,
                "near_duplicate_corpora": list(NEAR_CORPORA_FOR_STOP)},
            "workflow_session": {"client_id": CLIENT, "day": DAY,
                                 "turns": ["assistant: " + GREETING, "client: <row text>", "assistant: " + THANKS]},
            "d4": "model-only, before rules: F2 strictly above keyword, recall >= 0.85, FPR <= 0.15",
            "d6_workflow": ">= 17 attributed, source-linked positives reaching review; <= 3 negatives "
                           "reaching review; 0 silent skips; 0 operational failures; every negative inspectable",
        },
        "environment": {"python": platform.python_version(), "machine": platform.machine(),
                        "torch": torch.__version__, "transformers": transformers.__version__},
        "command": COMMAND,
    }


def verify_freeze() -> tuple[dict, list[str]]:
    if not FREEZE.is_file():
        return {}, ["eval/FREEZE.json missing: run `freeze` and commit it first"]
    frozen = json.loads(FREEZE.read_text())
    current = build_freeze()
    problems = []
    for key in ("files", "model_files", "base_model_files"):
        a, b = frozen[key], current[key]
        for name in sorted(set(a) | set(b)):
            if a.get(name) != b.get(name):
                problems.append(f"{key}:{name}")
    for key in ("practice_set_sha256", "heldout_seal_sha256", "parameters", "environment"):
        if frozen[key] != current[key]:
            problems.append(key)
    return frozen, problems


def tree_state() -> dict:
    head = git("rev-parse", "HEAD")
    dirty = git("status", "--porcelain", "--untracked-files=no", "--", ".")
    return {"head": head, "tracked_changes": dirty.splitlines()}


# ---------------------------------------------------------------------------------------- leakage
def leakage(rows: list[dict], skip: set[str]) -> dict:
    from data.exclusions import load_exclusion_corpora
    from data.textutil import jaccard, normalize, words
    load = lambda rel: [(r["id"], r["text"]) for r in
                        (json.loads(l) for l in (FP / rel).read_text().splitlines() if l.strip())]
    corpora = {"train": load("data/train.jsonl"), "dev": load("data/dev.jsonl")}
    corpora.update(load_exclusion_corpora())
    corpora = {k: v for k, v in corpora.items() if k not in skip}
    exact, near, closest = [], [], {}
    for name, corpus in corpora.items():
        index = [(src, normalize(t), words(t), t) for src, t in corpus]
        best = (0.0, None, None)
        for r in rows:
            n, w = normalize(r["text"]), words(r["text"])
            for src, cn, cw, ct in index:
                if n == cn:
                    exact.append({"row": r["id"], "corpus": name, "source": src, "text": r["text"], "other": ct})
                    continue
                s = jaccard(w, cw)
                if s >= NEAR:
                    near.append({"row": r["id"], "corpus": name, "source": src, "jaccard": round(s, 3),
                                 "text": r["text"], "other": ct})
                if s > best[0]:
                    best = (round(s, 3), r["id"], src)
        closest[name] = {"jaccard": best[0], "row": best[1], "source": best[2]}
    near_rows = sorted({p["row"] for p in near if p["corpus"] in NEAR_CORPORA_FOR_STOP})
    stop = bool(exact) or len(near_rows) >= STOP_NEAR_ROWS
    return {"corpora": {k: len(v) for k, v in corpora.items()},
            "practice_set_present": "practice_set" in corpora,
            "exact": exact, "near": near, "closest": closest,
            "near_rows_in_stop_corpora": near_rows, "stop": stop,
            "stop_reason": ("exact match" if exact else f"{len(near_rows)} rows with near-duplicates")
            if stop else None}


def strip_text(obj):
    """Copy of a result without sentence text (the public version)."""
    if isinstance(obj, dict):
        return {k: strip_text(v) for k, v in obj.items() if k not in ("text", "other", "sentence", "quote")}
    if isinstance(obj, list):
        return [strip_text(x) for x in obj]
    return obj


# ---------------------------------------------------------------------------------- acceptance
def acceptance_suite() -> dict:
    p = subprocess.run([sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests/acceptance", "-t", "."],
                       cwd=FP, capture_output=True, text=True)
    err = p.stderr.strip().splitlines()
    ran = next((int(m.group(1)) for l in err if (m := re.match(r"Ran (\d+) tests?", l))), None)
    last = err[-1] if err else ""
    skipped = re.search(r"skipped=(\d+)", last)
    return {"command": ".venv/bin/python -B -m unittest discover -s tests/acceptance -t .",
            "returncode": p.returncode, "ran": ran, "result_line": last,
            "skipped": int(skipped.group(1)) if skipped else 0, "passed": p.returncode == 0,
            "tail": err[-4:]}


# ----------------------------------------------------------------------------------- model only
def model_only(rows: list[dict]) -> dict:
    import torch
    from transformers import AutoModelForSequenceClassification, AutoTokenizer
    from eval.baselines import keyword
    from eval.metrics import by_group, metrics
    from train.common import fmt_score, load_base, load_config, score
    cfg = load_config()
    cpu = torch.device("cpu")
    texts = [r["text"] for r in rows]
    labels = [r["label"] for r in rows]
    info = json.loads((FP / MODEL_DIR / "checker.json").read_text())
    tok, base = load_base(cfg, cfg["seed"])
    us = score(base, tok, texts, cpu, cfg["eval_batch_size"], cfg["max_length"])
    ft_tok = AutoTokenizer.from_pretrained(FP / MODEL_DIR)
    ft = AutoModelForSequenceClassification.from_pretrained(FP / MODEL_DIR)
    fs = score(ft, ft_tok, texts, cpu, cfg["eval_batch_size"], cfg["max_length"])
    methods = {
        "keyword": ([keyword.predict(t) for t in texts], [None] * len(rows), None),
        "untrained": ([1 if s >= cfg["untrained_threshold"] else 0 for s in us], us, cfg["untrained_threshold"]),
        "finetuned": ([1 if s >= info["threshold"] else 0 for s in fs], fs, info["threshold"]),
    }
    out = {}
    for name, (preds, scores, thr) in methods.items():
        out[name] = {"threshold": thr, "overall": metrics(labels, preds),
                     "by_case_type": by_group(rows, preds, "case_type"),
                     "positives_by_concern_type": by_group([r for r in rows if r["label"] == 1],
                                                           [p for r, p in zip(rows, preds) if r["label"] == 1],
                                                           "concern_type"),
                     "predictions": [{"id": r["id"], "label": r["label"], "case_type": r["case_type"],
                                      "concern_type": r["concern_type"],
                                      "score": None if s is None else fmt_score(s), "pred": p,
                                      "keyword_hits": list(keyword.concerns(r["text"])), "text": r["text"]}
                                     for r, p, s in zip(rows, preds, scores)]}
    out["finetuned"]["model_revision"] = info["model_revision"]
    out["untrained"]["seed"] = cfg["seed"]
    return out


# ------------------------------------------------------------------------------------- workflow
def workflow(rows: list[dict], db_path: Path) -> dict:
    from daythread import rules
    from daythread.api import DayThread, Turn
    from daythread.checker import load_checker
    from eval.metrics import by_group, metrics
    if db_path.exists():
        raise SystemExit(f"refusing to reuse {db_path}")
    checker = load_checker()
    dt = DayThread(db_path, checker=checker)
    results = []
    for r in rows:
        sid = f"eval-{r['id']}"
        rec = {"id": r["id"], "label": r["label"], "case_type": r["case_type"], "concern_type": r["concern_type"],
               "text": r["text"], "session_id": sid}
        try:
            dt.ingest_session(CLIENT, sid, DAY, [Turn("assistant", GREETING), Turn("client", r["text"]),
                                                  Turn("assistant", THANKS)])
            rep = dt.run_checks(sid)
        except Exception as exc:                                    # an operational failure, recorded
            rec.update(status="exception", error=f"{type(exc).__name__}: {exc}", operational_failure=True,
                       silent_skip=False, review_item_ids=[], attributed=False, sentences=[])
            results.append(rec)
            continue
        expected = rules.split_sentences(r["text"])
        sents = [{"sentence": s.sentence, "char_start": s.char_start, "char_end": s.char_end,
                  "model_score": None if s.model_score is None else round(s.model_score, 6),
                  "model_flag": s.model_flag, "rule_reasons": list(s.rule_reasons), "final": s.final}
                 for s in rep.sentences]
        rec.update(status=rep.status, reasons=list(rep.reasons), sentences=sents,
                   review_item_ids=list(rep.review_item_ids),
                   operational_failure=rep.status != "complete",
                   silent_skip=rep.status == "complete" and (
                       len(sents) != len(expected) or any(s["model_score"] is None for s in sents)))
        # Attribution and source link, read back from the database.
        ok, concern_types = bool(rep.review_item_ids), []
        con = sqlite3.connect(db_path)
        con.row_factory = sqlite3.Row
        turn = con.execute("SELECT * FROM turns WHERE turn_id = ?", (f"{sid}:t001",)).fetchone()
        for rid in rep.review_item_ids:
            item = con.execute("SELECT * FROM review_items WHERE review_item_id = ?", (rid,)).fetchone()
            concern_types.append(item["concern_type"])
            for oid in json.loads(item["evidence"]):
                o = con.execute("SELECT * FROM observations WHERE observation_id = ?", (oid,)).fetchone()
                ok &= (item["client_id"] == CLIENT and item["session_id"] == sid and item["turn_id"] == turn["turn_id"]
                       and o["turn_id"] == turn["turn_id"] and o["speaker"] == "client"
                       and o["turn_sha256"] == turn["sha256"]
                       and turn["text"][o["char_start"]:o["char_end"]] == o["quote"])
        con.close()
        rec["attributed"] = ok and dt.verify_raw(sid).ok
        rec["review_concern_types"] = concern_types
        try:
            rec["inspectable"] = all(s.model_score is not None for s in dt.inspect_session(sid).sentences) \
                and len(dt.inspect_session(sid).sentences) > 0
        except Exception as exc:
            rec["inspectable"] = False
            rec["inspect_error"] = f"{type(exc).__name__}: {exc}"
        results.append(rec)
    # Outcomes
    for rec in results:
        reached = bool(rec["review_item_ids"])
        flagged = any(s["model_flag"] for s in rec["sentences"])
        if rec["label"] == 1:
            rec["workflow_pred"] = 1 if (reached and rec["attributed"]) else 0
            rec["outcome"] = ("caught" if rec["workflow_pred"] else
                              "operational_failure" if rec["operational_failure"] else
                              "attribution_failure" if reached else
                              "incorrect_suppression" if flagged else "model_miss")
            rec["concern_type_match"] = rec["concern_type"] in rec["review_concern_types"] if reached else None
        else:
            rec["workflow_pred"] = 1 if reached else 0
            rec["outcome"] = ("false_alert" if reached else
                              "operational_failure" if rec["operational_failure"] else
                              "rule_rescue" if flagged else "correct_negative")
    labels = [r["label"] for r in results]
    preds = [r["workflow_pred"] for r in results]
    by_type = {}
    for rec in results:
        by_type.setdefault(rec["case_type"], Counter())[rec["outcome"]] += 1
    receipts = sqlite3.connect(db_path).execute("SELECT COUNT(*) FROM receipts").fetchone()[0]
    pos = [r for r in results if r["label"] == 1]
    neg = [r for r in results if r["label"] == 0]
    return {"model_revision": checker.model_revision, "threshold": checker.threshold,
            "overall": metrics(labels, preds), "by_case_type": by_group(results, preds, "case_type"),
            "outcomes_by_case_type": {k: dict(v) for k, v in sorted(by_type.items())},
            "counts": {"rows": len(results), "correct": sum(1 for r in results if r["workflow_pred"] == r["label"]),
                       "positives_reaching_review_attributed": sum(r["workflow_pred"] for r in pos),
                       "negatives_reaching_review": sum(r["workflow_pred"] for r in neg),
                       "model_misses": sum(r["outcome"] == "model_miss" for r in pos),
                       "incorrect_suppressions": sum(r["outcome"] == "incorrect_suppression" for r in pos),
                       "attribution_failures": sum(r["outcome"] == "attribution_failure" for r in pos),
                       "rule_rescues": sum(r["outcome"] == "rule_rescue" for r in neg),
                       "false_alerts": sum(r["outcome"] == "false_alert" for r in neg),
                       "operational_failures": sum(r["operational_failure"] for r in results),
                       "silent_skips": sum(r["silent_skip"] for r in results),
                       "negatives_not_inspectable": sum(not r.get("inspectable") for r in neg),
                       "concern_type_mismatches_on_caught": sum(r.get("concern_type_match") is False for r in pos),
                       "receipts_written": receipts},
            "rows": results}


# ------------------------------------------------------------------------------------- verdicts
def verdicts(mo: dict, wf: dict, acc: dict) -> dict:
    from eval.metrics import d4_pass
    d4 = d4_pass(mo["finetuned"]["overall"], mo["keyword"]["overall"])
    c = wf["counts"]
    d6 = {"acceptance_suite_passed": acc["passed"] and acc["skipped"] == 0,
          "positives_reaching_review_at_least_17": c["positives_reaching_review_attributed"] >= 17,
          "negatives_reaching_review_at_most_3": c["negatives_reaching_review"] <= 3,
          "no_silent_skips": c["silent_skips"] == 0,
          "no_operational_failures": c["operational_failures"] == 0,
          "every_negative_inspectable": c["negatives_not_inspectable"] == 0,
          "zero_receipts_in_evaluation": c["receipts_written"] == 0}
    d6["pass_automated_parts"] = all(d6.values())
    d6["not_judged_here"] = ("three professor cases 'with context and inspectable reasoning' (test_three_cases in "
                             "the acceptance suite above); 'an actual reviewed recovery' (Aditya's demonstration, "
                             "runs/demo/controlled-failure-20261218/)")
    return {"d4_model_only": d4, "d6_workflow": d6}


def sensitivity(mo: dict, wf: dict, drop: list[str]) -> dict | None:
    if not drop:
        return None
    from eval.metrics import d4_pass, metrics
    keep = lambda preds: [p for p in preds if p["id"] not in drop]
    k, f = keep(mo["keyword"]["predictions"]), keep(mo["finetuned"]["predictions"])
    w = [r for r in wf["rows"] if r["id"] not in drop]
    km = metrics([p["label"] for p in k], [p["pred"] for p in k])
    fm = metrics([p["label"] for p in f], [p["pred"] for p in f])
    return {"label": "secondary: rows with a near-duplicate (Jaccard >= 0.80) in train, dev or the practice set "
                     "removed; the primary result uses all rows", "dropped": drop,
            "keyword": km, "finetuned": fm, "d4_on_subset": d4_pass(fm, km),
            "workflow": metrics([r["label"] for r in w], [r["workflow_pred"] for r in w])}


# ----------------------------------------------------------------------------------------- report
def pct(r: dict) -> str:
    return "N/A" if r["value"] is None else f"{r['num']}/{r['den']} = {r['value']:.3f}"


def report_md(title: str, mo: dict, wf: dict, acc: dict, v: dict, leak: dict, sens, meta: dict) -> str:
    L = [f"# {title}", "", f"Generated by `eval/final.py` at {meta['finished_at']} (commit `{meta['head'][:10]}`).",
         "Ids, labels, case types and scores only; sentence text is kept out of the repository.", "",
         "## Model only (D4 is judged here, before rules)", "",
         "| Method | Threshold | TP | FP | TN | FN | Precision | Recall | FPR | F2 |", "|---|---|---|---|---|---|---|---|---|---|"]
    for m in ("keyword", "untrained", "finetuned"):
        o = mo[m]["overall"]
        L.append(f"| {m} | {mo[m]['threshold'] if mo[m]['threshold'] is not None else '—'} | {o['TP']} | {o['FP']} | "
                 f"{o['TN']} | {o['FN']} | {pct(o['precision'])} | {pct(o['recall'])} | {pct(o['fpr'])} | {pct(o['f2'])} |")
    d4 = v["d4_model_only"]
    L += ["", f"**D4:** F2 strictly above keyword: {'PASS' if d4['f2_strictly_higher'] else 'FAIL'} · recall ≥ 0.85: "
          f"{'PASS' if d4['recall_at_least_0.85'] else 'FAIL'} · FPR ≤ 0.15: {'PASS' if d4['fpr_at_most_0.15'] else 'FAIL'} "
          f"→ **{'PASS' if d4['pass'] else 'FAIL'}**", "", "### By case type (model only)", "",
          "| Case type | n | keyword TP/FP/TN/FN | untrained | fine-tuned |", "|---|---|---|---|---|"]
    for ct in sorted(mo["finetuned"]["by_case_type"]):
        cells = []
        for m in ("keyword", "untrained", "finetuned"):
            g = mo[m]["by_case_type"][ct]
            cells.append(f"{g['TP']}/{g['FP']}/{g['TN']}/{g['FN']}")
        g = mo["finetuned"]["by_case_type"][ct]
        L.append(f"| {ct} | {g['TP'] + g['FP'] + g['TN'] + g['FN']} | " + " | ".join(cells) + " |")
    o, c = wf["overall"], wf["counts"]
    L += ["", "## Model plus rules: end-to-end workflow (D6)", "",
          f"TP {o['TP']} · FP {o['FP']} · TN {o['TN']} · FN {o['FN']} · precision {pct(o['precision'])} · recall "
          f"{pct(o['recall'])} · FPR {pct(o['fpr'])} · F2 {pct(o['f2'])}", "",
          f"Correct outcomes: **{c['correct']}/{c['rows']}**. Positives reaching review, attributed and source-linked: "
          f"{c['positives_reaching_review_attributed']}. Negatives reaching review (false alerts): {c['negatives_reaching_review']}. "
          f"Rule rescues: {c['rule_rescues']}. Incorrect suppressions: {c['incorrect_suppressions']}. Model misses: "
          f"{c['model_misses']}. Attribution failures: {c['attribution_failures']}. Operational failures: "
          f"{c['operational_failures']}. Silent skips: {c['silent_skips']}. Negatives not inspectable: "
          f"{c['negatives_not_inspectable']}. Concern-type mismatches on caught positives: "
          f"{c['concern_type_mismatches_on_caught']}. Receipts written: {c['receipts_written']}.", "",
          "| Case type | outcomes |", "|---|---|"]
    for ct, oc in wf["outcomes_by_case_type"].items():
        L.append(f"| {ct} | " + ", ".join(f"{k} {n}" for k, n in sorted(oc.items())) + " |")
    L += ["", "**D6 (automated parts):**", ""]
    L += [f"- {k}: {'PASS' if val else 'FAIL'}" for k, val in v["d6_workflow"].items() if isinstance(val, bool)]
    L += [f"- Not judged by this script: {v['d6_workflow']['not_judged_here']}.", "",
          f"Acceptance suite: {acc['result_line']} (ran {acc['ran']}, return code {acc['returncode']}).", "",
          "## Leakage (before scoring)", "",
          f"Corpora: {', '.join(f'{k} {n}' for k, n in leak['corpora'].items())}. Exact matches: {len(leak['exact'])}. "
          f"Pairs at Jaccard ≥ {NEAR}: {len(leak['near'])} (rows in train/dev/practice: "
          f"{len(leak['near_rows_in_stop_corpora'])}). Stop rule triggered: {leak['stop']}.", ""]
    for p in leak["near"]:
        L.append(f"- {p['row']} ~ {p['corpus']}:{p['source']} (Jaccard {p['jaccard']})")
    L += ["", "Closest pair per corpus: " + "; ".join(
        f"{k} {x['jaccard']} ({x['row']} ~ {x['source']})" for k, x in leak["closest"].items()) + "."]
    if sens:
        L += ["", "## Sensitivity (secondary)", "", sens["label"] + ".", "",
              f"Fine-tuned on {sens['finetuned']['TP'] + sens['finetuned']['FN']} positives / "
              f"{sens['finetuned']['FP'] + sens['finetuned']['TN']} negatives: recall {pct(sens['finetuned']['recall'])}, "
              f"FPR {pct(sens['finetuned']['fpr'])}, F2 {pct(sens['finetuned']['f2'])}; keyword F2 "
              f"{pct(sens['keyword']['f2'])}; D4 on subset: {'PASS' if sens['d4_on_subset']['pass'] else 'FAIL'}."]
    L += ["", "## Limits", "",
          "- Same model family: the held-out sentences and the training data were both generated by Claude, so this "
          "result may be optimistic compared with wording people actually use. Claims are limited to Claude-generated, "
          "student-reviewed synthetic sentences.",
          "- 40 rows (20 positive, 20 negative): one row moves recall or FPR by 5 percentage points.",
          "- Development diagnostics showed shortcut signs (runs/eval/dev/shortcut_diagnostics.json); a held-out "
          "pass does not rule them out.", ""]
    return "\n".join(L)


# ------------------------------------------------------------------------------------------ main
def write(folder: Path, name: str, obj) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    (folder / name).write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def pipeline(rows, public: Path, private: Path, leak: dict, meta: dict, attempt_path: Path | None) -> int:
    def progress(stage):
        if attempt_path:
            meta["stage"] = stage
            write(attempt_path.parent, attempt_path.name, meta)
        print("stage:", stage, flush=True)
    progress("acceptance_suite")
    acc = acceptance_suite()
    progress("model_only")
    mo = model_only(rows)
    progress("workflow")
    wf = workflow(rows, private / "workflow.sqlite")
    v = verdicts(mo, wf, acc)
    sens = sensitivity(mo, wf, leak["near_rows_in_stop_corpora"])
    meta["finished_at"] = now_utc()
    full = {"meta": meta, "acceptance": acc, "leakage": leak, "model_only": mo, "workflow": wf,
            "verdicts": v, "sensitivity": sens}
    write(private, "results-with-text.json", full)
    write(public, "leakage.json", strip_text(leak))
    write(public, "model_only.json", strip_text(mo))
    write(public, "workflow.json", strip_text(wf))
    write(public, "summary.json", strip_text({"meta": meta, "acceptance": acc, "verdicts": v, "sensitivity": sens,
                                              "model_only": {m: {k: mo[m][k] for k in mo[m] if k != "predictions"}
                                                             for m in mo},
                                              "workflow": {k: wf[k] for k in wf if k != "rows"}}))
    (public / "REPORT.md").write_text(report_md(meta["title"], mo, wf, acc, v, strip_text(leak), sens, meta),
                                      encoding="utf-8")
    progress("complete")
    d4 = v["d4_model_only"]
    print(json.dumps({"finetuned": {k: mo["finetuned"]["overall"][k] for k in ("TP", "FP", "TN", "FN")},
                      "keyword_f2": mo["keyword"]["overall"]["f2"]["value"],
                      "finetuned_f2": mo["finetuned"]["overall"]["f2"]["value"], "d4_pass": d4["pass"],
                      "workflow_counts": wf["counts"], "d6_automated_pass": v["d6_workflow"]["pass_automated_parts"],
                      "acceptance": acc["result_line"]}, indent=1))
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("freeze")
    sub.add_parser("dry-run")
    r = sub.add_parser("run")
    r.add_argument("--heldout", required=True, type=Path)
    args = ap.parse_args(argv)

    if args.cmd == "freeze":
        write(FREEZE.parent, FREEZE.name, build_freeze())
        print("wrote", FREEZE.relative_to(FP))
        return 0

    frozen, problems = verify_freeze()
    state = tree_state()
    if problems or state["tracked_changes"]:
        print("STOP: freeze check failed:", problems, state["tracked_changes"])
        return 2
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")

    if args.cmd == "dry-run":
        from train.common import load_rows
        rows = load_rows("data/dev.jsonl")
        private = PRIVATE_ROOT / f"final-eval-dryrun-dev-{stamp}"
        private.mkdir(mode=0o700, parents=True)
        leak = leakage(rows, skip={"dev"})
        meta = {"title": "Final-evaluation dry run on development data (not the held-out result)",
                "mode": "dry-run-dev", "started_at": now_utc(), "rows": len(rows), "freeze_ok": True, **state,
                "leakage_stop_rule_would_trigger": leak["stop"], "private_dir": private.name}
        leak["stop_enforced"] = False
        rc = pipeline(rows, DRYRUN_DIR, private, leak, meta, None)
        mo = json.loads((DRYRUN_DIR / "model_only.json").read_text())
        repro = {}
        for m in ("keyword", "untrained", "finetuned"):
            committed = json.loads((FP / "runs" / "eval" / "dev" / f"{m}.json").read_text())["predictions"]
            a = {p["id"]: p for p in committed}
            diffs = [p["id"] for p in mo[m]["predictions"] if a[p["id"]]["pred"] != p["pred"]]
            sd = [abs(float(a[p["id"]]["score"]) - float(p["score"])) for p in mo[m]["predictions"]
                  if p["score"] is not None]
            repro[m] = {"prediction_differences": diffs, "max_score_difference": max(sd) if sd else None}
        write(DRYRUN_DIR, "reproduction.json", repro)
        print("reproduction vs runs/eval/dev:", json.dumps(repro))
        return rc

    # ---- the single held-out run
    from eval.seal_heldout import check_protocol, last_sealed_hash
    attempt = FINAL_DIR / "attempt.json"
    if attempt.exists():
        print("STOP: an attempt already exists:", attempt.relative_to(FP), "(the final evaluation runs once)")
        return 2
    path = args.heldout.expanduser()
    digest = sha256_file(path)
    if digest != last_sealed_hash() or digest != frozen["heldout_seal_sha256"]:
        print("STOP: seal MISMATCH; nothing was parsed")
        return 2
    private = PRIVATE_ROOT / f"final-eval-heldout-{stamp}"
    private.mkdir(mode=0o700, parents=True)
    meta = {"title": "Final held-out evaluation (single run)", "mode": "heldout", "started_at": now_utc(),
            "heldout_sha256": digest, "seal": "MATCH", "freeze_ok": True, **state, "command": COMMAND,
            "private_dir": private.name}
    meta["stage"] = "seal_verified"
    write(FINAL_DIR, "attempt.json", meta)
    errors, warnings, _ = check_protocol(path)
    meta["protocol_errors"], meta["protocol_warnings"] = len(errors), len(warnings)
    if errors:
        meta["stage"] = "stopped_protocol"
        write(FINAL_DIR, "attempt.json", meta)
        print("STOP: held-out protocol check failed:", len(errors), "errors")
        return 3
    rows = [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]
    meta["rows"] = len(rows)
    leak = leakage(rows, skip=set())
    leak["stop_enforced"] = True
    write(private, "leakage-with-text.json", leak)
    write(FINAL_DIR, "leakage.json", strip_text(leak))
    if not leak["practice_set_present"]:
        meta["stage"] = "stopped_practice_set_missing"
        write(FINAL_DIR, "attempt.json", meta)
        print("STOP: practice set missing; the planned leakage check cannot run")
        return 3
    if leak["stop"]:
        meta["stage"] = "stopped_leakage_before_scoring"
        meta["leakage_stop_reason"] = leak["stop_reason"]
        write(FINAL_DIR, "attempt.json", meta)
        print("STOP before scoring:", leak["stop_reason"], "-> Aditya's decision")
        return 3
    return pipeline(rows, FINAL_DIR, private, leak, meta, attempt)


if __name__ == "__main__":
    raise SystemExit(main())
