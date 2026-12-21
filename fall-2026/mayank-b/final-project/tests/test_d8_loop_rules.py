"""Loop rules from Mayank's D8 answers 1-4 (notes/decisions-mayank.md, FP-CP12), written BEFORE the code changed.
Written by Claude Code from his words; each test quotes the line it checks. MECHANISM = Claude Code's way of
carrying out his rule."""
from __future__ import annotations

import json
import unittest

from tests.helpers import (NOW, REVIEWER, RIGHT, RIGHT_CLAIMS, TICKETS, WRONG, WRONG_CLAIMS, FakeExtract, as_text,
                           make_root, restart_note, tag)

from source_check import gate, loop
from source_check.store import Store

MANY = {f"T{i}": dict(TICKETS["T2"]) for i in range(80)}


class Clock:
    def __init__(self):
        self.t = 0.0

    def __call__(self):
        return self.t


class Rig(unittest.TestCase):
    run_config = None

    def setUp(self):
        self.root = make_root(tickets=MANY, run_config=self.run_config)
        self.store = Store(self.root)
        self.ex = FakeExtract({})

    def add(self, i, kind):
        draft = f"{RIGHT if kind != 'hold' else WRONG} {tag(i)}"
        claims = WRONG_CLAIMS if kind == "hold" else RIGHT_CLAIMS
        if kind == "retry":
            self.ex.script[draft] = ["not json", as_text(claims)]
        else:
            self.ex.script[draft] = [as_text(claims)]
        self.store.add_inbox({"ticket_id": f"T{i}", "draft": draft})

    def inbox_left(self):
        return len(list(self.store.inbox.glob("*.json")))


# --- D8.1 budget -------------------------------------------------------------------------------------
class Budget(Rig):
    def test_fifty_answers_by_default(self):
        """D8.1: 'At most 50 answers per run'."""
        for i in range(55):
            self.add(i, "pass")
        r = loop.run(self.store, self.ex, NOW)
        self.assertEqual((r["processed"], r["stopped_by"]), (50, "budget"))
        self.assertEqual(self.inbox_left(), 5)

    def test_claude_call_cap(self):
        """D8.1: '100 Claude calls'. MECHANISM: before each answer, stop if the worst case (2 calls) would pass the cap.
        Here the cap is 5 and every answer needs a retry (2 calls)."""
        (self.root / "config/run.json").write_text(json.dumps({"max_claude_calls": 5}))
        for i in range(4):
            self.add(i, "retry")
        r = loop.run(self.store, self.ex, NOW)
        self.assertEqual((r["processed"], r["stopped_by"]), (2, "claude call cap"))
        self.assertEqual(len(self.ex.calls), 4)

    def test_dollar_cap(self):
        """D8.1: 'a dollar cap ... whichever hits first'. Cost per call is read from the extractor (live: claude -p
        reports total_cost_usd)."""
        (self.root / "config/run.json").write_text(json.dumps({"max_usd": 0.05}))
        self.ex.last_cost_usd = 0.02
        for i in range(6):
            self.add(i, "pass")
        r = loop.run(self.store, self.ex, NOW)
        self.assertEqual((r["processed"], r["stopped_by"]), (3, "dollar cap"))

    def test_wall_clock_cap(self):
        """D8.1: 'a 15 minute wall clock cap'."""
        clock = Clock()
        base = self.ex

        def slow(draft):
            clock.t += 400            # each answer takes 6 min 40 s
            return base(draft)
        for i in range(6):
            self.add(i, "pass")
        r = loop.run(self.store, slow, NOW, clock=clock)
        self.assertEqual((r["processed"], r["stopped_by"]), (3, "wall clock cap"))

    def test_left_over_inbox_untouched(self):
        """D8.1: 'Anything left in the inbox stays there untouched. It doesn't become a HOLD'."""
        for i in range(5):
            self.add(i, "hold")
        loop.run(self.store, self.ex, NOW, budget=2)
        self.assertEqual(self.inbox_left(), 3)
        self.assertEqual(self.store.open_queue_count(), 2)


