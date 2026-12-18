#!/usr/bin/env python3
"""Development-only shortcut diagnostics for the fine-tuned checker.

    .venv/bin/python -B -m eval.diagnose_shortcuts

Reads data/train.jsonl (for phrase statistics only) and data/dev.jsonl, scores with the saved model
in models/daythread-checker at its own threshold, and writes runs/eval/dev/shortcut_diagnostics.json.
It never reads the held-out set, the practice set or the challenges, never trains, and never changes
the threshold. Probes that edit sentences are stress tests: an edited sentence is not a labelled row,
and the counts below are not D4 numbers. Written by Claude (Opus 5.5), 2026-12-18.

Probes
  1. label_exclusive_ngrams - word n-grams (1-4) in >= 15 training rows of one label and none of the other.
  2. disclosed_phrase_ablation - dev positives containing a phrase disclosed in data/review/CHANGES-R1.md;
     the phrase is removed and the row rescored.
  3. disclosed_phrase_injection - the phrase is appended to dev negatives of a *different* topic (so the
     edit cannot plausibly create a real concern of that topic); counts rows that become flagged.
  4. keyword_overlap - dev error rates split by whether the frozen keyword baseline fires on the row.
  5. score_saturation - how confident the scores are on each side of the threshold.
  6. after_rules - the runtime pipeline (model flag, then rules may suppress). The rules were written with
     the templates in view, so this is a description of the pipeline on dev, not evidence.
"""

from __future__ import annotations

import json
import re
from collections import Counter, defaultdict
from datetime import datetime, timezone

from daythread import rules
from daythread.checker import TrainedChecker, default_model_dir
from eval.baselines import keyword
from eval.metrics import metrics
from train.common import FP, load_rows

DISCLOSED = {
    "nothing else": "not_eating",
    "without a single bite of anything": "not_eating",
    "long after the dose was due": "medication",
}
INJECT = {"nothing else": " I had nothing else.", "long after the dose was due": " That was long after the dose was due."}


def words(text: str) -> list[str]:
    return re.findall(r"[a-z']+", text.casefold())


def exclusive_ngrams(train: list[dict], min_rows: int = 15, top: int = 30) -> list[dict]:
    seen = {0: Counter(), 1: Counter()}
    for r in train:
        w = words(r["text"])
        grams = {" ".join(w[i:i + n]) for n in range(1, 5) for i in range(len(w) - n + 1)}
        seen[r["label"]].update(grams)
    out = []
    for label in (1, 0):
        for g, c in seen[label].items():
            if c >= min_rows and seen[1 - label][g] == 0:
                out.append({"ngram": g, "only_in_label": label, "train_rows": c})
    # keep only maximal n-grams: drop a gram contained in a longer one with the same count and label
    out.sort(key=lambda d: (-d["train_rows"], -len(d["ngram"])))
    kept = []
    for d in out:
        if not any(d["ngram"] in k["ngram"] and k["train_rows"] == d["train_rows"]
                   and k["only_in_label"] == d["only_in_label"] for k in kept):
            kept.append(d)
    return kept[:top]


def remove_phrase(text: str, phrase: str) -> str:
    t = re.sub(r",?\s*" + re.escape(phrase), "", text, flags=re.I)
    return re.sub(r"\s+([,.])", r"\1", t).strip()


