"""js4.store: versioned JSON store. Offline; each test uses a temp root."""

import json
import tempfile
import unittest
from pathlib import Path

from agent.policy import PolicyRefusal
from js4.store import (CorruptState, MissingWithHistory, StaleWrite, Store,
                       sha256_bytes)

SEEN = "out/state/seen.json"


class StoreCase(unittest.TestCase):

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        (self.root / "out" / "state").mkdir(parents=True)
        self.store = Store(SEEN, root=self.root)

    def tearDown(self):
        self._tmp.cleanup()

    def file(self, rel=SEEN):
        return self.root / rel


class ReadTests(StoreCase):

    def test_missing_file_with_empty_history_is_version_0(self):
        self.assertEqual(self.store.read(), (None, 0, None))

    def test_missing_file_with_history_is_an_error(self):
        hist = self.root / "out" / "state" / "history"
        hist.mkdir()
        (hist / "seen.v1.json").write_text('{"version": 1, "data": {}}')
        with self.assertRaises(MissingWithHistory):
            self.store.read()

    def test_other_stores_history_does_not_count(self):
        hist = self.root / "out" / "state" / "history"
        hist.mkdir()
        (hist / "notes.v1.json").write_text('{"version": 1, "data": {}}')
        self.assertEqual(self.store.read()[1], 0)

    def test_unparseable_file_is_corrupt_not_missing(self):
        self.file().write_text("{not json")
        with self.assertRaises(CorruptState):
            self.store.read()

    def test_empty_file_is_corrupt(self):
        self.file().write_text("")
        with self.assertRaises(CorruptState):
            self.store.read()

    def test_bad_versions_are_corrupt(self):
        for bad in ('{"version": "1", "data": {}}',
                    '{"version": true, "data": {}}',
                    '{"version": 0, "data": {}}',
                    '{"version": 1.0, "data": {}}',
                    '{"data": {}}',
                    '[1, 2]'):
            self.file().write_text(bad)
            with self.subTest(bad=bad), self.assertRaises(CorruptState):
                self.store.read()

    def test_read_returns_sha256_of_exact_bytes(self):
        raw = b'{"version": 3, "data": {"a": 1}}'
        self.file().write_bytes(raw)
        data, version, sha = self.store.read()
        self.assertEqual((data, version, sha), ({"a": 1}, 3, sha256_bytes(raw)))

    def test_store_outside_read_area_is_refused(self):
        with self.assertRaises(PolicyRefusal):
            Store("elsewhere/seen.json", root=self.root).read()


class WriteTests(StoreCase):

    def test_first_write_creates_version_1_without_archive(self):
        version, sha = self.store.write({"x": 1}, 0, None)
        self.assertEqual(version, 1)
        self.assertEqual(self.store.read(), ({"x": 1}, 1, sha))
        self.assertEqual(self.store.history(), [])

    def test_write_archives_previous_version_unchanged(self):
        self.store.write({"x": 1}, 0, None)
        before = self.file().read_bytes()
        _, v, sha = self.store.read()
        self.store.write({"x": 2}, v, sha)
        archived = self.file("out/state/history/seen.v1.json").read_bytes()
        self.assertEqual(archived, before)
        self.assertEqual(self.store.read()[:2], ({"x": 2}, 2))
        self.assertEqual([v for v, _ in self.store.history()], [1])

    def test_stale_version_is_rejected_and_file_unchanged(self):
        self.store.write({"x": 1}, 0, None)
        _, v, sha = self.store.read()
        self.store.write({"x": "other"}, v, sha)           # someone else
        before = self.file().read_bytes()
        with self.assertRaises(StaleWrite) as ctx:
            self.store.write({"x": "mine"}, v, sha)
        self.assertEqual((ctx.exception.expected_version,
                          ctx.exception.found_version), (1, 2))
        self.assertEqual(self.file().read_bytes(), before)

    def test_same_version_different_sha_is_rejected(self):
        self.store.write({"x": 1}, 0, None)
        _, v, sha = self.store.read()
        # Hand-edited file that kept its version number.
        self.file().write_text('{"version": 1, "data": {"x": 99}}')
        with self.assertRaises(StaleWrite) as ctx:
            self.store.write({"x": 2}, v, sha)
        self.assertEqual(ctx.exception.found_version, 1)
        self.assertNotEqual(ctx.exception.found_sha256, sha)

    def test_expecting_version_0_when_file_exists_is_stale(self):
        self.store.write({"x": 1}, 0, None)
        with self.assertRaises(StaleWrite):
            self.store.write({"x": 2}, 0, None)

    def test_write_over_corrupt_file_raises_corrupt(self):
        self.file().write_text("garbage")
        with self.assertRaises(CorruptState):
            self.store.write({"x": 1}, 0, None)

    def test_conflicting_existing_archive_is_refused(self):
        self.store.write({"x": 1}, 0, None)
        _, v, sha = self.store.read()
        hist = self.root / "out" / "state" / "history"
        hist.mkdir()
        (hist / "seen.v1.json").write_text('{"version": 1, "data": "x"}')
        with self.assertRaises(CorruptState):
            self.store.write({"x": 2}, v, sha)
        self.assertEqual(self.store.read()[0], {"x": 1})

    def test_no_temp_files_left_behind(self):
        self.store.write({"x": 1}, 0, None)
        _, v, sha = self.store.read()
        self.store.write({"x": 2}, v, sha)
        leftovers = [p.name for p in (self.root / "out" / "state").iterdir()
                     if p.name.endswith(".tmp")]
        self.assertEqual(leftovers, [])

    def test_store_outside_out_state_is_refused(self):
        # PLAN.md v2 puts notes at out/notes/notes.json; the policy only
        # allows replacing files under out/state/.
        (self.root / "out" / "notes").mkdir()
        store = Store("out/notes/notes.json", root=self.root)
        with self.assertRaises(PolicyRefusal):
            store.write({"x": 1}, 0, None)

    def test_read_archived_returns_old_data(self):
        self.store.write({"x": 1}, 0, None)
        _, v, sha = self.store.read()
        self.store.write({"x": 2}, v, sha)
        self.assertEqual(self.store.read_archived(1)[0], {"x": 1})

    def test_file_is_valid_json_with_version_and_data(self):
        self.store.write({"x": 1}, 0, None)
        doc = json.loads(self.file().read_text())
        self.assertEqual(doc, {"version": 1, "data": {"x": 1}})


if __name__ == "__main__":
    unittest.main()
