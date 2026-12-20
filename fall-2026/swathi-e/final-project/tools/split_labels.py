# Written by Claude Code (Opus 5.5) on 2026-12-17 from packet/PLAN.md sections 7.3, 7.5 and 10.5,
# packet/DATA-BOUNDARY.md section 8, evaluation/SPLIT-FREEZE.md and tests/test_split_labels.py (commit 7aff12fd).
"""Split the frozen labels into separate dev and held-out label files, without changing the original.

Usage (from the final-project folder; the output folder must be outside the repository):
    python3 tools/split_labels.py --labels LABELS.csv --labels-sha256 SHA256 \
        --dev dev.csv --heldout heldout.csv --manifest config/manifest.json --out OUTPUT_DIR \
        [--column company=HEADER --column posting_title=HEADER --column label=HEADER --column legal_entity=HEADER]

Writes OUTPUT_DIR/labels_dev.csv (20 rows) and OUTPUT_DIR/labels_heldout.csv (40 rows) with the columns
company, posting_title, label, legal_entity, in the row order of dev.csv and heldout.csv, values copied
unchanged; any other label column is left out. Refuses, writing nothing, unless the labels file has the frozen
SHA-256, the selection files match the manifest, the split is exactly 20/40 without overlap and the label pairs
equal the selected pairs exactly. Prints counts and SHA-256 values only, never a row or a value.
Standard library only.
"""

import argparse
import csv
import hashlib
import io
import pathlib
import sys

PROJECT_ROOT = pathlib.Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from agent import manifest  # noqa: E402  (after the path setup above)

DEV_COUNT = 20
HELDOUT_COUNT = 40
OUTPUT_COLUMNS = ("company", "posting_title", "label", "legal_entity")
OUTPUT_FILES = {"dev": "labels_dev.csv", "heldout": "labels_heldout.csv"}


class SplitRefused(Exception):
    """The split was refused; nothing was written. Messages never contain row values."""


def _repository_root(start=PROJECT_ROOT):
    for folder in (start, *start.parents):
        if (folder / ".git").exists():
            return folder
    return start


def _rows(data, what):
    try:
        reader = csv.DictReader(io.StringIO(data.decode("utf-8")))
        return reader.fieldnames or [], list(reader)
    except (UnicodeDecodeError, csv.Error):
        raise SplitRefused(f"{what} is not a readable UTF-8 CSV file") from None


def _selection_pairs(path, what):
    try:
        header, rows = _rows(pathlib.Path(path).read_bytes(), what)
    except OSError:
        raise SplitRefused(f"{what} is unreadable") from None
    if not {"company", "title"} <= set(header):
        raise SplitRefused(f"{what} lacks the company and title columns")
    return [(row["company"].strip(), row["title"].strip()) for row in rows]


def _labels(path, sha256, columns):
    try:
        data = pathlib.Path(path).read_bytes()
    except OSError:
        raise SplitRefused("labels file is unreadable") from None
    if hashlib.sha256(data).hexdigest() != sha256:
        raise SplitRefused("labels file SHA-256 does not match the frozen value")
    header, rows = _rows(data, "labels file")
    missing = [name for name in OUTPUT_COLUMNS if columns[name] not in header]
    if missing:
        raise SplitRefused(f"labels file lacks the columns for {missing}")
    by_pair = {}
    for row in rows:
        values = [row[columns[name]] if row[columns[name]] is not None else "" for name in OUTPUT_COLUMNS]
        key = (values[0].strip(), values[1].strip())
        if key in by_pair:
            raise SplitRefused("labels file has a duplicate company and posting_title pair")
        by_pair[key] = values
    return by_pair


def split(labels_path, labels_sha256, dev_path, heldout_path, manifest_path, out_dir, columns=None):
    """Write the two label files; returns {"dev": {"rows", "sha256"}, "heldout": {...}}."""
    columns = {name: name for name in OUTPUT_COLUMNS} | dict(columns or {})
    unknown = sorted(set(columns) - set(OUTPUT_COLUMNS))
    if unknown:
        raise SplitRefused(f"unknown output columns: {unknown}")
    out_dir = pathlib.Path(out_dir).resolve()
    repo = _repository_root().resolve()
    if out_dir == repo or repo in out_dir.parents:
        raise SplitRefused("the output folder must be outside the repository (DATA-BOUNDARY.md)")
    try:
        manifest.verify(manifest.load(manifest_path), {"dev": dev_path, "heldout": heldout_path})
    except manifest.ManifestError as error:
        raise SplitRefused(f"selection files do not match the manifest: {error}") from None
    dev, heldout = _selection_pairs(dev_path, "dev.csv"), _selection_pairs(heldout_path, "heldout.csv")
    if len(set(dev)) != len(dev) or len(set(heldout)) != len(heldout):
        raise SplitRefused("a selection file repeats a company and title pair")
    if (len(dev), len(heldout)) != (DEV_COUNT, HELDOUT_COUNT):
        raise SplitRefused(f"split must be exactly {DEV_COUNT}/{HELDOUT_COUNT}, found {len(dev)}/{len(heldout)}")
    if set(dev) & set(heldout):
        raise SplitRefused(f"{len(set(dev) & set(heldout))} pair(s) appear in both dev and held-out")
    labels = _labels(labels_path, labels_sha256, columns)
    if set(labels) != set(dev) | set(heldout):
        raise SplitRefused(f"label pairs do not equal the selected pairs: {len(set(dev) | set(heldout) - set(labels))} "
                           f"missing, {len(set(labels) - set(dev) - set(heldout))} extra")
    targets = {key: out_dir / name for key, name in OUTPUT_FILES.items()}
    if any(path.exists() for path in targets.values()):
        raise SplitRefused("output files already exist; they are never overwritten")
    out_dir.mkdir(parents=True, exist_ok=True)
    result = {}
    for key, pairs in (("dev", dev), ("heldout", heldout)):
        buffer = io.StringIO()
        writer = csv.writer(buffer, lineterminator="\n")
        writer.writerow(OUTPUT_COLUMNS)
        writer.writerows(labels[pair] for pair in pairs)
        data = buffer.getvalue().encode("utf-8")
        with open(targets[key], "xb") as handle:
            handle.write(data)
        result[key] = {"rows": len(pairs), "sha256": hashlib.sha256(data).hexdigest()}
    return result


def _column(text):
    name, sep, header = text.partition("=")
    if not sep or name not in OUTPUT_COLUMNS or not header:
        raise argparse.ArgumentTypeError(f"expected NAME=HEADER with NAME one of {OUTPUT_COLUMNS}")
    return name, header


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python3 tools/split_labels.py",
                                     description="Split frozen labels into dev and held-out label files.")
    for name in ("--labels", "--labels-sha256", "--dev", "--heldout", "--manifest", "--out"):
        parser.add_argument(name, required=True)
    parser.add_argument("--column", type=_column, action="append", default=[],
                        help="map an output column to the labels file header, NAME=HEADER")
    args = parser.parse_args(argv)
    try:
        result = split(args.labels, args.labels_sha256, args.dev, args.heldout, args.manifest, args.out,
                       dict(args.column))
    except SplitRefused as error:
        print(f"Refused: {error}", file=sys.stderr)
        return 1
    for key, name in OUTPUT_FILES.items():
        print(f"{name}: {result[key]['rows']} rows, SHA-256 {result[key]['sha256']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
