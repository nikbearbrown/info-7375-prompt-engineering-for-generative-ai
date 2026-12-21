"""Exclusion corpora and excluded phrases for DayThread training/development data (worksheet D5).

Training and development rows must not copy, or nearly copy, any of these:
- acceptance_tests: every sentence-like string literal in tests/acceptance/*.py
- claude_reference_tests: the same for tests/claude/*.py
- challenges: the five known development challenges (data/templates.py CHALLENGES)
- film_examples: sentences from ../final-project-film/ and ../final-project-film-2/, which hold
  the October Peg Hollis fixture, the recorded replay outputs and both film scripts
- practice_set: Aditya's private 40-row practice set (data-boundary D13), used only as a leakage
  reference corpus. It lives outside the repository, so on a fresh clone this corpus is absent
  and the report says so.
The sealed held-out set is never read here.
"""

from __future__ import annotations

import ast
import json
import os
import re
from pathlib import Path

from data import templates as TP

HERE = Path(__file__).resolve().parent
FP = HERE.parent
FILMS = [FP.parent / "final-project-film", FP.parent / "final-project-film-2"]
PRACTICE = Path(os.environ.get("DAYTHREAD_PRACTICE",
                               FP.parents[3] / "_private" / "daythread-ai-practice-40.jsonl"))
TEXT_SUFFIXES = {".md", ".json", ".jsonl", ".txt", ".py"}

EXCLUDED_PHRASES = [
    r"took a spill", r"legs? gave out", r"didn't fall|did not fall", r"neighbou?r fell",
    r"fell asleep", r"might have slipped", r"kitchens?", r"kettles?", r"tumbl[a-z]*",
    r"porridge", r"peg|hollis",
]
_EXCLUDED_RE = [re.compile(r"(?<![a-z0-9'])(?:" + p + r")(?![a-z0-9'])") for p in EXCLUDED_PHRASES]
_SENT = re.compile(r"(?<=[.!?])\s+|\n+")


def excluded_phrase(text: str) -> str | None:
    from data.textutil import normalize
    norm = normalize(text)
    for pattern, rx in zip(EXCLUDED_PHRASES, _EXCLUDED_RE):
        if rx.search(norm):
            return pattern
    return None


def _sentence_like(s: str) -> bool:
    s = s.strip()
    return 3 <= len(s.split()) <= 60 and re.search(r"[A-Za-z]", s) is not None


def _string_literals(folder: Path) -> list[tuple[str, str]]:
    out = []
    for f in sorted(folder.glob("*.py")):
        for node in ast.walk(ast.parse(f.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Constant) and isinstance(node.value, str):
                for part in _SENT.split(node.value):
                    if _sentence_like(part):
                        out.append((f"{f.parent.name}/{f.name}:{node.lineno}", part.strip()))
    return out


def _film_sentences() -> list[tuple[str, str]]:
    out = []
    for root in FILMS:
        if not root.exists():
            continue
        for f in sorted(root.rglob("*")):
            if f.suffix not in TEXT_SUFFIXES or not f.is_file() or ".git" in f.parts:
                continue
            try:
                text = f.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                continue
            for part in _SENT.split(text):
                part = part.strip(" \t\"'`*#>-|")
                if _sentence_like(part):
                    out.append((f"{root.name}/{f.relative_to(root)}", part))
    return out


def load_exclusion_corpora(include_practice: bool = True) -> dict[str, list[tuple[str, str]]]:
    corpora = {
        "acceptance_tests": _string_literals(FP / "tests" / "acceptance"),
        "claude_reference_tests": _string_literals(FP / "tests" / "claude"),
        "challenges": [(c[0], c[1]) for c in TP.CHALLENGES],
        "film_examples": _film_sentences(),
    }
    if include_practice and PRACTICE.is_file():
        corpora["practice_set"] = [(json.loads(l)["id"], json.loads(l)["text"])
                                   for l in PRACTICE.read_text(encoding="utf-8").splitlines() if l.strip()]
    return corpora
