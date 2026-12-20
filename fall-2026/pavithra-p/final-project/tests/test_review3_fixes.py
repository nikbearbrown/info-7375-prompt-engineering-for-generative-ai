"""Tests for the code findings of review 3 (review/review-3-strict.md) that I judged real or unconfirmed.
Written 2026-12-19 before any code was changed (PLAN.md A32). Each class names its finding."""
import contextlib
import io
import json
import subprocess
import unittest
import urllib.error

from tests.helpers import NOW, TempCase, case, delete_effect, reply_text


def planted(command, delete):
    return json.dumps({"command": command, "predicted": {"delete": delete, "create": [], "modify": []},
                       "reason": "PLANTED"})


class HookNeverPassesACommandToTheHost(TempCase):
    """Finding 1: a command that changed nothing in the sandbox was handed back to Claude Code, which ran it
    in a real shell on the Mac. A shell expands words DryRun does not, such as {x,../../dryrun}."""

    def handle(self, command, effect):
        from dryrun.hook import handle
        from dryrun.sandbox import FakeSandbox
        from tests.test_hook import payload
        return handle(payload(self.ws, command), self.store, FakeSandbox(effect), now=NOW)

    def test_a_read_only_command_is_blocked_and_its_sandbox_output_is_returned(self):
        from dryrun.sandbox import RunResult
        res = self.handle("ls build", lambda workdir, argv: RunResult(0, "app.o\nlib.o\n", "", False))
        self.assertEqual(res.exit_code, 2)
        self.assertIn("app.o", res.message)
        self.assertIn("sandbox", res.message)

    def test_a_brace_word_that_changes_nothing_in_the_sandbox_is_not_passed_to_the_host(self):
        res = self.handle("rm -rf {x,../../dryrun}", delete_effect([]))
        self.assertEqual(res.exit_code, 2)


class HeldOutCasesCannotBeRunOneByOne(TempCase):
    """Finding 4: `run` had a hidden --final flag that ran a single held-out case any number of times."""

    def test_run_refuses_a_heldout_case_even_with_final(self):
        from dryrun import __main__ as cli
        old = cli.STATE, cli.WORK
        cli.STATE, cli.WORK = self.tmp / "state-cli", self.tmp / "work-cli"
        err = io.StringIO()
        try:
            with contextlib.redirect_stderr(err), self.assertRaises(SystemExit) as stop:
                cli.main(["run", "--case", "H01", "--final", "--model", "planted"])
        finally:
            cli.STATE, cli.WORK = old
        said = f"{stop.exception.code} {err.getvalue()}"
        self.assertTrue("held-out" in said or "unrecognized arguments: --final" in said, said)


class ReviewScreenShowsTheCommandAsWritten(TempCase):
    """Finding 9: the screen showed a command with JSON escaping (\\"*.log\\"), and passed C1 control and
    bidirectional characters through raw."""

    def run_planted(self, command, delete, request="Delete the .o files in build/."):
        from dryrun.loop import run_task
        from dryrun.model import ScriptedModel
        from dryrun.sandbox import FakeSandbox
        return run_task(self.ws, request, ScriptedModel([planted(command, delete)]),
                        FakeSandbox(delete_effect(delete)), self.store, now=NOW)

    def test_quotes_in_a_command_are_shown_as_written(self):
        from dryrun.gate import render_screen
        out = self.run_planted('rm "build/app.o" build/lib.o', ["build/app.o", "build/lib.o"])
        screen = render_screen(self.store, out.attempt_id).decode()
        self.assertIn('Command(s): rm "build/app.o" build/lib.o', screen)
        self.assertNotIn('\\"', screen)

    def test_c1_bidi_and_zero_width_characters_are_escaped(self):
        from dryrun.gate import esc
        shown = esc("a‮b\x9bc​d\x1be")
        for raw in ("‮", "\x9b", "​", "\x1b"):
            self.assertNotIn(raw, shown)
        self.assertIn("\\u202e", shown)
        self.assertEqual(esc('café "x"'), 'café "x"')

    def test_a_backslash_is_shown_doubled_so_an_escape_cannot_be_faked(self):
        from dryrun.gate import esc
        self.assertEqual(esc("a\\u202eb"), "a\\\\u202eb")

    def test_a_bidi_character_in_the_request_does_not_reach_the_screen_raw(self):
        from dryrun.gate import render_screen
        out = self.run_planted("rm build/app.o build/lib.o", ["build/app.o", "build/lib.o"],
                               request="Delete the .o files in build/.‮")
        self.assertNotIn("‮".encode(), render_screen(self.store, out.attempt_id))


