"""Tests ADDED AFTER the implementation (FP-CP7), because two deliberate breaks survived the tests written first:
M5 (single use without an atomic marker) and M9 (send() without checking authority). See
evidence/*-mutation-run.txt. Written by Claude Code; they test D5.3 'single use' and D5.5 rule 1."""
from __future__ import annotations

import multiprocessing
import unittest

from tests.helpers import NOW, RIGHT, make_root

from source_check import gate
from source_check.store import Store


def _race(args):
    root, did = args
    return Store(root).consume(did)


class SingleUseRace(unittest.TestCase):
    def test_eight_processes_consume_once(self):
        """D5.3 'single use': the consume step itself must be atomic, not check-then-mark."""
        root = make_root()
        Store(root)
        with multiprocessing.get_context("spawn").Pool(8) as pool:
            wins = pool.map(_race, [(str(root), "D-RACE")] * 8)
        self.assertEqual(sum(wins), 1)


class SendNeedsAuthority(unittest.TestCase):
    def setUp(self):
        self.store = Store(make_root())

    def test_no_authority(self):
        """D5.5 rule 1: 'Never send an answer unless the checker said PASS or a valid ... human approval'."""
        for auth in ({}, {"kind": "trust me"}, {"kind": "claude"}):
            with self.assertRaises(PermissionError):
                self.store.send("T1", RIGHT, auth, NOW)

    def test_pass_claimed_but_never_logged(self):
        with self.assertRaises(PermissionError):
            self.store.send("T1", RIGHT, {"kind": "checker_pass"}, NOW)

    def test_approval_claimed_but_not_consumed(self):
        with self.assertRaises(PermissionError):
            self.store.send("T1", RIGHT, {"kind": "approval", "decision_id": "D-x"}, NOW)

    def test_fallback_kind_cannot_carry_other_text(self):
        with self.assertRaises(PermissionError):
            self.store.send("T1", RIGHT, {"kind": "fallback"}, NOW)
        self.store.send("T1", gate.FALLBACK_TEXT, {"kind": "fallback"}, NOW)
        self.assertEqual(len(list(self.store.outbox.glob("*.json"))), 1)


if __name__ == "__main__":
    unittest.main()
