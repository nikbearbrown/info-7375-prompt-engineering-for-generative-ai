"""Loop tests, written before checker/loop.py exists.

Each test marked "Rule N" encodes Lavanya R's loop rules
(notes/2026-12-15-loop-and-gate-rules.md, items 1-3). Claude wrote the test code.
"""
import json
import unittest

from checker.loop import Limits, run_loop
from checker.steps import Step
from tests.fakes import FakeBox, FakeClaude, FakeClock, factory

README = "\n".join(f"line {n}" for n in range(1, 60))


def steps(n, independent=()):
    return [Step(id=i, readme_line=i, text=f"line {i}", command=f"cmd{i}",
                 independent=i in independent) for i in range(1, n + 1)]


def fail_reply(line, quote):
    return json.dumps({"verdict": "fail", "readme_line": line, "quote": quote, "reason": "r"})


class Budget(unittest.TestCase):

    def test_rule_1_at_most_20_steps_run(self):
        box = FakeBox()
        res = run_loop(steps(25), README, factory(box), FakeClaude([]), Limits(), clock=FakeClock())
        self.assertEqual(len(box.ran), 20)
        self.assertEqual(res.stop_reason, "step budget (20) reached")
        self.assertEqual([r["status"] for r in res.rows[20:]], ["not run"] * 5)

    def test_rule_1_call_budget_counts_retries_and_stops(self):
        # every step fails, Claude always answers badly: 2 calls per step
        box = FakeBox({f"cmd{i}": (1, "", "boom") for i in range(1, 7)})
        res = run_loop(steps(6, independent=range(2, 7)), README, factory(box),
                       FakeClaude(["bad"] * 50), Limits(max_calls=4), clock=FakeClock())
        self.assertEqual(res.calls_used, 4)
        self.assertEqual(res.stop_reason, "Claude call budget (4) reached")
        self.assertEqual(len(box.ran), 2)

    def test_rule_1_time_budget_stops(self):
        clock = FakeClock()
        box = FakeBox()
        original = box.run

        def slow(command, readme_line=None, timeout_s=300):
            clock.t += 250
            return original(command, readme_line, timeout_s)
        box.run = slow
        res = run_loop(steps(5), README, factory(box), FakeClaude([]), Limits(max_seconds=600), clock=clock)
        self.assertEqual(len(box.ran), 3)
        self.assertEqual(res.stop_reason, "time budget (600 s) reached")

    def test_rule_1_step_timeout_never_exceeds_time_left(self):
        clock = FakeClock()
        box = FakeBox()
        seen = []
        original = box.run

        def spy(command, readme_line=None, timeout_s=300):
            seen.append(timeout_s)
            clock.t += 500
            return original(command, readme_line, timeout_s)
        box.run = spy
        run_loop(steps(2), README, factory(box), FakeClaude([]), Limits(max_seconds=600), clock=clock)
        self.assertLessEqual(seen[1], 100)


class Stops(unittest.TestCase):

    def test_rule_2_after_fail_only_independent_steps_run(self):
        box = FakeBox({"cmd2": (1, "", "No such file: x")})
        res = run_loop(steps(5, independent={4}), README, factory(box),
                       FakeClaude([fail_reply(2, "No such file: x")]), Limits(), clock=FakeClock())
        self.assertEqual(box.ran, ["cmd1", "cmd2", "cmd4", "cmd5"])
        self.assertEqual(res.rows[2]["status"], "not run")
        self.assertIn("step 2", res.rows[2]["why"])

    def test_rule_2_container_unusable_stops_the_run(self):
        box = FakeBox(break_at="cmd2")
        res = run_loop(steps(4), README, factory(box), FakeClaude([]), Limits(), clock=FakeClock())
        self.assertEqual(res.stop_reason, "container unusable")
        self.assertEqual(box.ran, ["cmd1"])
        self.assertEqual([r["status"] for r in res.rows[1:]], ["not run"] * 3)

    def test_rule_2_stops_when_nothing_can_run_usefully(self):
        box = FakeBox({"cmd1": (1, "", "err")})
        res = run_loop(steps(4), README, factory(box),
                       FakeClaude([json.dumps({"verdict": "blocked", "readme_line": 1, "quote": "err", "reason": "r"})]),
                       Limits(), clock=FakeClock())
        self.assertEqual(box.ran, ["cmd1"])
        self.assertEqual(res.stop_reason, "no remaining step can run (all depend on a failed or blocked step)")


class InvalidReplies(unittest.TestCase):

    def test_rule_3_retry_once_with_the_validation_error(self):
        box = FakeBox({"cmd1": (1, "", "No such file: x")})
        claude = FakeClaude(["not json", fail_reply(1, "No such file: x")])
        res = run_loop(steps(1), README, factory(box), claude, Limits(), clock=FakeClock())
        self.assertEqual(res.rows[0]["verdict"].label, "fail")
        self.assertEqual(res.calls_used, 2)
        self.assertIn("not a single JSON object", claude.prompts[1])

    def test_rule_3_two_bad_replies_mean_blocked_with_the_failure_recorded(self):
        box = FakeBox({"cmd1": (1, "", "No such file: x")})
        res = run_loop(steps(1), README, factory(box), FakeClaude(["nope", "still nope"]),
                       Limits(), clock=FakeClock())
        v = res.rows[0]["verdict"]
        self.assertEqual(v.label, "blocked")
        self.assertIn("contract", v.reason.lower())
        self.assertEqual(len(res.rows[0]["attempts"]), 2)


class Record(unittest.TestCase):

    def test_trace_has_observe_decide_act_record_and_stop(self):
        box = FakeBox()
        res = run_loop(steps(2), README, factory(box), FakeClaude([]), Limits(), clock=FakeClock())
        kinds = {e["event"] for e in res.trace}
        self.assertTrue({"observe", "decide", "act", "record", "stop"} <= kinds)
        self.assertEqual(res.trace[-1]["event"], "stop")


if __name__ == "__main__":
    unittest.main()
