"""The register's machine gate (JS5 Step 2, chapter 14): it checks the shape of REGISTER.md, never its truth.

Usage, from the repo root:

    python3 -I tools/check_register.py [REGISTER.md] [--files-from LIST]

What it checks, and only this (14:87: "it refuses only what it can refuse exactly"):

1. The brief's five sections are there, once each, and not empty: level-2 headings whose first word is Data,
   Owners, Never, People or Deferral.
2. Under Data, a table of the files in this repo and a table of the places outside it, with exactly these headers:
       | Files | What it is | Label | Where stored | Kept (days) | Deleted how | Verb |
       | Place | What it is | Label | Where stored | Kept (days) | Deleted how | Verb |
3. Every tracked file (git ls-files, or the list given with --files-from, one path per line) is matched by exactly
   one row of the files tables. A file in no row, or in two rows, is a problem. A pattern that matches no tracked
   file yet is only a note (a row may be written before its files exist).
4. Each Label is exactly public, synthetic or personal (the brief's three, lowercase). A personal row is not a
   problem: it is routed to review, as lesson 14 routes "personal" (14:148).
5. Kept (days) is a whole number of days, 0 included, or the word indefinite. true and false are not days (the first
   wrong version in 14:47), and 0 is a retention, not a missing value (the second).
6. The files or place, What it is, Where stored and Deleted how are filled: blank, "-", "TBD", "TODO", "?" and "n/a"
   count as missing. "unknown" is allowed, since 14:212 asks for unknowns to be marked.
7. Verb is one of chapter 14's four rungs (14:176): listed, confirmed, exercised, verified.

What it cannot check: whether a label is the true one, whether anyone accepted a role, whether a deletion happened,
or whether the register is ethical, consented to or compliant (14:51). Its "ready for review" is never an approval.

Exit 0: no problems (status ready-for-review, or review-required when a row is personal). Exit 1: problems.
Exit 2: the register cannot be read (no file, not UTF-8, no Data section or no files table with the exact header,
or no way to list the tracked files).

Patterns, as chosen for this checker: written in backticks, several in one cell separated by commas, relative to
the folder that holds the register. ** as a whole path part matches any number of folders, * matches within one
name (names that start with a dot included) and ? one character; [ ], { }, a leading or trailing / and a backslash
are refused.

It imports only the standard library and nothing from this repo.
"""

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SECTIONS = ("Data", "Owners", "Never", "People", "Deferral")
FILES_HEADER = ("Files", "What it is", "Label", "Where stored", "Kept (days)", "Deleted how", "Verb")
PLACES_HEADER = ("Place",) + FILES_HEADER[1:]
LABELS = ("public", "synthetic", "personal")
VERBS = ("listed", "confirmed", "exercised", "verified")
PLACEHOLDERS = ("", "-", "\u2013", "\u2014", "tbd", "todo", "?", "n/a")  # an en dash or a long dash alone
FILLED = ("What it is", "Where stored", "Deleted how")
SHOWN = 40  # problems printed before "and N more"


class Unreadable(Exception):
    """The register cannot be read at all (exit 2)."""


def header_text(header) -> str:
    return "| " + " | ".join(header) + " |"


def cells(line: str) -> list:
    """The cells of one table line, trimmed; a backslash keeps a | inside a cell."""
    inner = line.strip()
    if inner.startswith("|"):
        inner = inner[1:]
    if inner.endswith("|") and not inner.endswith("\\|"):
        inner = inner[:-1]
    return [part.replace("\\|", "|").strip() for part in re.split(r"(?<!\\)\|", inner)]


def sections(text: str) -> list:
    """Each level-2 heading outside fenced code, with its first word, its line and the lines under it. A line inside
    fenced code is kept as (number, line, True), so it counts as content but is never read as a heading or a table."""
    found, current, fence = [], None, None
    for number, line in enumerate(text.splitlines(), 1):
        marker = line.lstrip()[:3]
        opens_or_closes = marker in ("```", "~~~") and fence in (None, marker)
        inside = fence is not None or opens_or_closes
        if opens_or_closes:
            fence = None if fence else marker  # a fence closes only with the marker that opened it
        if not inside and line.startswith("## "):
            title = line[3:].strip()
            word = re.match(r"[A-Za-z]+", title)
            current = {"name": word.group(0) if word else title, "line": number, "body": []}
            found.append(current)
        elif current is not None:
            current["body"].append((number, line, inside))
    return found


def _table_line(entry) -> bool:
    number, line, fenced = entry
    return not fenced and line.lstrip().startswith("|")


