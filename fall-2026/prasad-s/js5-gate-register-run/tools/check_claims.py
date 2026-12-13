"""The claims checker (CONTRACT.md v0.24 items 1-7; the JS5 brief, Step 3 items 2 and 3).

A tool outside the agent, run by me from this folder:

    python3.13 tools/check_claims.py [--root ROOT]

--root defaults to this tool's folder's parent. It imports nothing from agent/ or tools/, and the
agent never imports it. Standard library only.

Claims (items 2-3). CLAIMS.md's table under the heading "## Claims" (to the next heading of level 1
or 2): every row starting "| C" plus a digit, outside fenced code, seven columns: Claim, Stated in,
Stated as, Record, Record says, Status, Note. A cell's \\| is read as |. Paths are relative to the
folder. A row it cannot read stops it before any check, naming the row: exit status 2.

For each row the checker works out a verdict from the files, never from the Status cell:
- removed: the Stated as text is absent from the Stated in file, and the Record file holds the
  Record says text (the evidence that refuted it);
- supported: the Stated as text is in the Stated in file, and the Record file holds the Record says text;
- unsupported: otherwise (the Record is "—", or the record file is missing, or the text is not in it).
Text is matched as a substring after every run of whitespace is collapsed to one space, on both
sides, and nothing else: no case folding, no Markdown stripping. A row fails when its verdict
differs from its written Status, when it is supported or unsupported and its Stated as text is not
in its Stated in file, or when its Stated in file cannot be read.

Links (item 4). Every Markdown link [text](target) in packet/*.md, README.md and CLAIMS.md, outside
fenced code and inline code spans. A relative target resolves against the linking file's folder and
must exist, spelled exactly (GitHub's paths are case-sensitive, this disk may not be). A #section must
match a heading in the target, a Markdown file, slugged by item 4's rule; a link that is only
#section checks its own file. An http, https or mailto link is listed as external and never fetched.

It writes nothing and makes no network request (item 5): it prints one line per claim and per
link, and a last summary line, to stdout. Exit status (item 6): 0 when every row's verdict matches
its written Status and every relative link resolves; 1 otherwise; 2 when it stops on a row it
cannot read.
"""

import argparse
import os
import re
import sys
from pathlib import Path, PurePosixPath
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parent.parent
CLAIMS_FILE = "CLAIMS.md"
README_FILE = "README.md"
PACKET_DIR = "packet"
CLAIMS_HEADING = "## Claims"
COLUMNS = ("Claim", "Stated in", "Stated as", "Record", "Record says", "Status", "Note")
SUPPORTED, UNSUPPORTED, REMOVED = "supported", "unsupported", "removed"
STATUSES = (SUPPORTED, UNSUPPORTED, REMOVED)
NO_RECORD = "—"  # item 3: a Record of "—" means the claim has no record
EXTERNAL_SCHEMES = ("http", "https", "mailto")

_ROW = re.compile(r"\| C\d")
_CLAIM_ID = re.compile(r"C\d+")
_FENCE = re.compile(r" {0,3}(`{3,}|~{3,})(.*)")
_HEADING = re.compile(r" {0,3}(#{1,6})(?:[ \t]+(.*?))?[ \t]*")
_CODE_SPAN = re.compile(r"(`+)(?!`).*?(?<!`)\1(?!`)")
# [text](target "title"): text may hold one level of brackets; target may be <...> or hold one level of parens.
_LINK = re.compile(r"(?<![\\])\[((?:[^\[\]\\\n]|\\.|\[[^\[\]\n]*\])*)\]"
                   r"\(\s*(<[^<>\n]*>|[^\s()<>]*(?:\([^\s()]*\)[^\s()<>]*)*)"
                   r"(?:\s+(?:\"[^\"\n]*\"|'[^'\n]*'|\([^()\n]*\)))?\s*\)")
_SCHEME = re.compile(r"[A-Za-z][A-Za-z0-9+.-]*:")
_INLINE_LINK = re.compile(r"!?\[([^\[\]]*)\]\([^()]*\)")
_HTML_TAG = re.compile(r"</?[A-Za-z][^<>]*>")
_WHITESPACE = re.compile(r"\s+")


