"""H2 — observations persist only when tied to exact source words and location (speaker, client, day, span).

Aditya writes these tests (the gate). Claude wrote only this blank scaffold on
2026-12-16 and will not edit your test bodies. Replace `self.unwritten()` with
your test. Interface: daythread/api.py. Doubles: daythread/testing.py.
"""

from tests.acceptance._base import AcceptanceCase, Turn  # noqa: F401


class H2Observations(AcceptanceCase):
    def test_h2_success(self):
        """SUCCESS. Which quote, turn, span, speaker, client and day do you propose, and what proves it was accepted with interpretation kept separate from quotation?"""
        self.unwritten()

    def test_h2_broken_input(self):
        """BROKEN INPUT. Which fabricated or misattributed evidence do you propose (wrong speaker, wrong client, wrong day, span mismatch, paraphrase as quote), and what rejection reason do you expect?"""
        self.unwritten()

    # Add more broken inputs as extra methods named test_h2_broken_<what>.
