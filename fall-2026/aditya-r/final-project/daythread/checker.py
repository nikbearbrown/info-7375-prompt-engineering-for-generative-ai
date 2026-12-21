"""Load the fine-tuned DayThread checker for inference (Claude, Opus 5.5, 2026-12-18).

The model and its threshold come from the directory train/finetune.py writes
(models/daythread-checker/, with checker.json). This module never trains and never falls back to
another model, rules or saved predictions: if the directory is missing, callers get an error (or a
skipped test via daythread.testing.load_trained_checker_or_skip).
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Sequence

FP = Path(__file__).resolve().parents[1]


def default_model_dir() -> Path:
    return Path(os.environ.get("DAYTHREAD_CHECKER", FP / "models" / "daythread-checker"))


class TrainedChecker:
    """Implements daythread.api.Checker: score(sentences) -> P(concern) for each sentence."""

    def __init__(self, model_dir: Path, device: str = "cpu", max_length: int = 64) -> None:
        import torch
        from transformers import AutoModelForSequenceClassification, AutoTokenizer
        info = json.loads((model_dir / "checker.json").read_text(encoding="utf-8"))
        self.info = info
        self.threshold = float(info["threshold"])
        self.model_revision = str(info["model_revision"])
        self._torch = torch
        self._device = device
        self._max_length = max_length
        self._tok = AutoTokenizer.from_pretrained(model_dir)
        self._model = AutoModelForSequenceClassification.from_pretrained(model_dir).to(device).eval()

    def score(self, sentences: Sequence[str]) -> list[float]:
        sentences = list(sentences)
        if not sentences:
            return []
        torch = self._torch
        enc = self._tok(sentences, padding=True, truncation=True, max_length=self._max_length,
                        return_tensors="pt").to(self._device)
        with torch.no_grad():
            probs = torch.softmax(self._model(**enc).logits.float(), dim=-1)[:, 1]
        return [float(p) for p in probs.cpu()]


def load_checker(model_dir: Path | None = None, device: str = "cpu") -> TrainedChecker:
    return TrainedChecker(Path(model_dir) if model_dir else default_model_dir(), device=device)
