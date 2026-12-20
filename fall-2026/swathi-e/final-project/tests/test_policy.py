# Written by Claude Code (Opus 5.5) on 2026-12-17 from packet/PLAN.md sections 3, 4 and 8 and
# packet/ACTION-SURFACE.md sections 1, 2, 4 and 6, before agent/policy.py is adapted from JS4 (commit 07bf7f9a).
"""Permission policy: modes, read and write boundaries, dataset hashes, budgets and the runtime limit.

Interface these tests expect from the adapted agent/policy.py:

    policy.MODES          ("replay", "live")
    policy.PLAN_LIMITS    {"employers_per_run": 40, "tool_calls_per_employer": 10, "tool_calls_per_run": 400,
                           "model_calls_per_employer": 2, "model_calls_per_run": 80, "runtime_seconds": 1800}
    policy.RUN_SUBDIRS    ("state", "evidence", "review", "receipts", "logs")
    policy.PolicyError; policy.BudgetExceeded and policy.RunTimeExceeded are PolicyError subclasses
    policy.Policy(mode, run_dir, read_paths, live=False, limits=None, usage=None, clock=None)
        mode "live" needs live=True (the owner's explicit --live flag, section 8.9), else PolicyError.
        limits: optional overrides of PLAN_LIMITS; each must be an int from 0 up to the PLAN limit.
        usage: a usage() dict from an earlier session; counters continue from it (resume, section 3).
        clock: monotonic seconds function (default time.monotonic), read once at construction.
        .check_read(path)        resolved Path if it is, or is inside, one of read_paths; else PolicyError
        .check_write(path)       resolved Path if inside run_dir/<one of RUN_SUBDIRS>/; else PolicyError.
                                 An existing file under evidence/ is sealed: writing it again is refused.
        .verify_sha256(path, expected)   PolicyError unless the file's SHA-256 equals expected
        .start_employer(input_id)        counts one employer
        .authorize_tool_call(input_id)   counts one retrieval query (section 8.1)
        .authorize_model_call(input_id)  counts one model call
        .usage() -> {"employers": n, "tool_calls": {"total": n, "by_employer": {id: n}},
                     "model_calls": {"total": n, "by_employer": {id: n}}, "elapsed_seconds": float}
    The three counting methods raise BudgetExceeded when the count would pass a limit, and RunTimeExceeded
    when elapsed time (previous usage + this session) is above runtime_seconds (exactly the limit is allowed).
    A refused call is not counted.

All paths are temporary; SEEDED data only. Standard library only; no network.
"""

import hashlib
import os
import pathlib
import tempfile
import unittest

from _support import load

policy, IMPORT_ERROR = load("policy")


class FakeClock:
    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now


class PolicyCase(unittest.TestCase):
    def setUp(self):
        if policy is None:
            self.fail(f"agent.policy is not importable: {IMPORT_ERROR}")
        self._tmp = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self._tmp.name).resolve()
        self.data = self.root / "data"
        self.data.mkdir()
        self.slim = self.data / "slim.csv"
        self.slim.write_text("CASE_NUMBER\nSYN-0001\n", encoding="utf-8")
        self.run_dir = self.root / "runs" / "SEEDED-RUN-1"
        for name in ("state", "evidence", "review", "receipts", "logs"):
            (self.run_dir / name).mkdir(parents=True)
        self.clock = FakeClock()

    def tearDown(self):
        self._tmp.cleanup()

    def make(self, mode="replay", **kwargs):
        kwargs.setdefault("clock", self.clock)
        return policy.Policy(mode, self.run_dir, [self.slim, self.run_dir], **kwargs)