def tables(body: list) -> list:
    """The files and places tables in a section: (kind, header, [(line number, cells), ...]) for each."""
    found, index = [], 0
    while index < len(body):
        head = tuple(cells(body[index][1])) if _table_line(body[index]) else None
        kind = "files" if head == FILES_HEADER else "places" if head == PLACES_HEADER else None
        index += 1
        if kind is None:
            continue
        if index < len(body) and _table_line(body[index]) and \
                all(re.fullmatch(r":?-+:?", cell) for cell in cells(body[index][1])):
            index += 1  # the |---|---| line under the header
        rows = []
        while index < len(body) and _table_line(body[index]):
            rows.append((body[index][0], cells(body[index][1])))
            index += 1
        found.append((kind, head, rows))
    return found


def glob_regex(pattern: str):
    """The pattern as a compiled regular expression for whole paths (rules in the module docstring)."""
    if not pattern or pattern.startswith("/") or pattern.endswith("/") or "//" in pattern or "\\" in pattern:
        raise ValueError("a pattern is a path relative to the register's folder, with no leading or trailing /")
    out, index = [], 0
    while index < len(pattern):
        if pattern.startswith("**", index):
            after = pattern[index + 2:index + 3]
            if (index and pattern[index - 1] != "/") or after not in ("", "/"):
                raise ValueError("** must be a whole path part")
            out.append("(?:[^/]+/)*" if after == "/" else ".+")
            index += 3 if after == "/" else 2
        elif pattern[index] == "*":
            out.append("[^/]*")
            index += 1
        elif pattern[index] == "?":
            out.append("[^/]")
            index += 1
        elif pattern[index] in "[]{}":
            raise ValueError("[ ] and { } are not pattern characters here")
        else:
            out.append(re.escape(pattern[index]))
            index += 1
    return re.compile("".join(out) + r"\Z")


def backticked(cell: str):
    """The patterns in backticks in a cell, and whatever else the cell holds besides commas and spaces."""
    patterns = re.findall(r"`([^`]*)`", cell)
    rest = re.sub(r"`[^`]*`", "", cell).replace(",", "").strip()
    return patterns, rest


def scalar(cell: str):
    """A Kept (days) cell read as a JSON value when it is one (365, 0, true, null), else as its text. A quoted
    "indefinite" stays as typed, quotes and all, so only the bare word counts."""
    try:
        value = json.loads(cell)
    except ValueError:
        return cell
    return cell if isinstance(value, str) else value


def kept_problem(value):
    """None when the value is a whole number of days (0 included) or the word indefinite; else the reason."""
    if value is None or value == "":
        return "missing"
    if isinstance(value, bool):
        return "true or false is not a number of days"
    if isinstance(value, int):
        return None if value >= 0 else "a negative number of days"
    if value == "indefinite":
        return None
    return "not a whole number of days, nor the word indefinite"


def missing(cell: str) -> bool:
    return cell.strip().lower() in PLACEHOLDERS


