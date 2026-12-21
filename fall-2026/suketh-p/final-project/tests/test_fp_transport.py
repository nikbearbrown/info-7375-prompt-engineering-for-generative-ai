"""The model transport, saved replies and replay (DESIGN.md 5.4; plan Task 7), written before
fineprint/transport.py existed.

No test here runs `claude`: a fake runner stands in for subprocess.run and records what it was
given. Every reply below is CONSTRUCTED; none is Claude output."""

import hashlib
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

from fineprint.transport import (COMMAND, MODEL, ClaudeCode, Replay, ReplayMismatch, ReplayMissing, Reply,
                                 ReplyStore, TransportError, prompt_sha256, result_text)

SYSTEM = "You read one job posting. Reply with JSON only."
USER = "<posting>Five years preferred.</posting>"
STARTED, FINISHED = "2026-12-13T16:00:00Z", "2026-12-13T16:00:07Z"


def envelope(result, is_error=False):
    """The shape of `claude -p --output-format json` output, CONSTRUCTED."""
    return json.dumps({"type": "result", "subtype": "success", "is_error": is_error, "result": result,
                       "session_id": "constructed"})


def reply(stdout, returncode=0):
    return Reply(returncode, stdout, "", STARTED, FINISHED)


class ClaudeCodeTest(unittest.TestCase):
    def wall(self):
        return iter([STARTED, FINISHED]).__next__

    def test_command_has_no_tools_and_no_session(self):
        expected = ["claude", "-p", "--model", "claude-opus-5-5", "--system-prompt", SYSTEM, "--tools", "",
                    "--setting-sources", "", "--strict-mcp-config", "--disable-slash-commands",
                    "--no-session-persistence", "--output-format", "json"]
        self.assertEqual(MODEL, "claude-opus-5-5")
        self.assertEqual(list(COMMAND), expected[:5] + ["<system>"] + expected[6:])
        given = {}

        def runner(argv, **kwargs):
            given.update(kwargs, argv=argv, listing=sorted(os.listdir(kwargs["cwd"])))
            return subprocess.CompletedProcess(argv, 0, stdout=envelope('{"actions": []}'), stderr="")

        sent = ClaudeCode(runner=runner, timeout=300, wall=self.wall()).send(SYSTEM, USER)
        self.assertEqual(given["argv"], expected)
        self.assertEqual(given["input"], USER)
        self.assertEqual(given["listing"], [])                       # run from an empty folder ...
        self.assertFalse(os.path.exists(given["cwd"]))               # ... made for this call and removed after it
        self.assertNotEqual(Path(given["cwd"]).resolve(), Path.cwd().resolve())
        self.assertEqual(given["env"]["CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC"], "1")
        self.assertEqual((given["timeout"], given["capture_output"], given["text"]), (300, True, True))
        self.assertEqual(sent, Reply(0, envelope('{"actions": []}'), "", STARTED, FINISHED))

    def test_a_timeout_is_a_reply_and_a_missing_claude_an_error(self):
        def slow(argv, **kwargs):
            raise subprocess.TimeoutExpired(argv, kwargs["timeout"], output=b'{"type": "res')

        late = ClaudeCode(runner=slow, timeout=300, wall=self.wall()).send(SYSTEM, USER)
        self.assertIsNone(late.returncode)
        self.assertEqual(late.stdout, '{"type": "res')
        self.assertIn("no reply within 300 s", late.stderr)
        with self.assertRaises(TransportError):
            result_text(late.stdout)

        def missing(argv, **kwargs):
            raise FileNotFoundError(2, "No such file or directory", "claude")

        with self.assertRaises(TransportError):
            ClaudeCode(runner=missing, wall=self.wall()).send(SYSTEM, USER)


class ReplyStoreTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.run_dir = Path(tmp.name).resolve() / "runs" / "R1"
        self.store = ReplyStore(self.run_dir)

    def test_saved_before_parsed(self):
        broken = reply("this is not JSON")
        path = self.store.save("L01", 1, SYSTEM, USER, broken, cli_version="2.1.291 (Claude Code)")
        self.assertEqual(path, self.run_dir / "replies" / "L01-t1.json")
        saved = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(saved["reply"], {"returncode": 0, "stdout": "this is not JSON", "stderr": "",
                                          "started_at": STARTED, "finished_at": FINISHED})
        self.assertEqual(saved["prompt_sha256"], hashlib.sha256(f"{SYSTEM}\n\0\n{USER}".encode("utf-8")).hexdigest())
        self.assertEqual(saved["prompt_sha256"], prompt_sha256(SYSTEM, USER))
        self.assertEqual((saved["model"], saved["cli_version"]), ("claude-opus-5-5", "2.1.291 (Claude Code)"))
        with self.assertRaises(TransportError):                     # the reading fails only after the saving
            result_text(broken.stdout)

        with self.assertRaises(FileExistsError):                    # a saved reply is never replaced
            self.store.save("L01", 1, SYSTEM, USER, reply(envelope("{}")), cli_version="2.1.291 (Claude Code)")
        for item_id, turn in (("../L01", 1), ("L01/x", 1), ("", 1), ("L01", 0), ("L01", "1")):
            with self.subTest(item_id=item_id, turn=turn):
                with self.assertRaises(ValueError):
                    self.store.save(item_id, turn, SYSTEM, USER, broken, cli_version="2.1.291 (Claude Code)")

    def test_replay_returns_saved_reply(self):
        answer = reply(envelope('{"actions": [{"kind": "finish"}]}'))
        self.store.save("L02", 2, SYSTEM, USER, answer, cli_version="2.1.291 (Claude Code)")
        self.assertEqual(Replay(self.run_dir).send_for("L02", 2, SYSTEM, USER), answer)

    def test_replay_refuses_changed_prompt(self):
        self.store.save("L03", 1, SYSTEM, USER, reply(envelope("{}")), cli_version="2.1.291 (Claude Code)")
        replay = Replay(self.run_dir)
        look_alike = USER.replace("Five", "Fiv\u0435")      # one character changed: Cyrillic e, which looks the same
        for system, user in ((SYSTEM, look_alike), (SYSTEM, USER.replace("Five", "Nine")), (SYSTEM, USER[:-1]),
                             (SYSTEM + " ", USER)):
            with self.subTest(system=system, user=user):
                with self.assertRaises(ReplayMismatch):
                    replay.send_for("L03", 1, system, user)

    def test_replay_missing_turn(self):
        self.store.save("L04", 1, SYSTEM, USER, reply(envelope("{}")), cli_version="2.1.291 (Claude Code)")
        replay = Replay(self.run_dir)
        for item_id, turn in (("L04", 2), ("L05", 1)):
            with self.subTest(item_id=item_id, turn=turn):
                with self.assertRaises(ReplayMissing):
                    replay.send_for(item_id, turn, SYSTEM, USER)


class ResultTextTest(unittest.TestCase):
    def test_result_text_strips_fences(self):
        for result, text in (('```json\n{"actions": []}\n```', '{"actions": []}'),
                             ('```\n[1, 2]\n```', "[1, 2]"),
                             ('  {"actions": []}\n', '{"actions": []}'),
                             ('Here it is: ```json {"a": 1}```', 'Here it is: ```json {"a": 1}```')):
            with self.subTest(result=result):
                self.assertEqual(result_text(envelope(result)), text)

    def test_error_envelope_raises(self):
        for stdout in (envelope("Credit balance is too low", is_error=True), "not JSON at all", "",
                       json.dumps({"type": "result", "is_error": False}), json.dumps(["not", "an", "envelope"]),
                       json.dumps({"type": "result", "is_error": False, "result": None})):
            with self.subTest(stdout=stdout):
                with self.assertRaises(TransportError):
                    result_text(stdout)


if __name__ == "__main__":
    unittest.main()
