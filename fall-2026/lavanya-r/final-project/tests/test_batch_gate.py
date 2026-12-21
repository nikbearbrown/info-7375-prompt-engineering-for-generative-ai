"""Batch gate tests, written before checker/batch.py exists.

Each test marked "Batch rule" encodes Lavanya R's batch rule
(notes/2026-12-15-fixture-plan-v1.md, section 2): one approval covers the exact reviewed
versions of all fixtures shown on the gate screen; each fixture still gets its own container
and budgets; the clock starts when its run starts; any changed fixture requires fresh approval.
The test marked "6a" encodes a reading Claude proposed and Lavanya R confirmed on 2026-12-19
(notes/2026-12-19-answer-key-decisions.md, 6a).
Claude wrote the test code.
"""
import unittest

from checker.batch import (ENVIRONMENTS, batch_fingerprint, build_batch, check_fixture_before_run,
                           mark_fixture_used, record_batch, render_batch)
from checker.gate import GateError, build_packet, fingerprint
from checker.loop import Limits
from checker.steps import Step
from checker.verdicts import Policy

README_A = "# A\n```bash\npython app.py\n```\n"
README_B = "# B\n```bash\npip install greetlib\npython app.py\n```\n"


def entry(name, readme, env="none", steps=None):
    steps = steps or [Step(1, 3, "python app.py", "python app.py")]
    p = build_packet(f"fixtures/dev/{name}/README.md", readme, steps, Policy(), "python:3.11-slim",
                     env, Limits())
    return {"name": name, "fixture": f"fixtures/dev/{name}", "environment": env, "packet": p}


def batch():
    two = [Step(1, 3, "pip install greetlib", "pip install greetlib"),
           Step(2, 4, "python app.py", "python app.py")]
    return build_batch("dev", [entry("d01-a", README_A), entry("d02-b", README_B, "index-down", two)])


class OneScreenOneApproval(unittest.TestCase):

    def test_batch_rule_screen_shows_every_fixture_and_one_code(self):
        b = batch()
        fp = batch_fingerprint(b)
        screen = render_batch(b, fp)
        for text in ("d01-a", "d02-b", "pip install greetlib", "line 4", fp[:8], "20 steps",
                     "sudo", ENVIRONMENTS["index-down"]):
            self.assertIn(text, screen)
        self.assertEqual(screen.count("Code to type"), 1)

    def test_batch_rule_one_approval_covers_all_fixtures(self):
        b = batch()
        fp = batch_fingerprint(b)
        appr = record_batch("approve", b, fp, fp[:8], "tester")
        for e in b["fixtures"]:
            check_fixture_before_run(appr, e["name"], e["packet"])  # no error for either

    def test_batch_rule_typed_code_must_match_screen(self):
        b = batch()
        fp = batch_fingerprint(b)
        with self.assertRaises(GateError):
            record_batch("approve", b, fp, "00000000", "tester")

    def test_batch_rule_fingerprint_covers_every_fixture(self):
        b1 = batch()
        b2 = batch()
        b2["fixtures"][1] = entry("d02-b", README_B + "\nextra line\n", "index-down",
                                  [Step(1, 3, "pip install greetlib", "pip install greetlib"),
                                   Step(2, 4, "python app.py", "python app.py")])
        self.assertNotEqual(batch_fingerprint(b1), batch_fingerprint(b2))

    def test_batch_rule_environment_is_part_of_what_was_approved(self):
        b = batch()
        fp = batch_fingerprint(b)
        appr = record_batch("approve", b, fp, fp[:8], "tester")
        now = entry("d02-b", README_B, "index-up",
                    [Step(1, 3, "pip install greetlib", "pip install greetlib"),
                     Step(2, 4, "python app.py", "python app.py")])
        with self.assertRaises(GateError):
            check_fixture_before_run(appr, "d02-b", now["packet"])


class FreshApprovalOnChange(unittest.TestCase):

    def test_batch_rule_changed_fixture_needs_fresh_approval(self):
        b = batch()
        fp = batch_fingerprint(b)
        appr = record_batch("approve", b, fp, fp[:8], "tester")
        changed = entry("d01-a", README_A.replace("app.py", "main.py"))
        with self.assertRaises(GateError) as cm:
            check_fixture_before_run(appr, "d01-a", changed["packet"])
        self.assertIn("fresh approval", str(cm.exception))

    def test_6a_unchanged_fixtures_stay_approved(self):
        # Decision 6a: a change to one fixture blocks only that fixture.
        b = batch()
        fp = batch_fingerprint(b)
        appr = record_batch("approve", b, fp, fp[:8], "tester")
        check_fixture_before_run(appr, "d02-b", b["fixtures"][1]["packet"])

    def test_fixture_not_on_screen_is_not_approved(self):
        b = batch()
        fp = batch_fingerprint(b)
        appr = record_batch("approve", b, fp, fp[:8], "tester")
        with self.assertRaises(GateError):
            check_fixture_before_run(appr, "d99-new", entry("d99-new", README_A)["packet"])


class OneRunPerFixture(unittest.TestCase):

    def test_batch_rule_each_fixture_runs_once_per_approval(self):
        b = batch()
        fp = batch_fingerprint(b)
        appr = record_batch("approve", b, fp, fp[:8], "tester")
        e = b["fixtures"][0]
        check_fixture_before_run(appr, e["name"], e["packet"])
        mark_fixture_used(appr, e["name"])
        with self.assertRaises(GateError):
            check_fixture_before_run(appr, e["name"], e["packet"])
        check_fixture_before_run(appr, "d02-b", b["fixtures"][1]["packet"])  # the other is still open

    def test_refuse_and_defer_run_nothing(self):
        b = batch()
        fp = batch_fingerprint(b)
        for choice in ("refuse", "defer"):
            appr = record_batch(choice, b, fp, fp[:8], "tester")
            with self.assertRaises(GateError):
                check_fixture_before_run(appr, "d01-a", b["fixtures"][0]["packet"])

    def test_unknown_environment_is_rejected(self):
        with self.assertRaises(GateError):
            build_batch("dev", [entry("d01-a", README_A, "internet")])

    def test_single_fixture_fingerprint_unchanged_by_batching(self):
        e = entry("d01-a", README_A)
        b = build_batch("dev", [e])
        self.assertEqual(b["fixtures"][0]["fingerprint"], fingerprint(e["packet"]))


if __name__ == "__main__":
    unittest.main()
