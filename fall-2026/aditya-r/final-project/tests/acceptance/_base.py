"""Shared setup for Aditya's acceptance tests (scaffolding by Claude; no expected outcomes here)."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from daythread.api import DayThread, Turn  # noqa: F401  (re-exported for test files)


class AcceptanceCase(unittest.TestCase):
    """Each test gets a fresh DayThread on a fresh temporary SQLite file."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="daythread-acceptance-")
        self.db_path = Path(self._tmp.name) / "daythread.sqlite"

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def app(self, **kwargs) -> DayThread:
        return DayThread(self.db_path, **kwargs)

    def unwritten(self) -> None:
        self.skipTest("UNWRITTEN: Aditya's acceptance test, not yet written")
