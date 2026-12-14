"""The student's labels file: the filled label template, read as a spreadsheet saves it (Phase 2
plan, Tasks 9 and 10).

  labels/labels.tsv   the columns of labels/labels-template.tsv, one row per label ID

read() takes the file as tab-separated values the way Python's csv module reads them: a byte-order
mark is dropped, CRLF line ends are fine, and a cell in double quotes may hold tabs, line breaks
and doubled quotes. A blank line is skipped and a short row is padded with empty cells. A file
that cannot be read safely is refused with LabelFileError rather than guessed at: no label_id
column, a row with more cells than the header, a row with cells but no label ID, or a label ID
given twice. Cells are returned as written; normal() is how a cell is compared with a value.

Claude Code's call where the plan is silent: the run (Task 9) and the scorer (Task 10) share this
reader, so a label is read the same way by both."""

import csv
from pathlib import Path

ID_COLUMN = "label_id"
_APOSTROPHES = str.maketrans({"’": "'", "‘": "'", "ʼ": "'"})


class LabelFileError(ValueError):
    """The labels file cannot be read as one row per label ID."""


def normal(text):
    """A cell as it is compared: curly apostrophes made straight, runs of whitespace one space,
    the ends trimmed, lowercase. "Can’t  Tell " is "can't tell"."""
    return " ".join(str(text or "").translate(_APOSTROPHES).split()).lower()


def read(path):
    """{"columns": [...], "rows": {label_id: {column: cell}}} from a labels file."""
    path = Path(path)
    name = path.name
    try:
        with open(path, encoding="utf-8-sig", newline="") as handle:
            lines = list(csv.reader(handle, delimiter="\t"))
    except UnicodeDecodeError as error:
        raise LabelFileError(f"{name} is not UTF-8 text ({error})") from None
    except csv.Error as error:
        raise LabelFileError(f"{name} could not be read as tab-separated values ({error})") from None
    rows = [(number, cells) for number, cells in enumerate(lines, start=1) if any(c.strip() for c in cells)]
    if not rows:
        raise LabelFileError(f"{name} is empty")
    columns = [cell.strip() for cell in rows[0][1]]
    if ID_COLUMN not in columns:
        raise LabelFileError(f"{name} has no {ID_COLUMN} column in its first row")
    twice = sorted({c for c in columns if c and columns.count(c) > 1})
    if twice:
        raise LabelFileError(f"{name} names the column {', '.join(twice)} twice")
    found, where = {}, {}
    for number, cells in rows[1:]:
        if len(cells) > len(columns):
            raise LabelFileError(f"{name}, row {number}: {len(cells)} cells, more cells than the header's "
                                 f"{len(columns)} (a tab inside a cell?)")
        cells = cells + [""] * (len(columns) - len(cells))
        row = dict(zip(columns, cells))
        label_id = row[ID_COLUMN].strip()
        if not label_id:
            raise LabelFileError(f"{name}, row {number}: cells but no label_id")
        if label_id in found:
            raise LabelFileError(f"{name}: {label_id} twice (rows {where[label_id]} and {number})")
        row[ID_COLUMN] = label_id
        found[label_id], where[label_id] = row, number
    return {"columns": columns, "rows": found}
