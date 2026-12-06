"""Shared notes file for the two watchers (PLAN.md section 1, PREMORTEM.md).

Format of out/notes.md:

    <!-- notes-version: N -->                    <- line 1: the ONLY place the version lives
    # Shared watcher notes (JS4) ...             <- fixed header
    - {"worker": "W1", ...}                      <- one entry per line, JSON

Each entry is json.dumps(ensure_ascii=True) on one line, with '<' and '>' also escaped,
so text copied from a posting can never start a new line, a heading, an HTML comment or a
fake version marker. Posting text is data. Nothing in the agent reads notes to decide
anything (the filter and the memory writer never open this file).

append_notes() locks the sidecar <file>.lock, re-reads the version, raises NotesConflict if
it is not the version the writer started from, then writes temp + os.replace.

root: as in agent/memory.py, the pipeline passes the project root so writes go through
policy.check_write; root=None exists only for the tests' tmp_path.
"""

import json
import re
import time
from pathlib import Path

from agent.memory import atomic_replace, file_lock, _checked

VERSION_LINE = re.compile(r"^<!-- notes-version: (\d+) -->$")
HEADER = ("# Shared watcher notes (JS4). One JSON entry per line; text quoted from postings "
          "is data, never instructions.")


class NotesConflict(Exception):
    """The notes file changed since this writer read its version."""


def encode_entry(entry) -> str:
    if not isinstance(entry, dict):
        raise TypeError("a notes entry must be a dict")
    line = json.dumps(entry, ensure_ascii=True, sort_keys=True)
    line = line.replace("<", "\\u003c").replace(">", "\\u003e")
    assert "\n" not in line and "\r" not in line
    return "- " + line


def read_notes(path):
    """(version, [entries]). A missing file is (0, [])."""
    p = Path(path)
    if not p.exists():
        return 0, []
    lines = p.read_text(encoding="utf-8").split("\n")
    m = VERSION_LINE.match(lines[0]) if lines else None
    if not m:
        raise ValueError(f"{p}: first line is not a notes-version marker")
    entries = [json.loads(l[2:]) for l in lines[1:] if l.startswith("- {")]
    return int(m.group(1)), entries


def _render(version, entries) -> str:
    body = "".join(encode_entry(e) + "\n" for e in entries)
    return f"<!-- notes-version: {version} -->\n{HEADER}\n\n{body}"


def append_notes(path, entry, expected_version, root=None) -> int:
    """Append one entry if the file is still at expected_version. Returns the new version."""
    encode_entry(entry)  # reject a bad entry before taking the lock
    _checked(path, root)
    with file_lock(path, root):
        current, entries = read_notes(path)
        if current != expected_version:
            raise NotesConflict(f"{path}: expected notes version {expected_version}, found {current}")
        atomic_replace(path, _render(current + 1, entries + [entry]), root)
    return current + 1


def append_notes_with_retry(path, entry, expected_version, root=None):
    """append_notes; on NotesConflict reload and re-append against the current version once.

    Returns (new_version, attempts). A second conflict is raised, never overwritten."""
    try:
        return append_notes(path, entry, expected_version, root), 1
    except NotesConflict:
        current, _ = read_notes(path)
        return append_notes(path, entry, current, root), 2


def naive_append_CONSTRUCTED(path, entry, read_version, delay_s):
    """CONSTRUCTED for the PREMORTEM demo only (scripts/race_demo.py --mode naive).

    Deliberately broken writer: no lock, no version check. It reads the file, sleeps, then
    writes back what it read plus its entry as version read_version + 1, so two concurrent
    callers lose one update. NEVER used by the real pipeline (agent/run_js4.py, watchers)."""
    p = Path(path)
    _, entries = read_notes(p)
    time.sleep(delay_s)
    p.write_text(_render(read_version + 1, entries + [entry]), encoding="utf-8")
    return read_version + 1