class ModeTests(PolicyCase):
    def test_constants_match_plan_section_3(self):
        self.assertEqual(policy.MODES, ("replay", "live"))
        self.assertEqual(policy.PLAN_LIMITS, {
            "employers_per_run": 40, "tool_calls_per_employer": 10, "tool_calls_per_run": 400,
            "model_calls_per_employer": 2, "model_calls_per_run": 80, "runtime_seconds": 1800})
        self.assertEqual(policy.RUN_SUBDIRS, ("state", "evidence", "review", "receipts", "logs"))
        self.assertTrue(issubclass(policy.BudgetExceeded, policy.PolicyError))
        self.assertTrue(issubclass(policy.RunTimeExceeded, policy.PolicyError))

    def test_unknown_mode_refused(self):
        for mode in ("fixture", "LIVE", "", None):
            with self.subTest(mode=mode), self.assertRaises(policy.PolicyError):
                self.make(mode)

    def test_live_without_owner_flag_refused(self):
        """Section 8.9: live execution requires the owner's explicit --live flag."""
        with self.assertRaises(policy.PolicyError):
            self.make("live")
        self.make("live", live=True)  # the flag alone is accepted here; pre-flight checks belong to model.py

    def test_limits_cannot_exceed_plan(self):
        """Section 3: limits are enforced in code; overrides may only lower them."""
        self.make(limits={"model_calls_per_run": 80})
        self.make(limits={"model_calls_per_run": 0})
        for bad in ({"model_calls_per_run": 81}, {"runtime_seconds": 1801}, {"tool_calls_per_run": -1},
                    {"employers_per_run": True}, {"employers_per_run": 2.0}, {"unknown_limit": 1}):
            with self.subTest(limits=bad), self.assertRaises(policy.PolicyError):
                self.make(limits=bad)


class ReadWriteTests(PolicyCase):
    def test_read_allowed_only_inside_read_paths(self):
        """ACTION-SURFACE section 1: only explicitly allowed read paths."""
        p = self.make()
        self.assertEqual(p.check_read(self.slim), self.slim)
        self.assertEqual(p.check_read(self.run_dir / "state" / "run-state.json"),
                         self.run_dir / "state" / "run-state.json")
        labels = self.root / "notes" / "LABELS.csv"
        labels.parent.mkdir()
        labels.write_text("decoy\n", encoding="utf-8")
        for path in (labels, self.data / "other.csv", self.data / ".." / "notes" / "LABELS.csv",
                     self.run_dir / ".." / "OTHER-RUN" / "state.json"):
            with self.subTest(path=str(path)), self.assertRaises(policy.PolicyError):
                p.check_read(path)

    def test_write_allowed_only_in_run_subdirs(self):
        """ACTION-SURFACE section 2: writes only under runs/<run_id>/{state,evidence,review,receipts,logs}."""
        p = self.make()
        for name in ("state", "evidence", "review", "receipts", "logs"):
            target = self.run_dir / name / "x.json"
            self.assertEqual(p.check_write(target), target)
        for path in (self.slim, self.run_dir / "x.json", self.run_dir / "notes" / "x.json",
                     self.run_dir / "evidence" / ".." / ".." / "x.json", self.root / "x.json",
                     pathlib.Path("/tmp/final-project-escape.json"),
                     self.run_dir.parent / "SEEDED-RUN-2" / "evidence" / "x.json"):
            with self.subTest(path=str(path)), self.assertRaises(policy.PolicyError):
                p.check_write(path)

    def test_symlink_out_of_run_dir_refused(self):
        outside = self.root / "outside"
        outside.mkdir()
        os.symlink(outside, self.run_dir / "logs" / "escape")
        with self.assertRaises(policy.PolicyError):
            self.make().check_write(self.run_dir / "logs" / "escape" / "x.json")

    def test_sealed_evidence_cannot_be_overwritten(self):
        """ACTION-SURFACE section 2: evidence is append-only; sealed results cannot be overwritten."""
        p = self.make()
        sealed = self.run_dir / "evidence" / "001.json"
        sealed.write_text("{}\n", encoding="utf-8")
        with self.assertRaises(policy.PolicyError):
            p.check_write(sealed)
        state = self.run_dir / "state" / "run-state.json"  # versioned state may be replaced
        state.write_text("{}\n", encoding="utf-8")
        self.assertEqual(p.check_write(state), state)

    def test_dataset_hash_mismatch_refused(self):
        """PLAN section 4: required dataset hashes must match."""
        p = self.make()
        good = hashlib.sha256(self.slim.read_bytes()).hexdigest()
        p.verify_sha256(self.slim, good)
        for bad in ("0" * 64, good.upper(), good[:-1], ""):
            with self.subTest(expected=bad), self.assertRaises(policy.PolicyError):
                p.verify_sha256(self.slim, bad)


