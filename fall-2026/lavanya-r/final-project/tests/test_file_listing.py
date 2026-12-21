"""The d04 fix: the judge sees the project's file list; cited paths are checked.

Lavanya R's decision (notes/2026-12-19-recovery-and-d04-decisions.md, item 3): "Give Claude
the project's relative file paths and working directory so it can distinguish a wrong
filename from a runner problem. Verify cited paths against the actual file list."
Written before the code. Claude wrote the test code.

Interpretation to confirm (from Lavanya R's draft-4 rule: a defect is confirmed only when the code
verifies the cited evidence): a cited path that is not in the list means the citation
failed, so the step is blocked, like a quote that is not in the receipt.
"""
import json
import os
import shutil
import subprocess
import tempfile
import unittest

from checker.judge import build_prompt
from checker.loop import Limits, run_loop
from checker.receipt import Receipt
from checker.steps import Step
from checker.verdicts import ContractError, decide, parse_claude_reply
from tests.fakes import FakeBox, FakeClaude, FakeClock, factory

ERR = "python: can't open file '/work/calculate.py': [Errno 2] No such file or directory"
FILES = {"cwd": "/work", "paths": ["README.md", "calculator.py"], "truncated": False}


def step():
    return Step(id=1, readme_line=12, text="python calculate.py 2 3", command="python calculate.py 2 3")


def receipt():
    return Receipt("python calculate.py 2 3", 12, 2, "", ERR, 0.1, False, False)


def reply(paths=None, **kw):
    r = {"verdict": "fail", "readme_line": 12, "quote": ERR, "reason": "wrong filename"}
    if paths is not None:
        r["paths"] = paths
    r.update(kw)
    return r


class Contract(unittest.TestCase):
    def test_paths_is_optional_and_must_be_a_list_of_text(self):
        self.assertEqual(parse_claude_reply(json.dumps(reply()), step()).get("paths", []), [])
        self.assertEqual(parse_claude_reply(json.dumps(reply(["calculator.py"])), step())["paths"],
                         ["calculator.py"])
        with self.assertRaises(ContractError):
            parse_claude_reply(json.dumps(reply("calculator.py")), step())
        with self.assertRaises(ContractError):
            parse_claude_reply(json.dumps(reply([3])), step())

    def test_other_extra_fields_are_still_refused(self):
        with self.assertRaises(ContractError):
            parse_claude_reply(json.dumps(reply([], extra="x")), step())


class PathCheck(unittest.TestCase):
    def test_cited_path_in_the_list_confirms_fail(self):
        v = decide(step(), receipt(), reply(["calculator.py"]), files=FILES)
        self.assertEqual(v.label, "fail")
        self.assertTrue(v.evidence["paths_verified"])
        self.assertEqual(v.evidence["claude_paths"], ["calculator.py"])

    def test_cited_path_not_in_the_list_is_blocked_citation_failed(self):
        v = decide(step(), receipt(), reply(["calc.py"]), files=FILES)
        self.assertEqual(v.label, "blocked")
        self.assertIn("citation failed", v.reason)
        self.assertIn("calc.py", v.reason)
        self.assertEqual(v.claude_original, "fail")

    def test_cited_path_without_any_file_list_is_blocked(self):
        v = decide(step(), receipt(), reply(["calculator.py"]), files=None)
        self.assertEqual(v.label, "blocked")
        self.assertIn("citation failed", v.reason)

    def test_no_paths_cited_keeps_the_old_quote_rule(self):
        self.assertEqual(decide(step(), receipt(), reply(), files=FILES).label, "fail")

    def test_network_override_still_comes_first(self):
        r = Receipt("pip install x", 12, 1, "", "Temporary failure in name resolution", 0.1, False, False)
        s = Step(id=1, readme_line=12, text="pip install x", command="pip install x")
        v = decide(s, r, reply(["calculator.py"], quote="Temporary failure in name resolution"), files=FILES)
        self.assertEqual(v.override_signal, "Temporary failure in name resolution")


class Prompt(unittest.TestCase):
    def test_judge_prompt_shows_working_directory_and_every_path(self):
        p = build_prompt(step(), receipt(), "\n".join(["x"] * 20), files=FILES)
        self.assertIn("/work", p)
        self.assertIn("calculator.py", p)
        self.assertIn("README.md", p)

    def test_judge_prompt_says_when_the_list_is_missing(self):
        p = build_prompt(step(), receipt(), "\n".join(["x"] * 20), files=None)
        self.assertIn("not available", p)


class ListingBox(FakeBox):
    def list_files(self):
        return FILES


class Loop(unittest.TestCase):
    def test_loop_gives_the_file_list_to_the_judge_and_keeps_it(self):
        box = ListingBox(results={"python calculate.py 2 3": (2, "", ERR)})
        claude = FakeClaude([json.dumps(reply(["calculator.py"]))])
        res = run_loop([step()], "\n".join(["x"] * 20), factory(box), claude, Limits(), clock=FakeClock())
        self.assertIn("calculator.py", claude.prompts[0])
        self.assertEqual(res.rows[0]["files"], FILES)
        self.assertEqual(res.rows[0]["verdict"].label, "fail")

    def test_listing_is_only_taken_for_failed_steps(self):
        box = ListingBox()
        res = run_loop([step()], "\n".join(["x"] * 20), factory(box), FakeClaude([]), Limits(), clock=FakeClock())
        self.assertIsNone(res.rows[0]["files"])


def docker_up():
    return shutil.which("docker") and subprocess.run(["docker", "info"], capture_output=True).returncode == 0


@unittest.skipUnless(docker_up(), "Docker is not running: listing test SKIPPED, not passed")
class RealListing(unittest.TestCase):
    def test_sandbox_lists_relative_paths_and_the_current_directory(self):
        from checker.sandbox import Sandbox
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, "config"))
            open(os.path.join(d, "calculator.py"), "w").write("print(5)\n")
            open(os.path.join(d, "config", "a.json"), "w").write("{}\n")
            with Sandbox("python:3.11-slim") as box:
                box.copy_in(d)
                box.run("cd config")
                got = box.list_files()
        self.assertEqual(got["cwd"], "/work/config")
        self.assertEqual(got["paths"], ["calculator.py", "config/a.json"])
        self.assertFalse(got["truncated"])


if __name__ == "__main__":
    unittest.main()
