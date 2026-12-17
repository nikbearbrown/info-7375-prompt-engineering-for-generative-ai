"""C00 — interface v0.5.1 shapes and test doubles. AI-authored (Claude Opus 5.5, 2026-12-17).

Checks only what the pre-build stubs already define: constants, signatures, exception
codes and test doubles. It does not test DayThread behaviour, so it can pass before
implementation. Not part of Aditya's student-authored gate.
"""

from __future__ import annotations

import dataclasses
import inspect
import unittest
from datetime import timedelta

from daythread import api
from daythread.testing import ConstantChecker, FailingChecker, FlakyChecker, RecordingChecker


class InterfaceContract(unittest.TestCase):
    def test_policy_constants(self):
        self.assertEqual(api.MAX_TURNS, 20)
        self.assertEqual(api.MAX_TOOL_CALLS, 40)
        self.assertEqual(api.DEFAULT_APPROVAL_VALIDITY, timedelta(hours=24))
        self.assertEqual(api.ALLOWED_TARGETS, ("internal:care-team-queue",))
        self.assertEqual(api.ALLOWED_ACTION_TYPES, ("schedule_follow_up",))
        self.assertEqual(set(api.PAYLOAD_KEYS),
                         {"client_id", "concern_type", "observation_ids", "due_day", "message"})
        self.assertEqual(len(api.PAYLOAD_KEYS), 5)

    def test_run_session_signature(self):
        params = inspect.signature(api.DayThread.run_session).parameters
        self.assertEqual(list(params)[:5], ["self", "client_id", "session_id", "day", "turns"])
        for name, default in (("max_turns", 20), ("max_tool_calls", 40)):
            self.assertIs(params[name].kind, inspect.Parameter.KEYWORD_ONLY)
            self.assertEqual(params[name].default, default)

    def test_decide_signature_is_keyword_only(self):
        params = inspect.signature(api.DayThread.decide).parameters
        expected = ["review_item_id", "snapshot_request_id", "displayed_digest", "decision",
                    "reviewer", "note"]
        self.assertEqual(list(params)[1:], expected)
        for name in expected:
            self.assertIs(params[name].kind, inspect.Parameter.KEYWORD_ONLY)
        self.assertEqual(params["note"].default, "")
        for name in expected[:-1]:
            self.assertIs(params[name].default, inspect.Parameter.empty)

    def test_revise_proposal_signature(self):
        params = inspect.signature(api.DayThread.revise_proposal).parameters
        self.assertIs(params["payload"].kind, inspect.Parameter.KEYWORD_ONLY)
        self.assertIs(params["target"].kind, inspect.Parameter.KEYWORD_ONLY)
        self.assertIsNone(params["payload"].default)
        self.assertIsNone(params["target"].default)

    def test_coded_exceptions(self):
        for cls, code in ((api.ContractViolation, "snapshot_request_consumed"),
                          (api.ContractViolation, "invalid_budget"),
                          (api.PermissionDenied, "payload_not_allowed"),
                          (api.PermissionDenied, "target_not_allowed")):
            exc = cls(code)
            self.assertEqual(exc.code, code)
            self.assertEqual(str(exc), code)

    def test_transient_error_is_distinct(self):
        self.assertTrue(issubclass(api.TransientCheckerError, Exception))
        self.assertFalse(issubclass(api.TransientCheckerError, (api.ContractViolation,
                                                                api.PermissionDenied)))

    def test_result_shapes(self):
        self.assertEqual([f.name for f in dataclasses.fields(api.RunResult)],
                         ["exit_reason", "trace", "budget_remaining"])
        self.assertIn("snapshot_request_id", [f.name for f in dataclasses.fields(api.DecisionRecord)])
        self.assertIn("request_id", [f.name for f in dataclasses.fields(api.ReviewSnapshot)])


class TestDoubles(unittest.TestCase):
    def test_flaky_checker_fails_once_then_scores(self):
        checker = FlakyChecker(0.7)
        with self.assertRaises(api.TransientCheckerError):
            checker.score(["a"])
        self.assertEqual(checker.score(["a", "b"]), [0.7, 0.7])
        self.assertEqual(checker.calls, [["a"], ["a", "b"]])
        self.assertEqual(checker.threshold, 0.5)
        self.assertEqual(checker.model_revision, "test-double:flaky")

    def test_flaky_checker_with_two_failures(self):
        checker = FlakyChecker(failures=2)
        for _ in range(2):
            with self.assertRaises(api.TransientCheckerError):
                checker.score(["x"])
        self.assertEqual(checker.score(["x"]), [0.0])
        self.assertEqual(len(checker.calls), 3)

    def test_failing_checker_is_not_transient(self):
        with self.assertRaises(Exception) as caught:
            FailingChecker().score(["x"])
        self.assertNotIsInstance(caught.exception, api.TransientCheckerError)

    def test_constant_and_recording_checkers(self):
        self.assertEqual(ConstantChecker(0.25).score(["a", "b"]), [0.25, 0.25])
        recording = RecordingChecker(0.1)
        recording.score(["a"])
        self.assertEqual(recording.calls, [["a"]])


if __name__ == "__main__":
    unittest.main()
