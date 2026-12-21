#!/usr/bin/env python3
"""Fine-tune distilbert/distilroberta-base as DayThread's checker (Aditya launches this himself).

    .venv/bin/python -B -m train.finetune                 # train with train/config.json
    .venv/bin/python -B -m train.finetune --device cpu    # exact-reproducibility fallback
    .venv/bin/python -B -m train.finetune --dry-run       # load, score 8 dev rows, save/reload; no training

Trains on data/train.jsonl only; picks the epoch and threshold on data/dev.jsonl only (worksheet
D5). Never reads the held-out set. Writes:
  models/daythread-checker/            weights + tokenizer + checker.json (ignored by Git)
  runs/training/<run_id>/              train_log.jsonl (every logged step), epochs.json, run.json
                                       (config, data hashes, environment, selection) -- commit these
Written by Claude (Opus 5.5), 2026-12-17.
"""

from __future__ import annotations

import argparse
import copy
import getpass
import json
import sys
import tempfile
import time
from datetime import datetime, timezone

import torch
from torch.utils.data import DataLoader

from train.common import (FP, choose_threshold, environment, file_sha256, fmt_score, load_base,
                          load_config, load_rows, pick_device, score)


def dry_run(cfg: dict, device: torch.device) -> int:
    tok, model = load_base(cfg, cfg["seed"])
    dev = load_rows(cfg["dev_file"])[:8]
    probs = score(model, tok, [r["text"] for r in dev], device, max_length=cfg["max_length"])
    with tempfile.TemporaryDirectory() as tmp:
        model.save_pretrained(tmp)
        tok.save_pretrained(tmp)
        from transformers import AutoModelForSequenceClassification, AutoTokenizer
        again = score(AutoModelForSequenceClassification.from_pretrained(tmp),
                      AutoTokenizer.from_pretrained(tmp), [r["text"] for r in dev], device,
                      max_length=cfg["max_length"])
    same = max(abs(a - b) for a, b in zip(probs, again))
    print(json.dumps({"dry_run": True, "device": str(device), "rows_scored": len(probs),
                      "scores_untrained": [fmt_score(p) for p in probs],
                      "save_reload_max_abs_diff": same, "optimizer_steps": 0}, indent=1))
    return 0 if same < 1e-5 else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default=str(FP / "train" / "config.json"))
    ap.add_argument("--device", default="auto")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--max-dev-fpr", type=float, default=None,
                    help="optional: only thresholds with development FPR <= this value compete (D4 cap: 0.15)")
    args = ap.parse_args(argv)
    cfg = load_config(args.config)
    device = pick_device(args.device)
    if args.dry_run:
        return dry_run(cfg, device)

    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    run_dir = FP / "runs" / "training" / run_id
    run_dir.mkdir(parents=True, exist_ok=False)
    train_rows, dev_rows = load_rows(cfg["train_file"]), load_rows(cfg["dev_file"])
    tok, model = load_base(cfg, cfg["seed"])
    model.to(device)
    enc = tok([r["text"] for r in train_rows], padding=True, truncation=True,
              max_length=cfg["max_length"], return_tensors="pt")
    labels = torch.tensor([r["label"] for r in train_rows])
    dataset = torch.utils.data.TensorDataset(enc["input_ids"], enc["attention_mask"], labels)
    gen = torch.Generator().manual_seed(cfg["seed"])
    loader = DataLoader(dataset, batch_size=cfg["batch_size"], shuffle=True, generator=gen)
    steps_total = cfg["epochs"] * len(loader)
    warmup = max(1, int(cfg["warmup_fraction"] * steps_total))
    no_decay = ("bias", "LayerNorm.weight", "layer_norm.weight")
    params = [{"params": [p for n, p in model.named_parameters() if not n.endswith(no_decay)],
               "weight_decay": cfg["weight_decay"]},
              {"params": [p for n, p in model.named_parameters() if n.endswith(no_decay)],
               "weight_decay": 0.0}]
    opt = torch.optim.AdamW(params, lr=cfg["learning_rate"])
    sched = torch.optim.lr_scheduler.LambdaLR(
        opt, lambda s: (s + 1) / warmup if s < warmup else max(0.0, (steps_total - s) / max(1, steps_total - warmup)))

    log = (run_dir / "train_log.jsonl").open("w", encoding="utf-8")
    dev_labels = [r["label"] for r in dev_rows]
    epochs, best, step, t0 = [], None, 0, time.time()
    for epoch in range(1, cfg["epochs"] + 1):
        model.train()
        running = []
        for ids, mask, y in loader:
            ids, mask, y = ids.to(device), mask.to(device), y.to(device)
            loss = model(input_ids=ids, attention_mask=mask, labels=y).loss
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), cfg["grad_clip"])
            opt.step()
            sched.step()
            opt.zero_grad()
            step += 1
            running.append(loss.item())
            if step % cfg["log_every_steps"] == 0 or step == steps_total:
                log.write(json.dumps({"step": step, "epoch": epoch, "train_loss": round(sum(running) / len(running), 6),
                                      "lr": sched.get_last_lr()[0], "elapsed_s": round(time.time() - t0, 1)}) + "\n")
                log.flush()
                running = []
        probs = score(model, tok, [r["text"] for r in dev_rows], device, cfg["eval_batch_size"], cfg["max_length"])
        with torch.no_grad():
            dev_loss = float(torch.nn.functional.binary_cross_entropy(
                torch.tensor(probs).clamp(1e-7, 1 - 1e-7), torch.tensor(dev_labels, dtype=torch.float)))
        chosen = choose_threshold(dev_labels, probs, cfg["threshold_grid"], args.max_dev_fpr)
        rec = {"epoch": epoch, "step": step, "dev_loss": round(dev_loss, 6), "threshold": chosen["threshold"],
               "constraint_met": chosen["constraint_met"], "dev_metrics": chosen["metrics"],
               "dev_scores": [fmt_score(p) for p in probs]}
        epochs.append(rec)
        log.write(json.dumps({"step": step, "epoch": epoch, "dev_loss": rec["dev_loss"],
                              "dev_f2": chosen["metrics"]["f2"]["value"], "threshold": chosen["threshold"]}) + "\n")
        log.flush()
        f2 = chosen["metrics"]["f2"]["value"] or -1.0
        key = (chosen["constraint_met"], f2, -chosen["metrics"]["FP"], chosen["threshold"], -epoch)
        if best is None or key > best[0]:
            best = (key, rec, copy.deepcopy({k: v.detach().cpu() for k, v in model.state_dict().items()}))
        print(f"epoch {epoch}: dev_loss={rec['dev_loss']:.4f} threshold={rec['threshold']} "
              f"F2={chosen['metrics']['f2']['value']:.4f} FP={chosen['metrics']['FP']} FN={chosen['metrics']['FN']}")
    log.close()

    model.load_state_dict(best[2])
    out = FP / cfg["output_dir"]
    out.mkdir(parents=True, exist_ok=True)
    model.save_pretrained(out)
    tok.save_pretrained(out)
    selected = best[1]
    selection_rule = cfg["selection"] + ("" if args.max_dev_fpr is None else
                                         f"; command line: only thresholds with development FPR <= {args.max_dev_fpr}")
    checker = {"model_revision": f"distilroberta-base@{cfg['base_revision'][:12]}+daythread-ft-{run_id}",
               "threshold": selected["threshold"], "selected_epoch": selected["epoch"], "run_id": run_id,
               "base_model": cfg["base_model"], "base_revision": cfg["base_revision"],
               "selection_rule": selection_rule, "constraint_met": selected["constraint_met"],
               "dev_metrics_at_threshold": selected["dev_metrics"]}
    (out / "checker.json").write_text(json.dumps(checker, indent=2) + "\n", encoding="utf-8")
    run = {"run_id": run_id, "config": cfg, "environment": environment(device),
           "data": {f: file_sha256(f) for f in (cfg["train_file"], cfg["dev_file"])},
           "steps": step, "steps_per_epoch": len(loader), "selected": checker,
           "process": {"os_user": getpass.getuser(), "interactive_terminal": sys.stdin.isatty(),
                       "argv": sys.argv[1:],
                       "note": "observed by the script; who typed the command is a human statement, not verified here"},
           "duration_s": round(time.time() - t0, 1)}
    (run_dir / "epochs.json").write_text(json.dumps(epochs, indent=2) + "\n", encoding="utf-8")
    (run_dir / "run.json").write_text(json.dumps(run, indent=2) + "\n", encoding="utf-8")
    print(f"selected epoch {selected['epoch']} threshold {selected['threshold']}; model -> {out}; "
          f"records -> {run_dir.relative_to(FP)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