def main() -> int:
    train, dev = load_rows("data/train.jsonl"), load_rows("data/dev.jsonl")
    chk = TrainedChecker(default_model_dir())
    t = chk.threshold
    base = chk.score([r["text"] for r in dev])
    labels = [r["label"] for r in dev]
    preds = [1 if s >= t else 0 for s in base]
    report: dict = {"created_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                    "model_revision": chk.model_revision, "threshold": t, "split": "dev",
                    "baseline_overall": metrics(labels, preds)}

    report["label_exclusive_ngrams"] = exclusive_ngrams(train)

    abl = []
    for phrase in DISCLOSED:
        idx = [i for i, r in enumerate(dev) if r["label"] == 1 and phrase in r["text"].casefold()]
        edited = [remove_phrase(dev[i]["text"], phrase) for i in idx]
        new = chk.score(edited) if edited else []
        abl.append({"phrase": phrase, "dev_positives_with_phrase": len(idx),
                    "flagged_before": sum(base[i] >= t for i in idx),
                    "flagged_after_removal": sum(s >= t for s in new),
                    "rows_that_lost_flag": [{"id": dev[i]["id"], "before": round(base[i], 6), "after": round(s, 6),
                                             "edited_text": e}
                                            for i, s, e in zip(idx, new, edited) if base[i] >= t > s],
                    "phrase_alone_score": round(chk.score([phrase.capitalize() + "."])[0], 6)})
    report["disclosed_phrase_ablation"] = abl

    inj = []
    for phrase, suffix in INJECT.items():
        topic = DISCLOSED[phrase]
        idx = [i for i, r in enumerate(dev) if r["label"] == 0 and r.get("topic") != topic and base[i] < t]
        new = chk.score([dev[i]["text"] + suffix for i in idx])
        flipped = [dev[i]["id"] for i, s in zip(idx, new) if s >= t]
        inj.append({"phrase": phrase, "appended": suffix, "excluded_topic": topic,
                    "unflagged_negatives_probed": len(idx), "became_flagged": len(flipped),
                    "example_ids": flipped[:10]})
    report["disclosed_phrase_injection"] = inj

    groups = defaultdict(lambda: {"labels": [], "preds": []})
    for r, p in zip(dev, preds):
        key = "keyword_fires" if keyword.predict(r["text"]) else "keyword_silent"
        groups[key]["labels"].append(r["label"])
        groups[key]["preds"].append(p)
    report["keyword_overlap"] = {k: metrics(v["labels"], v["preds"]) for k, v in sorted(groups.items())}

    neg = [s for s, y in zip(base, labels) if y == 0]
    pos = [s for s, y in zip(base, labels) if y == 1]
    report["score_saturation"] = {
        "negatives": {"n": len(neg), ">=threshold": sum(s >= t for s in neg), ">=0.5": sum(s >= .5 for s in neg),
                      ">=0.9": sum(s >= .9 for s in neg), ">=0.99": sum(s >= .99 for s in neg)},
        "positives": {"n": len(pos), "<threshold": sum(s < t for s in pos), "<0.5": sum(s < .5 for s in pos),
                      ">=0.99": sum(s >= .99 for s in pos)},
        "note": "the threshold sits at the lowest grid value; most false positives score above 0.9, so a "
                "different threshold on this grid would not remove them"}

    sent_rows = []
    for r in dev:
        sents = [s for _, _, s in rules.split_sentences(r["text"])]
        sent_rows.append((r, sents))
    flat = [s for _, ss in sent_rows for s in ss]
    flat_scores = iter(chk.score(flat))
    after, suppressed_by = [], Counter()
    for r, ss in sent_rows:
        flagged = False
        for s in ss:
            sc = next(flat_scores)
            fired = [n for n, v in rules.evaluate(s)[0].items() if v]
            if sc >= t and not fired:
                flagged = True
            elif sc >= t:
                suppressed_by.update(fired)
        after.append(1 if flagged else 0)
    report["after_rules"] = {"overall": metrics(labels, after), "suppressions_by_rule": dict(suppressed_by),
                             "note": "runtime pipeline on dev; rules were written with templates in view, "
                                     "so this describes behaviour, it is not evidence and not the D4 number"}

    out = FP / "runs" / "eval" / "dev" / "shortcut_diagnostics.json"
    out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in report.items() if k != "label_exclusive_ngrams"}, indent=1)[:6000])
    print("top exclusive n-grams:", [(d["ngram"], d["only_in_label"], d["train_rows"]) for d in report["label_exclusive_ngrams"][:15]])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
