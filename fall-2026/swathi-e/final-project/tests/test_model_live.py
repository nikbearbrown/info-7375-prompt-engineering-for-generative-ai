# Written by Claude Code (Opus 5.5) on 2026-12-17 from packet/ACTION-SURFACE.md section 3, packet/PLAN.md
# sections 2, 3, 8.9 and 8.15, and tools/preflight_isolation.py (commit 12c091d2; PASS run 20261217T031005Z),
# before live mode exists in agent/model.py. A FAKE runner only: no test calls claude.
"""Live claude -p mode: the exact pre-flight launcher, refusal rules, per-call isolation checks.

Interface these tests expect from agent/model.py:

    model.EXPECTED_CLI_VERSION = "2.1.308"; model.MODEL = "claude-opus-5-5"; model.LIVE_TIMEOUT_SECONDS > 0
    model.LiveRefused          live execution refused (nothing is sent to Claude)
    model.live_command()       exactly tools/preflight_isolation.py isolated_command("T4", ...)
    model.live_env()           exactly tools/preflight_isolation.py minimal_env(): ENV_KEYS present in os.environ,
                               plus FIXED_ENV; nothing else (no credentials or other variables)
    model.LiveSource(live, preflight_summary_path, preflight_summary_sha256, runner=None, settings_hashes=None)
        execution_mode = "live". Refuses (LiveRefused) unless all of these hold (PLAN.md 8.9):
          live is True (the owner's explicit --live flag);
          the pre-flight summary file has the approved SHA-256, "overall" == "PASS", "check1_version" == 2,
          "model" == MODEL, "fixed_environment" == FIXED_ENV, its "claude_version" is 2.1.308, and
          tests.T4.command == live_command();
          settings_hashes() returns the same remote_settings_sha256 and managed_settings_sha256 as the summary;
          runner(["claude", "--version"], ...) reports version 2.1.308 (first word, exactly).
        runner(cmd, *, input, env, cwd, timeout) -> object with returncode, stdout, stderr (text); default is a
        subprocess.run wrapper. settings_hashes() -> {"remote_settings_sha256", "managed_settings_sha256"}.
        .get(input_id, attempt, prompt) -> {"text", "provenance"}: runs live_command() with the prompt on stdin,
        env live_env(), a new empty temporary working directory outside the repository (removed afterwards)
        and timeout LIVE_TIMEOUT_SECONDS. The stream-json output must show an init event with no tools, no MCP
        servers and cwd equal to that directory, and no tool_use block; otherwise LiveRefused. text is the result
        event's "result"; provenance starts with "actual model response" (PLAN.md 8.15).
    model.decide(...) passes the prompt to source.get(input_id, attempt, prompt) (ReplaySource ignores it) and
        blocks network and subprocess (NetworkGuard) only for replay.

Every test here runs with sockets and subprocess patched to fail; the PASS record used is synthetic, written to a
temporary folder (the real record stays outside the repository). Standard library only.
"""

import hashlib
import importlib.util
import json
import os
import pathlib
import subprocess
import tempfile
import unittest
from unittest import mock

from _support import PROJECT_ROOT, load, no_network_or_subprocess

model, IMPORT_ERROR = load("model")
_spec = importlib.util.spec_from_file_location("preflight_isolation", PROJECT_ROOT / "tools" / "preflight_isolation.py")
preflight = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(preflight)

T4_COMMAND = preflight.isolated_command("T4", pathlib.Path("/unused"))
SETTINGS = {"remote_settings_sha256": "1" * 64, "managed_settings_sha256": "absent"}
ANSWER = json.dumps({"classification": "match", "reasoning": "SEEDED", "case_numbers": ["SYN-BWR-0035"]})


def pass_record(**changes):
    record = {"overall": "PASS", "check1_version": 2, "model": preflight.MODEL,
              "fixed_environment": dict(preflight.FIXED_ENV), "claude_version": "2.1.308 (Claude Code)",
              "tests": {"T4": {"command": list(T4_COMMAND), "status": "PASS"}}, **SETTINGS}
    record.update(changes)
    return record


