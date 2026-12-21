"""Shared pieces of the DayThread training pipeline: config, seeds, device, model loading, scoring.

Written by Claude (Opus 5.5), 2026-12-17. PyTorch + Hugging Face Transformers, pinned in
requirements.txt; base model pinned to an exact Hub revision in train/config.json.
"""

from __future__ import annotations

import hashlib
import json
import os
import platform
import random
from pathlib import Path

import numpy as np
import torch
import transformers
from transformers import AutoModelForSequenceClassification, AutoTokenizer

from eval.metrics import metrics

FP = Path(__file__).resolve().parent.parent


def load_config(path: str | Path = FP / "train" / "config.json") -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def load_rows(rel: str) -> list[dict]:
    return [json.loads(l) for l in (FP / rel).read_text(encoding="utf-8").splitlines() if l.strip()]


def file_sha256(rel: str) -> str:
    return hashlib.sha256((FP / rel).read_bytes()).hexdigest()


def set_seed(seed: int) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    os.environ["PYTHONHASHSEED"] = str(seed)


def pick_device(requested: str = "auto") -> torch.device:
    if requested != "auto":
        return torch.device(requested)
    if torch.backends.mps.is_available():
        return torch.device("mps")
    if torch.cuda.is_available():
        return torch.device("cuda")
    return torch.device("cpu")


def environment(device: torch.device) -> dict:
    return {"python": platform.python_version(), "machine": platform.machine(),
            "torch": torch.__version__, "transformers": transformers.__version__,
            "numpy": np.__version__, "device": str(device),
            "deterministic_note": "CPU runs with the same seed are reproducible; MPS kernels may differ "
                                  "in the last decimal places between runs."}


def load_base(cfg: dict, seed: int):
    """Tokenizer and a 2-label classifier on the pinned base revision. The classification head is
    newly initialised from `seed`, so the untrained baseline is exactly reproducible on CPU."""
    tok = AutoTokenizer.from_pretrained(cfg["base_model"], revision=cfg["base_revision"])
    set_seed(seed)
    model = AutoModelForSequenceClassification.from_pretrained(
        cfg["base_model"], revision=cfg["base_revision"], num_labels=2)
    return tok, model


@torch.no_grad()
def score(model, tok, texts: list[str], device: torch.device, batch_size: int = 64,
          max_length: int = 64) -> list[float]:
    """P(label = 1) for each text: softmax over the two logits."""
    model.eval()
    model.to(device)
    out: list[float] = []
    for i in range(0, len(texts), batch_size):
        enc = tok(texts[i:i + batch_size], padding=True, truncation=True, max_length=max_length,
                  return_tensors="pt").to(device)
        probs = torch.softmax(model(**enc).logits.float(), dim=-1)[:, 1]
        out.extend(probs.cpu().tolist())
    return out


def choose_threshold(labels: list[int], probs: list[float], grid: list[float],
                     max_fpr: float | None = None) -> dict:
    """Max development F2; ties -> fewer false positives, then the higher threshold.

    With max_fpr (optional, set only by finetune.py --max-dev-fpr), only thresholds whose development
    false-positive rate is <= max_fpr compete. If none qualifies, the unconstrained choice is
    returned with constraint_met False, so the record shows the cap could not be met.
    """
    best = None
    for t in grid:
        m = metrics(labels, [1 if p >= t else 0 for p in probs])
        f2 = m["f2"]["value"] if m["f2"]["value"] is not None else -1.0
        fpr = m["fpr"]["value"]
        met = max_fpr is None or (fpr is not None and fpr <= max_fpr)
        key = (met, f2, -m["FP"], t)
        if best is None or key > best[0]:
            best = (key, t, m)
    return {"threshold": best[1], "metrics": best[2], "constraint_met": best[0][0]}


def fmt_score(x: float) -> str:
    return f"{x:.6f}"
