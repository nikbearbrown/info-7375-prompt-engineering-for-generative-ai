"""Repeat suppression, the per-call deadline, and per-step telemetry (C-010).

All three come from one preserved run,
evidence/runs/dev-stale-cache-01-live-02/, and each of them from a specific
number in it:

  repeat suppression  its first four steps were all read_deploys with
                      identical arguments, collecting the same three deploy
                      events four times; 59 of its 116 records were exact
                      duplicates of earlier ones.

  the deadline        one step ran 2904 seconds -- longer than the entire
                      900-second budget -- under a 300-second setting, with
                      runtime_model_calls of 12 for 12 steps proving there
                      was no retry. One call, ten times its own timeout, no
                      error. A socket timeout bounds each blocking socket
                      operation, not the call; a budget checked between steps
                      cannot interrupt a step already in progress.

  telemetry           the run recorded prompt size nowhere, token counts
                      nowhere, and latency nowhere, so the overflow that
                      caused its failure was invisible in its own evidence.

Offline and deterministic: replay transcripts, injected clocks, stubbed
transport. Nothing here opens a socket.
"""

from __future__ import annotations

import os
import sys
import time
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agent import loop as loop_module  # noqa: E402
from agent import model as model_module  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
RUN_DIR = os.path.join(HERE, "fixtures", "run-stale-cache-01")
TRANSCRIPTS = os.path.join(HERE, "fixtures", "transcripts")
FIXED_NOW = "2026-12-17T10:00:00Z"


def transcript(name):
    return os.path.join(TRANSCRIPTS, "%s.json" % name)


def fixed_now():
    return FIXED_NOW


class StepClock(object):
    """Monotonic, advancing a fixed amount per reading. No wall clock."""

    def __init__(self, step=0.1):
        self.step = step
        self.t = 0.0

    def __call__(self):
        value = self.t
        self.t += self.step
        return value


def run_with(name, **overrides):
    kwargs = dict(
        run_dir=RUN_DIR,
        scenario_id="stale-cache-01",
        adapter="replay",
        transcript=transcript(name),
        now=fixed_now,
        clock=StepClock(),
        write=False,
    )
    kwargs.update(overrides)
    return loop_module.run(**kwargs)


def run_capturing_steps(name, **overrides):
    """Return (manifest, steps). The loop keeps steps internally, so capture
    them through the writer rather than re-deriving them."""
    captured = {}
    real = loop_module._write_run

    def spy(*args, **kwargs):
        # _write_run(evidence_root, run_id, manifest, evidence, claims, steps, ...)
        captured["steps"] = args[5] if len(args) > 5 else kwargs.get("steps")
        captured["run_config"] = kwargs.get("run_config")
        return real(*args, **kwargs)

    loop_module._write_run = spy
    try:
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            overrides.setdefault("write", True)
            overrides.setdefault("evidence_root", os.path.join(tmp, "evidence"))
            overrides.setdefault("snapshot_sources", False)
            manifest = run_with(name, **overrides)
    finally:
        loop_module._write_run = real
    return manifest, captured.get("steps") or [], captured.get("run_config")


# ---------------------------------------------------------------------------
# repeat suppression
# ---------------------------------------------------------------------------

