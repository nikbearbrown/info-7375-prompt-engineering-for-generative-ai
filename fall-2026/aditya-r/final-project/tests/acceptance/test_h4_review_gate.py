"""H4 — the coordinator sees the full snapshot before deciding; a decision binds to the digest actually displayed; no decision stays pending.

Aditya writes these tests (the gate). Claude wrote only this blank scaffold on
2026-12-16 and will not edit your test bodies. Replace `self.unwritten()` with
your test. Interface: daythread/api.py. Doubles: daythread/testing.py.
"""

from tests.acceptance._base import AcceptanceCase, Turn  # noqa: F401


class H4ReviewGate(AcceptanceCase):
    def test_h4_success(self):
        """SUCCESS. What must the snapshot content contain for your review item, and what decision record proves the decision is bound to that displayed digest?"""
        self.unwritten()

    def test_h4_broken_input(self):
        """BROKEN INPUT. Which broken decision do you attempt (a digest that was never displayed, a stale digest, no decision at all), and what do you expect the record and status to be?"""
        self.unwritten()

    # Add more broken inputs as extra methods named test_h4_broken_<what>.
