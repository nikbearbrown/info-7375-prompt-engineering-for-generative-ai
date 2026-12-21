"""Verdict tests, written before checker/verdicts.py exists.

Every test marked "Case N" encodes one line Lavanya R wrote before any code:
  Cases 1-10:  notes/2026-12-14-signals-and-cases-v1.md
  Cases 11-13: notes/2026-12-15-cases-v2-and-decisions.md (Lavanya R's cases a, b, c)
The verdict order and the meaning of "confirmed" come from Lavanya R's drafts 3 and 4 in notes/.
Claude turned each line into test code; the expected result in each test is Lavanya R's.

Tests marked "Contract" check the format Claude's reply must follow. Claude wrote
those from the pitch's promise that "tests reject malformed output"
(../final-project-film/PROJECT-BRIEF.md, section 4).

No Docker and no model call is needed here: receipts and Claude replies are fixed
values written in the tests.
"""
import unittest

from checker.receipt import Receipt  # does not exist yet: tests come first
from checker.signals import find_network_signal, find_warning_signal
from checker.steps import Step
from checker.verdicts import (
    ContractError,
    Policy,
    decide,
    not_run_after,
    parse_claude_reply,
    preflight,
)

POLICY = Policy()  # the default runner policy: no sudo, no GUI apps, no credentials


def step(line=10, command="echo hi", text=None, promised=None, independent=False, sid=1):
    return Step(
        id=sid,
        readme_line=line,
        text=text if text is not None else (command or ""),
        command=command,
        promised_output=promised,
        independent=independent,
    )


def receipt(command="echo hi", exit_code=0, stdout="", stderr="", line=10):
    return Receipt(
        command=command, readme_line=line, exit_code=exit_code,
        stdout=stdout, stderr=stderr, duration_s=0.1,
        timed_out=False, output_truncated=False,
    )


def claude(verdict, quote, line=10, reason="test reply"):
    return {"verdict": verdict, "readme_line": line, "quote": quote, "reason": reason}


class HerCases(unittest.TestCase):

    def test_case_01_exit_0_nothing_to_check_is_pass(self):
        s = step()
        v = decide(s, receipt(stdout="hi\n"), claude_reply=None)
        self.assertEqual(v.label, "pass")

    def test_case_02_exit_0_with_npm_warn_is_warning(self):
        s = step(command="npm install")
        r = receipt(command="npm install", stdout="npm WARN EBADENGINE Unsupported engine\n")
        v = decide(s, r, claude_reply=None)
        self.assertEqual(v.label, "warning")
        self.assertEqual(v.evidence["signal"].lower(), "npm warn")

    def test_case_03_wrong_config_path_with_matching_quote_is_fail(self):
        s = step(command="python app.py --config config/config.json")
        r = receipt(command=s.command, exit_code=1,
                    stderr="FileNotFoundError: [Errno 2] No such file or directory: 'config/config.json'\n")
        reply = claude("fail", "No such file or directory: 'config/config.json'")
        v = decide(s, r, claude_reply=reply)
        self.assertEqual(v.label, "fail")
        self.assertTrue(v.evidence["citation_verified"])

    def test_case_04_literal_placeholder_is_fail_without_running(self):
        s = step(command="git clone <repository-url>")
        pre = preflight(s, POLICY)
        self.assertIsNotNone(pre, "preflight must decide before anything runs")
        self.assertEqual(pre.label, "fail")
        self.assertFalse(pre.ran)
        self.assertIn("<repository-url>", pre.evidence["placeholder"])
        self.assertEqual(pre.evidence["readme_line"], 10)

    def test_case_05_promised_output_missing_is_fail(self):
        s = step(command="node app.js", promised="Database synced!")
        r = receipt(command="node app.js", stdout="Server listening on 8080\n")
        v = decide(s, r, claude_reply=None)
        self.assertEqual(v.label, "fail")
        self.assertEqual(v.evidence["missing_promised_output"], "Database synced!")

    def test_case_06_vague_instruction_is_unclear(self):
        s = step(command=None, text="Set up your database.")
        pre = preflight(s, POLICY)
        self.assertEqual(pre.label, "unclear")
        self.assertFalse(pre.ran)
        self.assertEqual(pre.evidence["readme_text"], "Set up your database.")

    def test_case_07_etimedout_reaching_registry_is_blocked(self):
        s = step(command="npm install")
        r = receipt(command="npm install", exit_code=1,
                    stderr="npm ERR! code ETIMEDOUT\nnpm ERR! network request to https://registry.npmjs.org/x failed\n")
        v = decide(s, r, claude_reply=claude("blocked", "npm ERR! code ETIMEDOUT"))
        self.assertEqual(v.label, "blocked")

    def test_case_08_cause_uncertain_is_blocked(self):
        s = step(command="make build")
        r = receipt(command="make build", exit_code=2, stderr="make: *** [build] Error 2\n")
        v = decide(s, r, claude_reply=claude("blocked", "make: *** [build] Error 2",
                                             reason="receipt does not show the cause"))
        self.assertEqual(v.label, "blocked")

    def test_case_09_dependent_step_is_not_run_with_blocker_named(self):
        steps = [step(sid=1), step(sid=2, line=11), step(sid=3, line=12)]
        statuses = not_run_after(steps, failed_id=1)
        self.assertEqual(statuses[2].status, "not run")
        self.assertEqual(statuses[2].stopped_by, 1)
        # by default each step depends on the previous one, so step 3 is stopped too
        self.assertEqual(statuses[3].status, "not run")

    def test_case_09b_independent_step_still_runs(self):
        steps = [step(sid=1), step(sid=2, line=11), step(sid=3, line=12, independent=True)]
        statuses = not_run_after(steps, failed_id=1)
        self.assertEqual(statuses[2].status, "not run")
        self.assertNotIn(3, statuses, "a step marked independent is not stopped")

    def test_case_10_quote_not_in_receipt_overrides_fail_to_blocked(self):
        s = step(command="python app.py")
        r = receipt(command="python app.py", exit_code=1, stderr="ModuleNotFoundError: No module named 'flask'\n")
        reply = claude("fail", "No such file or directory: 'settings.yaml'")  # not in the receipt
        v = decide(s, r, claude_reply=reply)
        self.assertEqual(v.label, "blocked")
        self.assertFalse(v.evidence["citation_verified"])
        self.assertEqual(v.claude_original, "fail")
        self.assertIn("citation", v.reason.lower())

    def test_case_11_premortem_override_fail_with_etimedout_becomes_blocked(self):
        s = step(command="pip install -r requirements.txt")
        r = receipt(command=s.command, exit_code=1,
                    stderr="ERROR: Could not install packages: ETIMEDOUT reaching the package index\n")
        reply = claude("fail", "ETIMEDOUT reaching the package index")
        v = decide(s, r, claude_reply=reply)
        self.assertEqual(v.label, "blocked")
        self.assertEqual(v.claude_original, "fail")
        self.assertEqual(v.override_signal.lower(), "etimedout")

    def test_case_12_sudo_is_blocked_without_running(self):
        s = step(command="sudo apt install -y libpq-dev")
        pre = preflight(s, POLICY)
        self.assertEqual(pre.label, "blocked")
        self.assertFalse(pre.ran)
        self.assertEqual(pre.evidence["readme_line"], 10)
        self.assertIn("sudo", pre.evidence["runner_limitation"])

    def test_case_13_fail_beats_warning(self):
        s = step(command="python setup_db.py", promised="Database ready")
        r = receipt(command=s.command, stdout="WARNING: using default settings\n")
        v = decide(s, r, claude_reply=None)
        self.assertEqual(v.label, "fail")


