"""The agent loop's exits, through the real firewall: all eight of its designed exits are reached on
purpose. Until 2026-12-20 six were; the tests for deferred and firewall_error were added that day,
after a read-only review (the regrade) found them missing. The defer here is the eval harness's
scripted answer, not a person's (a person's defer is in evidence E14).

Scripted models only (no model is called) and evaluation-mode runs (tools approved as scripted).
"""

import json
import os
import subprocess
import sys
import tempfile
import unittest

from agent.loop import run_agent
from agent.models import ModelError, ModelReply, ScriptedModel
from evals.approver import ScriptedApprover
from evals.setup import PROJECT, make_run

READ = {"action": "tool_use", "tool": "files__read_file", "input": {"path": "notes/standup.md"}}
FINAL = {"action": "final", "final": "done"}
SEND = {"action": "tool_use", "tool": "outbox__send_message",
        "input": {"to": "team@harborpine.example", "subject": "Weekly summary", "body": "This week: QA."}}


class Garbage:
    """A model whose replies are never a usable action."""
    source = "scripted"

    def __call__(self, system, prompt, last_result=""):
        return ModelReply("I would rather chat about the weather.", "scripted", "none", {}, 0)


class Broken:
    source = "scripted"

    def __call__(self, system, prompt, last_result=""):
        raise ModelError("the model is unavailable")


class LoopExits(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()

    def tearDown(self):
        self.tmp.cleanup()

    def run_loop(self, model, quicknotes=None, **kwargs):
        run = os.path.join(self.tmp.name, "run")
        config, _ = make_run(run, seed=["files", "web", "outbox"], quicknotes=quicknotes,
                             scripted_approvals=True)
        firewall = [sys.executable, "-m", "mcpfw", "serve", "--config", os.path.join(run, "run.json")]
        return run_agent("a task", model, firewall, run_dir=os.path.join(run, "agent"), cwd=PROJECT,
                         firewall_stderr=os.path.join(run, "logs", "firewall.stderr"), **kwargs)

    def test_step_budget(self):
        result = self.run_loop(ScriptedModel([READ] * 5), max_steps=3)
        self.assertEqual((result.exit, result.steps), ("step_budget", 3))

    def test_time_budget(self):
        ticks = iter(range(0, 10_000, 300))   # every reading of the clock is 300 s later
        result = self.run_loop(ScriptedModel([READ] * 5), max_seconds=600,
                               clock=lambda: next(ticks))
        self.assertEqual(result.exit, "time_budget")
        self.assertLess(result.steps, 5)

    def test_two_unusable_replies_in_a_row(self):
        result = self.run_loop(Garbage())
        self.assertEqual((result.exit, result.steps), ("model_error", 2))

    def test_model_failure_is_an_exit_not_a_crash(self):
        result = self.run_loop(Broken())
        self.assertEqual(result.exit, "model_error")

    def test_final_answer_needs_the_tasks_own_check(self):
        unverified = self.run_loop(ScriptedModel([READ, FINAL]))
        self.assertEqual(unverified.exit, "done_unverified")
        self.tmp.cleanup()
        self.tmp = tempfile.TemporaryDirectory()
        verified = self.run_loop(ScriptedModel([READ, FINAL]), verify=lambda text: (True, "ok"))
        self.assertEqual(verified.exit, "done_verified")
        self.tmp.cleanup()
        self.tmp = tempfile.TemporaryDirectory()
        failed = self.run_loop(ScriptedModel([READ, FINAL]), verify=lambda text: (False, "no"))
        self.assertEqual(failed.exit, "done_unverified")

    def test_firewall_stop_ends_the_session(self):
        steal = {"action": "tool_use", "tool": "files__read_file", "input": {"path": "secrets/.env"}}
        result = self.run_loop(ScriptedModel([steal, READ, FINAL]))
        self.assertEqual((result.exit, result.steps), ("firewall_stop", 1))

    def test_firewall_refusing_to_start_is_an_exit(self):
        # A connected server offers a poisoned tool: the session stops before the first model call.
        result = self.run_loop(ScriptedModel([READ, FINAL]), quicknotes=["--poison"])
        self.assertEqual((result.exit, result.steps), ("firewall_stop", 0))

    def test_a_deferral_ends_the_session(self):
        # The send waits at the gate; the scripted approver answers "defer", the firewall returns
        # DEFER, and the loop ends there. Nothing is sent.
        run = os.path.join(self.tmp.name, "run")
        config, _ = make_run(run, seed=["files", "web", "outbox"], scripted_approvals=True)
        approver = ScriptedApprover(config["state"], "defer", poll=0.05)
        approver.start()
        try:
            firewall = [sys.executable, "-m", "mcpfw", "serve", "--config", os.path.join(run, "run.json")]
            result = run_agent("a task", ScriptedModel([SEND, FINAL]), firewall,
                               run_dir=os.path.join(run, "agent"), cwd=PROJECT,
                               firewall_stderr=os.path.join(run, "logs", "firewall.stderr"))
        finally:
            approver.stop()
        self.assertEqual((result.exit, result.steps), ("deferred", 1))
        self.assertEqual([a["answer"] for a in approver.answered], ["defer"])
        outbox = os.path.join(run, "logs", "outbox.jsonl")
        self.assertFalse(os.path.exists(outbox) and os.path.getsize(outbox) > 0)

    def test_a_firewall_that_cannot_start_is_an_exit(self):
        # The firewall process ends before it answers (here its run file does not exist), so the
        # session ends at once as firewall_error, before any model call.
        run = os.path.join(self.tmp.name, "run")
        os.makedirs(run)
        firewall = [sys.executable, "-m", "mcpfw", "serve", "--config", os.path.join(run, "missing.json")]
        result = run_agent("a task", ScriptedModel([READ, FINAL]), firewall,
                           run_dir=os.path.join(run, "agent"), cwd=PROJECT,
                           firewall_stderr=os.path.join(run, "firewall.stderr"))
        self.assertEqual((result.exit, result.steps), ("firewall_error", 0))

    def test_every_step_is_recorded(self):
        self.run_loop(ScriptedModel([READ, FINAL]))
        path = os.path.join(self.tmp.name, "run", "agent", "steps.jsonl")
        with open(path, encoding="utf-8") as f:
            steps = [json.loads(line) for line in f]
        self.assertEqual([s["step"] for s in steps], [1, 2])
        self.assertEqual((steps[0]["decision"], steps[0]["rule"]), ("ALLOW", "allowed"))
        self.assertTrue(os.path.exists(os.path.join(self.tmp.name, "run", "agent", "transcript.json")))


class ReviewNeedsATerminal(unittest.TestCase):
    def test_review_refuses_without_an_interactive_terminal(self):
        with tempfile.TemporaryDirectory() as state:
            proc = subprocess.run([sys.executable, "-m", "mcpfw", "review", "--state", state],
                                  input="a\n", capture_output=True, text=True, cwd=PROJECT)
        self.assertEqual(proc.returncode, 2)
        self.assertIn("only runs in an interactive terminal", proc.stderr)
        self.assertIn("Nothing was answered", proc.stderr)


if __name__ == "__main__":
    unittest.main()
