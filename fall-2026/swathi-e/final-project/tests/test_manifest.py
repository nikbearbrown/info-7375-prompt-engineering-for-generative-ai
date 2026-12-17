# Written by Claude Code (Opus 5.5) on 2026-12-17 from packet/PLAN.md sections 4, 6 and 8.10, packet/ACTION-SURFACE.md
# section 1 and evaluation/SPLIT-FREEZE.md, before agent/manifest.py and config/manifest.json exist.
"""Dataset and split manifest: committed SHA-256 values, checked before any real run (PLAN.md 8.10).

Interface these tests expect from agent/manifest.py:

    manifest.DEFAULT_PATH        <final-project>/config/manifest.json
    manifest.REQUIRED            ("slim_sha256", "dev_sha256", "heldout_sha256")
    manifest.ManifestError       raised on any problem; nothing is read beyond the file being checked
    manifest.load(path=DEFAULT_PATH) -> dict
        Refused when a REQUIRED key is missing, a value is not 64 lowercase hex characters, or any key mentions
        labels (section 8.10: "Reference labels will not be included"). Other keys (for example "note") are kept.
    manifest.sha256_file(path) -> hex digest (streamed, for the large slim file)
    manifest.verify(values, files) -> {name: sha256}
        files maps a name ("slim", "dev", "heldout") to a path; each file's SHA-256 must equal values[name +
        "_sha256"]. Only the given files are read (a dev run need not touch heldout.csv). ManifestError on a
        missing file, an unknown name or any mismatch.

config/manifest.json must hold the dev.csv and heldout.csv values recorded in evaluation/SPLIT-FREEZE.md and the
slim value beginning 7c4e3bb4. Tests read only synthetic files and committed documents; never the real data.
Standard library only; no network.
"""

import hashlib
import json
import pathlib
import re
import tempfile
import unittest

from _support import PROJECT_ROOT, load

manifest, IMPORT_ERROR = load("manifest")

SPLIT_FREEZE = PROJECT_ROOT / "evaluation" / "SPLIT-FREEZE.md"
COMMITTED = PROJECT_ROOT / "config" / "manifest.json"
HEX64 = re.compile(r"^[0-9a-f]{64}$")


def split_freeze_value(name):
    match = re.search(rf"`{re.escape(name)}` SHA-256: `([0-9a-f]{{64}})`", SPLIT_FREEZE.read_text(encoding="utf-8"))
    assert match, name
    return match.group(1)


class ManifestCase(unittest.TestCase):
    def setUp(self):
        if manifest is None:
            self.fail(f"agent.manifest is not importable: {IMPORT_ERROR}")
        self._tmp = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self._tmp.name)
        self.files = {}
        for name, text in (("slim", "CASE_NUMBER\nSYN-0001\n"), ("dev", "group,company,title,url\nSEEDED,A,B,C\n"),
                           ("heldout", "group,company,title,url\nSEEDED,D,E,F\n")):
            path = self.root / f"{name}.csv"
            path.write_text(text, encoding="utf-8")
            self.files[name] = path
        self.values = {f"{name}_sha256": manifest.sha256_file(path) for name, path in self.files.items()}

    def tearDown(self):
        self._tmp.cleanup()

    def write(self, data, name="manifest.json"):
        path = self.root / name
        path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        return path


class LoadTests(ManifestCase):
    def test_constants(self):
        self.assertEqual(manifest.REQUIRED, ("slim_sha256", "dev_sha256", "heldout_sha256"))
        self.assertEqual(pathlib.Path(manifest.DEFAULT_PATH).resolve(), COMMITTED.resolve())

    def test_valid_manifest_loads_with_extra_keys(self):
        loaded = manifest.load(self.write({**self.values, "note": "SEEDED"}))
        self.assertEqual({k: loaded[k] for k in manifest.REQUIRED}, self.values)
        self.assertEqual(loaded["note"], "SEEDED")

    def test_missing_or_malformed_values_refused(self):
        for name, data in {
            "missing heldout": {k: v for k, v in self.values.items() if k != "heldout_sha256"},
            "upper case": {**self.values, "dev_sha256": self.values["dev_sha256"].upper()},
            "short": {**self.values, "slim_sha256": "7c4e3bb4"},
            "not a string": {**self.values, "dev_sha256": 1},
            "not an object": [self.values],
        }.items():
            with self.subTest(case=name), self.assertRaises(manifest.ManifestError):
                manifest.load(self.write(data, f"{name}.json"))

    def test_label_keys_refused(self):
        """Section 8.10: reference labels are not included in the manifest."""
        for key in ("labels_sha256", "LABEL_FILE", "reference_labels"):
            with self.subTest(key=key), self.assertRaises(manifest.ManifestError):
                manifest.load(self.write({**self.values, key: "0" * 64}, f"{key}.json"))

    def test_unreadable_manifest_refused(self):
        bad = self.root / "bad.json"
        bad.write_text("{not json", encoding="utf-8")
        for path in (bad, self.root / "missing.json"):
            with self.subTest(path=path.name), self.assertRaises(manifest.ManifestError):
                manifest.load(path)


class VerifyTests(ManifestCase):
    def test_matching_files_pass(self):
        self.assertEqual(manifest.verify(self.values, self.files),
                         {name: self.values[f"{name}_sha256"] for name in self.files})

    def test_only_given_files_are_checked(self):
        """A dev run checks the slim file and dev.csv only."""
        (self.files["heldout"]).unlink()
        result = manifest.verify(self.values, {"slim": self.files["slim"], "dev": self.files["dev"]})
        self.assertEqual(sorted(result), ["dev", "slim"])

    def test_any_mismatch_refused(self):
        """PLAN.md section 4: required dataset hashes must match."""
        for name in ("slim", "dev", "heldout"):
            with self.subTest(file=name):
                changed = self.root / f"changed-{name}.csv"
                changed.write_text(self.files[name].read_text(encoding="utf-8") + "extra\n", encoding="utf-8")
                with self.assertRaises(manifest.ManifestError):
                    manifest.verify(self.values, {**self.files, name: changed})

    def test_missing_file_or_unknown_name_refused(self):
        with self.assertRaises(manifest.ManifestError):
            manifest.verify(self.values, {"dev": self.root / "absent.csv"})
        with self.assertRaises(manifest.ManifestError):
            manifest.verify(self.values, {"labels": self.files["dev"]})

    def test_streamed_hash_matches_hashlib(self):
        big = self.root / "big.csv"
        big.write_bytes(b"SYN," * 600_000)
        self.assertEqual(manifest.sha256_file(big), hashlib.sha256(big.read_bytes()).hexdigest())


class CommittedManifestTests(unittest.TestCase):
    def test_committed_values_match_split_freeze_and_slim_prefix(self):
        """config/manifest.json carries the frozen values (SPLIT-FREEZE.md; slim 7c4e3bb4...)."""
        if manifest is None:
            self.fail(f"agent.manifest is not importable: {IMPORT_ERROR}")
        self.assertTrue(COMMITTED.exists(), "config/manifest.json does not exist yet")
        values = manifest.load(COMMITTED)
        self.assertEqual(values["dev_sha256"], split_freeze_value("dev.csv"))
        self.assertEqual(values["heldout_sha256"], split_freeze_value("heldout.csv"))
        self.assertTrue(values["slim_sha256"].startswith("7c4e3bb4"))
        self.assertTrue(HEX64.match(values["slim_sha256"]))
        self.assertFalse([k for k in values if "label" in k.casefold()])