class Unreadable(Exception):
    """Stops the checker before any check: exit status 2."""


# ---------------------------------------------------------------- shared reading

def collapse(text):
    """Item 3: every run of whitespace becomes one space; nothing else changes."""
    return _WHITESPACE.sub(" ", text)


def read_text(path):
    """(text, problem): the file as UTF-8, or None and why not."""
    if not path.exists():
        return None, "does not exist"
    if not path.is_file():
        return None, "is not a file"
    try:
        return path.read_text(encoding="utf-8"), None
    except (OSError, UnicodeDecodeError) as exc:
        return None, f"cannot be read as UTF-8 text ({type(exc).__name__})"


def outside_fences(text):
    """[(line number, line)] for every line outside fenced code (``` or ~~~, closed by the same
    character, at least as long). An unclosed fence runs to the end of the file."""
    lines, fence = [], None
    for number, line in enumerate(text.split("\n"), start=1):
        line = line.rstrip("\r")
        match = _FENCE.fullmatch(line)
        if fence is None:
            if match and not (match.group(1)[0] == "`" and "`" in match.group(2)):
                fence = match.group(1)
                continue
            lines.append((number, line))
        elif match and match.group(1)[0] == fence[0] and len(match.group(1)) >= len(fence) and not match.group(2).strip():
            fence = None
    return lines


# ---------------------------------------------------------------- claims (items 2-3)

def split_row(line):
    """A table row's cells, \\| read as |. None when the row does not start and end with an unescaped |."""
    cells, cell, index = [], [], 0
    text = line.strip()
    while index < len(text):
        char = text[index]
        if char == "\\" and text[index + 1:index + 2] == "|":
            cell.append("|")
            index += 2
            continue
        if char == "|":
            cells.append("".join(cell))
            cell = []
        else:
            cell.append(char)
        index += 1
    if not text.startswith("|") or not text.endswith("|") or text.endswith("\\|"):
        return None
    return [c.strip() for c in cells[1:]]  # cells[0] is what stands before the first |, which is empty


def read_claims(root):
    """[claim] from CLAIMS.md's table. Anything it cannot read raises Unreadable, naming the row."""
    text, problem = read_text(Path(root) / CLAIMS_FILE)
    if text is None:
        raise Unreadable(f"{CLAIMS_FILE} {problem}")
    lines = outside_fences(text)
    starts = [i for i, (_, line) in enumerate(lines) if line.rstrip() == CLAIMS_HEADING]
    if not starts:
        raise Unreadable(f'{CLAIMS_FILE} has no "{CLAIMS_HEADING}" heading')
    if len(starts) > 1:
        raise Unreadable(f'{CLAIMS_FILE} has more than one "{CLAIMS_HEADING}" heading')
    claims, seen = [], set()
    for number, line in lines[starts[0] + 1:]:
        heading = _HEADING.fullmatch(line)
        if heading and len(heading.group(1)) <= 2:
            break
        if not _ROW.match(line):
            continue
        first = line.split("|")[1].strip() if line.count("|") > 1 else ""
        name = f"{CLAIMS_FILE} line {number}" + (f", row {first}" if _CLAIM_ID.fullmatch(first) else "")
        cells = split_row(line)
        if cells is None:
            raise Unreadable(f"{name}: the row does not end with an unescaped |")
        if len(cells) != len(COLUMNS):
            raise Unreadable(f"{name}: {len(cells)} columns, expected {len(COLUMNS)}")
        claim = dict(zip(COLUMNS, cells), line=number)
        problems = []
        if not _CLAIM_ID.fullmatch(claim["Claim"]):
            problems.append("the Claim cell is not C and a number")
        for column in ("Stated in", "Stated as", "Record"):
            if not claim[column]:
                problems.append(f"the {column} cell is empty")
        if claim["Record"] != NO_RECORD and not claim["Record says"]:
            problems.append(f"the Record says cell is empty and the Record is not {NO_RECORD}")
        if claim["Status"] not in STATUSES:
            problems.append(f"the Status is {claim['Status']!r}, not one of {', '.join(STATUSES)}")
        if claim["Claim"] in seen:
            problems.append("the claim is listed twice")
        if problems:
            raise Unreadable(f"{name}: " + "; ".join(problems))
        seen.add(claim["Claim"])
        claims.append(claim)
    if not claims:
        raise Unreadable(f'{CLAIMS_FILE}: the table under "{CLAIMS_HEADING}" holds no claim row')
    return claims