class TestRepeatSuppression(unittest.TestCase):
    def test_the_same_call_twice_is_run_once(self):
        manifest, steps, _cfg = run_capturing_steps("repeat-deploys")
        kinds = [s.get("kind") for s in steps]
        self.assertEqual(kinds[0], "tool_call")
        self.assertEqual(kinds[1], "repeat_suppressed")
        self.assertEqual(kinds[2], "repeat_suppressed")

    def test_a_suppressed_repeat_adds_no_evidence(self):
        """The preserved run collected 3 deploy events four times over."""
        manifest, steps, _cfg = run_capturing_steps("repeat-deploys")
        first = len(steps[0]["evidence_added"])
        self.assertEqual(steps[1]["evidence_added"], [])
        self.assertEqual(steps[2]["evidence_added"], [])
        self.assertEqual(manifest["evidence_count"], first)

    def test_the_repeat_still_appears_in_the_tool_call_record(self):
        """It was asked for. Hiding the ask would hide the behaviour."""
        manifest, _steps, _cfg = run_capturing_steps("repeat-deploys")
        names = [c["tool"] for c in manifest["tool_calls"]]
        self.assertEqual(names, ["read_deploys", "read_deploys", "read_deploys"])

    def test_the_suppression_names_the_step_it_repeats(self):
        _m, steps, _cfg = run_capturing_steps("repeat-deploys")
        self.assertEqual(steps[1]["repeat_of_step"], 1)
        self.assertEqual(steps[2]["repeat_of_step"], 1)

    def test_the_model_is_told_what_to_do_instead(self):
        """Telling it "no" without telling it "try this" just wastes a step."""
        _m, steps, _cfg = run_capturing_steps("repeat-deploys")
        note = steps[1]["error"]
        self.assertIn("already ran read_deploys", note)
        self.assertIn("evidence has not changed", note)
        for option in ("another tool", "different arguments", "conclude", "abstain"):
            self.assertIn(option, note)

    def test_the_suppression_reaches_the_next_prompt(self):
        """A rejection the model never sees changes nothing about its next move."""
        prompts = []
        real = loop_module.build_prompt_planned

        def recording(*args, **kwargs):
            text, plan = real(*args, **kwargs)
            prompts.append(text)
            return text, plan

        loop_module.build_prompt_planned = recording
        try:
            run_with("repeat-deploys")
        finally:
            loop_module.build_prompt_planned = real
        self.assertGreaterEqual(len(prompts), 3)
        self.assertIn("already ran read_deploys", prompts[2])

    def test_it_is_counted_in_the_run_config(self):
        _m, _steps, cfg = run_capturing_steps("repeat-deploys")
        self.assertEqual(cfg["repeats_suppressed"], 2)

    def test_a_changed_answer_is_not_a_repeat(self):
        """The test is "would the answer differ", not "have you asked before".

        If the evidence underneath a tool really did change, the second call
        returns new information and suppressing it would lose a fact.
        """
        from agent import tools as tools_pkg

        real = tools_pkg.dispatch
        calls = {"n": 0}

        def changing(name, **kwargs):
            calls["n"] += 1
            records = real(name, **kwargs)
            if calls["n"] > 1:
                for record in records:
                    record["content"] = record["content"] + " CHANGED"
                    record.pop("sha256", None)
            return records

        tools_pkg.dispatch = changing
        try:
            _m, steps, _cfg = run_capturing_steps("repeat-deploys")
        finally:
            tools_pkg.dispatch = real
        self.assertEqual(steps[1]["kind"], "tool_call")
        self.assertTrue(steps[1]["evidence_added"])

    def test_suppression_does_not_change_the_stop_reason(self):
        """It removes wasted work; it does not decide the run's outcome."""
        manifest, _steps, _cfg = run_capturing_steps("repeat-deploys")
        self.assertEqual(manifest["stop_reason"], "insufficient_evidence")


# ---------------------------------------------------------------------------
# the per-call deadline
# ---------------------------------------------------------------------------

class TestTheCallDeadlineIsReal(unittest.TestCase):
    def test_a_call_that_overruns_is_abandoned(self):
        """The 2904-second step, in miniature and in under a second."""
        real = model_module._http_post_json

        def slow(url, body, timeout):
            time.sleep(5.0)
            return "{}"

        model_module._http_post_json = slow
        try:
            started = time.monotonic()
            with self.assertRaises(model_module.DeadlineExceeded):
                model_module._post_json_within_deadline("http://x", {}, 0.2)
            elapsed = time.monotonic() - started
        finally:
            model_module._http_post_json = real
        self.assertLess(elapsed, 2.0, "the deadline did not bound the call")

    def test_an_overrun_is_reported_as_a_timeout_not_a_crash(self):
        real = model_module._http_post_json

        def slow(url, body, timeout):
            time.sleep(5.0)
            return "{}"

        model_module._http_post_json = slow
        try:
            result, failure = model_module.call_ollama("hello", timeout=0.2)
        finally:
            model_module._http_post_json = real
        self.assertIsNone(result)
        self.assertEqual(failure["kind"], "timeout")
        self.assertIn("wall-clock deadline", failure["reason"])

    def test_a_socket_timeout_and_a_deadline_are_different_claims(self):
        """One says no byte arrived for N seconds. The other says the call
        took longer than N seconds. The second does not follow from the
        first, and believing it did is what cost 48 minutes."""
        import socket

        kind_a, _ = model_module._classify_transport_error(socket.timeout())
        kind_b, reason_b = model_module._classify_transport_error(
            model_module.DeadlineExceeded(300.0)
        )
        self.assertEqual(kind_a, "timeout")
        self.assertEqual(kind_b, "timeout")
        self.assertIn("wall-clock", reason_b)

    def test_a_fast_call_is_unaffected(self):
        real = model_module._http_post_json
        model_module._http_post_json = lambda url, body, timeout: '{"response": "ok"}'
        try:
            raw = model_module._post_json_within_deadline("http://x", {}, 5.0)
        finally:
            model_module._http_post_json = real
        self.assertEqual(raw, '{"response": "ok"}')

    def test_an_error_inside_the_call_is_raised_on_the_callers_thread(self):
        """A worker thread that swallowed exceptions would turn every
        transport failure into a deadline overrun and mislabel all of them."""
        real = model_module._http_post_json

        def boom(url, body, timeout):
            raise ValueError("kaboom")

        model_module._http_post_json = boom
        try:
            with self.assertRaises(ValueError):
                model_module._post_json_within_deadline("http://x", {}, 5.0)
        finally:
            model_module._http_post_json = real


