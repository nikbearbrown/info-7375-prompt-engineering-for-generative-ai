"""The student's labels file: the filled label template, read as a spreadsheet saves it (Phase 2
plan, Tasks 9 and 10).

  labels/labels.tsv   the columns of labels/labels-template.tsv, one row per label ID

read() takes the file as tab-separated values the way Python's csv module reads them: a byte-order
mark is dropped, CRLF line ends are fine, and a cell in double quotes may hold tabs, line breaks
and doubled quotes. A blank line is skipped and a short row is padded with empty cells. A file
that cannot be read safely is refused with LabelFileError rather than guessed at: no label_id
column, a row with more cells than the header, a row with cells but no label ID, or a label ID
given twice. Cells are returned as written; normal() is how a cell is compared with a value.

checked_rows() checks the rows against labels/schema.json and the student's conventions
(labels/conventions.json, their answer 3): every column the schema names must be there and every
value one it names, read as normal() reads it. alex_meets is read only where the label's strength
is required, either_or or preferred; where it is not_stated, the cell must be what the student's
convention says, once that is answered (until then it is not checked). A cell that fails is
refused with LabelFileError, naming the label ID and the column.

Claude Code's call where the plan is silent: the run (Task 9) and the scorer (Task 10) share this
reader and this check, so a label is read the same way by both. The scorer checks every row; a run
checks the rows of its split before it reads any posting (review fix 2, 2026-12-13), so the labels
of a run are complete before its output is seen, and the scorer does not pass a run scored with any
labels file but the one it recorded (score.score)."""

import csv
import json
import re
from pathlib import Path

from fineprint.labelpage import columns

ID_COLUMN = "label_id"
CONVENTIONS_SCHEMA = "fineprint-label-conventions/1"
STATED = ("required", "either_or", "preferred")      # the strengths whose alex_meets cell is read
_APOSTROPHES = str.maketrans({"’": "'", "‘": "'", "ʼ": "'"})
_LABEL_NUMBER = re.compile(r"L([0-9]+)")
_MORE_SHOWN = 10


class LabelFileError(ValueError):
    """The labels file cannot be read as one row per label ID."""


def label_order(label_id):
    """Sort key: L2 before L10, then anything that is not L<number> by its text."""
    match = _LABEL_NUMBER.fullmatch(str(label_id))
    return (0, int(match.group(1)), "") if match else (1, 0, str(label_id))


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


# The check -------------------------------------------------------------------------------------

def conventions_of(document):
    """The student's label conventions, with answered true only when both values are given."""
    document = document if isinstance(document, dict) else {}
    plain, sponsorship = document.get("not_stated_alex_meets"), document.get("sponsorship_silent_alex_meets")
    return {"answered": isinstance(plain, str) and isinstance(sponsorship, str),
            "not_stated_alex_meets": plain, "sponsorship_silent_alex_meets": sponsorship,
            "student_words": document.get("student_words")}


def load_conventions(path):
    """labels/conventions.json, checked; raises ValueError."""
    try:
        document = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise ValueError(f"{Path(path).name}: the label conventions could not be read ({error})") from None
    if not isinstance(document, dict) or document.get("schema") != CONVENTIONS_SCHEMA:
        raise ValueError(f"{Path(path).name}: not a label-conventions file ({CONVENTIONS_SCHEMA})")
    for key in ("not_stated_alex_meets", "sponsorship_silent_alex_meets"):
        if document.get(key) is not None and not isinstance(document[key], str):
            raise ValueError(f"{Path(path).name}: {key} is text or null")
    return conventions_of(document)


def column_values(schema):
    """{column: allowed values (normalized), or None for free text}."""
    allowed = {schema["id_column"]: None}
    for column in schema["posting_columns"]:
        allowed[column["name"]] = None if column["values"] is None else [normal(v) for v in column["values"]]
    for category in schema["categories"]:
        for column in schema["category_columns"]:
            values = column["values"]
            allowed[f"{category['name']}_{column['suffix']}"] = None if values is None else [normal(v) for v in values]
    return allowed


class _Problem(Exception):
    pass


def _value(label_id, column, cell, allowed, why=None):
    if allowed is None:
        return cell
    value = normal(cell)
    if value not in allowed:
        said = "is empty" if value == "" else f"{cell!r} is not one of {', '.join(allowed)}"
        if value == "":
            said += f"; write one of {', '.join(allowed)}"
        raise _Problem(f"{label_id} {column}: {said}" + (f" ({why})" if why else ""), f"{label_id} {column}")
    return value


def _row(label_id, cells, schema, allowed, rules, problems):
    """One row as compared; each cell that fails goes into `problems` as (words, "<label ID> <column>")."""
    row = {"label_id": label_id}

    def checked(column, cell, why=None):
        try:
            return _value(label_id, column, cell, allowed.get(column), why)
        except _Problem as problem:
            problems.append(problem.args)
            return None

    for column in schema["posting_columns"]:
        row[column["name"]] = checked(column["name"], cells.get(column["name"], ""))
    for category in (c["name"] for c in schema["categories"]):
        strength_column, meets_column = f"{category}_strength", f"{category}_alex_meets"
        cell = cells.get(meets_column, "")
        strength, meets = checked(strength_column, cells.get(strength_column, "")), normal(cell)
        if strength in STATED:
            meets = checked(meets_column, cell, why=f"the strength is {strength}")
        elif strength is not None and rules["answered"]:
            key = "sponsorship_silent_alex_meets" if category == "sponsorship" else "not_stated_alex_meets"
            expected = normal(rules[key])
            if meets != expected:
                wanted = "a blank cell" if expected == "" else f"{expected!r}"
                problems.append((f"{label_id} {meets_column}: {cell!r} where the strength is not_stated; the "
                                 f"student's convention (labels/conventions.json) is {wanted}",
                                 f"{label_id} {meets_column}"))
        row[strength_column], row[meets_column] = strength, meets
    return row


def checked_rows(path, schema, conventions, *, label_ids=None):
    """{label_id: row} from the labels file, checked against `schema` (labels/schema.json) and the
    student's `conventions` (load_conventions; a document of that shape is read the same way).
    label_ids: the rows to check, each of which must be there (a run's split); None: every row (the
    scorer). Rows hold the values as compared: normalized (normal), except free-text cells such as
    reason, kept as written. Raises LabelFileError naming the first cell that fails, with the label
    ID and column, and the others after it."""
    table = read(path)
    names = columns(schema)
    missing = [name for name in names if name not in table["columns"]]
    if missing:
        raise LabelFileError(f"the labels file has no {', '.join(missing)} column")
    if label_ids is None:
        wanted = sorted(table["rows"], key=label_order)
    else:
        wanted = sorted(set(label_ids), key=label_order)
        absent = [label_id for label_id in wanted if label_id not in table["rows"]]
        if absent:
            raise LabelFileError(f"no row for {', '.join(absent)}")
    allowed, rules, problems = column_values(schema), conventions_of(conventions), []
    rows = {label_id: _row(label_id, table["rows"][label_id], schema, allowed, rules, problems) for label_id in wanted}
    if problems:
        words = problems[0][0]
        others = [where for _words, where in problems[1:]]
        if others:
            shown = ", ".join(others[:_MORE_SHOWN]) + (f" and {len(others) - _MORE_SHOWN} more"
                                                      if len(others) > _MORE_SHOWN else "")
            words += f" (also to fix: {shown})"
        raise LabelFileError(words)
    return rows
