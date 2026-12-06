"""PLAN v1 §2 / review W11: the exact Claude command. No real call."""

import json
import os
import pathlib
import unittest

from agent import claude_call

ROOT = pathlib.Path(__file__).resolve().parent.parent


class Fake:
    def __init__(self, stdout, rc=0):
        self.stdout, self.returncode, self.stderr = stdout, rc, ""
        self.seen = None

    def __call__(self, cmd, **kw):
        self.seen = dict(kw, cmd=cmd)
        return self


class TestCommand(unittest.TestCase):
    def test_flags_are_exactly_the_plans(self):
        self.assertEqual(claude_call.command(), [
            "claude", "-p", "--model", "claude-opus-5-5", "--tools", "",
            "--strict-mcp-config", "--disable-slash-commands",
            "--no-session-persistence", "--output-format", "json"])

    def test_command_matches_plan_text(self):
        plan = (ROOT / "PLAN.md").read_text()
        self.assertIn('claude -p --model claude-opus-5-5 --tools "" '
                      '--strict-mcp-config --disable-slash-commands '
                      '--no-session-persistence --output-format json', plan)

    def test_runs_outside_repo_with_app_keys_removed(self):
        f = Fake(json.dumps({"result": "PROBE-OK"}))
        os.environ["ANTHROPIC_API_KEY"] = "app-key-not-mine"
        try:
            claude_call.call("hi", run=f)
        finally:
            del os.environ["ANTHROPIC_API_KEY"]
        self.assertNotIn("ANTHROPIC_API_KEY", f.seen["env"])
        self.assertFalse(str(f.seen["cwd"]).startswith(str(ROOT)))
        self.assertEqual(f.seen["input"], "hi")

    def test_probe_needs_the_exact_answer(self):
        ok, _ = claude_call.probe(run=Fake(json.dumps({"result":
                                                       "PROBE-OK\n"})))
        self.assertTrue(ok)

    def test_probe_fails_on_auth_error_even_with_exit_0(self):
        # CE1: what the CLI printed on 2026-12-06 at 21:00:55Z
        env = {"is_error": True, "result": "Failed to authenticate: OAuth "
               "session expired and could not be refreshed"}
        ok, _ = claude_call.probe(run=Fake(json.dumps(env)))
        self.assertFalse(ok)

    def test_probe_fails_on_other_text(self):
        ok, _ = claude_call.probe(run=Fake(json.dumps({"result": "Sure! "
                                                       "PROBE-OK"})))
        self.assertFalse(ok)

    def test_json_object(self):
        self.assertEqual(claude_call.json_object('x {"a": 1} y'), {"a": 1})
        self.assertIsNone(claude_call.json_object("no json"))
        self.assertIsNone(claude_call.json_object("{broken"))


if __name__ == "__main__":
    unittest.main()