def stream(cwd, text=ANSWER, tools=(), tool_use=False, init=True, mcp=()):
    events = []
    if init:
        events.append({"type": "system", "subtype": "init", "tools": list(tools), "mcp_servers": list(mcp),
                       "cwd": str(cwd), "model": preflight.MODEL, "plugins": [], "agents": []})
    content = [{"type": "text", "text": text}]
    if tool_use:
        content.append({"type": "tool_use", "name": "Bash", "input": {"command": "ls"}})
    events.append({"type": "assistant", "message": {"content": content}})
    events.append({"type": "result", "subtype": "success", "result": text, "num_turns": 1})
    return "\n".join(json.dumps(e) for e in events) + "\n"


class FakeRunner:
    """Answers `claude --version` and classification calls; records every call. Never runs a process."""

    def __init__(self, version="2.1.308 (Claude Code)", **stream_options):
        self.version, self.stream_options, self.calls = version, stream_options, []
        self.cwd_state = []

    def __call__(self, cmd, *, input, env, cwd, timeout):
        self.calls.append({"cmd": list(cmd), "input": input, "env": dict(env), "cwd": cwd, "timeout": timeout})
        if list(cmd) == ["claude", "--version"]:
            return subprocess.CompletedProcess(cmd, 0, stdout=self.version + "\n", stderr="")
        path = pathlib.Path(cwd)
        self.cwd_state.append({"exists": path.is_dir(), "empty": path.is_dir() and not any(path.iterdir())})
        return subprocess.CompletedProcess(cmd, 0, stdout=stream(cwd, **self.stream_options), stderr="")

    def classification_calls(self):
        return [c for c in self.calls if c["cmd"] != ["claude", "--version"]]


class LiveCase(unittest.TestCase):
    def setUp(self):
        if model is None:
            self.fail(f"agent.model is not importable: {IMPORT_ERROR}")
        for name in ("LiveSource", "LiveRefused", "live_command", "live_env"):
            if not hasattr(model, name):
                self.fail(f"agent.model has no {name} yet")
        self._tmp = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self._tmp.name)
        self.guard = no_network_or_subprocess()
        self.guard.__enter__()

    def tearDown(self):
        self.guard.__exit__(None, None, None)
        self._tmp.cleanup()

    def record(self, data=None):
        path = self.root / "summary.json"
        path.write_text(json.dumps(data or pass_record(), indent=2) + "\n", encoding="utf-8")
        return path, hashlib.sha256(path.read_bytes()).hexdigest()

    def source(self, runner=None, live=True, data=None, sha=None, settings=None):
        path, digest = self.record(data)
        return model.LiveSource(live, path, sha or digest, runner=runner or FakeRunner(),
                                settings_hashes=lambda: dict(settings or SETTINGS))


class LauncherTests(LiveCase):
    def test_constants(self):
        self.assertEqual((model.EXPECTED_CLI_VERSION, model.MODEL), ("2.1.308", preflight.MODEL))
        self.assertGreater(model.LIVE_TIMEOUT_SECONDS, 0)

    def test_command_is_exactly_the_preflight_t4_command(self):
        """ACTION-SURFACE section 3: the launcher uses the verified pre-flight flags (tools disabled)."""
        self.assertEqual(model.live_command(), T4_COMMAND)

    def test_environment_is_exactly_the_preflight_minimal_env(self):
        with mock.patch.dict(os.environ, {"ANTHROPIC_API_KEY": "SEEDED-not-a-key", "SEEDED_EXTRA": "x"}):
            env = model.live_env()
            self.assertEqual(env, preflight.minimal_env())
        for key, value in preflight.FIXED_ENV.items():
            self.assertEqual(env[key], value)
        self.assertNotIn("ANTHROPIC_API_KEY", env)
        self.assertNotIn("SEEDED_EXTRA", env)


