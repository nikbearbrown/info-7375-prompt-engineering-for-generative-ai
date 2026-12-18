"""scripts/check_bundle.py: is the evidence bundle in place, byte for byte?

The public commit leaves out the raw posting text, the saved prompts with their replies and the
labelling page (the student's release decision, 2026-12-17; SOURCES.md, section 4). They travel
as the evidence bundle, and evidence/bundle/SHA256SUMS lists every file in it. These tests run
the check the way a reviewer would (python3 -I, a separate process) on a small folder built in a
temporary directory, and read the committed manifest itself. None of them needs the bundle.
Written by Claude Code on 2026-12-17, before the check existed."""

import fnmatch
import hashlib
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

FOLDER = Path(__file__).resolve().parent.parent
CHECKER = FOLDER / "scripts" / "check_bundle.py"
MANIFEST = FOLDER / "evidence" / "bundle" / "SHA256SUMS"
HINT = 'The evidence bundle is not in this folder. README.md, "Full replay needs the evidence bundle", says how to get it.'


def run_check(folder):
    done = subprocess.run([sys.executable, "-B", "-I", str(CHECKER), str(folder)],
                          capture_output=True, text=True, timeout=60)
    return done.returncode, done.stdout.splitlines(), done.stderr


class CheckBundleTest(unittest.TestCase):
    FILES = {"labels/LABEL-POSTINGS.html": b"<p>page</p>\n",
             "runs/r-1/raw/ashby-acme.body.gz": b"\x1f\x8b raw body",
             "runs/r-1/replies/L01-t1.json": b'{"user": "prompt"}\n'}

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name) / "final-project"
        (self.folder / "evidence" / "bundle").mkdir(parents=True)
        lines = [f"{hashlib.sha256(data).hexdigest()}  {path}\n" for path, data in sorted(self.FILES.items())]
        (self.folder / "evidence" / "bundle" / "SHA256SUMS").write_text("".join(lines), encoding="utf-8")

    def place(self, *paths):
        for path in paths or self.FILES:
            target = self.folder / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(self.FILES[path])

    def test_every_file_in_place_passes(self):
        self.place()
        code, out, _ = run_check(self.folder)
        self.assertEqual(code, 0)
        self.assertEqual(out, ["bundle: 3 of 3 files in place and matching"])

    def test_a_missing_file_fails_and_is_named(self):
        self.place("labels/LABEL-POSTINGS.html", "runs/r-1/replies/L01-t1.json")
        code, out, _ = run_check(self.folder)
        self.assertEqual(code, 1)
        self.assertEqual(out, ["MISSING  runs/r-1/raw/ashby-acme.body.gz",
                               "bundle: 2 of 3 files in place and matching"])

    def test_a_changed_file_fails_and_is_named(self):
        self.place()
        (self.folder / "labels" / "LABEL-POSTINGS.html").write_bytes(b"<p>edited</p>\n")
        code, out, _ = run_check(self.folder)
        self.assertEqual(code, 1)
        self.assertEqual(out, ["CHANGED  labels/LABEL-POSTINGS.html",
                               "bundle: 2 of 3 files in place and matching"])

    def test_no_bundle_at_all_says_where_to_get_it(self):
        code, out, _ = run_check(self.folder)
        self.assertEqual(code, 1)
        self.assertEqual(out, ["bundle: 0 of 3 files in place and matching", HINT])

    def test_a_manifest_line_outside_the_folder_is_refused_and_nothing_is_read(self):
        manifest = self.folder / "evidence" / "bundle" / "SHA256SUMS"
        manifest.write_text("0" * 64 + "  ../outside.txt\n", encoding="utf-8")
        (self.folder.parent / "outside.txt").write_bytes(b"not part of the bundle")
        code, out, err = run_check(self.folder)
        self.assertEqual(code, 2)
        self.assertEqual(out, [])
        self.assertIn("SHA256SUMS line 1 is not '<SHA-256>  <path inside this folder>'", err)

    def test_a_folder_with_no_manifest_is_a_usage_error(self):
        (self.folder / "evidence" / "bundle" / "SHA256SUMS").unlink()
        code, out, err = run_check(self.folder)
        self.assertEqual(code, 2)
        self.assertEqual(out, [])
        self.assertIn("SHA256SUMS", err)


class CommittedManifestTest(unittest.TestCase):
    """The manifest in this commit: what the public commit leaves out, file by file."""

    def setUp(self):
        self.lines = MANIFEST.read_text(encoding="utf-8").splitlines()
        self.paths = [line[66:] for line in self.lines]

    def test_every_line_is_in_the_sha256sum_format_with_sorted_unique_paths(self):
        for line in self.lines:
            self.assertRegex(line, r"^[0-9a-f]{64}  [^ ].*$")
        self.assertEqual(self.paths, sorted(set(self.paths)))

    def test_it_lists_the_raw_bodies_the_saved_replies_and_the_labelling_page(self):
        raw = [p for p in self.paths if re.fullmatch(r"runs/[^/]+/raw/[^/]+\.body\.gz", p)]
        replies = [p for p in self.paths if re.fullmatch(r"runs/[^/]+/replies/L\d\d-t\d+\.json", p)]
        self.assertEqual((len(raw), len(replies)), (19, 121))
        self.assertEqual(sorted(set(self.paths) - set(raw) - set(replies)), ["labels/LABEL-POSTINGS.html"])

    def test_the_gitignore_keeps_every_listed_file_out_of_the_commit(self):
        patterns = [line.strip() for line in (FOLDER / ".gitignore").read_text(encoding="utf-8").splitlines()]
        bundle = ["runs/*/raw/", "runs/*/replies/", "labels/LABEL-POSTINGS.html"]
        for pattern in bundle:
            self.assertIn(pattern, patterns)
        for path in self.paths:
            self.assertTrue(any(fnmatch.fnmatch(path, p + "*" if p.endswith("/") else p) for p in bundle), path)


if __name__ == "__main__":
    unittest.main()
