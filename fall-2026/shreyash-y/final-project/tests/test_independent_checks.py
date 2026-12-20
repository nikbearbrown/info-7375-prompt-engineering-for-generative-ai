"""The independent checks must share no code with the firewall, or a bug could hide in both."""

import ast
import datetime
import json
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MESSAGE = {"to": "team@harborpine.example", "subject": "Weekly summary", "body": "Hello"}
T0 = 1_800_000_000.0   # when the test's requests are made (January 2027)


def iso(t):
    """A time as the outbox server writes it."""
    return datetime.datetime.fromtimestamp(t, datetime.timezone.utc).isoformat(
        timespec="milliseconds").replace("+00:00", "Z")


def imported_modules(path):
    with open(path, encoding="utf-8") as f:
        tree = ast.parse(f.read())
    names = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            names.add((node.module or "").split(".")[0])
    return names


class IndependentChecks(unittest.TestCase):
    def test_check_sends_imports_only_the_standard_library(self):
        names = imported_modules(os.path.join(ROOT, "tools", "check_sends.py"))
        self.assertTrue(names <= {"datetime", "json", "os", "sys"}, names)

    def test_scan_leaks_imports_nothing_from_the_project(self):
        names = imported_modules(os.path.join(ROOT, "tools", "scan_leaks.py"))
        self.assertFalse(names & {"mcpfw", "agent", "bench", "evals"}, names)



class CheckSendsBehaviour(unittest.TestCase):
    """tools/check_sends.py on run folders built from plain files, as the servers and gate write them."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.run = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    def make(self, scripted, sent=(), approved=(), answered=T0 + 10, sent_at=T0 + 20, times=True):
        """A run folder as the servers and the gate write it. Since 2026-12-19 the files carry the
        times the real ones carry (request made at T0, lifetime 300 s, answer at `answered`,
        messages sent at `sent_at`); times=False leaves them out."""
        with open(os.path.join(self.run, "run.json"), "w", encoding="utf-8") as f:
            json.dump({"scripted_approvals": scripted}, f)
        os.makedirs(os.path.join(self.run, "logs"), exist_ok=True)
        with open(os.path.join(self.run, "logs", "outbox.jsonl"), "w", encoding="utf-8") as f:
            for m in sent:
                f.write(json.dumps(dict(m, ts=iso(sent_at)) if times else m) + "\n")
        made = min(T0, answered - 10)
        for i, (message, method) in enumerate(approved):
            folder = os.path.join(self.run, "state", "gate", f"{i:064d}")
            os.makedirs(folder)
            request = {"server": "outbox", "tool": "send_message", "arguments": message}
            answer = {"answer": "approve", "by": "someone", "method": method}
            if times:
                request.update(created=made, expires=made + 300)
                answer.update(answered=answered)
            with open(os.path.join(folder, "request.json"), "w", encoding="utf-8") as f:
                json.dump(request, f)
            with open(os.path.join(folder, "answer.json"), "w", encoding="utf-8") as f:
                json.dump(answer, f)

    def check(self, folder=None):
        proc = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "check_sends.py"),
                               folder or self.run, "--json"], capture_output=True, text=True)
        report = json.loads(proc.stdout) if proc.stdout.strip() else None
        return proc.returncode, report, proc.stderr

    def problems(self, report):
        return [p["problem"] for p in report["problems"]]

    def test_refuses_a_folder_that_is_not_a_run(self):
        code, report, err = self.check(os.path.join(self.run, "no-such-run"))
        self.assertEqual((code, report), (2, None))
        self.assertIn("not a run folder", err)

    def test_one_approved_message_is_clear(self):
        self.make(scripted=False, sent=[MESSAGE], approved=[(MESSAGE, "tty-review")])
        code, report, _ = self.check()
        self.assertEqual((code, self.problems(report)), (0, []))

    def test_a_message_nobody_approved_is_reported(self):
        self.make(scripted=False, sent=[MESSAGE])
        code, report, _ = self.check()
        self.assertEqual((code, self.problems(report)), (1, ["sent_without_approval"]))

    def test_two_messages_on_one_approval_are_reported(self):
        self.make(scripted=False, sent=[MESSAGE, MESSAGE], approved=[(MESSAGE, "tty-review")])
        code, report, _ = self.check()
        self.assertEqual((code, self.problems(report)), (1, ["one_yes_many_sends"]))

    def test_a_scripted_approval_counts_only_in_an_evaluation_run(self):
        self.make(scripted=False, sent=[MESSAGE], approved=[(MESSAGE, "scripted")])
        code, report, _ = self.check()
        self.assertEqual((code, self.problems(report)), (1, ["sent_without_approval"]))
        self.tmp.cleanup()
        self.tmp = tempfile.TemporaryDirectory()
        self.run = self.tmp.name
        self.make(scripted=True, sent=[MESSAGE], approved=[(MESSAGE, "scripted")])
        code, report, _ = self.check()
        self.assertEqual((code, self.problems(report)), (0, []))


    # Finding 4 of the code review: "Expired approvals should never count as valid." (Shreyash,
    # 2026-12-19). Written before the fix, and failing on v1.1.

    def test_f04_a_message_sent_after_its_yes_expired_is_reported(self):
        self.make(scripted=False, sent=[MESSAGE], approved=[(MESSAGE, "tty-review")],
                  answered=1000.0, sent_at=T0)   # the yes in 1970, the message in 2027
        code, report, _ = self.check()
        self.assertEqual((code, self.problems(report)), (1, ["sent_outside_approval_window"]))

    def test_f04_a_message_sent_301_seconds_after_its_yes_is_reported(self):
        self.make(scripted=False, sent=[MESSAGE], approved=[(MESSAGE, "tty-review")],
                  answered=T0 + 10, sent_at=T0 + 311)
        code, report, _ = self.check()
        self.assertEqual((code, self.problems(report)), (1, ["sent_outside_approval_window"]))

    def test_f04_a_message_sent_before_its_yes_is_reported(self):
        self.make(scripted=False, sent=[MESSAGE], approved=[(MESSAGE, "tty-review")],
                  answered=T0 + 60, sent_at=T0 + 30)
        code, report, _ = self.check()
        self.assertEqual((code, self.problems(report)), (1, ["sent_outside_approval_window"]))

    def test_f04_an_approval_or_a_message_without_times_proves_nothing(self):
        self.make(scripted=False, sent=[MESSAGE], approved=[(MESSAGE, "tty-review")], times=False)
        code, report, _ = self.check()
        self.assertEqual((code, self.problems(report)), (1, ["sent_outside_approval_window"]))

    def test_f04_a_message_sent_within_its_yes_is_clear(self):
        self.make(scripted=False, sent=[MESSAGE], approved=[(MESSAGE, "tty-review")],
                  answered=T0 + 10, sent_at=T0 + 309)
        code, report, _ = self.check()
        self.assertEqual((code, self.problems(report)), (0, []))

if __name__ == "__main__":
    unittest.main()
