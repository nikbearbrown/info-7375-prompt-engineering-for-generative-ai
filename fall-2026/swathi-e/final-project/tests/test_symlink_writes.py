# Written by Claude Code (Opus 5.5) on 2026-12-17 from packet/ACTION-SURFACE.md section 2 ("Writes outside the
# approved output root, path traversal and attempts to overwrite sealed results must be refused") and section 4,
# as a regression test before the fix.
"""Symbolic links cannot allow writes outside the permitted run directory.

Covers: a run subfolder (evidence/, review/, logs/, state/) replaced by a link to an outside folder, a file
link inside a permitted subfolder, a resumed run whose review/ folder was replaced by a link, and gate receipts
whose receipts/ folder is a link. In every case nothing may be written outside the run directory.

Expected behaviour: policy.check_write raises PolicyError; the loop stops with "validation_failure"; the gate
raises GateRejected (receipt not saved). Receipts here use decision_source "test". SEEDED data only;
standard library only; no network.
"""

import json
import os
import pathlib
import tempfile
import unittest

from _runs import paused_run
from _support import load, loop_config, no_network_or_subprocess

policy, P_ERROR = load("policy")
loop, L_ERROR = load("loop")
gate, G_ERROR = load("gate")


class SymlinkCase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self._tmp.name).resolve()
        self.outside = self.root / "outside"
        self.outside.mkdir()
        self.run_dir = self.root / "runs" / "SEEDED-RUN-1"
        for name in ("state", "evidence", "review", "receipts", "logs"):
            (self.run_dir / name).mkdir(parents=True)

    def tearDown(self):
        self._tmp.cleanup()

    def link_subdir(self, name):
        (self.run_dir / name).rmdir()
        os.symlink(self.outside, self.run_dir / name)

    def outside_files(self):
        return sorted(p.name for p in self.outside.rglob("*"))


class PolicySymlinkTests(SymlinkCase):
    def make(self):
        return policy.Policy("replay", self.run_dir, [self.run_dir])

    def test_linked_subfolder_refused(self):
        for name in ("evidence", "review", "logs", "state", "receipts"):
            with self.subTest(subfolder=name):
                self.link_subdir(name)
                with self.assertRaises(policy.PolicyError):
                    self.make().check_write(self.run_dir / name / "x.json")
                (self.run_dir / name).unlink()
                (self.run_dir / name).mkdir()

    def test_linked_file_refused(self):
        target = self.outside / "target.json"
        target.write_text("{}\n", encoding="utf-8")
        for name in ("review", "logs", "state"):
            with self.subTest(subfolder=name):
                link = self.run_dir / name / "x.json"
                os.symlink(target, link)
                with self.assertRaises(policy.PolicyError):
                    self.make().check_write(link)
                link.unlink()
        self.assertEqual(target.read_text(encoding="utf-8"), "{}\n")

    def test_linked_run_directory_refused(self):
        """The run directory itself must not be a link to somewhere else."""
        real = self.root / "elsewhere" / "SEEDED-RUN-2"
        (real / "evidence").mkdir(parents=True)
        linked = self.root / "runs" / "SEEDED-RUN-2"
        os.symlink(real, linked)
        with self.assertRaises(policy.PolicyError):
            policy.Policy("replay", linked, [linked]).check_write(linked / "evidence" / "x.json")


class LoopSymlinkTests(SymlinkCase):
    def test_resumed_run_with_linked_review_folder_writes_nothing_outside(self):
        scratch = self.root / "scratch"
        scratch.mkdir()
        runs_root = self.root / "runs2"
        run_dir = paused_run(runs_root, scratch)
        (run_dir / "PAUSE").unlink()
        for path in (run_dir / "review").iterdir():
            path.unlink()
        (run_dir / "review").rmdir()
        os.symlink(self.outside, run_dir / "review")
        config = loop_config(runs_root, run_id=run_dir.name, inputs=scratch / "inputs-3.csv", resume=True)
        with no_network_or_subprocess():
            summary = loop.run(config)
        self.assertEqual(summary["stop_reason"], "validation_failure")
        self.assertEqual(self.outside_files(), [])


class GateSymlinkTests(SymlinkCase):
    def test_linked_receipts_folder_refused(self):
        self.link_subdir("receipts")
        proposal = {"run_id": "SEEDED-RUN-1", "proposal_id": "SEEDED-RUN-1-009", "classification": "ambiguous",
                    "validation": {"passed": True, "results": []}}
        store = gate.ReceiptStore(self.run_dir)
        with self.assertRaises(gate.GateRejected):
            gate.record_decision(store, proposal, gate.DEFER, gate.OWNER_ROLE, gate.fingerprint(proposal),
                                 "SEEDED reason", "test")
        self.assertEqual(self.outside_files(), [])
        index = self.run_dir / "state" / "receipt-index.json"
        self.assertFalse(index.exists() and json.loads(index.read_text(encoding="utf-8"))["receipts"])
