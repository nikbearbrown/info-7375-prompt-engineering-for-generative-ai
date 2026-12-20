# Written by Claude Code (Opus 5.5) on 2026-12-17 from packet/PLAN.md sections 7.3, 7.5 and 10.5,
# packet/ACTION-SURFACE.md sections 1 and 4, evaluation/SPLIT-FREEZE.md and packet/DATA-BOUNDARY.md, before
# tools/split_labels.py exists. Synthetic files only: no test opens the real LABELS.csv.
"""Split the frozen labels into separate dev and held-out label files (PLAN.md 10.5) without changing them.

Interface these tests expect from tools/split_labels.py (loaded by path; the folder is not a package):

    split_labels.DEV_COUNT = 20, split_labels.HELDOUT_COUNT = 40
    split_labels.OUTPUT_COLUMNS = ("company", "posting_title", "label", "legal_entity")
    split_labels.SplitRefused     raised on any problem; nothing is written
    split_labels.split(labels_path, labels_sha256, dev_path, heldout_path, manifest_path, out_dir, columns=None)
        -> {"dev": {"rows": 20, "sha256": ...}, "heldout": {"rows": 40, "sha256": ...}}
        1. labels_path must have the given SHA-256 (the frozen labels are only read).
        2. dev_path and heldout_path must match dev_sha256 and heldout_sha256 in the manifest (agent/manifest.py).
        3. columns maps each OUTPUT_COLUMNS name to the header used in the labels file (default: the same name);
           other label columns (for example notes) are never copied.
        4. Pairs are (company, posting_title) from the labels and (company, title) from the selection files
           (columns group, company, title, url). Refused unless dev has exactly 20 and held-out exactly 40
           distinct pairs, the two do not overlap, and the label pairs equal their union exactly (no duplicate,
           missing or extra label rows).
        5. out_dir must be outside the Git repository; labels_dev.csv and labels_heldout.csv are created there
           (never overwritten), rows in the order of dev.csv and heldout.csv, values copied unchanged.
    split_labels.main(argv) -> exit code; prints counts and SHA-256 values only, never a row or a value.
        --labels PATH --labels-sha256 SHA --dev PATH --heldout PATH --manifest PATH --out DIR
        [--column NAME=HEADER ...]

Every company, title and label here is SEEDED. Standard library only; no network.
"""

import contextlib
import csv
import hashlib
import importlib.util
import io
import json
import pathlib
import tempfile
import unittest

from _support import PROJECT_ROOT

TOOL = PROJECT_ROOT / "tools" / "split_labels.py"
try:
    _spec = importlib.util.spec_from_file_location("split_labels", TOOL)
    split_labels = importlib.util.module_from_spec(_spec)
    _spec.loader.exec_module(split_labels)
    IMPORT_ERROR = None
except (FileNotFoundError, ImportError) as error:
    split_labels, IMPORT_ERROR = None, error

PRIVATE_NOTE = "SEEDED-PRIVATE-NOTE-never-copied"
HEADERS = {"company": "Employer", "posting_title": "Posting title", "label": "Label", "legal_entity": "Legal entity"}


def sha(path):
    return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()


def write_csv(path, header, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)
    return path


class SplitCase(unittest.TestCase):
    def setUp(self):
        if split_labels is None:
            self.fail(f"tools/split_labels.py is not loadable: {IMPORT_ERROR}")
        self._tmp = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self._tmp.name).resolve()
        self.pairs = [(f"Seeded Company {n:02d}", f"Seeded Title {n:02d}") for n in range(1, 61)]
        self.dev_pairs, self.heldout_pairs = self.pairs[:20], self.pairs[20:]
        self.dev = write_csv(self.root / "dev.csv", ["group", "company", "title", "url"],
                             [["SEEDED", c, t, "https://example.invalid/"] for c, t in self.dev_pairs])
        self.heldout = write_csv(self.root / "heldout.csv", ["group", "company", "title", "url"],
                                 [["SEEDED", c, t, "https://example.invalid/"] for c, t in self.heldout_pairs])
        labels = ["Match", "No match", "Ambiguous"]
        # labels file in a different row order, with custom headers and an extra private column
        self.label_rows = [[c, t, labels[n % 3], f"{c} LLC" if n % 3 != 2 else "Unresolved", PRIVATE_NOTE]
                           for n, (c, t) in enumerate(reversed(self.pairs))]
        self.labels = self.write_labels(self.label_rows)
        self.manifest = self.write_manifest()
        self.out = self.root / "out"

    def tearDown(self):
        self._tmp.cleanup()

    def write_labels(self, rows, name="LABELS-SEEDED.csv"):
        return write_csv(self.root / name, [HEADERS[c] for c in split_labels.OUTPUT_COLUMNS] + ["Notes"], rows)

    def write_manifest(self, dev=None, heldout=None):
        path = self.root / "manifest.json"
        path.write_text(json.dumps({"slim_sha256": "7c4e3bb4" + "0" * 56, "dev_sha256": dev or sha(self.dev),
                                    "heldout_sha256": heldout or sha(self.heldout)}) + "\n", encoding="utf-8")
        return path

    def run_split(self, labels=None, dev=None, heldout=None, out=None, labels_sha256=None):
        labels = labels or self.labels
        return split_labels.split(labels, labels_sha256 or sha(labels), dev or self.dev, heldout or self.heldout,
                                  self.manifest, out or self.out, columns=HEADERS)

    def assertRefused(self, **kwargs):
        with self.assertRaises(split_labels.SplitRefused):
            self.run_split(**kwargs)
        self.assertFalse((kwargs.get("out") or self.out).exists() and any((kwargs.get("out") or self.out).iterdir()))

    def read(self, name):
        with open(self.out / name, newline="", encoding="utf-8") as f:
            return list(csv.reader(f))


