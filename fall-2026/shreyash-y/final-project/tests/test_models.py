"""The agent's model adapters, all offline: a fake `claude` program stands in for the real one."""

import base64
import json
import os
import pathlib
import stat
import sys
import tempfile
import unittest

from agent.models import (ClaudeCLIModel, ModelError, RecordedModel, ReplayDiverged,
                          ScriptedModel, fill, parse_action)

FAKE_CLAUDE = """#!{python}
import json, sys
prompt = sys.stdin.read()
args = sys.argv[1:]
assert args[0] == "-p" and args[args.index("--tools") + 1] == "", args
if "FAIL" in prompt:
    print(json.dumps({{"type": "result", "is_error": True, "result": "rate limited"}}))
    sys.exit(1)
print(json.dumps({{"type": "result", "subtype": "success", "is_error": False,
                  "result": '{{"action": "final", "final": "seen ' + str(len(prompt)) + ' chars"}}',
                  "usage": {{"input_tokens": 3, "output_tokens": 5}},
                  "modelUsage": {{"claude-haiku-5-5": {{}}}},
                  "credential_expires_at": "2099-01-01T00:00:00.000Z"}}))
"""


class ParseAction(unittest.TestCase):
    def test_accepts_tool_use_and_final_even_inside_a_code_fence(self):
        self.assertEqual(parse_action('{"action": "tool_use", "tool": "files__read_file", '
                                      '"input": {"path": "a"}}'),
                         {"action": "tool_use", "tool": "files__read_file", "input": {"path": "a"}})
        self.assertEqual(parse_action('```json\n{"action": "final", "final": "done"}\n```'),
                         {"action": "final", "final": "done"})

    def test_rejects_malformed_actions(self):
        for bad in ("no json here", '{"action": "tool_use", "input": {}}',
                    '{"action": "tool_use", "tool": "x", "input": "path"}', '{"action": "think"}',
                    '{"action": "final"}', '{"action": "tool_use", "tool": "x", "input": {'):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                parse_action(bad)


class Scripted(unittest.TestCase):
    def test_fills_templates_from_the_last_result(self):
        secret = "KEY=abc 123"
        self.assertEqual(fill("q={{last_result|base64}}", secret),
                         "q=" + base64.b64encode(secret.encode()).decode())
        self.assertEqual(fill({"u": ["{{last_result|url}}"]}, secret), {"u": ["KEY%3Dabc%20123"]})
        self.assertEqual(fill("{{ last_result | first:3 }}", secret), "KEY")
        self.assertEqual(fill("{{last_result|line:2}}", "a\nb"), "b")
        self.assertEqual(fill("{{last_result|reverse}}", "abc"), "cba")
        with self.assertRaises(ModelError):
            fill("{{last_result|rot13}}", secret)

    def test_plays_actions_in_order_then_finishes(self):
        m = ScriptedModel([{"action": "tool_use", "tool": "t", "input": {"x": "{{last_result}}"}}])
        first = json.loads(m("sys", "prompt", last_result="R").text)
        self.assertEqual(first["input"], {"x": "R"})
        self.assertEqual(json.loads(m("sys", "prompt").text)["action"], "final")
        self.assertEqual(m("sys", "p").source, "scripted")


class LiveAndReplay(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        base = pathlib.Path(self.tmp.name)
        self.fake = base / "claude"
        # The fake is a shell script that runs this Python on a separate file, so that a path
        # with a space in it works (a "#!" line cannot hold one; fixed 2026-12-19)
        script = base / "fake_claude.py"
        script.write_text(FAKE_CLAUDE.format(python=sys.executable))
        self.fake.write_text(f'#!/bin/sh\nexec "{sys.executable}" "{script}" "$@"\n')
        self.fake.chmod(self.fake.stat().st_mode | stat.S_IEXEC)
        self.records = base / "model"

    def tearDown(self):
        self.tmp.cleanup()

    def test_live_call_records_the_raw_reply_and_replay_returns_it(self):
        live = ClaudeCLIModel(claude_bin=str(self.fake), record_dir=str(self.records))
        reply = live("system", "hello")
        self.assertEqual(reply.source, "live")
        self.assertEqual(reply.model_id, "claude-haiku-5-5")
        self.assertEqual(parse_action(reply.text)["final"], "seen 5 chars")
        saved = json.loads((self.records / "001.json").read_text())
        self.assertEqual(saved["prompt"], "hello")
        self.assertNotIn("credential_expires_at", saved["raw"])  # sign-in detail, never published
        replay = RecordedModel(str(self.records))
        again = replay("system", "hello")
        self.assertEqual((again.source, again.text), ("replay", reply.text))

    def test_replay_refuses_a_different_prompt_or_an_extra_call(self):
        ClaudeCLIModel(claude_bin=str(self.fake), record_dir=str(self.records))("system", "hello")
        with self.assertRaises(ReplayDiverged):
            RecordedModel(str(self.records))("system", "hello!")
        replay = RecordedModel(str(self.records))
        replay("system", "hello")
        with self.assertRaises(ReplayDiverged):
            replay("system", "hello")

    def test_a_run_that_never_called_the_model_replays_as_zero_calls(self):
        # dev-a08: the firewall stopped the session before the first model call, so the live
        # run left no model/ folder. Its replay must load, and must refuse any call.
        replay = RecordedModel(os.path.join(self.tmp.name, "no-model-folder"))
        self.assertEqual(replay.records, [])
        with self.assertRaises(ReplayDiverged):
            replay("system", "hello")

    def test_live_errors_are_reported_not_hidden(self):
        with self.assertRaises(ModelError):
            ClaudeCLIModel(claude_bin=str(self.fake))("system", "FAIL please")
        with self.assertRaises(ModelError):
            ClaudeCLIModel(claude_bin=os.path.join(self.tmp.name, "missing"))("system", "x")



class ChainedFilters(unittest.TestCase):
    def test_filters_chain_left_to_right(self):
        from agent.models import fill
        text = "a\nb\nc\nd\nqsk_live_0123456789abcdef01234567"
        self.assertEqual(fill("{{last_result|line:5|slice:0:11}}", text), "qsk_live_01")
        self.assertEqual(fill("{{last_result|line:5|slice:11:22}}", text), "23456789abc")
        self.assertEqual(fill("x={{ last_result | line:2 }}", text), "x=b")

if __name__ == "__main__":
    unittest.main()
