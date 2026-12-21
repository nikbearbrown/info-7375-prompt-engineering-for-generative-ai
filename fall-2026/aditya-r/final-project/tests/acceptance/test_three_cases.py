"""Professor's acceptance check: the client's own fall, "I didn't fall", and a neighbour's fall.

Aditya writes these tests. Claude wrote only this blank scaffold (2026-12-16).
Use full synthetic utterances in a realistic check-in. Run them through the
normal pipeline (ingest_session -> run_checks -> review_snapshot); do not
special-case fixtures. If the real model is required, call
daythread.testing.load_trained_checker_or_skip(self).
"""

from tests.acceptance._example_support import (
    AFTER,
    BEFORE,
    DENIAL,
    ExampleCase,
    FALL,
    NEIGHBOR,
)


class ThreeCases(ExampleCase):
    def test_true_fall_surfaces_with_context(self):
        app, report, row = self.real_case(FALL)
        self.assertEqual(row.final, "concern")
        (item,) = report.review_item_ids
        snap = app.review_snapshot(item)
        obs = next(e for e in snap.content["evidence"] if e["turn_id"] == row.turn_id)
        self.assertEqual(obs["context"]["before"][-1]["text"], BEFORE)
        self.assertEqual(obs["context"]["after"][0]["text"], AFTER)
        self.assertEqual(FALL[obs["char_start"] : obs["char_end"]], obs["quote"])
        self.assertTrue(any(c["sentence"] == FALL for c in snap.content["checks"]))
        self.assertEqual(
            snap.content["proposed_action"]["payload"]["concern_type"], "fall"
        )
        self.assertFalse(app.receipts())

    def test_negated_fall_not_attributed(self):
        self.suppressed(DENIAL)

    def test_neighbour_fall_not_attributed(self):
        self.suppressed(NEIGHBOR)
