#!/usr/bin/env python3
"""Score the development set or the five challenges with the three methods and save every prediction.

    .venv/bin/python -B -m eval.score --split dev          (after Aditya approves the keyword baseline)
    .venv/bin/python -B -m eval.score --split challenges

Methods: keyword (eval/baselines/keyword.py, binary); untrained (pinned base model with a seeded,
untrained classification head, fixed threshold 0.5 -- no tuning of any kind); finetuned
(models/daythread-checker, threshold from its checker.json, chosen on development data). The
fine-tuned method is skipped with a recorded reason if the model does not exist yet.
The held-out set is NOT a choice here: the single final evaluation has its own frozen command.
Writes runs/eval/<split>/<method>.json with per-row scores and metrics overall, by case type and
by topic. Written by Claude (Opus 5.5), 2026-12-17.
"""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone

from eval.baselines import keyword
from eval.metrics import by_group, metrics
from train.common import FP, fmt_score, load_base, load_config, load_rows, pick_device, score

SPLITS = {"dev": "data/dev.jsonl", "challenges": "data/challenges.jsonl"}


def summarise(rows, preds, scores, method, extra):
    for r in rows:
        r.setdefault("topic", r.get("concern_type") if r["label"] == 1 else r.get("topic", "unknown"))
    return {"method": method, "created_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            **extra, "overall": metrics([r["label"] for r in rows], preds),
            "by_case_type": by_group(rows, preds, "case_type"),
            "by_topic": by_group(rows, preds, "topic"),
            "predictions": [{"id": r["id"], "label": r["label"], "case_type": r["case_type"],
                             "score": None if s is None else fmt_score(s), "pred": p,
                             "keyword_hits": keyword.concerns(r["text"])}
                            for r, p, s in zip(rows, preds, scores)]}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", choices=sorted(SPLITS), required=True)
    ap.add_argument("--device", default="auto")
    args = ap.parse_args(argv)
    cfg, device = load_config(), pick_device(args.device)
    rows = load_rows(SPLITS[args.split])
    texts = [r["text"] for r in rows]
    out_dir = FP / "runs" / "eval" / args.split
    out_dir.mkdir(parents=True, exist_ok=True)
    results = {}
    kp = [keyword.predict(t) for t in texts]
    results["keyword"] = summarise(rows, kp, [None] * len(rows), "keyword", {"threshold": None})
    tok, model = load_base(cfg, cfg["seed"])
    us = score(model, tok, texts, device, cfg["eval_batch_size"], cfg["max_length"])
    t = cfg["untrained_threshold"]
    results["untrained"] = summarise(rows, [1 if s >= t else 0 for s in us], us, "untrained",
                                     {"threshold": t, "seed": cfg["seed"], "base_revision": cfg["base_revision"]})
    ft_dir = FP / cfg["output_dir"]
    if (ft_dir / "checker.json").is_file():
        from transformers import AutoModelForSequenceClassification, AutoTokenizer
        info = json.loads((ft_dir / "checker.json").read_text())
        fs = score(AutoModelForSequenceClassification.from_pretrained(ft_dir), AutoTokenizer.from_pretrained(ft_dir),
                   texts, device, cfg["eval_batch_size"], cfg["max_length"])
        results["finetuned"] = summarise(rows, [1 if s >= info["threshold"] else 0 for s in fs], fs, "finetuned",
                                         {"threshold": info["threshold"], "model_revision": info["model_revision"]})
    else:
        results["finetuned"] = {"method": "finetuned", "skipped": "models/daythread-checker does not exist yet"}
    for name, res in results.items():
        (out_dir / f"{name}.json").write_text(json.dumps(res, indent=2) + "\n", encoding="utf-8")
        o = res.get("overall")
        print(name, "skipped: " + res["skipped"] if not o else
              f"TP={o['TP']} FP={o['FP']} TN={o['TN']} FN={o['FN']} F2={o['f2']['value']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
