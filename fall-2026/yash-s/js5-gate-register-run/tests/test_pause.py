"""The fail-closed pause (REGISTER.md, Owners; gate PA; pre-mortem PM17). Every entry point that runs
a supervised run, processes an approval or changes the shortlist must refuse while paused, and when
the pause state cannot be read. SYNTHETIC temporary folders only; no request is made."""
import json
import os
import shutil
import unittest

import helpers as H
import approve as AP
import fingerprint as FP
import gate as G
import pause as PAUSE
import proposal as PR
import run_js5 as RUN


def entry_points(root):
    fp = FP.proposal_fingerprint(json.loads((root / "proposals" / "prop-r.json").read_text()))
    net = H.FakeNet(range(100, 108), ["o0", "o1", "o2", "o3"])
    return {
        "proposal.build": lambda: PR.build("r", root),
        "approve.record_decisions": lambda: AP.record_decisions("prop-r", H.APPROVER, fp[:12], {"anthropic:100": "approve"}, root, now=H.at(1)),
        "approve.revoke": lambda: AP.revoke("prop-r", 1, H.APPROVER, "x", root, now=H.at(1)),
        "approve.record_advice": lambda: AP.record_advice("openai:x", H.APPROVER, "proceed", "x", "2026-12-13", root),
        "gate.apply": lambda: G.apply("prop-r", net.get, root, now=H.at(2), sleep=net.sleep),
        "run_js5.init_memory": lambda: RUN.init_memory(root),
        "run_js5.preflight": lambda: RUN.preflight(root),
        "run_js5.live": lambda: RUN.live("r2", 20261213, root),
    }


class Pause(unittest.TestCase):
    def setUp(self):
        self.tmp, self.root, self.prop = H.make_root()

    def tearDown(self):
        self.tmp.cleanup()

    def assert_all_refuse(self):
        for name, call in entry_points(self.root).items():
            with self.subTest(name):
                with self.assertRaises(PAUSE.Paused):
                    call()
        self.assertFalse((self.root / "approvals").exists())
        self.assertFalse((self.root / "shortlist" / "approved.json").exists())
        self.assertFalse((self.root / "runs").exists())

    def test_every_entry_point_refuses_while_paused(self):
        PAUSE.pause(H.APPROVER, "SYNTHETIC test", self.root, now="2026-12-13T15:00:00Z")
        self.assert_all_refuse()

    def test_fail_closed_when_the_pause_state_cannot_be_read(self):
        shutil.rmtree(self.root / "config")
        (self.root / "config").write_text("not a folder")            # unreadable as a pause state
        self.assert_all_refuse()

    def test_a_dangling_pause_link_still_counts_as_paused(self):
        os.symlink(self.root / "nowhere", self.root / "config" / "PAUSED")
        self.assertEqual(PAUSE.state(self.root)[0], "paused")
        self.assert_all_refuse()

    def test_only_the_owner_pauses_and_resumes_and_both_are_logged(self):
        with self.assertRaises(PermissionError):
            PAUSE.pause("Someone Else", "x", self.root)
        PAUSE.pause(H.APPROVER, "SYNTHETIC pause", self.root, now="2026-12-13T15:00:00Z")
        with self.assertRaises(FileExistsError):
            PAUSE.pause(H.APPROVER, "again", self.root)
        with self.assertRaises(PermissionError):
            PAUSE.resume("Someone Else", "x", self.root)
        PAUSE.resume(H.APPROVER, "SYNTHETIC resume", self.root, now="2026-12-13T16:00:00Z")
        log = [json.loads(x) for x in (self.root / "config" / "pause-log.jsonl").read_text().splitlines()]
        self.assertEqual([(e["event"], e["by"]) for e in log], [("pause", H.APPROVER), ("resume", H.APPROVER)])
        self.assertIn("SYNTHETIC pause", log[1]["pause_record"])
        self.assertEqual(PAUSE.state(self.root)[0], "running")

    def test_after_resume_the_gate_works_again(self):
        PAUSE.pause(H.APPROVER, "x", self.root)
        PAUSE.resume(H.APPROVER, "y", self.root)
        fp = FP.proposal_fingerprint(self.prop)
        AP.record_decisions("prop-r", H.APPROVER, fp[:12], {"anthropic:100": "approve"}, self.root, now=H.at(1))
        net = H.FakeNet(range(100, 108), [])
        self.assertEqual(G.apply("prop-r", net.get, self.root, now=H.at(2), sleep=net.sleep)["states"]["anthropic:100"][0], "added")

    def test_a_live_run_never_starts_outside_this_folder(self):
        """Not paused, a temporary folder: the live run refuses BEFORE any worker process (and so any request) starts."""
        RUN.init_memory(self.root)
        with self.assertRaises(RuntimeError):
            RUN.live("r2", 20261213, self.root)
        self.assertFalse((self.root / "runs").exists())

    def test_the_worker_entry_point_checks_the_pause_first(self):
        src = (H.ROOT / "js5_worker.py").read_text()
        self.assertLess(src.index("require_not_paused"), src.index("reuse.js4()"))


if __name__ == "__main__":
    unittest.main()