class RefusalTests(LiveCase):
    def test_refuses_without_live_flag(self):
        """PLAN.md 8.9: live execution requires the owner's explicit --live flag."""
        runner = FakeRunner()
        with self.assertRaises(model.LiveRefused):
            self.source(runner=runner, live=False)
        self.assertEqual(runner.calls, [])

    def test_refuses_other_cli_versions(self):
        for version in ("2.1.309 (Claude Code)", "2.1.3080 (Claude Code)", "2.1.30", "", "claude 2.1.308"):
            runner = FakeRunner(version=version)
            with self.subTest(version=version), self.assertRaises(model.LiveRefused):
                self.source(runner=runner)
            self.assertEqual(runner.classification_calls(), [])

    def test_refuses_when_pass_record_does_not_match(self):
        """PLAN.md 8.9: matching approved pre-flight version and settings."""
        other_command = list(T4_COMMAND) + ["--extra-flag"]
        cases = {
            "overall FAIL": dict(data=pass_record(overall="FAIL")),
            "check 1 v1": dict(data=pass_record(check1_version=1)),
            "other model": dict(data=pass_record(model="claude-sonnet-5-5")),
            "other fixed env": dict(data=pass_record(fixed_environment={**preflight.FIXED_ENV, "DISABLE_TELEMETRY": "0"})),
            "other recorded version": dict(data=pass_record(claude_version="2.1.307 (Claude Code)")),
            "other T4 command": dict(data=pass_record(tests={"T4": {"command": other_command, "status": "PASS"}})),
            "record hash": dict(sha="0" * 64),
            "remote settings changed": dict(settings={**SETTINGS, "remote_settings_sha256": "2" * 64}),
            "managed settings appeared": dict(settings={**SETTINGS, "managed_settings_sha256": "3" * 64}),
        }
        for name, kwargs in cases.items():
            runner = FakeRunner()
            with self.subTest(case=name), self.assertRaises(model.LiveRefused):
                self.source(runner=runner, **kwargs)
            self.assertEqual(runner.classification_calls(), [], name)


class CallTests(LiveCase):
    def test_call_uses_stdin_empty_workdir_env_and_timeout(self):
        """ACTION-SURFACE section 3: isolated empty temporary directory, tools disabled, no session context."""
        runner = FakeRunner()
        result = self.source(runner=runner).get("001", 1, "SEEDED prompt text")
        call = runner.classification_calls()[0]
        self.assertEqual(call["cmd"], T4_COMMAND)
        self.assertNotIn("SEEDED prompt text", " ".join(call["cmd"]))
        self.assertEqual((call["input"], call["env"], call["timeout"]),
                         ("SEEDED prompt text", model.live_env(), model.LIVE_TIMEOUT_SECONDS))
        self.assertEqual(runner.cwd_state[0], {"exists": True, "empty": True})
        cwd = pathlib.Path(call["cwd"]).resolve()
        self.assertNotIn(PROJECT_ROOT.resolve(), cwd.parents)
        self.assertFalse(cwd.exists(), "the temporary working directory was not removed")
        self.assertEqual(result["text"], ANSWER)
        self.assertTrue(result["provenance"].startswith("actual model response"))

    def test_each_call_gets_a_new_directory(self):
        runner = FakeRunner()
        source = self.source(runner=runner)
        source.get("001", 1, "p")
        source.get("001", 2, "p")
        first, second = (c["cwd"] for c in runner.classification_calls())
        self.assertNotEqual(first, second)

    def test_isolation_failures_refused(self):
        """ACTION-SURFACE section 3: refuse if the restrictions cannot be established and verified."""
        for name, options in {"tools enabled": dict(tools=["Bash"]), "tool_use block": dict(tool_use=True),
                              "no init event": dict(init=False), "MCP server": dict(mcp=[{"name": "x"}])}.items():
            with self.subTest(case=name), self.assertRaises(model.LiveRefused):
                self.source(runner=FakeRunner(**options)).get("001", 1, "p")

    def test_decide_in_live_mode_labels_evidence_and_does_not_block_its_runner(self):
        """PLAN.md section 5: actual model results are distinguished from fixture and replay results."""
        blocked_stub = subprocess.run  # the test's own stub; model.decide must not swap in NetworkGuard here
        seen = []

        class CheckingRunner(FakeRunner):
            def __call__(self, cmd, **kwargs):
                seen.append(subprocess.run is blocked_stub)
                return super().__call__(cmd, **kwargs)

        runner = CheckingRunner()
        source = self.source(runner=runner)
        retrieval = {"search_terms": ["seeded"], "tool_calls": 1, "candidates_total": 0,
                     "candidates_truncated": False, "candidates": []}
        result = model.decide(source, "001", "Seeded Employer", "Data Analyst", retrieval, lambda: None)
        self.assertEqual((result["execution_mode"], result["valid"], result["classification"]), ("live", True, "match"))
        self.assertTrue(result["provenance"].startswith("actual model response"))
        call = runner.classification_calls()[0]
        self.assertEqual(hashlib.sha256(call["input"].encode("utf-8")).hexdigest(), result["prompt_sha256"])
        self.assertTrue(seen and all(seen))
