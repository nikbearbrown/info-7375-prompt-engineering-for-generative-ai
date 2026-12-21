"""H3 — the independent checker reads raw client utterances only; deterministic checks run separately; a missing or failed checker blocks.

Aditya writes these tests (the gate). Claude wrote only this blank scaffold on
2026-12-16 and will not edit your test bodies. Exception: the methods marked
"Added by Claude" were written by Claude (Opus 5.5) at Aditya's request on 2026-12-17. Replace `self.unwritten()` with
your test. Interface: daythread/api.py. Doubles: daythread/testing.py.
"""

from daythread.api import ContractViolation, Turn
from daythread.testing import FailingChecker, RecordingChecker
from tests.acceptance._example_support import (
    BEFORE,
    CLIENT,
    DAY,
    ExampleCase,
    FALL,
    FULL,
)


class H3Checker(ExampleCase):
    def test_h3_success(self):
        checker = RecordingChecker(0.90)
        app = self.app(checker=checker)
        records = app.ingest_session(
            CLIENT,
            "s1",
            DAY,
            [
                Turn("other:daughter", "Can I ask a question?"),
                Turn("assistant", BEFORE),
                Turn("client", FALL),
            ],
        )
        report = app.run_checks("s1")
        self.assertEqual(report.status, "complete")
        self.assertEqual([s for batch in checker.calls for s in batch], [FALL])
        (row,) = report.sentences
        self.assertEqual(row.turn_id, records[2].turn_id)
        self.assertEqual(row.sentence, FALL)
        self.assertEqual((row.char_start, row.char_end), (0, len(FALL)))
        self.assertEqual(row.model_score, 0.90)
        self.assertEqual(row.threshold, 0.50)
        self.assertEqual(row.model_revision, checker.model_revision)
        self.assertIs(row.model_flag, True)
        self.assertTrue(row.rules)
        self.assertEqual(row.final, "concern")

    def test_h3_broken_input(self):
        for sid, checker, status in [
            ("missing", None, "incomplete"),
            ("failure", FailingChecker(), "check_failed"),
        ]:
            with self.subTest(sid=sid):
                app = self.app(checker=checker)
                self.ingest(app, sid=sid)
                report = app.run_checks(sid)
                self.assertEqual(report.status, status)
                self.assertFalse(report.review_item_ids)
                self.assertFalse(app.list_proposals())
                with self.assertRaises(ContractViolation) as err:
                    app.summary_only_concerns(FULL)
                self.assertEqual(err.exception.code, "check_failed")

    # Added by Claude (Opus 5.5) at Aditya's request, 2026-12-17; not written by Aditya.
    def test_h3_broken_unscored_rows(self):
        # C3: a checker error must never become a negative result (interface v0.5, section 7).
        for sid, checker, status, reason in [
            ("missing", None, "incomplete", "checker_missing"),
            ("failure", FailingChecker(), "check_failed", "checker_failed"),
        ]:
            with self.subTest(sid=sid):
                app = self.app(checker=checker)
                records = self.ingest(app, sid=sid)
                report = app.run_checks(sid)
                self.assertEqual(report.status, status)
                self.assertEqual(report.reasons, (reason,))
                client = [r.turn_id for r in records if r.speaker == "client"]
                self.assertEqual([row.turn_id for row in report.sentences], client)
                for row in report.sentences:
                    self.assertEqual(row.final, "needs_review")
                    self.assertNotEqual(row.final, "no_concern")
                    self.assertIsNone(row.model_score)
                    self.assertIsNone(row.model_flag)
                self.assertFalse(report.review_item_ids)
                self.assertFalse(app.list_proposals())
                self.assertEqual(app.inspect_session(sid), report)

# Add more broken inputs as extra methods named test_h3_broken_<what>.
