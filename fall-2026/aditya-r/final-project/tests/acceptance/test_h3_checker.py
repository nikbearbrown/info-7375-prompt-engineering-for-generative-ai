"""H3 — the independent checker reads raw client utterances only; deterministic checks run separately; a missing or failed checker blocks.

Aditya writes these tests (the gate). Claude wrote only this blank scaffold on
2026-12-16 and will not edit your test bodies. Replace `self.unwritten()` with
your test. Interface: daythread/api.py. Doubles: daythread/testing.py.
"""

from tests.acceptance._base import AcceptanceCase, Turn  # noqa: F401


class H3Checker(AcceptanceCase):
    def test_h3_success(self):
        """SUCCESS. Which raw session do you check, and which recorded fields (sentence, score, threshold, model revision, rule results) must be present for each client sentence?"""
        self.unwritten()

    def test_h3_broken_input(self):
        """BROKEN INPUT. Which broken condition do you create (checker=None, FailingChecker, a non-client speaker, a summary passed instead of raw text), and which status (incomplete / check_failed) and blocking behaviour do you expect?"""
        self.unwritten()

    # Add more broken inputs as extra methods named test_h3_broken_<what>.