class TestTheClockDoesNotStopWhenTheMachineSleeps(unittest.TestCase):
    """The real cause of the 2904-second step, and it is not a timeout bug.

    time.monotonic() on macOS derives from mach_absolute_time(), which does
    not advance across system sleep, and Python enforces socket timeouts
    against exactly that clock. Measured on the build machine 2026-12-17:
    uptime by wall clock 4,836,754 s against time.monotonic() of 1,879,439 s
    -- the monotonic clock 821 hours behind. The 300-second timeout never
    failed; it was counting against a clock that was stopped. pmset puts the
    machine in Deep Idle across that window, waking at 19:42:19, and the
    step completed at 19:42:32. Re-sent, the same prompt takes 45.8 s.
    """

    def test_a_frozen_monotonic_clock_does_not_freeze_the_deadline(self):
        """Monotonic says no time passed. The wall clock says 100 s did."""
        mono0 = time.monotonic()
        wall0 = time.time() - 100.0
        self.assertGreaterEqual(model_module.elapsed_seconds(mono0, wall0), 99.0)

    def test_a_wall_clock_stepped_backwards_cannot_rewind_the_deadline(self):
        """NTP moving the wall clock back is why monotonic exists. Taking the
        larger of the two keeps that protection while catching sleep."""
        mono0 = time.monotonic()
        wall0 = time.time() + 1000.0
        elapsed = model_module.elapsed_seconds(mono0, wall0)
        self.assertGreaterEqual(elapsed, 0.0)
        self.assertLess(elapsed, 1.0)

    def test_normally_the_two_clocks_agree(self):
        mono0, wall0 = time.monotonic(), time.time()
        time.sleep(0.05)
        elapsed = model_module.elapsed_seconds(mono0, wall0)
        self.assertGreater(elapsed, 0.04)
        self.assertLess(elapsed, 2.0)

    def test_the_loops_default_clock_is_sleep_aware_too(self):
        """The loop's time budget had the same defect as the socket timeout."""
        clock = loop_module.make_clock()
        first = clock()
        time.sleep(0.05)
        second = clock()
        self.assertGreaterEqual(first, 0.0)
        self.assertGreater(second, first)

    def test_the_loop_no_longer_defaults_to_bare_monotonic(self):
        """Structural: a future edit that puts time.monotonic back here
        reintroduces a budget that stops counting when the lid closes."""
        import inspect

        source = inspect.getsource(loop_module.run)
        self.assertIn("make_clock()", source)
        self.assertNotIn("clock or time.monotonic", source)


class TestTheDeadlineFollowsTheRemainingBudget(unittest.TestCase):
    def _deadlines(self, **overrides):
        seen = []
        real = model_module.complete

        def spy(prompt, **kwargs):
            seen.append(kwargs.get("timeout"))
            return real(prompt, **kwargs)

        model_module.complete = spy
        try:
            run_with("repeat-deploys", **overrides)
        finally:
            model_module.complete = real
        return seen

    def test_the_cap_applies_when_there_is_plenty_of_time(self):
        seen = self._deadlines(time_budget_s=900.0, per_call_timeout_s=240.0,
                               clock=StepClock(step=0.0))
        self.assertTrue(seen)
        self.assertEqual(seen[0], 240.0)

    def test_the_remaining_budget_wins_when_it_is_smaller(self):
        """This is the line that makes the overall budget true rather than
        aspirational: a call started with 30 seconds left gets 30 seconds."""
        seen = self._deadlines(time_budget_s=30.0, per_call_timeout_s=240.0,
                               clock=StepClock(step=0.0))
        self.assertEqual(seen[0], 30.0)

    def test_the_deadline_shrinks_as_the_run_uses_its_budget(self):
        seen = self._deadlines(time_budget_s=100.0, per_call_timeout_s=240.0,
                               clock=StepClock(step=10.0))
        self.assertGreaterEqual(len(seen), 2)
        self.assertLess(seen[1], seen[0])

    def test_the_deadline_never_goes_to_zero_or_below(self):
        seen = self._deadlines(time_budget_s=0.5, per_call_timeout_s=240.0,
                               clock=StepClock(step=10.0))
        for value in seen:
            self.assertGreaterEqual(value, 1.0)


# ---------------------------------------------------------------------------
# telemetry
# ---------------------------------------------------------------------------

