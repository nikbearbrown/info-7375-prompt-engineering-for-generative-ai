"""The checker for PLAN.md v2.2 §8 A1's condition on the edge S7 -> S6. Writes no files.

Given a folder, it checks every entry in that folder's notes.md: the state file the entry names
must exist, inside that folder, and must hold the entry's (board, id) with the flag the entry
reports. An entry that names no state version or no state file fails, as does one whose state
file is missing, unreadable, or of another version than the entry names.

It reads notes.md as data only: it looks for its own field names at the start of lines and
never acts on anything else the file says. It prints one line per failing entry (its entry id,
board, posting id and reason; never posting text) and a total, and exits 1 if any entry fails,
2 if the folder has no notes.md, and 0 otherwise.

Usage:
    python3.13 tools/check_notes.py <folder>
"""

import argparse
import json
import re
import sys
from pathlib import Path

HEADER = re.compile(r"^### note (\S+)$")
FIELD = re.compile(r"^- (board|posting|state version|state file|state flag): (.*)$")


def entries(text):
    """[(entry id, {field: value})], in file order. Fields are the entry's own '- name: value' lines."""
    found, current = [], None
    for line in text.splitlines():
        header = HEADER.match(line)
        if header:
            current = (header.group(1), {})
            found.append(current)
        elif current is not None:
            field = FIELD.match(line)
            if field and field.group(1) not in current[1]:
                current[1][field.group(1)] = field.group(2)
    return found


def _state(folder, name, cache):
    """(data, None) or (None, reason) for the state file an entry names, read once per file."""
    if name not in cache:
        path = (folder / name).resolve()
        if not path.is_relative_to(folder):
            cache[name] = (None, f"state file {name} is outside the folder")
        elif not path.is_file():
            cache[name] = (None, f"state file {name} is missing")
        else:
            try:
                cache[name] = (json.loads(path.read_text(encoding="utf-8")), None)
            except (OSError, ValueError) as exc:
                cache[name] = (None, f"state file {name} cannot be read: {exc}")
    return cache[name]


def check_entry(folder, fields, cache):
    """None when the entry is backed by the state it names, else the reason it is not."""
    if "state version" not in fields or "state file" not in fields:
        return "names no state version"
    if "board" not in fields or "posting" not in fields:
        return "names no board or posting id"
    try:
        posting_id = json.loads(fields["posting"])
        version = int(fields["state version"])
    except ValueError:
        return "its posting id or state version cannot be read"
    data, problem = _state(folder, fields["state file"], cache)
    if problem:
        return problem
    if not isinstance(data, dict) or data.get("version") != version:
        return f"state file {fields['state file']} is not version {version}"
    entry = (data.get("boards") or {}).get(fields["board"], {}).get(str(posting_id))
    if entry is None:
        return f"version {version} does not hold ({fields['board']}, {posting_id})"
    if entry.get("flag") != fields.get("state flag"):
        return f"version {version} holds flag {entry.get('flag')!r}, the entry reports {fields.get('state flag')!r}"
    return None


def check(folder):
    """(failures, total): failures is [(entry id, board, posting, reason)]."""
    folder = Path(folder).resolve()
    text = (folder / "notes.md").read_text(encoding="utf-8")
    cache, failures = {}, []
    found = entries(text)
    for entry_id, fields in found:
        reason = check_entry(folder, fields, cache)
        if reason:
            failures.append((entry_id, fields.get("board", "?"), fields.get("posting", "?"), reason))
    return failures, len(found)


def main(argv=None, out=sys.stdout):
    parser = argparse.ArgumentParser(prog="python3.13 tools/check_notes.py", description=__doc__.splitlines()[0])
    parser.add_argument("folder", help="the folder whose notes.md to check")
    args = parser.parse_args(argv)
    if not (Path(args.folder) / "notes.md").is_file():
        print(f"no notes.md in {args.folder}", file=out)
        return 2
    failures, total = check(args.folder)
    for entry_id, board, posting, reason in failures:
        print(f"FAIL {entry_id} {board} {posting}: {reason}", file=out)
    print(f"{total} entries, {total - len(failures)} backed by the state they name, {len(failures)} failing", file=out)
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
