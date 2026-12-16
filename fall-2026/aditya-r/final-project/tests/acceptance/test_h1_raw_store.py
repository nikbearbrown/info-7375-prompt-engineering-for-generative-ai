"""H1 — raw check-in stored append-only with stable IDs and SHA-256, verified before anything is derived.

Aditya writes these tests (the gate). Claude wrote only this blank scaffold on
2026-12-16 and will not edit your test bodies. Replace `self.unwritten()` with
your test. Interface: daythread/api.py. Doubles: daythread/testing.py.
"""

from tests.acceptance._base import AcceptanceCase, Turn  # noqa: F401


class H1RawStore(AcceptanceCase):
    def test_h1_success(self):
        """SUCCESS. Which synthetic session do you ingest, and which observable facts prove it was stored correctly (IDs, hashes, verify_raw)?"""
        self.unwritten()

    def test_h1_broken_input(self):
        """BROKEN INPUT. Which mutation or corruption do you attempt (app edit_turn and/or testing.corrupt_turn_text), and what exact refusal or detection do you expect? What must NOT be derived afterwards?"""
        self.unwritten()

    # Add more broken inputs as extra methods named test_h1_broken_<what>.
