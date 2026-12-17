"""C09 — every run_session budget boundary, retry and exhaustion case (INTERFACE §9, v0.5.1).

AI-authored (Claude Opus 5.5, 2026-12-17). Not part of Aditya's student-authored gate.
Aditya (worksheet C8, 2026-12-17): 20 turns across all speakers, 40 tool calls, one retry
only for a transient checker failure, charged to the budget; no overrun; strict turn limit
with overflow turns never stored or evaluated.
"""

from __future__ import annotations

import json
import unittest

from daythread.api import Turn
from daythread.testing import ConstantChecker, FailingChecker, FlakyChecker, RecordingChecker
from tests.claude._support import CLIENT, DAY, FALL, ClaudeCase, turn_sha256

ENTRY_KEYS = {"step", "kind", "name", "outcome", "turns_used", "tool_calls_used", "detail"}
NOTICE_KEYS = {"budget", "limit", "pending", "attempt", "turns_unprocessed", "actionable"}
RUN_CHECKS_KEYS = {"attempt", "status", "reasons", "review_item_ids"}
SPEAKERS = ("assistant", "client", "other:daughter")


def make_turns(n: int) -> list[Turn]:
    """n turns cycling through three speakers; client text carries no concern."""
    texts = {"assistant": "How is your week going, part {i}?",
             "client": "I watered the plants by the window, part {i}.",
             "other:daughter": "She seems cheerful today, part {i}."}
    return [Turn(SPEAKERS[i % 3], texts[SPEAKERS[i % 3]].format(i=i)) for i in range(n)]