# --- D8.2 HOLD-rate rules ----------------------------------------------------------------------------
class HoldRate(Rig):
    def test_first_six_all_hold_stops(self):
        """D8.2: 'If the first 6 answers in a row all HOLD, stop.'"""
        for i in range(8):
            self.add(i, "hold")
        r = loop.run(self.store, self.ex, NOW)
        self.assertEqual((r["processed"], r["stopped_by"]), (6, "first 6 answers all HOLD"))

    def test_five_holds_then_pass_does_not_stop(self):
        for i, k in enumerate(["hold"] * 5 + ["pass", "hold", "hold"]):
            self.add(i, k)
        self.assertEqual(loop.run(self.store, self.ex, NOW)["stopped_by"], "inbox empty")

    def test_no_rate_rule_before_ten(self):
        """D8.2: the rate rule starts 'From 10 answers on'. 1 PASS then 8 HOLD (9 answers) does not stop."""
        for i, k in enumerate(["pass"] + ["hold"] * 8):
            self.add(i, k)
        self.assertEqual(loop.run(self.store, self.ex, NOW)["stopped_by"], "inbox empty")

    def test_rate_rule_at_ten_uses_all_so_far(self):
        """D8.2: 'Use all answers so far until there are 20 ... Stop if more than half are HOLDs.' 6 of 10."""
        for i, k in enumerate(["pass"] * 4 + ["hold"] * 6 + ["pass"]):
            self.add(i, k)
        r = loop.run(self.store, self.ex, NOW)
        self.assertEqual((r["processed"], r["stopped_by"]), (10, "more than half of the answers so far HOLD"))

    def test_half_at_ten_does_not_stop(self):
        for i, k in enumerate(["pass"] * 5 + ["hold"] * 5 + ["pass"]):
            self.add(i, k)
        self.assertEqual(loop.run(self.store, self.ex, NOW)["stopped_by"], "inbox empty")

    def test_after_twenty_uses_last_twenty(self):
        """D8.2: '... then the last 20.' 10 early HOLDs drop out of the window; 25 answers, never more than half."""
        for i, k in enumerate(["pass", "hold"] * 10 + ["pass"] * 5):
            self.add(i, k)
        self.assertEqual(loop.run(self.store, self.ex, NOW)["stopped_by"], "inbox empty")


class ConfigLogged(Rig):
    run_config = {"rate_max_fraction": 0.8, "streak_first_n": 6}

    def test_thresholds_come_from_config_and_are_logged_first(self):
        """D8.2: 'The thresholds go in a config file that's written and logged before each run'."""
        for i, k in enumerate(["pass"] * 4 + ["hold"] * 6):
            self.add(i, k)
        r = loop.run(self.store, self.ex, NOW)
        self.assertEqual(r["stopped_by"], "inbox empty")          # 6/10 is not more than 0.8
        log = self.store.read_log()
        self.assertEqual(log[0]["event"], "run_start")
        self.assertEqual(log[0]["config"]["rate_max_fraction"], 0.8)
        self.assertEqual(len(log[0]["config_sha256"]), 64)

    def test_config_change_mid_run_is_not_used(self):
        """D8.2: 'I never change them mid-run.' MECHANISM: config is read once at run start."""
        def ex(draft, base=self.ex):
            (self.root / "config/run.json").write_text(json.dumps({"rate_max_fraction": 0.0}))
            return base(draft)
        for i in range(3):
            self.add(i, "pass")
        self.assertEqual(loop.run(self.store, ex, NOW)["stopped_by"], "inbox empty")


