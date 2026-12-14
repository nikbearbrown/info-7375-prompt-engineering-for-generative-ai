"""The command-line approval must be typed at an interactive terminal (gate.interactive_approve), and the two
limits of that check. SEEDED fixture runs; no network, ever."""
import io
import json
import os
import select
import subprocess
import sys
import time
import unittest
from contextlib import redirect_stdout
from datetime import datetime, timedelta, timezone

from agent5 import gate
from tests import test_gate
from tests.helpers import HERE, cleanup, make_root

ME = "Ashwin Thankachan"


class Interactive(unittest.TestCase):
    setUp = test_gate.Gate.setUp
    tearDown = test_gate.Gate.tearDown
    make = test_gate.Gate.make
    show = test_gate.Gate.show
    fp = test_gate.Gate.fp
    log = test_gate.Gate.log

    def ready(self, rid="i-seeded"):
        self.make(rid)
        with redirect_stdout(io.StringIO()):
            self.assertEqual(self.show(rid), 0)
        return rid, self.fp(rid)

    def run_it(self, rid, answers, tty=True):
        it = iter(answers)
        with redirect_stdout(io.StringIO()) as out:
            code = gate.interactive_approve(self.root, rid, ask=lambda prompt: next(it), is_tty=lambda: tty,
                                            now=self.t0 + timedelta(minutes=1), scope_date=self.sd)
        return code, out.getvalue()

    def approved(self):
        return [e for e in self.log() if e["event"] == "approved"]

    def test_no_terminal_is_refused_and_nothing_is_approved(self):
        rid, fp = self.ready()
        code, out = self.run_it(rid, [ME, fp[:12], "yes", "APPROVE"], tty=False)
        self.assertEqual(code, 2)
        self.assertIn("no terminal", out)
        self.assertEqual(self.approved(), [])
        self.assertEqual(self.log()[-1]["event"], "approve-refused")

    def test_a_wrong_fingerprint_prefix_is_refused(self):
        rid, fp = self.ready()
        code, _ = self.run_it(rid, [ME, "000000000000", "yes", "APPROVE"])
        self.assertEqual(code, 2)
        self.assertEqual(self.approved(), [])

    def test_a_too_short_prefix_says_so(self):
        rid, fp = self.ready()
        code, out = self.run_it(rid, [ME, fp[:10], "yes", "APPROVE"])
        self.assertEqual(code, 2)
        self.assertIn("has 10 characters; 12 are needed", out)
        self.assertEqual(self.approved(), [])

    def test_another_name_is_refused(self):
        rid, fp = self.ready()
        code, _ = self.run_it(rid, ["Supriya Sharma", fp[:12], "yes", "APPROVE"])
        self.assertEqual(code, 2)
        self.assertEqual(self.approved(), [])

    def test_not_typing_APPROVE_cancels(self):
        rid, fp = self.ready()
        code, _ = self.run_it(rid, [ME, fp[:12], "yes", "approve"])
        self.assertEqual(code, 2)
        self.assertEqual(self.approved(), [])
        self.assertEqual(self.log()[-1]["event"], "approve-cancelled")

    def test_typed_at_a_terminal_is_approved_and_says_how(self):
        rid, fp = self.ready()
        code, out = self.run_it(rid, [ME, fp[:12], "my yes", "APPROVE"])
        self.assertEqual(code, 0)
        self.assertIn(fp, out)                                   # the fingerprint is printed before the prompts
        (e,) = self.approved()
        self.assertEqual((e["fingerprint"], e["approver"], e["statement"]), (fp, ME, "my yes"))
        self.assertIn("proves a terminal, not a person", e["entry"])
        self.assertIn("seconds_from_prompt_to_APPROVE", e)

    def test_limit_a_direct_call_to_approve_skips_the_terminal_check(self):
        """Limit 1: the check lives in the command line. Python code calling gate.approve() records a yes with
        no terminal at all; the record then lacks the `entry` field, which is how a reader can tell."""
        rid, fp = self.ready()
        with redirect_stdout(io.StringIO()):
            code = gate.approve(self.root, rid, ME, fp, "not typed by a person",
                                now=self.t0 + timedelta(minutes=1), scope_date=self.sd)
        self.assertEqual(code, 0)
        (e,) = self.approved()
        self.assertNotIn("entry", e)

    @unittest.skipUnless(hasattr(os, "openpty"), "needs a Unix pseudo-terminal")
    def test_limit_a_program_with_a_pseudo_terminal_passes(self):
        """Limit 2: a program can open a pseudo-terminal and type the answers. The check proves a terminal,
        not a person."""
        rid, fp = self.ready()
        sd = self.sd
        script = ("import sys; from pathlib import Path; from agent5 import gate; "
                  f"sys.exit(gate.interactive_approve(Path({str(self.root)!r}), {rid!r}, scope_date={sd!r}))")
        master, slave = os.openpty()
        proc = subprocess.Popen([sys.executable, "-c", script], stdin=slave, stdout=slave, stderr=slave,
                                cwd=str(HERE), close_fds=True)
        os.close(slave)
        os.write(master, f"{ME}\n{fp[:12]}\ntyped by a program\nAPPROVE\n".encode())
        out, deadline = b"", time.time() + 20
        while proc.poll() is None and time.time() < deadline:
            r, _, _ = select.select([master], [], [], 0.2)
            if r:
                try:
                    out += os.read(master, 4096)
                except OSError:
                    break
        proc.wait(timeout=5)
        os.close(master)
        self.assertEqual(proc.returncode, 0, out.decode(errors="replace"))
        (e,) = self.approved()
        self.assertEqual(e["statement"], "typed by a program")
        self.assertIn("entry", e)                     # recorded as typed at a terminal, though no person typed it


if __name__ == "__main__":
    unittest.main()