REQUIRED_TELEMETRY = (
    "prompt_chars", "prompt_char_budget", "prompt_tokens",
    "input_token_ceiling", "truncated", "completion_tokens", "latency_s",
    "load_duration_s", "prompt_eval_duration_s", "eval_duration_s",
    "total_duration_s", "served_by", "call_deadline_s", "evidence_total",
    "evidence_included_full", "evidence_included_ref", "evidence_omitted",
    "evidence_omitted_ids", "evidence_duplicates_dropped",
    "prompt_over_budget", "model_error",
)


class TestEveryStepRecordsWhatItCost(unittest.TestCase):
    def test_every_step_carries_the_full_telemetry_block(self):
        _m, steps, _cfg = run_capturing_steps("repeat-deploys")
        self.assertTrue(steps)
        for step in steps:
            telemetry = step.get("telemetry")
            self.assertIsNotNone(telemetry, "step %s has none" % step["step"])
            for key in REQUIRED_TELEMETRY:
                self.assertIn(key, telemetry, "step %s" % step["step"])

    def test_prompt_size_is_recorded_against_the_budget_it_had(self):
        _m, steps, _cfg = run_capturing_steps("repeat-deploys")
        for step in steps:
            telemetry = step["telemetry"]
            self.assertGreater(telemetry["prompt_chars"], 0)
            self.assertGreater(telemetry["prompt_char_budget"], 0)

    def test_latency_is_recorded_for_every_call(self):
        _m, steps, _cfg = run_capturing_steps("repeat-deploys")
        for step in steps:
            self.assertIsNotNone(step["telemetry"]["latency_s"])

    def test_the_adapter_recorded_is_the_one_that_served_the_call(self):
        """Not the one that was asked for. A run that asked for ollama and
        was answered by replay must say replay here, every step."""
        _m, steps, _cfg = run_capturing_steps("repeat-deploys")
        for step in steps:
            self.assertEqual(step["telemetry"]["served_by"], "replay")

    def test_omitted_evidence_is_listed_by_id_not_just_counted(self):
        """A count tells you something was dropped. Ids tell you what."""
        _m, steps, _cfg = run_capturing_steps("repeat-deploys")
        for step in steps:
            telemetry = step["telemetry"]
            self.assertEqual(
                telemetry["evidence_omitted"],
                len(telemetry["evidence_omitted_ids"]),
            )


class TestTruncationIsThreeValued(unittest.TestCase):
    def test_nothing_measured_is_none_not_false(self):
        """"We did not measure" and "we measured and it was fine" are
        different facts, and only the second licenses reporting a result."""
        self.assertIsNone(loop_module._any_truncated([]))
        self.assertIsNone(
            loop_module._any_truncated([{"telemetry": {"truncated": None}}])
        )

    def test_one_truncated_step_condemns_the_whole_run(self):
        steps = [
            {"telemetry": {"truncated": False}},
            {"telemetry": {"truncated": True}},
            {"telemetry": {"truncated": False}},
        ]
        self.assertTrue(loop_module._any_truncated(steps))

    def test_all_clean_is_false(self):
        steps = [{"telemetry": {"truncated": False}} for _ in range(3)]
        self.assertIs(loop_module._any_truncated(steps), False)

    def test_a_replay_run_cannot_claim_it_was_not_truncated(self):
        """Replay reports no token count, so the honest answer is None."""
        _m, _steps, cfg = run_capturing_steps("repeat-deploys")
        self.assertIsNone(cfg["any_step_truncated"])


class TestTheRunRecordsItsOwnConfiguration(unittest.TestCase):
    REQUIRED = (
        "adapter_requested", "adapter_resolved", "strict", "model_requested",
        "num_ctx", "num_predict", "temperature", "seed",
        "input_token_ceiling", "prompt_char_budget",
        "chars_per_token_assumed", "chars_per_token_measured",
        "step_budget", "time_budget_s", "per_call_timeout_s", "min_evidence",
        "max_tool_errors", "model_errors", "served_by", "degraded_steps",
        "repeats_suppressed", "any_step_truncated", "any_step_over_budget",
    )

    def test_the_configuration_is_written_in_full(self):
        _m, _steps, cfg = run_capturing_steps("repeat-deploys")
        for key in self.REQUIRED:
            self.assertIn(key, cfg)

    def test_a_degraded_run_says_which_adapter_actually_answered(self):
        """Asked for ollama, answered by replay, and the file says so."""
        _m, _steps, cfg = run_capturing_steps("repeat-deploys")
        self.assertEqual(cfg["served_by"], {"replay": 4})

    def test_the_step_budget_default_is_eight(self):
        self.assertEqual(loop_module.DEFAULT_STEP_BUDGET, 8)

    def test_the_time_budget_default_is_the_agreed_nine_hundred(self):
        self.assertEqual(loop_module.DEFAULT_TIME_BUDGET_S, 900.0)


if __name__ == "__main__":
    unittest.main()