class LoopBudget(ClaudeCase):
    def run_loop(self, checker, n_turns, sid="s1", turns=None, **budgets):
        app = self.make(checker)
        turns = make_turns(n_turns) if turns is None else turns
        result = app.run_session(CLIENT, sid, DAY, turns, **budgets)
        limits = (budgets.get("max_turns", 20), budgets.get("max_tool_calls", 40))
        trace = self.assert_trace_invariants(result, sid, len(turns), *limits)
        return app, result, trace

    def assert_trace_invariants(self, result, sid, n_input, max_turns, max_tool_calls):
        trace = list(result.trace)
        self.assertTrue(trace)
        turns_used = calls_used = 0
        for step, entry in enumerate(trace, 1):
            self.assertEqual(set(entry), ENTRY_KEYS)
            self.assertEqual(entry["step"], step)
            self.assertIn(entry["kind"], {"tool_call", "notice", "stop"})
            if entry["kind"] == "tool_call":
                self.assertIn(entry["name"], {"record_turn", "verify_raw", "run_checks"})
                self.assertEqual(entry["tool_calls_used"], calls_used + 1)
                self.assertEqual(entry["turns_used"],
                                 turns_used + (1 if entry["name"] == "record_turn" else 0))
                if entry["name"] == "record_turn":
                    self.assertEqual(entry["outcome"], "ok")
                    self.assertEqual(entry["detail"], {"turn_id": f"{sid}:t{turns_used:03d}"})
                elif entry["name"] == "verify_raw":
                    self.assertEqual(set(entry["detail"]), {"problems"})
                else:
                    self.assertEqual(set(entry["detail"]), RUN_CHECKS_KEYS)
            else:
                self.assertEqual((entry["turns_used"], entry["tool_calls_used"]),
                                 (turns_used, calls_used))
            if entry["kind"] == "notice":
                self.assertIn(entry["name"], {"budget_exhausted", "checker_missing"})
                self.assertEqual(entry["outcome"], "not_actionable")
                self.assertIs(entry["detail"]["actionable"], False)
                if entry["name"] == "budget_exhausted":
                    self.assertEqual(set(entry["detail"]), NOTICE_KEYS)
                else:
                    self.assertEqual(entry["detail"], {"actionable": False})
            turns_used, calls_used = entry["turns_used"], entry["tool_calls_used"]
        stops = [e for e in trace if e["kind"] == "stop"]
        self.assertEqual(len(stops), 1)
        self.assertEqual(trace[-1]["kind"], "stop")
        self.assertEqual(trace[-1]["name"], "exit")
        self.assertEqual(trace[-1]["outcome"], result.exit_reason)
        self.assertEqual(trace[-1]["detail"], {})
        self.assertIn(result.exit_reason, {"completed", "halted", "incomplete"})
        self.assertLessEqual(turns_used, max_turns)
        self.assertLessEqual(calls_used, max_tool_calls)
        self.assertEqual(sum(e["kind"] == "tool_call" for e in trace), calls_used)
        self.assertEqual(sum(e["name"] == "record_turn" for e in trace), turns_used)
        self.assertEqual(result.budget_remaining,
                         {"turns": max_turns - turns_used, "tool_calls": max_tool_calls - calls_used})
        # never imply that unrecorded turns were evaluated: their ids appear nowhere
        dumped = json.dumps(trace)
        for k in range(turns_used, n_input):
            self.assertNotIn(f"{sid}:t{k:03d}", dumped)
        return trace

    def names(self, trace):
        return [e["name"] for e in trace]

    def checks(self, trace):
        return [e for e in trace if e["name"] == "run_checks"]

    def notice(self, trace):
        (found,) = [e for e in trace if e["name"] == "budget_exhausted"]
        return found["detail"]

    def assert_nothing_actionable(self, app, sid="s1"):
        self.assertEqual(app.list_proposals(), ())
        self.assertEqual(app.get_observations(CLIENT), ())
        self.assertNoReceipts(app)

    # ---- the 20/21-turn boundary
    def test_20_turns_completes_at_the_turn_limit(self):
        app, result, trace = self.run_loop(ConstantChecker(0.0), 20)
        self.assertEqual(result.exit_reason, "completed")
        self.assertEqual(self.names(trace), ["record_turn"] * 20 + ["verify_raw", "run_checks", "exit"])
        self.assertEqual(result.budget_remaining, {"turns": 0, "tool_calls": 18})
        (check,) = self.checks(trace)
        self.assertEqual((check["outcome"], check["detail"]["attempt"], check["detail"]["status"]),
                         ("ok", 1, "complete"))
        self.assertEqual(len(app.get_turns("s1")), 20)
        self.assertEqual(app.inspect_session("s1").status, "complete")

    def test_21_turns_is_incomplete_and_overflow_is_never_stored_or_scored(self):
        checker = RecordingChecker(0.0)
        turns = make_turns(21)
        app, result, trace = self.run_loop(checker, 21, turns=turns)
        self.assertEqual(result.exit_reason, "incomplete")
        self.assertEqual(self.names(trace), ["record_turn"] * 20 + ["budget_exhausted", "exit"])
        self.assertEqual(self.notice(trace), {"budget": "turns", "limit": 20, "pending": "record_turn",
                                              "attempt": None, "turns_unprocessed": 1,
                                              "actionable": False})
        self.assertEqual(result.budget_remaining, {"turns": 0, "tool_calls": 20})
        stored = app.get_turns("s1")
        self.assertEqual([(r.speaker, r.text) for r in stored], [(t.speaker, t.text) for t in turns[:20]])
        self.assertEqual(checker.calls, [])
        self.assertViolation("not_checked", app.inspect_session, "s1")
        self.assert_nothing_actionable(app)

    def test_exact_unprocessed_count(self):
        app, result, trace = self.run_loop(RecordingChecker(0.0), 25)
        self.assertEqual(result.exit_reason, "incomplete")
        self.assertEqual(self.notice(trace)["turns_unprocessed"], 5)
        self.assertEqual(len(app.get_turns("s1")), 20)

    def test_turn_budget_is_checked_before_tool_budget(self):
        app, result, trace = self.run_loop(ConstantChecker(0.0), 4, max_turns=3, max_tool_calls=3)
        self.assertEqual(result.exit_reason, "incomplete")
        self.assertEqual(self.notice(trace), {"budget": "turns", "limit": 3, "pending": "record_turn",
                                              "attempt": None, "turns_unprocessed": 1,
                                              "actionable": False})

    # ---- tool-call limits
    def test_completion_on_the_last_allowed_tool_call(self):
        app, result, trace = self.run_loop(ConstantChecker(0.0), 3, max_tool_calls=5)
        self.assertEqual(result.exit_reason, "completed")
        self.assertEqual(result.budget_remaining, {"turns": 17, "tool_calls": 0})

    def test_tool_budget_stops_before_run_checks(self):
        checker = RecordingChecker(0.0)
        app, result, trace = self.run_loop(checker, 3, max_tool_calls=4)
        self.assertEqual(result.exit_reason, "incomplete")
        self.assertEqual(self.names(trace)[-2:], ["budget_exhausted", "exit"])
        self.assertEqual(self.notice(trace), {"budget": "tool_calls", "limit": 4, "pending": "run_checks",
                                              "attempt": 1, "turns_unprocessed": 0,
                                              "actionable": False})
        self.assertEqual(checker.calls, [])
        self.assertViolation("not_checked", app.inspect_session, "s1")
        self.assert_nothing_actionable(app)

    def test_tool_budget_stops_before_verify_raw(self):
        app, result, trace = self.run_loop(RecordingChecker(0.0), 3, max_tool_calls=3)
        self.assertEqual(result.exit_reason, "incomplete")
        self.assertEqual(self.notice(trace), {"budget": "tool_calls", "limit": 3, "pending": "verify_raw",
                                              "attempt": None, "turns_unprocessed": 0,
                                              "actionable": False})
        self.assert_nothing_actionable(app)

    def test_tool_budget_stops_before_recording_remaining_turns(self):
        app, result, trace = self.run_loop(RecordingChecker(0.0), 3, max_tool_calls=2)
        self.assertEqual(result.exit_reason, "incomplete")
        self.assertEqual(self.notice(trace), {"budget": "tool_calls", "limit": 2, "pending": "record_turn",
                                              "attempt": None, "turns_unprocessed": 1,
                                              "actionable": False})
        self.assertEqual(len(app.get_turns("s1")), 2)
        self.assert_nothing_actionable(app)

    # ---- retry
    def test_transient_failure_retried_once_within_budget(self):
        checker = FlakyChecker(0.0)
        app, result, trace = self.run_loop(checker, 3, max_tool_calls=6)
        self.assertEqual(result.exit_reason, "completed")
        first, second = self.checks(trace)
        self.assertEqual((first["outcome"], first["detail"]["attempt"]), ("transient_failure", 1))
        self.assertEqual(first["detail"]["status"], "check_failed")
        self.assertEqual(list(first["detail"]["reasons"]), ["checker_transient"])
        self.assertEqual(list(first["detail"]["review_item_ids"]), [])
        self.assertEqual((second["outcome"], second["detail"]["attempt"]), ("ok", 2))
        self.assertEqual(second["detail"]["status"], "complete")
        self.assertEqual(len(checker.calls), 2)
        self.assertEqual(result.budget_remaining["tool_calls"], 0)

    def test_retry_needs_budget(self):
        checker = FlakyChecker(0.0)
        app, result, trace = self.run_loop(checker, 3, max_tool_calls=5)
        self.assertEqual(result.exit_reason, "incomplete")
        self.assertEqual(self.notice(trace), {"budget": "tool_calls", "limit": 5, "pending": "run_checks",
                                              "attempt": 2, "turns_unprocessed": 0,
                                              "actionable": False})
        self.assertEqual(len(checker.calls), 1)
        stored = app.inspect_session("s1")
        self.assertEqual((stored.status, tuple(stored.reasons)), ("check_failed", ("checker_transient",)))
        self.assertTrue(all(row.final == "needs_review" for row in stored.sentences))
        self.assert_nothing_actionable(app)

    def test_retry_on_the_last_allowed_call_with_20_turns(self):
        app, result, trace = self.run_loop(FlakyChecker(0.0), 20, max_tool_calls=23)
        self.assertEqual(result.exit_reason, "completed")
        self.assertEqual(result.budget_remaining, {"turns": 0, "tool_calls": 0})

    def test_retry_blocked_one_call_short_with_20_turns(self):
        app, result, trace = self.run_loop(FlakyChecker(0.0), 20, max_tool_calls=22)
        self.assertEqual(result.exit_reason, "incomplete")
        self.assertEqual(self.notice(trace)["pending"], "run_checks")
        self.assertEqual(self.notice(trace)["attempt"], 2)

    def test_second_transient_failure_halts_without_third_attempt(self):
        checker = FlakyChecker(0.0, failures=2)
        app, result, trace = self.run_loop(checker, 3)
        self.assertEqual(result.exit_reason, "halted")
        self.assertEqual([(c["outcome"], c["detail"]["attempt"]) for c in self.checks(trace)],
                         [("transient_failure", 1), ("transient_failure", 2)])
        self.assertEqual(len(checker.calls), 2)
        self.assertNotIn("budget_exhausted", self.names(trace))
        self.assert_nothing_actionable(app)

    def test_permanent_failure_is_not_retried(self):
        app, result, trace = self.run_loop(FailingChecker(), 3)
        self.assertEqual(result.exit_reason, "halted")
        (check,) = self.checks(trace)
        self.assertEqual(check["outcome"], "failed")
        self.assertEqual(list(check["detail"]["reasons"]), ["checker_failed"])
        self.assert_nothing_actionable(app)

    def test_missing_checker_is_incomplete_without_retry(self):
        app, result, trace = self.run_loop(None, 3)
        self.assertEqual(result.exit_reason, "incomplete")
        self.assertEqual(self.names(trace)[-3:], ["run_checks", "checker_missing", "exit"])
        (check,) = self.checks(trace)
        self.assertEqual(check["outcome"], "incomplete")
        self.assertEqual(list(check["detail"]["reasons"]), ["checker_missing"])
        self.assertNotIn("budget_exhausted", self.names(trace))
        self.assert_nothing_actionable(app)

    # ---- refusals before any step
    def test_invalid_budgets_refused_without_recording(self):
        app = self.make(ConstantChecker(0.0))
        for budgets in ({"max_turns": 21}, {"max_turns": 0}, {"max_tool_calls": 41},
                        {"max_tool_calls": 0}, {"max_turns": 5.0}, {"max_tool_calls": -1}):
            with self.subTest(**budgets):
                self.assertViolation("invalid_budget", app.run_session, CLIENT, "s1", DAY,
                                     make_turns(3), **budgets)
        # nothing was recorded, so the same session id still runs
        self.assertEqual(app.run_session(CLIENT, "s1", DAY, make_turns(3)).exit_reason, "completed")

    def test_empty_turns_refused(self):
        app = self.make(ConstantChecker(0.0))
        self.assertViolation("no_turns", app.run_session, CLIENT, "s1", DAY, [])
        self.assertEqual(app.run_session(CLIENT, "s1", DAY, make_turns(3)).exit_reason, "completed")

    def test_existing_session_refused(self):
        app = self.make(ConstantChecker(0.0))
        app.ingest_session(CLIENT, "s1", DAY, make_turns(3))
        self.assertViolation("session_exists", app.run_session, CLIENT, "s1", DAY, make_turns(3))
        app.run_session(CLIENT, "s2", DAY, make_turns(3))
        self.assertViolation("session_exists", app.run_session, CLIENT, "s2", DAY, make_turns(3))
        self.assertEqual(len(app.get_turns("s1")), 3)
        self.assertEqual(len(app.get_turns("s2")), 3)

    # ---- what a run may and may not do
    def test_run_records_turns_like_ingest(self):
        turns = make_turns(5)
        app, result, _trace = self.run_loop(ConstantChecker(0.0), 5, turns=turns)
        stored = app.get_turns("s1")
        self.assertEqual([r.turn_id for r in stored], [f"s1:t{i:03d}" for i in range(5)])
        self.assertEqual([r.turn_index for r in stored], list(range(5)))
        self.assertEqual([(r.speaker, r.text) for r in stored], [(t.speaker, t.text) for t in turns])
        for record in stored:
            self.assertEqual((record.client_id, record.session_id, record.day), (CLIENT, "s1", DAY))
            self.assertEqual(record.sha256, turn_sha256(record))
        self.assertTrue(app.verify_raw("s1").ok)

    def test_completed_run_leaves_review_items_pending(self):
        turns = [Turn("assistant", "How was your evening?"), Turn("client", FALL)]
        app, result, trace = self.run_loop(ConstantChecker(0.95), 2, turns=turns)
        self.assertEqual(result.exit_reason, "completed")
        (check,) = self.checks(trace)
        ids = list(check["detail"]["review_item_ids"])
        self.assertTrue(ids)
        self.assertEqual(ids, list(app.inspect_session("s1").review_item_ids))
        proposals = app.list_proposals()
        self.assertTrue(proposals)
        self.assertEqual({p["status"] for p in proposals}, {"pending"})
        self.assertNoReceipts(app)


if __name__ == "__main__":
    unittest.main()