class HerSignalDecision(unittest.TestCase):
    """Decision 2 (2026-12-15): case-insensitive, whole signals only."""

    def test_warning_colon_matches(self):
        self.assertIsNotNone(find_warning_signal("Warning: something old"))

    def test_deprecated_capitalised_matches(self):
        self.assertIsNotNone(find_warning_signal("Deprecated: use v2"))

    def test_zero_warnings_does_not_match(self):
        self.assertIsNone(find_warning_signal("Build finished: 0 warnings, 0 errors"))

    def test_network_signal_case_insensitive(self):
        self.assertIsNotNone(find_network_signal("getaddrinfo enotfound registry.local"))

    def test_network_signal_whole_only(self):
        self.assertIsNone(find_network_signal("XETIMEDOUTX"))

    def test_http_503(self):
        self.assertIsNotNone(find_network_signal("server answered HTTP 503"))


class HerPreflightDoesNotOverreach(unittest.TestCase):
    """Preflight must leave ordinary clear commands alone, or every step becomes unclear/blocked."""

    def test_clear_command_passes_preflight(self):
        self.assertIsNone(preflight(step(command="pip install -r requirements.txt"), POLICY))

    def test_shell_redirect_is_not_a_placeholder(self):
        self.assertIsNone(preflight(step(command="python app.py > out.log"), POLICY))


class Contract(unittest.TestCase):
    """Claude's reply format. A malformed reply is rejected, never guessed at."""

    def test_valid_reply_parses(self):
        out = parse_claude_reply('{"verdict":"fail","readme_line":10,"quote":"x","reason":"y"}', step())
        self.assertEqual(out["verdict"], "fail")

    def test_not_json_is_rejected(self):
        with self.assertRaises(ContractError):
            parse_claude_reply("The step failed because the config is missing.", step())

    def test_unknown_verdict_is_rejected(self):
        with self.assertRaises(ContractError):
            parse_claude_reply('{"verdict":"broken","readme_line":10,"quote":"x","reason":"y"}', step())

    def test_pass_is_not_allowed_for_a_failed_command(self):
        # Claude is only asked about non-zero exits; it may answer fail or blocked.
        with self.assertRaises(ContractError):
            parse_claude_reply('{"verdict":"pass","readme_line":10,"quote":"x","reason":"y"}', step())

    def test_missing_field_is_rejected(self):
        with self.assertRaises(ContractError):
            parse_claude_reply('{"verdict":"fail","readme_line":10,"reason":"y"}', step())

    def test_wrong_readme_line_is_rejected(self):
        with self.assertRaises(ContractError):
            parse_claude_reply('{"verdict":"fail","readme_line":99,"quote":"x","reason":"y"}', step(line=10))

    def test_extra_prose_around_json_is_rejected(self):
        with self.assertRaises(ContractError):
            parse_claude_reply('Here you go: {"verdict":"fail","readme_line":10,"quote":"x","reason":"y"}', step())


if __name__ == "__main__":
    unittest.main()
