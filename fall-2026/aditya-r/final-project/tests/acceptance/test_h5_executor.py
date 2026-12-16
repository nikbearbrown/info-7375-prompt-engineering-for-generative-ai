"""H5 — a separate executor recomputes the digest and needs a valid, unexpired, unused approval of that exact proposal; the only effect is a local simulated receipt.

Aditya writes these tests (the gate). Claude wrote only this blank scaffold on
2026-12-16 and will not edit your test bodies. Replace `self.unwritten()` with
your test. Interface: daythread/api.py. Doubles: daythread/testing.py.
"""

from tests.acceptance._base import AcceptanceCase, Turn  # noqa: F401


class H5Executor(AcceptanceCase):
    def test_h5_success(self):
        """SUCCESS. After an approval of the displayed snapshot, what receipt do you expect execute() to produce, and what proves nothing else happened?"""
        self.unwritten()

    def test_h5_broken_input(self):
        """BROKEN INPUT. Which broken path do you test (evidence changed via attach_evidence, action/recipient changed via revise_proposal, refusal, deferral, expiry, replay, duplicate execution)? Which receipts list do you expect before and after?"""
        self.unwritten()

    # Add more broken inputs as extra methods named test_h5_broken_<what>.
