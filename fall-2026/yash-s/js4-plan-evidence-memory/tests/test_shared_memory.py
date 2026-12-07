"""The versioned write with ONE writer at a time (no race; the race is in test_ce1_race.py).
All memory here is CONSTRUCTED, in temporary folders."""
import json
import os
import unittest

import helpers
import shared_memory as SM


def add(tag):
    def build(doc):
        doc["postings"][tag] = {"facts": []}
        return doc
    return build


class VersionedWrite(unittest.TestCase):
    def test_an_accepted_write_raises_the_version_by_one_and_saves_a_snapshot(self):
        with helpers.temp_memory() as st:
            r = st.write(1, add("x"), who="w")
            self.assertTrue(r["accepted"])
            self.assertEqual(st.read()["version"], 2)
            self.assertEqual(st.snapshot_path(2).read_bytes(), st.current.read_bytes())
            last = SM.read_log(st.folder)[-1]
            self.assertEqual((last["event"], last["new_version"], last["sha256"]), ("accepted", 2, r["sha256"]))

    def test_a_stale_write_is_rejected_logged_and_changes_nothing(self):
        """'Reject a stale write, and show it': one writer offers version 1 after the file reached 2."""
        with helpers.temp_memory() as st:
            st.write(1, add("first"), who="w1")
            before = st.current.read_bytes()
            r = st.write(1, add("stale"), who="w2")
            self.assertFalse(r["accepted"])
            self.assertEqual((r["expected"], r["found"]), (1, 2))
            self.assertEqual(st.current.read_bytes(), before)
            self.assertFalse(st.snapshot_path(3).exists())
            self.assertEqual(SM.read_log(st.folder)[-1]["event"], "rejected")

    def test_one_rebuild_after_a_stale_write_keeps_both_changes(self):
        with helpers.temp_memory() as st:
            st.write(1, add("first"), who="w1")
            final, attempts = st.write_with_one_rebuild(1, add("second"), who="w2")
            self.assertEqual([a["accepted"] for a in attempts], [False, True])
            self.assertEqual(st.read()["version"], 3)
            self.assertEqual(set(st.read()["postings"]), {"first", "second"})

    def test_the_lock_file_is_never_replaced(self):
        with helpers.temp_memory() as st:
            ino = os.stat(st.lock_path).st_ino
            cur = os.stat(st.current).st_ino
            st.write(1, add("a"), who="w")
            st.write(2, add("b"), who="w")
            self.assertEqual(os.stat(st.lock_path).st_ino, ino)
            self.assertNotEqual(os.stat(st.current).st_ino, cur)        # the data file IS replaced

    def test_snapshots_are_create_only(self):
        with helpers.temp_memory() as st:
            st.snapshot_path(2).write_bytes(b"someone else's version 2")
            with self.assertRaises(FileExistsError):
                st.write(1, add("a"), who="w")
            self.assertEqual(st.read()["version"], 1)

    def test_version_1_is_created_only_once(self):
        with helpers.temp_memory() as st:
            with self.assertRaises(SM.MemoryError_):
                st.create_version_1({"boards": {}, "postings": {}}, who="again")

    def test_check_refuses_a_missing_snapshot_or_a_malformed_file(self):
        with helpers.temp_memory() as st:
            st.write(1, add("a"), who="w")
            st.snapshot_path(2).unlink()
            with self.assertRaises(SM.MemoryError_):
                st.check()
        with helpers.temp_memory() as st:
            st.current.write_text(json.dumps({"version": "two", "postings": {}}))
            with self.assertRaises(SM.MemoryError_):
                st.check()


if __name__ == "__main__":
    unittest.main()
