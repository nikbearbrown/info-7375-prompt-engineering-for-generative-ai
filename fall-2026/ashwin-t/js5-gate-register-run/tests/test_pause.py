"""The pause switch (REGISTER.md R2) on SEEDED fixture runs. No network, ever."""
import io
import json
import unittest
from contextlib import redirect_stdout
from datetime import timedelta

from agent5 import gate, pause
from agent5.run import run
from tests import test_gate
from tests.helpers import standard_jobs, transport

ME = "Ashwin Thankachan"


def answers(items):
    it = iter(items)
    return lambda prompt: next(it)


class Pause(unittest.TestCase):
    G = test_gate.Gate
    setUp, tearDown, make, show, approve, fp, log = G.setUp, G.tearDown, G.make, G.show, G.approve, G.fp, G.log

    def quiet(self, fn, *a, **k):
        with redirect_stdout(io.StringIO()):
            return fn(*a, **k)

    def test_a_paused_run_makes_no_request_and_no_folder(self):
        self.assertEqual(self.quiet(pause.pause, self.root, "anyone", "testing R2"), 0)
        k, h = standard_jobs()
        t = transport(k, h, {})
        self.assertEqual(self.quiet(run, self.root, mode="seeded", transport=t, run_id="p-seeded",
                                    sleep=lambda s: None), 5)
        self.assertEqual(t.calls, [])
        self.assertFalse((self.root / "runs/p-seeded").exists())
        self.assertEqual(self.log()[-1]["event"], "paused")

    def test_approve_and_release_refuse_while_paused_and_the_approval_survives(self):
        self.make("p-seeded")
        fp = self.fp("p-seeded")
        self.quiet(self.show, "p-seeded")
        self.quiet(pause.pause, self.root, "anyone", "stop", now=self.t0)
        self.assertEqual(self.quiet(self.approve, "p-seeded", fp), 2)            # refused while paused
        self.quiet(pause.resume, self.root, ask=answers([ME, "RESUME"]), is_tty=lambda: True, now=self.t0)
        self.assertEqual(self.quiet(self.approve, "p-seeded", fp, at=2), 0)
        self.quiet(pause.pause, self.root, "anyone", "stop again", now=self.t0)
        calls = []
        tr = lambda url, timeout: calls.append(url)
        self.assertEqual(self.quiet(gate.release, self.root, "p-seeded", transport=tr,
                                    now=self.t0 + timedelta(minutes=3), sleep=lambda s: None, scope_date=self.sd), 2)
        self.assertEqual(calls, [])                                              # no request while paused
        self.assertEqual(self.log()[-1]["event"], "release-paused")
        self.assertEqual(len(gate.valid_approvals(self.log(), "p-seeded", fp, self.t0 + timedelta(minutes=3))), 1)

    def test_resume_needs_a_terminal_ashwin_and_RESUME(self):
        self.quiet(pause.pause, self.root, "anyone", "stop")
        self.assertEqual(self.quiet(pause.resume, self.root, ask=answers([ME, "RESUME"]), is_tty=lambda: False), 2)
        self.assertEqual(self.quiet(pause.resume, self.root, ask=answers(["Supriya Sharma", "RESUME"]),
                                    is_tty=lambda: True), 2)
        self.assertEqual(self.quiet(pause.resume, self.root, ask=answers([ME, "resume"]), is_tty=lambda: True), 2)
        self.assertIsNotNone(pause.paused(self.root))
        self.assertEqual(self.quiet(pause.resume, self.root, ask=answers([ME, "RESUME"]), is_tty=lambda: True), 0)
        self.assertIsNone(pause.paused(self.root))
        self.assertEqual([e["event"] for e in self.log()][-4:], ["resume-refused"] * 3 + ["resumed"])


if __name__ == "__main__":
    unittest.main()
