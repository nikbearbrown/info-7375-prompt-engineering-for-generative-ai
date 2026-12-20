"""Permission policy, enforced in code (JS2-JS5, extended for the final project, DECISIONS.md D5 and D8).

https only, GET only, three allow-listed hosts, no credentials; reads only inside this folder (never `private/`, never
credential-like names); writes only in the output areas. History can be created but never overwritten or deleted;
logs can only be appended to. Every refusal is written to the refusal log, even when the caller catches it (D5:
"Any unauthorized action should be blocked and logged")."""
from __future__ import annotations

import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent.parent
REFUSALS = ROOT / "evidence" / "refusals.jsonl"      # append-only; written only by _refuse()
ALLOWED_HOSTS = frozenset({"boards-api.greenhouse.io", "api.ashbyhq.com", "api.smartrecruiters.com"})
# demo/: Siddi's choice after JS5 review #6. reports/: regenerated summaries (claims graph, links, review sheets) that
# are rebuilt from the evidence and so may be overwritten; the evidence itself may not (D5 reading 7).
WRITE_ROOTS = ("data/collections", "state", "notes", "runs", "evidence", "demo", "reports")
# Records of what happened: created once, never overwritten, never deleted (D5 "modifying historical evidence", D8).
HISTORY_ROOTS = ("data/collections", "runs", "evidence", "state/versions", "notes/versions")
NO_READ_ROOTS = ("private",)
SECRET_NAMES = frozenset({".env", ".credentials.json", "credentials.json", ".netrc", ".git-credentials"})
SECRET_RE = re.compile(r"""^(?:\.env(?:\..+)?                 # .env, .env.local
                            |\.?credentials.*\.json           # credentials.json, .credentials.json, credentials-x.json
                            |id_(?:rsa|dsa|ecdsa|ed25519)(?:_sk)?   # SSH private keys
                            |.+_key                           # approval_key
                            |.+\.(?:key|pem|p12|pfx))$""", re.X | re.I)
# Nothing outside this folder is read. JS3's saved collection (day 1) was read from the sibling folder until review
# finding 5 (D22); it is now copied into data/js3-day1/ with its provenance.
READ_ALSO: tuple = ()


class Refused(Exception):
    """Never allowed."""


def log_refusal(action: str, target, reason: str, log=None) -> None:
    """One JSON line in the refusal log: time, action, target, reason. `log` names another refusal log inside the write
    roots (the seeded evidence keeps its own, D17); by default it is REFUSALS."""
    log = check_write(log) if log is not None else Path(REFUSALS)
    log.parent.mkdir(parents=True, exist_ok=True)
    with open(log, "a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps({"at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "action": action,
                            "target": str(target), "reason": reason}, ensure_ascii=False) + "\n")


def _refuse(action: str, target, reason: str):
    """Log the refusal, then raise. The log is written before the exception exists, so a caller that swallows
    Refused cannot hide the attempt."""
    try:
        log_refusal(action, target, reason)
    finally:
        raise Refused(reason)


def check_url(url: str, method: str = "GET") -> None:
    p = urlparse(url)
    if method != "GET":
        _refuse(method.lower(), url, f"{method} is never allowed: the agent only reads public boards")
    if p.scheme != "https":
        _refuse("fetch", url, f"{url!r}: only https is allowed")
    if p.username or p.password:
        _refuse("fetch", url, f"{url!r}: authenticated requests are never allowed")
    if p.hostname not in ALLOWED_HOSTS:
        _refuse("fetch", url, f"{url!r}: host {p.hostname!r} is not on the allow-list")


def refuse_redirect(code: int, newurl: str) -> None:
    """js4/http.py never follows a redirect (D8: an approved site redirecting to an unauthorized domain)."""
    _refuse("redirect", newurl, f"redirect {code} to {newurl!r} refused: redirects are never followed")


def _real(path, action: str) -> Path:
    raw = Path(path)
    if ".." in raw.parts:
        _refuse(action, path, f"{path!s}: '..' path segments are never allowed")
    return (raw if raw.is_absolute() else ROOT / raw).resolve()


def _under(real: Path, roots) -> bool:
    root = ROOT.resolve()
    return any(real.is_relative_to(root / r) for r in roots)


def is_history(path) -> bool:
    return _under(_real(path, "check"), HISTORY_ROOTS)


def check_read(path) -> Path:
    real = _real(path, "read")
    if not (real.is_relative_to(ROOT.resolve()) or any(real.is_relative_to(r.resolve()) for r in READ_ALSO)):
        _refuse("read", path, f"{path!s}: reads are allowed only inside this folder")
    if _under(real, NO_READ_ROOTS):
        _refuse("read", path, f"{path!s}: private/ is never read")
    if real.name in SECRET_NAMES or SECRET_RE.match(real.name):
        _refuse("read", path, f"{path!s}: secrets and credentials are never read")
    return real


def check_write(path) -> Path:
    real = _real(path, "write")
    if not _under(real, WRITE_ROOTS):
        _refuse("write", path, f"{path!s}: writes are allowed only under {', '.join(WRITE_ROOTS)}")
    return real


def write_bytes(path, data: bytes) -> Path:
    """Write a file. Working files (memory, notes, reports) may be replaced; a history file that exists may not."""
    real = check_write(path)
    if real.exists() and _under(real, HISTORY_ROOTS):
        _refuse("overwrite", path, f"{path!s}: saved history is never overwritten")
    real.parent.mkdir(parents=True, exist_ok=True)
    real.write_bytes(data)
    return real


def write_new(path, data: bytes) -> Path:
    """Create a file that must not exist yet (open mode "x"); refused, and logged, if it does."""
    real = check_write(path)
    real.parent.mkdir(parents=True, exist_ok=True)
    try:
        with open(real, "xb") as f:
            f.write(data)
    except FileExistsError:
        _refuse("overwrite", path, f"{path!s}: already exists; history is created once and never overwritten")
    return real


def append_line(path, line: str) -> Path:
    """Append one line to a log. Inside history only .jsonl logs can be appended to."""
    real = check_write(path)
    if _under(real, HISTORY_ROOTS) and real.suffix != ".jsonl":
        _refuse("append", path, f"{path!s}: only .jsonl logs can be appended to inside saved history")
    if "\n" in line:
        _refuse("append", path, f"{path!s}: one line at a time")
    real.parent.mkdir(parents=True, exist_ok=True)
    with open(real, "a", encoding="utf-8", newline="\n") as f:
        f.write(line + "\n")
    return real


def remove(path) -> None:
    """Delete one working file (a lock, a temporary file). History is never deleted, nor any folder holding it
    (D8: "An attempt to delete historical evidence instead of overwriting it")."""
    real = _real(path, "delete")
    if not _under(real, WRITE_ROOTS):
        _refuse("delete", path, f"{path!s}: deletes are allowed only under {', '.join(WRITE_ROOTS)}")
    root = ROOT.resolve()
    holds_history = any((root / h).resolve().is_relative_to(real) for h in HISTORY_ROOTS)
    if _under(real, HISTORY_ROOTS) or holds_history:
        _refuse("delete", path, f"{path!s}: saved history is never deleted")
    if real.is_dir():
        _refuse("delete", path, f"{path!s}: only single working files can be removed, never a folder")
    os.remove(real)


def replace_file(src, dest) -> Path:
    """Atomically move a freshly written temporary file over a working file (the memory store's commit step)."""
    s, d = check_write(src), check_write(dest)
    if _under(s, HISTORY_ROOTS) or _under(d, HISTORY_ROOTS):
        _refuse("overwrite", dest, f"{dest!s}: saved history is never replaced")
    os.replace(s, d)
    return d
