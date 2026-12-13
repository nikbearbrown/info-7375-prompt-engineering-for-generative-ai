"""Versioned store: revision 0, stale-write rejection, corrupt file, lock busy, killed lock holder."""
import json
import os
import signal
import subprocess
import sys
import time
import unittest

from agent4 import schema
from agent4.store import LockBusy, StaleWrite, StoreError, VersionedStore
from tests.helpers import cleanup, make_root

HOLDER = r'''
import fcntl, os, sys, time
fd = os.open(sys.argv[1], os.O_RDWR | os.O_CREAT, 0o644)
fcntl.flock(fd, fcntl.LOCK_EX)
open(sys.argv[2], "w").write('{"half": ')   # a half-written temporary file, as if killed mid-write
print("held", flush=True)
time.sleep(60)
'''


def doc(rev, note="x"):
    d = schema.empty("test")
    d["revision"] = rev
    d["boards"]["greenhouse/klaviyo"] = {"last_complete": None}
    return d


class Store(unittest.TestCase):
    def setUp(self):
        self.root = make_root()
        self.s = VersionedStore(self.root / "state/memory.json", schema.validate_memory)

    def tearDown(self):
        cleanup(self.root)

    def test_missing_file_is_revision_zero_then_one(self):
        self.assertEqual(self.s.read()[1:], (0, "none"))
        self.s.commit(doc(1), 0, "none", actor="t")
        self.assertEqual(self.s.read()[1], 1)

    def test_stale_write_rejected_and_file_unchanged(self):
        self.s.commit(doc(1), 0, "none", actor="a")
        _, r1, h1 = self.s.read()
        self.s.commit(doc(2), r1, h1, actor="b")
        before = self.s.path.read_bytes()
        with self.assertRaises(StaleWrite):
            self.s.commit(doc(2), r1, h1, actor="c")  # second proposal made from revision 1
        self.assertEqual(self.s.path.read_bytes(), before)
        events = [json.loads(l)["event"] for l in self.s.events_path.read_text().splitlines()]
        self.assertEqual(events, ["committed", "committed", "stale-write-rejected"])

    def test_new_revision_must_be_expected_plus_one(self):
        with self.assertRaises(StoreError):
            self.s.commit(doc(5), 0, "none", actor="t")

    def test_corrupt_file_is_run_fatal_not_revision_zero(self):
        self.s.path.parent.mkdir(parents=True, exist_ok=True)
        self.s.path.write_text("{not json")
        with self.assertRaises(StoreError):
            self.s.read()

    def test_lock_busy_then_killed_holder_releases_lock(self):
        self.s.commit(doc(1), 0, "none", actor="a")
        committed = self.s.path.read_bytes()
        tmp = self.s.path.with_name(".memory.json.99999.tmp")
        p = subprocess.Popen([sys.executable, "-c", HOLDER, str(self.s.lock_path), str(tmp)], stdout=subprocess.PIPE)
        self.assertEqual(p.stdout.readline().strip(), b"held")
        _, r, h = self.s.read()
        t0 = time.monotonic()
        with self.assertRaises(LockBusy):
            self.s.commit(doc(2), r, h, actor="b")
        self.assertLess(time.monotonic() - t0, 1.0)  # fails promptly, does not wait
        os.kill(p.pid, signal.SIGKILL)
        p.wait()
        p.stdout.close()
        self.assertTrue(tmp.exists())                       # the crash left a temporary file behind
        self.assertEqual(self.s.path.read_bytes(), committed)  # committed memory is unchanged and still valid
        self.assertEqual(self.s.read()[1], 1)
        self.s.commit(doc(2), r, h, actor="b")              # the OS released the lock; no forced unlock needed
        self.assertEqual(self.s.read()[1], 2)


if __name__ == "__main__":
    unittest.main()