def check_claim(root, claim):
    """(passed, the claim's report line), by item 3."""
    root = Path(root)
    where, record = claim["Stated in"], claim["Record"]
    stated_text, stated_problem = read_text(root / where)
    stated = stated_text is not None and collapse(claim["Stated as"]) in collapse(stated_text)
    quoted = f'"{collapse(claim["Record says"])}"'
    if record == NO_RECORD:
        holds, record_fact = False, f"no record ({NO_RECORD})"
    else:
        record_text, record_problem = read_text(root / record)
        if record_text is None:
            holds, record_fact = False, f"the record file {record} {record_problem}"
        else:
            holds = collapse(claim["Record says"]) in collapse(record_text)
            record_fact = f"{record} holds the Record says text {quoted}" if holds else \
                f"{record} does not hold the Record says text {quoted}"
    if not stated and holds:
        verdict = REMOVED
    elif stated and holds:
        verdict = SUPPORTED
    else:
        verdict = UNSUPPORTED
    status = claim["Status"]
    problems = []
    if stated_text is None:
        problems.append(f"the Stated in file {where} {stated_problem}")
    elif status == REMOVED and stated:
        problems.append(f"a removed claim is still stated in {where}")
    elif status != REMOVED and not stated:
        problems.append(f"the claim is not in {where} as written")
    if verdict != status:  # the record's part in the mismatch, when it has one
        if not holds and status != UNSUPPORTED:
            problems.append(record_fact)
        elif holds and status == UNSUPPORTED:
            problems.append(f"{record_fact}, so the claim is not unsupported")
    passed = not problems and verdict == status
    stated_fact = f"stated in {where}" if stated else f"absent from {where}"
    detail = "; ".join(problems) if not passed else f"{stated_fact}; {record_fact}"
    return passed, f"{claim['Claim']}: {verdict}, written {status}: {'ok' if passed else 'FAIL'}: {detail}"


# ---------------------------------------------------------------- links (item 4)

def slug(heading_text):
    """Item 4: lowercased, every character but letters, digits, spaces and hyphens removed, spaces
    turned to hyphens. The heading's text is read as GitHub renders it: a link or an image gives its
    text, an HTML tag gives nothing."""
    text = _HTML_TAG.sub("", _INLINE_LINK.sub(r"\1", heading_text)).strip().lower()
    return "".join(ch for ch in text if ch.isalpha() or ch.isdigit() or ch in " -").replace(" ", "-")


def heading_slugs(text):
    """Every ATX heading's slug, outside fenced code; a repeated slug numbered -1, -2 in order
    (github-slugger's rule, which also steps past a slug that is already taken)."""
    slugs, taken = [], {}
    for _, line in outside_fences(text):
        match = _HEADING.fullmatch(line)
        if not match:
            continue
        content = re.sub(r"(?:^|[ \t]+)#+[ \t]*$", "", match.group(2) or "")
        base = result = slug(content)
        while result in taken:
            taken[base] += 1
            result = f"{base}-{taken[base]}"
        taken[result] = 0
        slugs.append(result)
    return slugs


def links_in(text):
    """[(line number, link text, target)] outside fenced code and inline code spans."""
    found = []
    for number, line in outside_fences(text):
        visible = _CODE_SPAN.sub(lambda m: " " * len(m.group(0)), line)
        for match in _LINK.finditer(visible):
            target = match.group(2)
            if target.startswith("<") and target.endswith(">"):
                target = target[1:-1]
            found.append((number, match.group(1), target))
    return found


