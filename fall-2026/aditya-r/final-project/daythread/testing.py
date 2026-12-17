"""Test doubles and admin-bypass helpers for acceptance tests (scaffolding, Claude draft).

These helpers never encode an expected outcome for a particular sentence.
- ConstantChecker scores every sentence the same, so it can exercise plumbing
  (thresholds, missing scores) but cannot make a fixture pass by name.
- RecordingChecker (G7) is a ConstantChecker that also records every list of
  sentences it receives.
- FailingChecker raises, to exercise the check-failed path.
- load_trained_checker_or_skip loads the real fine-tuned checker when its
  weights are present locally, and otherwise skips the calling test with a
  visible reason (it never substitutes rules or saved predictions).
- corrupt_turn_text simulates a local database administrator bypassing the
  application and editing SQLite directly. Stub until the schema exists.
"""

from __future__ import annotations

import unittest
from pathlib import Path
from typing import Sequence


class ConstantChecker:
    def __init__(self, score: float, threshold: float = 0.5,
                 model_revision: str = "test-double:constant") -> None:
        self._score = score
        self.threshold = threshold
        self.model_revision = model_revision

    def score(self, sentences: Sequence[str]) -> list[float]:
        return [self._score for _ in sentences]


class RecordingChecker(ConstantChecker):
    """G7: a constant score for every sentence; records each list it was given.

    Lets an H3 test assert exactly which strings reached the checker (only raw
    client sentences; never summaries, labels or case IDs).
    """

    def __init__(self, score: float = 0.0, threshold: float = 0.5,
                 model_revision: str = "test-double:recording") -> None:
        super().__init__(score, threshold, model_revision)
        self.calls: list[list[str]] = []

    def score(self, sentences: Sequence[str]) -> list[float]:
        self.calls.append(list(sentences))
        return super().score(sentences)


class FailingChecker:
    threshold = 0.5
    model_revision = "test-double:failing"

    def score(self, sentences: Sequence[str]) -> list[float]:
        raise RuntimeError("checker unavailable (test double)")


def load_trained_checker_or_skip(test: unittest.TestCase):
    """Return the real fine-tuned checker, or skip `test` if it is not available."""
    test.skipTest("trained checker not built yet (pre-build)")


def corrupt_turn_text(db_path: str | Path, turn_id: str, new_text: str) -> None:
    """Edit a stored turn directly in SQLite, bypassing the application."""
    raise NotImplementedError("pre-build stub: schema not implemented yet")
