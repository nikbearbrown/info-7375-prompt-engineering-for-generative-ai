"""Gate tests, written before checker/gate.py exists.

Each test marked "Rule N" encodes Lavanya R's gate rules
(notes/2026-12-15-loop-and-gate-rules.md, items 4-6). Claude wrote the test code.
"""
import copy
import unittest

from checker.gate import GateError, build_packet, check_before_run, fingerprint, mark_used, record, render
from checker.loop import Limits
from checker.steps import Step
from checker.verdicts import Policy

README = "# Demo\n```bash\npip install -r requirements.txt\ngit clone <repository-url>\n```\n"


def packet(readme=README, image="python:3.11-slim", limits=None, independent=()):
    st = [Step(1, 3, "pip install -r requirements.txt", "pip install -r requirements.txt"),
          Step(2, 4, "git clone <repository-url>", "git clone <repository-url>", independent=2 in independent)]
    return build_packet("fixtures/demo/README.md", readme, st, Policy(), image, "none", limits or Limits())


class WhatTheApproverSees(unittest.TestCase):

    def test_rule_4_packet_and_screen_show_everything_listed(self):
        p = packet()
        for key in ("readme_sha256", "steps", "image", "network", "permissions", "limits"):
            self.assertIn(key, p)
        s2 = p["steps"][1]
        self.assertEqual(s2["readme_line"], 4)
        self.assertEqual(s2["command"], "git clone <repository-url>")
        self.assertEqual(s2["depends_on"], 1)
        self.assertEqual(s2["preflight"]["label"], "fail")
        screen = render(p, fingerprint(p))
        for text in ("git clone <repository-url>", "line 4", "python:3.11-slim", "network", "20 steps",
                     "depends on step 1", "sudo", fingerprint(p)[:8]):
            self.assertIn(text, screen)


class Choices(unittest.TestCase):

    def test_rule_5_approve_needs_the_code_shown_on_screen(self):
        p = packet()
        with self.assertRaises(GateError):
            record("approve", p, fingerprint(p), typed_code="wrong123", approver="Lavanya R")
        a = record("approve", p, fingerprint(p), typed_code=fingerprint(p)[:8], approver="Lavanya R")
        check_before_run(a, p)  # does not raise

    def test_rule_5_refuse_means_nothing_runs(self):
        p = packet()
        a = record("refuse", p, fingerprint(p), typed_code=fingerprint(p)[:8], approver="Lavanya R")
        with self.assertRaisesRegex(GateError, "refused"):
            check_before_run(a, p)

    def test_rule_5_defer_means_nothing_runs_yet(self):
        p = packet()
        a = record("defer", p, fingerprint(p), typed_code=fingerprint(p)[:8], approver="Lavanya R")
        with self.assertRaisesRegex(GateError, "deferred"):
            check_before_run(a, p)

    def test_rule_5_unknown_choice_is_rejected(self):
        p = packet()
        with self.assertRaises(GateError):
            record("yes", p, fingerprint(p), typed_code=fingerprint(p)[:8], approver="Lavanya R")


class Expiry(unittest.TestCase):

    def setUp(self):
        self.p = packet()
        self.a = record("approve", self.p, fingerprint(self.p), typed_code=fingerprint(self.p)[:8],
                        approver="Lavanya R")

    def _changed(self, p2):
        with self.assertRaisesRegex(GateError, "changed"):
            check_before_run(self.a, p2)

    def test_rule_6_readme_change_invalidates(self):
        self._changed(packet(readme=README + "\nnew line\n"))

    def test_rule_6_command_change_invalidates(self):
        p2 = copy.deepcopy(self.p)
        p2["steps"][0]["command"] = "pip install flask"
        self._changed(p2)

    def test_rule_6_dependency_change_invalidates(self):
        self._changed(packet(independent={2}))

    def test_rule_6_image_change_invalidates(self):
        self._changed(packet(image="python:3.12-slim"))

    def test_rule_6_limits_change_invalidates(self):
        self._changed(packet(limits=Limits(max_steps=30)))

    def test_rule_6_permission_change_invalidates(self):
        p2 = copy.deepcopy(self.p)
        p2["permissions"] = p2["permissions"][1:]
        self._changed(p2)

    def test_rule_6_approval_is_for_one_run_only(self):
        check_before_run(self.a, self.p)
        mark_used(self.a)
        with self.assertRaisesRegex(GateError, "already used"):
            check_before_run(self.a, self.p)


if __name__ == "__main__":
    unittest.main()