class SplitTests(SplitCase):
    def test_constants(self):
        self.assertEqual((split_labels.DEV_COUNT, split_labels.HELDOUT_COUNT), (20, 40))
        self.assertEqual(split_labels.OUTPUT_COLUMNS, ("company", "posting_title", "label", "legal_entity"))

    def test_writes_two_files_with_selection_order_and_unchanged_values(self):
        labels_before = self.labels.read_bytes()
        result = self.run_split()
        self.assertEqual(sorted(p.name for p in self.out.iterdir()), ["labels_dev.csv", "labels_heldout.csv"])
        by_pair = {(r[0], r[1]): r[:4] for r in self.label_rows}
        for name, pairs, key in (("labels_dev.csv", self.dev_pairs, "dev"),
                                 ("labels_heldout.csv", self.heldout_pairs, "heldout")):
            with self.subTest(file=name):
                rows = self.read(name)
                self.assertEqual(rows[0], list(split_labels.OUTPUT_COLUMNS))
                self.assertEqual(rows[1:], [by_pair[p] for p in pairs])
                self.assertEqual(result[key], {"rows": len(pairs), "sha256": sha(self.out / name)})
        self.assertEqual(self.labels.read_bytes(), labels_before)  # the frozen labels are only read

    def test_other_label_columns_are_never_copied(self):
        self.run_split()
        for name in ("labels_dev.csv", "labels_heldout.csv"):
            self.assertNotIn(PRIVATE_NOTE, (self.out / name).read_text(encoding="utf-8"))

    def test_labels_hash_mismatch_refused(self):
        self.assertRefused(labels_sha256="0" * 64)

    def test_selection_files_must_match_manifest(self):
        """Section 8.10 and SPLIT-FREEZE.md: the frozen selection files only."""
        changed = write_csv(self.root / "dev-changed.csv", ["group", "company", "title", "url"],
                            [["SEEDED", c, t, "https://example.invalid/changed"] for c, t in self.dev_pairs])
        self.assertRefused(dev=changed)

    def test_counts_must_be_exactly_20_and_40(self):
        moved = self.dev_pairs[:19]
        dev = write_csv(self.root / "dev-19.csv", ["group", "company", "title", "url"],
                        [["SEEDED", c, t, "u"] for c, t in moved])
        heldout = write_csv(self.root / "heldout-41.csv", ["group", "company", "title", "url"],
                            [["SEEDED", c, t, "u"] for c, t in self.heldout_pairs + self.dev_pairs[19:]])
        self.manifest = self.write_manifest(sha(dev), sha(heldout))
        self.assertRefused(dev=dev, heldout=heldout)

    def test_overlap_refused(self):
        heldout = write_csv(self.root / "heldout-overlap.csv", ["group", "company", "title", "url"],
                            [["SEEDED", c, t, "u"] for c, t in self.heldout_pairs[:39] + self.dev_pairs[:1]])
        self.manifest = self.write_manifest(heldout=sha(heldout))
        self.assertRefused(heldout=heldout)

    def test_label_pairs_must_equal_the_selection_exactly(self):
        for name, rows in {"missing": self.label_rows[1:],
                           "extra": self.label_rows + [["Seeded Extra", "Seeded Title", "Match", "X LLC", ""]],
                           "duplicate": self.label_rows + [self.label_rows[0]]}.items():
            with self.subTest(case=name):
                self.assertRefused(labels=self.write_labels(rows, f"labels-{name}.csv"))

    def test_missing_label_column_refused(self):
        bad = write_csv(self.root / "labels-no-entity.csv", ["Employer", "Posting title", "Label"],
                        [r[:3] for r in self.label_rows])
        self.assertRefused(labels=bad)

    def test_output_inside_repository_refused(self):
        """DATA-BOUNDARY: label files stay outside the repository."""
        inside = PROJECT_ROOT / "never-created-label-output"
        with self.assertRaises(split_labels.SplitRefused):
            self.run_split(out=inside)
        self.assertFalse(inside.exists())

    def test_existing_output_never_overwritten(self):
        self.run_split()
        before = (self.out / "labels_dev.csv").read_bytes()
        with self.assertRaises(split_labels.SplitRefused):
            self.run_split()
        self.assertEqual((self.out / "labels_dev.csv").read_bytes(), before)


class MainTests(SplitCase):
    def test_prints_counts_and_hashes_only(self):
        out = io.StringIO()
        argv = ["--labels", str(self.labels), "--labels-sha256", sha(self.labels), "--dev", str(self.dev),
                "--heldout", str(self.heldout), "--manifest", str(self.manifest), "--out", str(self.out)]
        argv += [arg for column, header in HEADERS.items() for arg in ("--column", f"{column}={header}")]
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            code = split_labels.main(argv)
        text = out.getvalue()
        self.assertEqual(code, 0, text)
        self.assertIn("20", text)
        self.assertIn("40", text)
        self.assertIn(sha(self.out / "labels_dev.csv"), text)
        self.assertIn(sha(self.out / "labels_heldout.csv"), text)
        for company, title in self.pairs:
            self.assertNotIn(company, text)
            self.assertNotIn(title, text)
        for word in ("Match", "No match", "Ambiguous", "Unresolved", "LLC", PRIVATE_NOTE):
            self.assertNotIn(word, text)

    def test_refusal_prints_no_rows(self):
        out = io.StringIO()
        argv = ["--labels", str(self.labels), "--labels-sha256", "0" * 64, "--dev", str(self.dev),
                "--heldout", str(self.heldout), "--manifest", str(self.manifest), "--out", str(self.out)]
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            code = split_labels.main(argv)
        self.assertNotEqual(code, 0)
        for company, _ in self.pairs:
            self.assertNotIn(company, out.getvalue())
