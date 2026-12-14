"""REGISTER.md in code: the never-list, the output privacy scan, and the retention schedule.

Never-list (REGISTER.md "What the agent may never do"), enforced here and by construction:
- The only action is create_file_once (a local shortlist file). Applying, submitting forms,
  sending email or messages, contacting a recruiter, logging in, publishing, changing the
  persona and overwriting are refused as prohibited actions.
- Boards are limited to Greenhouse stripe and Ashby notion/linear, and posting URLs must be
  on the allowed hosts. The gate makes no network request at all (no socket, http or url
  library is imported by agent/gate or checks/sponsorship_check.py; a test checks this).
- Output bytes may not contain an email address or phone number (another person's personal
  data). The persona is read and hashed, never written.
- Approved files are created once and never overwritten (writer.py).

Retention (REGISTER.md "Data"): working copies are deleted 30 days after final grading and
any appeal. REGISTER.md sets that rule but no date, so the report takes the dates as input and
deletes nothing. delete_local() removes one file under out/ and logs the date, the artifact
identifier and what was removed, never its content.
"""

import json
import os
import re
from datetime import date, timedelta
from pathlib import Path, PurePosixPath

from .clock import format_utc

ALLOWED_ACTIONS = ("create_file_once",)
PROHIBITED_ACTIONS = ("apply", "submit_form", "send_email", "send_message", "contact_recruiter", "login",
                      "fetch", "scrape", "publish", "change_persona", "overwrite", "bypass_approval")
RETENTION_DAYS = 30

_EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
_PHONE = re.compile(r"(?<!\d)(?:\+?1[\s.-]?)?\(?\d{3}\)?[\s.-]\d{3}[\s.-]\d{4}(?!\d)")

# Classes from REGISTER.md "Data", by folder under out/.
CLASSES = {
    "approved": "public-source shortlist (personal if joined with approval data)",
    "approvals": "personal: live approval records, displayed packets, terminal transcripts",
    "decisions": "personal: my no/later decisions",
    "claims": "personal: approval-use claims",
    "executions": "personal: execution records",
    "revocations": "personal: revocation records",
    "review-sessions": "personal: review-session budget records",
    "packets": "public-source evidence and proposal packets",
    "synthetic-test": "synthetic: seeded test output and simulated approvals",
}


def check_action(action) -> str | None:
    """None if allowed, else why it is refused."""
    if action in ALLOWED_ACTIONS:
        return None
    if action in PROHIBITED_ACTIONS:
        return f"action {action!r} is on the REGISTER.md never-list"
    return f"action {action!r} is not the one approved action {ALLOWED_ACTIONS[0]!r}"


def personal_data_findings(data: bytes) -> list[str]:
    text = data.decode("utf-8", errors="replace")
    return [f"email-like text at {m.start()}" for m in _EMAIL.finditer(text)] + \
           [f"phone-like text at {m.start()}" for m in _PHONE.finditer(text)]


def redact_local_paths(text: str, home: str | None = None) -> str:
    """REGISTER.md: use repository-relative paths or [LOCAL_PATH] in exports."""
    home = home or os.path.expanduser("~")
    return text.replace(home, "[LOCAL_PATH]") if home and home != "~" else text


def retention_report(root, final_grading: date, appeal_closed: date | None = None) -> list[dict]:
    """Read-only list of local artifacts under out/ with their class and deletion due date."""
    root = Path(root)
    due = max(final_grading, appeal_closed or final_grading) + timedelta(days=RETENTION_DAYS)
    rows = []
    out = root / "out"
    if not out.is_dir():
        return rows
    for path in sorted(p for p in out.rglob("*") if p.is_file() and not p.is_symlink()):
        rel = path.relative_to(root).as_posix()
        parts = PurePosixPath(rel).parts
        cls = CLASSES.get(parts[1], "unclassified: handle as personal until reviewed") if len(parts) > 2 else \
            "lock/log: personal"
        rows.append({"artifact": rel, "class": cls, "delete_on_or_after": due.isoformat()})
    return rows


def delete_local(root, rel: str, *, confirm: bool, clock) -> dict:
    """Delete one local working file under out/ (not under out/approved without confirm) and
    append a deletion-log entry without copying its content."""
    root = Path(root)
    p = PurePosixPath(rel)
    if p.is_absolute() or ".." in p.parts or not p.parts or p.parts[0] != "out" or p.name == "deletion-log.jsonl":
        raise ValueError(f"{rel!r} is not a local working file under out/")
    if not confirm:
        raise ValueError("deletion needs confirm=True")
    target = root / rel
    if target.is_symlink() or not target.is_file():
        raise ValueError(f"{rel!r} is not a regular file")
    size = target.stat().st_size
    target.unlink()
    entry = {"deleted_at": format_utc(clock.now()), "artifact": rel, "removed": f"regular file, {size} bytes",
             "content_copied": False}
    with open(root / "out" / "deletion-log.jsonl", "a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry, sort_keys=True) + "\n")
    return entry
