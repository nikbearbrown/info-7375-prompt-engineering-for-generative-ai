"""The shared notes file (PLAN.md v2 "Two workers, one notes file"; PREMORTEM failure 2).
Append-only and version-checked. Posting text is stored quoted, as data, with provenance;
nothing in agent4 or agent3 reads this file to decide anything."""
import json
import re
import threading
from pathlib import Path

from agent4.claims import normalise

_LOCK = threading.Lock()


class StaleNote(ValueError):
    pass


def read(path):
    path = Path(path)
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def version(path):
    entries = read(path)
    return entries[-1]["version"] if entries else 0


def append_note(path, entry, expected_version):
    if not isinstance(entry.get("provenance"), dict) or not entry["provenance"]:
        raise ValueError("a note needs provenance")
    path = Path(path)
    with _LOCK:
        current = version(path)
        if type(expected_version) is not int or expected_version != current:
            raise StaleNote(f"stale note: expected version {expected_version!r}, current {current}")
        line = json.dumps({**entry, "version": current + 1}, ensure_ascii=False, sort_keys=True)
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "a", encoding="utf-8", newline="\n") as f:
            f.write(line + "\n")
        return current + 1


EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}")
EMAIL_REMOVED = "[email removed]"


def posting_text(system, job):
    raw = job.get("content") if system == "greenhouse" else job.get("descriptionPlain")
    return normalise(raw or "")


def without_emails(text):
    """REGISTER.md: another person's address is never copied into notes (JS5 audit A4, 2026-12-12)."""
    return EMAIL.sub(EMAIL_REMOVED, text)


def record_posting(path, system, board, job, run_id, expected_version, constructed=False, source=None):
    entry = {"kind": "posting_text", "key": f"{system}:{board}:{job.get('id')}",
             "title": job.get("title"), "text": without_emails(posting_text(system, job)), "quoted": True,
             "provenance": {"system": system, "board": board, "run_id": run_id,
                            "source": source, "constructed": bool(constructed)}}
    return append_note(path, entry, expected_version)
