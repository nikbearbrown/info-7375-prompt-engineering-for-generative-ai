"""Professor's acceptance check: the client's own fall, "I didn't fall", and a neighbour's fall.

Aditya writes these tests. Claude wrote only this blank scaffold (2026-12-16).
Use full synthetic utterances in a realistic check-in. Run them through the
normal pipeline (ingest_session -> run_checks -> review_snapshot); do not
special-case fixtures. If the real model is required, call
daythread.testing.load_trained_checker_or_skip(self).
"""

from tests.acceptance._base import AcceptanceCase, Turn  # noqa: F401


class ThreeCases(AcceptanceCase):
    def test_true_fall_surfaces_with_context(self):
        """What exact client wording do you use, and what must the coordinator see (words, surrounding context, concern, raw model result, rule results) before deciding?"""
        self.unwritten()

    def test_negated_fall_not_attributed(self):
        """What negated wording do you use, and what final outcome and reasons do you expect? Should it still be inspectable?"""
        self.unwritten()

    def test_neighbour_fall_not_attributed(self):
        """What wording about someone else's fall do you use, and what attribution outcome do you expect?"""
        self.unwritten()