def locate(base, rel):
    """(path, problem): rel walked from base one name at a time, each name spelled exactly as on
    disk; ".." is lexical, as on GitHub."""
    current = base
    for part in PurePosixPath(rel).parts:
        if part in ("", "."):
            continue
        if part == "..":
            current = current.parent
            continue
        try:
            names = os.listdir(current)
        except OSError:
            return None, "does not exist"
        if part not in names:
            if part.lower() in {name.lower() for name in names}:
                return None, "does not exist as spelled (another case of its name exists; GitHub's paths are case-sensitive)"
            return None, "does not exist"
        current = current / part
    return current, None


def check_link(root, linking, number, text, target):
    """(passed or None for external, the link's report line)."""
    name = f"{linking.relative_to(root).as_posix() if linking.is_relative_to(root) else linking}:{number}"
    shown = f"{name}: [{text}]({target})"
    scheme = _SCHEME.match(target)
    if scheme:
        if scheme.group(0)[:-1].lower() in EXTERNAL_SCHEMES:
            return None, f"{shown}: external, not fetched"
        return False, f"{shown}: FAIL: the scheme {scheme.group(0)} is neither relative nor http, https or mailto"
    if not target:
        return False, f"{shown}: FAIL: the target is empty"
    if target.startswith("/"):
        return False, f"{shown}: FAIL: the target is an absolute path, not relative to {name.rsplit(':', 1)[0]}"
    path_part, _, section = target.partition("#")
    path_part, section = unquote(path_part), unquote(section)
    if path_part:
        resolved, problem = locate(linking.parent, path_part)
        if problem:
            return False, f"{shown}: FAIL: the target {path_part} {problem}"
    else:
        resolved = linking
    if not section:
        return True, f"{shown}: ok"
    if not resolved.is_file() or resolved.suffix.lower() != ".md":
        return False, f"{shown}: FAIL: #{section} names a section, but {path_part or name} is not a Markdown file"
    content, problem = read_text(resolved)
    if content is None:
        return False, f"{shown}: FAIL: the target {path_part} {problem}"
    if section not in heading_slugs(content):
        return False, f"{shown}: FAIL: no heading in {path_part or 'this file'} slugs to the section #{section}"
    return True, f"{shown}: ok"


def linking_files(root):
    """packet/*.md in name order, then README.md and CLAIMS.md; (files, a note for each one absent)."""
    root = Path(root)
    packet = root / PACKET_DIR
    files = sorted(packet.glob("*.md")) if packet.is_dir() else []
    notes = [] if files else [f"{PACKET_DIR}/*.md: no file found"]
    for name in (README_FILE, CLAIMS_FILE):
        if (root / name).is_file():
            files.append(root / name)
        else:
            notes.append(f"{name}: not found")
    return files, notes


# ---------------------------------------------------------------- the run

def run(root, out):
    """Prints the report; returns the exit status."""
    root = Path(root)
    try:
        claims = read_claims(root)
    except Unreadable as stop:
        print(f"stopped before any check: {stop}", file=out)
        return 2
    claim_failures = 0
    for claim in claims:
        passed, line = check_claim(root, claim)
        claim_failures += not passed
        print(line, file=out)
    files, notes = linking_files(root)
    for note in notes:
        print(note, file=out)
    links = link_failures = external = 0
    for linking in files:
        text, problem = read_text(linking)
        if text is None:
            link_failures += 1
            print(f"{linking.relative_to(root).as_posix()}: FAIL: the file {problem}", file=out)
            continue
        for number, link_text, target in links_in(text):
            passed, line = check_link(root, linking, number, link_text, target)
            links += 1
            external += passed is None
            link_failures += passed is False
            print(line, file=out)
    failed = claim_failures or link_failures
    print(f"summary: {len(claims)} claims, {claim_failures} failed; {links} links, {link_failures} failed, "
          f"{external} external and not fetched: {'FAIL' if failed else 'ok'}", file=out)
    return 1 if failed else 0


def main(argv=None, out=None):
    out = out or sys.stdout
    parser = argparse.ArgumentParser(prog="tools/check_claims.py",
                                     description="The claims checker (CONTRACT.md v0.24 items 1-7).")
    parser.add_argument("--root", default=str(ROOT), help="the project folder (default: this tool's folder's parent)")
    args = parser.parse_args(argv)
    return run(Path(args.root).resolve(), out)


if __name__ == "__main__":
    sys.exit(main())
