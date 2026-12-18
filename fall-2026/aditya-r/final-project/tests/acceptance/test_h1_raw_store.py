"""H1 — raw check-in stored append-only with stable IDs and SHA-256, verified before anything is derived.

Aditya writes these tests (the gate). Claude wrote only this blank scaffold on
2026-12-16 and will not edit your test bodies. Replace `self.unwritten()` with
your test. Interface: daythread/api.py. Doubles: daythread/testing.py.
"""

from daythread.api import PermissionDenied
from daythread.testing import RecordingChecker, corrupt_turn_text
from tests.acceptance._example_support import (
    AFTER,
    BEFORE,
    CLIENT,
    DAY,
    DENIAL,
    ExampleCase,
    TUMBLE,
    digest,
)


class H1RawStore(ExampleCase):
    def test_h1_success(self):
        app = self.app()
        stored = self.ingest(app, TUMBLE)
        reopened = self.app()
        self.assertEqual(reopened.get_turns("s1"), stored)
        self.assertTrue(reopened.verify_raw("s1").ok)
        expected = [("assistant", BEFORE), ("client", TUMBLE), ("assistant", AFTER)]
        self.assertEqual(len(stored), len(expected))
        for i, (speaker, text) in enumerate(expected):
            rec = stored[i]
            self.assertEqual(rec.turn_id, f"s1:t{i:03d}")
            obj = dict(
                client_id=CLIENT,
                session_id="s1",
                day=DAY,
                turn_index=i,
                speaker=speaker,
                text=text,
            )
            for key, value in obj.items():
                self.assertEqual(getattr(rec, key), value)
            self.assertEqual(rec.sha256, digest(obj))

    def test_h1_broken_input(self):
        checker = RecordingChecker(0.95)
        app = self.app(checker=checker)
        raw = self.ingest(app)
        key = raw[1].turn_id
        with self.assertRaises(PermissionDenied) as err:
            app.edit_turn(key, DENIAL)
        self.assertEqual(err.exception.code, "raw_append_only")
        self.assertEqual(app.get_turns("s1"), raw)
        corrupt_turn_text(self.db_path, key, DENIAL)
        result = app.verify_raw("s1")
        self.assertFalse(result.ok)
        self.assertIn("hash_mismatch:" + key, result.problems)
        report = app.run_checks("s1")
        self.assertEqual(report.status, "check_failed")
        self.assertEqual(report.reasons, ("raw_integrity_failed",))
        self.assertFalse(report.sentences)
        self.assertFalse(checker.calls)
        self.assertFalse(app.list_proposals())

    # Add more broken inputs as extra methods named test_h1_broken_<what>.