def check(text: str, files) -> dict:
    """The report on a register's text against the tracked files: rows, problems, personal rows, notes, status."""
    found = sections(text)
    data = [section for section in found if section["name"] == "Data"]
    if not data:
        raise Unreadable("no '## Data' section, so there are no data tables to read")
    problems, notes, personal = [], [], []
    for name in SECTIONS:
        hits = [section for section in found if section["name"] == name]
        if not hits:
            problems.append(f"no '## {name}' section")
        elif len(hits) > 1:
            problems.append(f"two '## {name}' sections (lines {hits[0]['line']} and {hits[1]['line']})")
        elif not any(line.strip() and (fenced or not line.lstrip().startswith("#"))
                     for _, line, fenced in hits[0]["body"]):
            problems.append(f"the '## {name}' section (line {hits[0]['line']}) is empty")
    blocks = tables(data[0]["body"])
    if not any(kind == "files" for kind, _, _ in blocks):
        raise Unreadable("no table under '## Data' with the header " + header_text(FILES_HEADER))
    if not any(kind == "places" for kind, _, _ in blocks):
        problems.append("no table of places outside this repo, with the header " + header_text(PLACES_HEADER))
    rows = [(kind, header, row) for kind, header, block in blocks for row in block]
    patterns = []
    for kind, header, (number, values) in rows:
        if len(values) != len(header):
            problems.append(f"line {number}: {len(values)} cells, not {len(header)}")
            continue
        row = dict(zip(header, values))
        if kind == "files":
            globs, rest = backticked(row["Files"])
            if rest or not globs:
                problems.append(f"line {number}: the Files cell must hold only patterns in backticks, "
                                "separated by commas")
            for glob in globs:
                try:
                    patterns.append((number, glob, glob_regex(glob)))
                except ValueError as why:
                    problems.append(f"line {number}: pattern `{glob}`: {why}")
        elif missing(row["Place"]):
            problems.append(f"line {number}: Place is missing")
        for column in FILLED:
            if missing(row[column]):
                problems.append(f"line {number}: {column} is missing")
        label = row["Label"]
        if label not in LABELS:
            problems.append(f"line {number}: label {label!r} is not exactly one of public, synthetic, personal")
        elif label == "personal":
            personal.append({"line": number, "what": row["Files"] if kind == "files" else row["Place"]})
        why = kept_problem(scalar(row["Kept (days)"]))
        if why:
            problems.append(f"line {number}: Kept (days) {row['Kept (days)']!r}: {why}")
        if row["Verb"] not in VERBS:
            problems.append(f"line {number}: verb {row['Verb']!r} is not one of listed, confirmed, exercised, verified")
    matched = set()
    for path in files:
        hits = sorted({number for number, _, regex in patterns if regex.match(path)})
        if not hits:
            problems.append(f"not in the register: {path}")
        elif len(hits) > 1:
            problems.append(f"in more than one row (lines {', '.join(map(str, hits))}): {path}")
        matched.update((number, glob) for number, glob, regex in patterns if regex.match(path))
    for number, glob, _ in patterns:
        if (number, glob) not in matched:
            notes.append(f"line {number}: `{glob}` matches no tracked file yet")
    status = "problems" if problems else "review-required" if personal else "ready-for-review"
    return {"rows": len(rows), "files_rows": sum(kind == "files" for kind, _, _ in rows),
            "places_rows": sum(kind == "places" for kind, _, _ in rows), "files": len(files),
            "problems": problems, "personal": personal, "notes": notes, "status": status}


def tracked(folder: Path) -> list:
    """The tracked files of the git work tree whose top is this folder."""
    try:
        top = subprocess.run(["git", "rev-parse", "--show-toplevel"], cwd=folder, capture_output=True, text=True,
                             check=True).stdout.strip()
        if Path(top).resolve() != folder.resolve():
            raise Unreadable(f"the register's folder is not the top of its git work tree ({top})")
        listed = subprocess.run(["git", "ls-files", "-z"], cwd=folder, capture_output=True, check=True).stdout
        names = listed.decode("utf-8")
    except (OSError, subprocess.CalledProcessError, UnicodeDecodeError) as why:
        raise Unreadable(f"cannot list the tracked files with git: {why}") from None
    return [name for name in names.split("\0") if name]


def read_text(path: Path, what: str) -> str:
    try:
        return path.read_bytes().decode("utf-8")
    except OSError as why:
        raise Unreadable(f"cannot read {what} {path}: {why.strerror or why}") from None
    except UnicodeDecodeError:
        raise Unreadable(f"{what} {path} is not UTF-8") from None


def report_lines(name: str, report: dict) -> list:
    lines = [f"register {name}: {report['files_rows']} rows of files, {report['places_rows']} of places outside "
             f"this repo; {report['files']} tracked files"]
    for title, items in (("problems", report["problems"]), ("notes", report["notes"])):
        if items:
            lines.append(f"{title} ({len(items)}):")
            lines.extend("  " + item for item in items[:SHOWN])
            if len(items) > SHOWN:
                lines.append(f"  and {len(items) - SHOWN} more")
    if report["personal"]:
        lines.append(f"routed to review, as lesson 14 routes personal data ({len(report['personal'])}):")
        lines.extend(f"  line {item['line']}: {item['what']}" for item in report["personal"])
    lines.append(f"status: {report['status']} (the register's shape only: this is not an approval)")
    return lines


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Check REGISTER.md's shape against the tracked files.")
    parser.add_argument("register", nargs="?", default=str(REPO / "REGISTER.md"))
    parser.add_argument("--files-from", help="a file with one tracked path per line, instead of git ls-files")
    args = parser.parse_args(argv)
    register = Path(args.register)
    try:
        text = read_text(register, "the register")
        if args.files_from:
            files = [line for line in read_text(Path(args.files_from), "the file list").splitlines() if line.strip()]
        else:
            files = tracked(register.resolve().parent)
        report = check(text, files)
    except Unreadable as why:
        print(f"the register cannot be read: {why}")
        return 2
    print("\n".join(report_lines(args.register, report)))
    return 1 if report["problems"] else 0


if __name__ == "__main__":
    sys.exit(main())