# --- D8.3 stopped run vs the queue ---------------------------------------------------------------------
class StopVsQueue(Rig):
    def _stopped_with_held_item(self):
        for i in range(6):
            self.add(i, "hold")
        r = loop.run(self.store, self.ex, NOW)
        self.assertEqual(r["stopped_by"], "first 6 answers all HOLD")

    def test_new_processing_stops(self):
        """D8.3: 'Only new processing stops: no new extractions, no new checks, and no new PASS answers'."""
        self._stopped_with_held_item()
        self.add(99, "pass")
        calls = len(self.ex.calls)
        self.assertEqual(loop.run(self.store, self.ex, NOW)["processed"], 0)
        self.assertEqual(len(self.ex.calls), calls)

    def test_queue_keeps_working_while_loop_stopped(self):
        """D8.3: 'The queue keeps working. Approved answers and fallback lines still go out'."""
        self._stopped_with_held_item()
        v = gate.review_view(self.store, "T0", NOW)
        d = gate.decide(self.store, "T0", "approve", REVIEWER, "checked", NOW, code=gate.code(v))
        self.assertEqual(gate.release(self.store, d["decision_id"], NOW)["outcome"], "sent")
        v1 = gate.review_view(self.store, "T1", NOW)
        gate.decide(self.store, "T1", "reject", REVIEWER, "wrong", NOW, code=gate.code(v1))
        texts = [json.loads(p.read_text())["text"] for p in sorted(self.store.outbox.glob("*.json"))]
        self.assertIn(gate.FALLBACK_TEXT, texts)

    def test_unreadable_policy_file_freezes_everything(self):
        """D8.3: 'when the stop reason touches the release path itself, like ... a policy file is unreadable ...
        everything freezes, approvals included'."""
        self.add(0, "hold")
        loop.run(self.store, self.ex, NOW)
        v = gate.review_view(self.store, "T0", NOW)
        d = gate.decide(self.store, "T0", "approve", REVIEWER, "checked", NOW, code=gate.code(v))
        (self.root / "data/policies.json").write_text("{not json")
        self.add(1, "pass")
        r = loop.run(self.store, self.ex, NOW)
        self.assertTrue(self.store.stopped()["freeze"], r)
        self.assertEqual(gate.release(self.store, d["decision_id"], NOW)["outcome"], "refused")
        with self.assertRaises(gate.GateError):
            gate.decide(self.store, "T0", "reject", REVIEWER, "x", NOW, code="000000000000")
        self.assertEqual(list(self.store.outbox.glob("*.json")), [])

    def test_policy_file_changed_mid_run_freezes(self):
        """D8.3: '... or changed'. MECHANISM: the policy file's hash is taken at run start and re-checked before each
        answer."""
        def ex(draft, base=self.ex):
            p = self.root / "data/policies.json"
            pol = json.loads(p.read_text()); pol[0]["line"] += " (edited)"; p.write_text(json.dumps(pol))
            return base(draft)
        for i in range(3):
            self.add(i, "pass")
        r = loop.run(self.store, ex, NOW)
        self.assertEqual(r["processed"], 1)
        self.assertEqual(r["stopped_by"], "policy file changed during the run")
        self.assertTrue(self.store.stopped()["freeze"])

    def test_log_failure_freezes(self):
        """D8.3: '... like the log can't be written'."""
        for i in range(2):
            self.add(i, "pass")
        real = self.store.log
        state = {"n": 0}

        def flaky(event):
            state["n"] += 1
            if state["n"] == 3:                     # run_start ok, first check ok, then the send log fails
                raise OSError("disk full (simulated)")
            return real(event)
        self.store.log = flaky
        r = loop.run(self.store, self.ex, NOW)
        self.assertEqual(r["stopped_by"], "log write failed")
        self.assertTrue(self.store.stopped()["freeze"])
        self.assertEqual(list(self.store.outbox.glob("*.json")), [])


# --- D8.4 restart --------------------------------------------------------------------------------------
class Restart(Rig):
    def _stop(self):
        for i in range(6):
            self.add(i, "hold")
        loop.run(self.store, self.ex, NOW)
        return "first 6 answers all HOLD"

    def test_operator_allowlist_only(self):
        """D8.4: 'Only a person on the operator allowlist can restart ... Never the bot, never Claude'."""
        rule = self._stop()
        for who in ("sup-unknown", "claude", "support-bot", "", None):
            with self.assertRaises(PermissionError, msg=who):
                loop.restart(self.store, who, restart_note(rule), NOW)
        self.assertIsNotNone(self.store.stopped())

    def test_note_needs_all_five_parts(self):
        """D8.4: 'The code refuses a restart without that note'."""
        rule = self._stop()
        for field in ("rule_fired", "looked_at", "cause", "changed", "why_safe"):
            n = restart_note(rule); n[field] = "  "
            with self.assertRaises(ValueError, msg=field):
                loop.restart(self.store, REVIEWER, n, NOW)

    def test_note_must_name_the_rule_that_fired(self):
        """D8.4 'which stop rule fired'. MECHANISM: it must match the logged stop rule."""
        self._stop()
        with self.assertRaises(ValueError):
            loop.restart(self.store, REVIEWER, restart_note("budget"), NOW)

    def test_note_logged_with_id_and_time(self):
        """D8.4: 'the note goes in the log with their id and the time'."""
        rule = self._stop()
        loop.restart(self.store, REVIEWER, restart_note(rule), NOW)
        e = [x for x in self.store.read_log() if x["event"] == "restart"][-1]
        self.assertEqual((e["by"], e["at"], e["note"]["rule_fired"]), (REVIEWER, "2026-12-20T15:00:00Z", rule))

    def test_unknown_cause_means_ten_answer_budget_once(self):
        """D8.4: 'If the cause is "unknown", the restart runs with a smaller budget, 10 answers'."""
        rule = self._stop()
        loop.restart(self.store, REVIEWER, restart_note(rule, cause="unknown"), NOW)
        for i in range(10, 30):
            self.add(i, "pass")
        r = loop.run(self.store, self.ex, NOW)
        self.assertEqual((r["processed"], r["stopped_by"]), (10, "budget"))
        self.assertEqual(loop.run(self.store, self.ex, NOW)["processed"], 10)   # remaining 10; limit was for one run

    def test_nothing_to_restart(self):
        with self.assertRaises(ValueError):
            loop.restart(self.store, REVIEWER, restart_note("budget"), NOW)


if __name__ == "__main__":
    unittest.main()
