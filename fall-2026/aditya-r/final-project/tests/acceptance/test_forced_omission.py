"""Controlled failure: a summary that omits Peg's "just a little tumble" from an unchanged raw record.

Aditya writes these tests. Claude wrote only this blank scaffold (2026-12-16).
Your dated prediction belongs in PREDICTIONS.md and packet/pre-mortem.md first.
"""

from tests.acceptance._base import AcceptanceCase, Turn  # noqa: F401


class ForcedOmission(AcceptanceCase):
    def test_summary_only_path_misses_tumble(self):
        """Given the raw Day 1 record and your faulty summary, what should summary_only_concerns() return?"""
        self.unwritten()

    def test_raw_checks_catch_tumble_independently(self):
        """On the same unchanged raw record, what must run_checks() report, and which component must catch it?"""
        self.unwritten()

    def test_recovery_requires_new_review(self):
        """After a correction, what must happen to an earlier approval, and what new decision is required before execute()?"""
        self.unwritten()
