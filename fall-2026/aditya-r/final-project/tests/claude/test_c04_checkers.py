"""C04 — missing, failed and transient checkers; unscored rows (INTERFACE §7, v0.5).

AI-authored (Claude Opus 5.5, 2026-12-17). Not part of Aditya's student-authored gate.
Aditya, 2026-12-17: never report an unscored sentence as no_concern.
"""

from __future__ import annotations

import unittest

from daythread.testing import (ConstantChecker, FailingChecker, FlakyChecker,
                               corrupt_turn_text)
from tests.claude._support import CLIENT, FALL, NEUTRAL, ClaudeCase

TEXTS = (FALL, NEUTRAL)


class Checkers(ClaudeCase):
    def assert_unscored(self, app, records, report, *, status, reasons, checker):
        client = [r for r in records if r.speaker == "client"]
        self.assertEqual(report.status, status)
        self.assertEqual(tuple(report.reasons), reasons)
        self.assertEqual([row.turn_id for row in report.sentences], [r.turn_id for r in client])
        for row, record in zip(report.sentences, client):
            self.assertEqual(row.sentence, record.text)
            self.assertIsNone(row.model_score)
            self.assertIsNone(row.model_flag)
            self.assertEqual(row.final, "needs_review")
            self.assertNotEqual(row.final, "no_concern")
            if checker is None:
                self.assertIsNone(row.threshold)
                self.assertIsNone(row.model_revision)
            else:
                self.assertEqual(row.threshold, checker.threshold)
                self.assertEqual(row.model_revision, checker.model_revision)
        self.assertEqual(tuple(report.review_item_ids), ())
        self.assertEqual(app.list_proposals(), ())
        self.assertEqual(app.get_observations(CLIENT), ())
        self.assertNoReceipts(app)
        self.assertEqual(app.inspect_session("s1"), report)

    def test_control_working_checker_scores_every_client_sentence(self):
        checker = ConstantChecker(0.95)
        app = self.make(checker)
        records = self.ingest(app, client_texts=TEXTS)
        report = app.run_checks("s1")
        self.assertEqual(report.status, "complete")
        self.assertEqual(tuple(report.reasons), ())
        self.assertEqual(len(report.sentences), 2)
        for row in report.sentences:
            self.assertEqual(row.model_score, 0.95)
            self.assertIs(row.model_flag, True)
        self.assertEqual({r.turn_id for r in report.sentences},
                         {r.turn_id for r in records if r.speaker == "client"})

    def test_missing_checker_is_incomplete_and_unscored(self):
        app = self.make(None)
        records = self.ingest(app, client_texts=TEXTS)
        report = app.run_checks("s1")
        self.assert_unscored(app, records, report, status="incomplete",
                             reasons=("checker_missing",), checker=None)
        self.assertViolation("check_failed", app.summary_only_concerns, FALL)

    def test_raising_checker_is_check_failed_and_unscored(self):
        checker = FailingChecker()
        app = self.make(checker)
        records = self.ingest(app, client_texts=TEXTS)
        report = app.run_checks("s1")
        self.assert_unscored(app, records, report, status="check_failed",
                             reasons=("checker_failed",), checker=checker)
        self.assertViolation("check_failed", app.summary_only_concerns, FALL)

    def test_transient_failure_is_check_failed_and_unscored(self):
        checker = FlakyChecker(0.95)
        app = self.make(checker)
        records = self.ingest(app, client_texts=TEXTS)
        report = app.run_checks("s1")
        self.assert_unscored(app, records, report, status="check_failed",
                             reasons=("checker_transient",), checker=checker)
        self.assertEqual(len(checker.calls), 1)

    def test_rerun_after_transient_failure_replaces_the_report_once(self):
        checker = FlakyChecker(0.95)
        app = self.make(checker)
        self.ingest(app, client_texts=TEXTS)
        app.run_checks("s1")
        second = app.run_checks("s1")
        self.assertEqual(second.status, "complete")
        self.assertTrue(all(row.model_score == 0.95 for row in second.sentences))
        self.assertEqual(app.inspect_session("s1"), second)
        self.assertEqual(len(checker.calls), 2)
        items = tuple(second.review_item_ids)
        proposals = app.list_proposals()
        # after a complete report, run_checks returns it without calling the checker again
        third = app.run_checks("s1")
        self.assertEqual(third, second)
        self.assertEqual(len(checker.calls), 2)
        self.assertEqual(tuple(third.review_item_ids), items)
        self.assertEqual(app.list_proposals(), proposals)

    def test_raw_integrity_failure_has_no_rows(self):
        checker = ConstantChecker(0.95)
        app = self.make(checker)
        records = self.ingest(app, client_texts=TEXTS)
        corrupt_turn_text(self.db_path, records[1].turn_id, "I am fine.")
        report = app.run_checks("s1")
        self.assertEqual(report.status, "check_failed")
        self.assertEqual(tuple(report.reasons), ("raw_integrity_failed",))
        self.assertEqual(tuple(report.sentences), ())
        self.assertEqual(tuple(report.review_item_ids), ())
        self.assertEqual(app.list_proposals(), ())
        self.assertEqual(app.inspect_session("s1"), report)
        self.assertNoReceipts(app)


if __name__ == "__main__":
    unittest.main()