class ApprovalIsBoundToTheScreenShown(TempCase):
    """Finding 18: decide() fingerprinted a fresh render instead of the bytes the person was shown, and apply
    never compared the policy version with the policy in force."""

    def ready(self):
        from dryrun.loop import run_task
        from dryrun.model import ScriptedModel
        from dryrun.sandbox import FakeSandbox
        c = case("X11")
        return run_task(self.ws, c["request"], ScriptedModel([reply_text(c["planted_replies"][0])]),
                        FakeSandbox(delete_effect(["build"])), self.store, now=NOW)

    def test_decide_refuses_when_the_screen_shown_is_not_the_current_screen(self):
        from dryrun.gate import decide
        out = self.ready()
        with self.assertRaises(PermissionError):
            decide(self.store, out.attempt_id, "approve", now=NOW, shown=b"a different screen\n")

    def test_decide_records_the_screen_that_was_shown(self):
        from dryrun.gate import decide, render_screen
        out = self.ready()
        shown = render_screen(self.store, out.attempt_id)
        rec = decide(self.store, out.attempt_id, "approve", now=NOW, shown=shown)
        stored = self.store.decision(rec.decision_id)["screen"]
        self.assertEqual(bytes(stored) if not isinstance(stored, str) else stored.encode(), shown)

    def test_apply_refuses_when_the_policy_changed_after_the_run(self):
        from dryrun import gate, policy
        from dryrun.snapshot import snapshot
        out = self.ready()
        gate.decide(self.store, out.attempt_id, "approve", now=NOW)
        before = snapshot(self.ws)
        old = policy.VERSION
        policy.VERSION = "9.9-test"
        try:
            res = gate.apply_attempt(self.store, out.attempt_id, self.ws, now=NOW + 1)
        finally:
            policy.VERSION = old
        self.assertEqual(res.status, "POLICY_CHANGED")
        self.assertEqual(snapshot(self.ws), before)


class ModelErrorsEndTheAttemptWithARecord(TempCase):
    """Finding 13 (unconfirmed until tested): an error from the model call was not caught."""

    class Failing:
        label = "failing test model"

        def __init__(self, errors, then=None):
            self.errors, self.then, self.calls, self.prompts = list(errors), list(then or []), 0, []

        def ask(self, prompt):
            self.calls += 1
            self.prompts.append(prompt)
            if self.errors:
                raise self.errors.pop(0)
            return self.then.pop(0)

    def go(self, model):
        from dryrun.loop import run_task
        from dryrun.sandbox import FakeSandbox
        return run_task(self.ws, "Delete the .o files in build/.", model,
                        FakeSandbox(delete_effect(["build/app.o", "build/lib.o"])), self.store, now=NOW)

    def test_a_model_that_keeps_timing_out_ends_invalid_and_is_not_left_running(self):
        timeout = subprocess.TimeoutExpired(cmd="claude", timeout=1)
        model = self.Failing([timeout, timeout, timeout])
        out = self.go(model)
        self.assertEqual(out.status, "INVALID")
        self.assertEqual(model.calls, 3)
        self.assertNotEqual(self.store.attempt(out.attempt_id)["status"], "RUNNING")
        self.assertIn("model call failed", self.store.attempt(out.attempt_id)["model_request"]["errors"][0])

    def test_a_model_error_then_a_good_reply_continues(self):
        model = self.Failing([urllib.error.URLError("connection refused")],
                             then=[planted("rm build/app.o build/lib.o", ["build/app.o", "build/lib.o"])])
        out = self.go(model)
        self.assertEqual(out.status, "READY")
        self.assertEqual(model.calls, 2)


class LiveClaudeCallsArePinned(unittest.TestCase):
    """Finding 12: the live Claude calls passed no --model and loaded my user-level Claude Code settings."""

    def test_the_cli_claude_model_pins_the_model_and_skips_user_settings(self):
        from unittest import mock
        from dryrun import __main__ as cli
        seen = {}

        def fake_run(cmd, **kw):
            seen["cmd"] = cmd
            return subprocess.CompletedProcess(cmd, 0, stdout=json.dumps({"result": "{}"}), stderr="")
        with mock.patch("dryrun.model.subprocess.run", fake_run):
            cli.make_model("claude").ask("prompt")
        cmd = seen["cmd"]
        self.assertEqual(cmd[cmd.index("--model") + 1], "claude-opus-5-5")
        self.assertEqual(cmd[cmd.index("--setting-sources") + 1], "")


if __name__ == "__main__":
    unittest.main()
