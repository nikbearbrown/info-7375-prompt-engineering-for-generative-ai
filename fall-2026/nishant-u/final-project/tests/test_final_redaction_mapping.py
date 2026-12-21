"""The baseline raw.json hash check after the 2026-12-17 redaction (REDACTION.md).

experiment/hand_labels.py and experiment/make_split.py keep the recorded baseline sha256 and accept one
other hash: the redacted file's, through an explicit old -> new mapping. These tests check that the
mapping matches REDACTION.md, that the committed file loads, and that any other content is still refused.
"""
import importlib.util
import json
import re
import shutil
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OLD = "3c10b536e3805bb5a4fca46800ac5caf4c521fa84c9beec30a8ab0beb995c2b7"
NEW = "e0a197ad69bdeeef1175723095eae03bf1fa7e112aa95bfa978e3bedb5deb7e9"


def load(name):
    spec = importlib.util.spec_from_file_location(f"final_{name}", ROOT / "experiment" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Mapping(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix="final-redaction-"))
        self.addCleanup(shutil.rmtree, self.dir, True)

    def test_both_scripts_keep_the_baseline_hash_and_map_it_to_the_redacted_one(self):
        for name in ("hand_labels", "make_split"):
            with self.subTest(script=name):
                m = load(name)
                self.assertEqual(m.RAW_SHA256, OLD)
                self.assertEqual(m.REDACTED_SHA256, {OLD: NEW})

    def test_the_mapping_is_the_row_recorded_in_redaction_md(self):
        text = (ROOT / "REDACTION.md").read_text(encoding="utf-8")
        row = next(l for l in text.splitlines() if l.startswith("| `runs/2026-10-29-1/raw.json`"))
        self.assertEqual(re.findall(r"`([0-9a-f]{64})`", row), [OLD, NEW])

    def test_the_committed_redacted_file_loads(self):
        jobs = load("hand_labels").postings()
        self.assertTrue(jobs)
        self.assertNotIn("@faire.com", json.dumps(jobs))

    def test_other_content_is_refused(self):
        m = load("hand_labels")
        changed = self.dir / "raw.json"
        changed.write_bytes(m.RAW.read_bytes().replace(b"[email removed]", b"[email REMOVED]"))
        m.RAW = changed
        with self.assertRaises(SystemExit) as caught:
            m.postings()
        self.assertIn("refused", str(caught.exception))

    def test_make_split_refuses_other_content_before_drawing(self):
        m = load("make_split")
        changed = self.dir / "raw.json"
        changed.write_bytes(b'{"jobs": []}')
        m.RAW, m.OUT = changed, self.dir / "out"
        m.OUT.mkdir()
        with self.assertRaises(SystemExit) as caught:
            m.main()
        self.assertIn("refused: raw.json", str(caught.exception))
        self.assertEqual(list(m.OUT.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
