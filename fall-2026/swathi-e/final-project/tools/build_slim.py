"""Build the slim FY2026 LCA file from the four DOL quarterly Excel files.

Rules, applied in this order:

1. Read the 16 keep-list column names and the four DOL files' SHA-256
   values from packet/DATA-BOUNDARY.md as committed at HEAD
   (`git show HEAD:...`). Nothing is hard-coded here; the script stops if
   it cannot find exactly 16 names and exactly 4 hashes.
2. Verify each file in ~/INFO7375/data/final-project/dol/ against its
   SHA-256. Stop before reading any rows if a file is missing or differs.
3. Read each file with openpyxl in read_only mode. Stop if a keep-list
   column is missing from a file's header row. Skip rows whose cells are
   all empty.
4. Write ONLY the 16 keep-list columns plus SOURCE_QUARTER (Q1 to Q4) to
   ~/INFO7375/data/final-project/slim/lca_fy2026_slim.csv (outside the
   repository). The file is written under a temporary name and renamed
   only if every check passes.
5. Print the row count (it must be 553,859), the output SHA-256, and
   confirm that no dropped column name appears in the output header.

Standard library plus openpyxl only; no network access.
"""

import csv
import datetime
import hashlib
import re
import subprocess
import sys
from pathlib import Path

from openpyxl import load_workbook

PACKET = Path(__file__).resolve().parents[1] / "packet"
DOL_DIR = Path.home() / "INFO7375" / "data" / "final-project" / "dol"
OUT_DIR = Path.home() / "INFO7375" / "data" / "final-project" / "slim"
OUT_FILE = OUT_DIR / "lca_fy2026_slim.csv"

EXPECTED_ROWS = 553_859
KEEP_LINE = re.compile(r"^The 16 keep-list columns are: (.+)\.$")
HASH_ROW = re.compile(
    r"^\| (LCA_Disclosure_Data_FY2026_(Q[1-4])\.xlsx) \| [\d,]+ \| `([0-9a-f]{64})` \|"
)


def read_boundary():
    """Return (keep columns, [(file name, quarter, sha256), ...]) from HEAD."""
    text = subprocess.run(
        ["git", "-C", str(PACKET), "show", "HEAD:./DATA-BOUNDARY.md"],
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    keep, files = None, []
    for line in text.splitlines():
        if match := KEEP_LINE.match(line):
            keep = [name.strip() for name in match.group(1).split(",")]
        elif match := HASH_ROW.match(line):
            files.append(match.groups())
    if keep is None or len(keep) != 16 or len(set(keep)) != 16:
        raise SystemExit(f"DATA-BOUNDARY.md: expected 16 distinct keep-list names, got {keep}")
    if sorted(quarter for _, quarter, _ in files) != ["Q1", "Q2", "Q3", "Q4"]:
        raise SystemExit(f"DATA-BOUNDARY.md: expected one hash per quarter, got {files}")
    return keep, sorted(files, key=lambda item: item[1])


def sha256_of(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def verify_files(files):
    for name, _, expected in files:
        path = DOL_DIR / name
        if not path.is_file():
            raise SystemExit(f"missing {path}")
        actual = sha256_of(path)
        if actual != expected:
            raise SystemExit(f"STOP: {name} sha256 {actual} != {expected}")
        print(f"verified {name} {actual}")


def cell_text(value):
    """Return a cell as CSV text; midnight datetimes become plain dates."""
    if value is None:
        return ""
    if isinstance(value, datetime.datetime):
        if value.time() == datetime.time(0, 0):
            return value.date().isoformat()
        return value.isoformat()
    if isinstance(value, datetime.date):
        return value.isoformat()
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value)


def copy_quarter(path, quarter, keep, writer):
    """Write one quarter's keep-list rows; return (rows, source header)."""
    workbook = load_workbook(path, read_only=True, data_only=True)
    try:
        rows = workbook.worksheets[0].iter_rows(values_only=True)
        header = [cell_text(name).strip() for name in next(rows)]
        missing = [name for name in keep if name not in header]
        if missing:
            raise SystemExit(f"{path.name}: keep-list columns missing: {missing}")
        positions = [header.index(name) for name in keep]
        count = 0
        for row in rows:
            if all(value is None for value in row):
                continue
            writer.writerow([cell_text(row[i]) for i in positions] + [quarter])
            count += 1
    finally:
        workbook.close()
    return count, header


def main():
    keep, files = read_boundary()
    print(f"keep-list ({len(keep)}): {', '.join(keep)}")
    verify_files(files)

    out_header = keep + ["SOURCE_QUARTER"]
    dropped = set()
    total = 0
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    partial = OUT_FILE.with_suffix(".csv.partial")
    with open(partial, "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(out_header)
        for name, quarter, _ in files:
            count, header = copy_quarter(DOL_DIR / name, quarter, keep, writer)
            dropped.update(set(header) - set(keep))
            print(f"{quarter}: {count:,} rows")
            total += count

    leaked = [name for name in out_header if name in dropped]
    if leaked:
        raise SystemExit(f"STOP: dropped columns in output header: {leaked}")
    if total != EXPECTED_ROWS:
        raise SystemExit(f"STOP: {total:,} rows, expected {EXPECTED_ROWS:,}; left {partial}")

    partial.replace(OUT_FILE)
    print(f"total rows: {total:,} (expected {EXPECTED_ROWS:,})")
    print(f"dropped columns: {len(dropped)}; none in output header")
    print(f"output {OUT_FILE}")
    print(f"output sha256 {sha256_of(OUT_FILE)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
