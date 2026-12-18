"""Test doubles and admin-bypass helpers for acceptance tests (scaffolding, Claude draft).

These helpers never encode an expected outcome for a particular sentence.
- ConstantChecker scores every sentence the same, so it can exercise plumbing
  (thresholds, missing scores) but cannot make a fixture pass by name.
- RecordingChecker (G7) is a ConstantChecker that also records every list of
  sentences it receives.
- FailingChecker raises, to exercise the check-failed path.
- FlakyChecker (v0.5) raises TransientCheckerError on its first `failures`
  calls (default 1) and then scores like ConstantChecker, to exercise the
  single retry in run_session deterministically.
- load_trained_checker_or_skip loads the real fine-tuned checker when its
  weights are present locally, and otherwise skips the calling test with a
  visible reason (it never substitutes rules or saved predictions).
- corrupt_turn_text simulates a local database administrator bypassing the
  application and editing SQLite directly (it drops and restores the
  append-only trigger, which only an administrator could do).
"""

from __future__ import annotations

import sqlite3
import unittest
from pathlib import Path
from typing import Sequence

from daythread.api import TransientCheckerError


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


class FlakyChecker(ConstantChecker):
    """v0.5: fails transiently `failures` times (default once), then succeeds.

    Every call, failed or not, is recorded in `.calls`, so a test can assert the
    number of attempts: len(checker.calls).
    """

    def __init__(self, score: float = 0.0, failures: int = 1, threshold: float = 0.5,
                 model_revision: str = "test-double:flaky") -> None:
        super().__init__(score, threshold, model_revision)
        self.failures = failures
        self.calls: list[list[str]] = []

    def score(self, sentences: Sequence[str]) -> list[float]:
        self.calls.append(list(sentences))
        if len(self.calls) <= self.failures:
            raise TransientCheckerError("transient checker failure (test double)")
        return super().score(sentences)


def load_trained_checker_or_skip(test: unittest.TestCase):
    """Return the real fine-tuned checker, or skip `test` if it is not available.

    Looks for models/daythread-checker/checker.json (written by train/finetune.py), or the
    directory named by the DAYTHREAD_CHECKER environment variable. Never substitutes rules,
    another model or saved predictions.
    """
    from daythread.checker import default_model_dir, load_checker
    model_dir = default_model_dir()
    if not (model_dir / "checker.json").is_file():
        test.skipTest(f"trained checker not built yet ({model_dir} has no checker.json)")
    return load_checker(model_dir)


_RESTORE_TRIGGER = ("CREATE TRIGGER turns_no_update BEFORE UPDATE ON turns "
                    "BEGIN SELECT RAISE(ABORT, 'raw_append_only'); END")


def corrupt_turn_text(db_path: str | Path, turn_id: str, new_text: str) -> None:
    """Edit a stored turn directly in SQLite, bypassing the application."""
    con = sqlite3.connect(str(db_path), isolation_level=None)
    try:
        con.execute("BEGIN IMMEDIATE")
        con.execute("DROP TRIGGER IF EXISTS turns_no_update")
        cur = con.execute("UPDATE turns SET text = ? WHERE turn_id = ?", (new_text, turn_id))
        if cur.rowcount != 1:
            con.execute("ROLLBACK")
            raise KeyError(turn_id)
        con.execute(_RESTORE_TRIGGER)
        con.execute("COMMIT")
    finally:
        con.close()