class BudgetTests(PolicyCase):
    def test_employers_per_run_boundary_40(self):
        p = self.make()
        for n in range(40):
            p.start_employer(f"{n:03d}")
        with self.assertRaises(policy.BudgetExceeded):
            p.start_employer("040")
        self.assertEqual(p.usage()["employers"], 40)

    def test_tool_calls_per_employer_boundary_10(self):
        """Section 8.1: one tool call = one retrieval query."""
        p = self.make()
        p.start_employer("001")
        for _ in range(10):
            p.authorize_tool_call("001")
        with self.assertRaises(policy.BudgetExceeded):
            p.authorize_tool_call("001")
        self.assertEqual(p.usage()["tool_calls"], {"total": 10, "by_employer": {"001": 10}})

    def test_tool_calls_per_run_boundary_400(self):
        p = self.make()
        for e in range(40):
            p.start_employer(f"{e:03d}")
            for _ in range(10):
                p.authorize_tool_call(f"{e:03d}")
        self.assertEqual(p.usage()["tool_calls"]["total"], 400)
        # the run limit binds before the per-employer limit (lowered here only to isolate it)
        small = self.make(limits={"tool_calls_per_run": 5})
        small.start_employer("001")
        for _ in range(3):
            small.authorize_tool_call("001")
        small.start_employer("002")
        for _ in range(2):
            small.authorize_tool_call("002")
        with self.assertRaises(policy.BudgetExceeded):
            small.authorize_tool_call("002")
        self.assertEqual(small.usage()["tool_calls"]["total"], 5)

    def test_model_calls_per_employer_boundary_2_and_counted_separately(self):
        """PLAN section 3: one initial call and at most one retry; section 8.1: counted separately."""
        p = self.make()
        p.start_employer("001")
        p.authorize_model_call("001")
        p.authorize_model_call("001")
        with self.assertRaises(policy.BudgetExceeded):
            p.authorize_model_call("001")
        usage = p.usage()
        self.assertEqual(usage["model_calls"], {"total": 2, "by_employer": {"001": 2}})
        self.assertEqual(usage["tool_calls"]["total"], 0)

    def test_model_calls_per_run_boundary_80(self):
        p = self.make()
        for e in range(40):
            p.start_employer(f"{e:03d}")
            p.authorize_model_call(f"{e:03d}")
            p.authorize_model_call(f"{e:03d}")
        self.assertEqual(p.usage()["model_calls"]["total"], 80)
        small = self.make(limits={"model_calls_per_run": 3})
        small.start_employer("001")
        small.authorize_model_call("001")
        small.authorize_model_call("001")
        small.start_employer("002")
        small.authorize_model_call("002")
        with self.assertRaises(policy.BudgetExceeded):
            small.authorize_model_call("002")  # employer 002 has used 1 of 2; the run has used 3 of 3
        self.assertEqual(small.usage()["model_calls"]["total"], 3)

    def test_runtime_boundary_1800_seconds(self):
        """Section 3: at most 30 minutes of active runtime; exactly 1800 s is allowed."""
        p = self.make()
        p.start_employer("001")
        self.clock.now += 1800
        p.authorize_tool_call("001")
        self.clock.now += 0.001
        with self.assertRaises(policy.RunTimeExceeded):
            p.authorize_tool_call("001")
        with self.assertRaises(policy.RunTimeExceeded):
            p.authorize_model_call("001")
        self.assertEqual(p.usage()["tool_calls"]["total"], 1)

    def test_resume_does_not_reset_budget(self):
        """Section 3 and ACTION-SURFACE section 4: pausing or resuming never resets budgets."""
        p = self.make()
        p.start_employer("001")
        p.authorize_model_call("001")
        self.clock.now += 1000
        saved = p.usage()
        resumed = self.make(usage=saved)  # a new session: the clock restarts, previous time is kept
        self.assertEqual(resumed.usage()["model_calls"], saved["model_calls"])
        self.assertEqual(resumed.usage()["employers"], 1)
        resumed.authorize_model_call("001")
        with self.assertRaises(policy.BudgetExceeded):
            resumed.authorize_model_call("001")
        self.clock.now += 800
        resumed.start_employer("002")  # 1000 + 800 = 1800, allowed
        self.clock.now += 1
        with self.assertRaises(policy.RunTimeExceeded):
            resumed.authorize_tool_call("002")
