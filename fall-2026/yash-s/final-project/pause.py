#!/usr/bin/env python3
"""Fail-closed pause (CONTRACT.md C11.4, A8, P2, P5).

ADAPTED from JS5 js5-gate-register-run/pause.py (commit 8a946392, sha256 9685b08d4d03...) by Claude Code,
2026-12-16. What changed, and why:
  * The pause LOG now decides, as well as the file (fixes JS5 F10). If the log's last event is "pause"
    and config/PAUSED is missing, the file was deleted without a logged resume: the system STAYS paused
    and says so. A PAUSED file with no logged pause also counts as paused.
  * Resuming needs a name on the approver list (config/approvers.json, C1.1) and a reason that passes
    the C4.3 rule (reasons.py): at least 20 characters after trimming (P5).
  * Pausing, like resuming, needs a name on the approver list (CONTRACT AM12, 2026-12-17). Before that
    amendment anyone could pause. If config/approvers.json cannot be read, no one can pause or resume.
  * command() returns a result instead of only printing, so the tests run the same command code.

While paused, nothing runs: every entry point that decides, adds or changes anything calls state()
or require_not_paused() first, and treats anything other than "running" as paused.

    python3 -B pause.py status
    python3 -B pause.py pause  --by "Yash Saraf" [--reason "<why>"]
    python3 -B pause.py resume --by "Yash Saraf" --reason "<at least 20 characters>"
"""
import argparse
import datetime
import json
import os
import sys
from pathlib import Path

import reasons as REASONS

HERE = Path(__file__).resolve().parent


class Paused(Exception):
    """Raised when the system is paused, or when the pause state cannot be read (fail-closed)."""


class PauseRefused(Exception):
    """A pause or resume command that was refused. `code` is a CONTRACT section 14 reason code, or None."""

    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


def now_utc():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def paths(root=HERE):
    root = Path(root)
    return root / "config", root / "config" / "PAUSED", root / "config" / "pause-log.jsonl"


def last_logged_event(root=HERE):
    """'pause', 'resume' or None (no log yet). A line that does not parse raises ValueError (fail-closed)."""
    _, _, log = paths(root)
    if not os.path.lexists(log):
        return None
    last = None
    for line in log.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        event = json.loads(line).get("event")
        if event not in ("pause", "resume"):
            raise ValueError(f"unexpected pause-log event {event!r}")
        last = event
    return last


def state(root=HERE):
    """('running', '') only if config/ is readable, the log parses, PAUSED does not exist, and the log's last
    event is not 'pause'. Anything else is ('paused', why) or ('unreadable', why), and both mean paused."""
    cfg, paused, _ = paths(root)
    try:
        if not cfg.is_dir():
            return "unreadable", f"{cfg.name}/ is missing or not a folder"
        os.listdir(cfg)
        logged = last_logged_event(root)
        file_exists = os.path.lexists(paused)
    except (OSError, ValueError) as e:
        return "unreadable", f"the pause state cannot be read: {e}"
    if file_exists and logged == "pause":
        try:
            return "paused", paused.read_text(encoding="utf-8").strip()
        except OSError as e:
            return "paused", f"config/PAUSED exists (cannot read it: {e})"
    if file_exists:
        return "paused", "config/PAUSED exists, but the pause log records no pause (was it created by hand?)"
    if logged == "pause":
        return "paused", ("the pause log says paused, but config/PAUSED is missing: it was deleted without a "
                          "logged resume, so the system stays paused (CONTRACT C11.4)")
    return "running", ""


def require_not_paused(root=HERE):
    s, detail = state(root)
    if s != "running":
        raise Paused(f"{s}: {detail}")


def _log(root, rec):
    _, _, log = paths(root)
    fd = os.open(log, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o644)
    try:
        os.write(fd, (json.dumps(rec, sort_keys=True, ensure_ascii=False) + "\n").encode("utf-8"))
        os.fsync(fd)
    finally:
        os.close(fd)


def pause(by, reason="", root=HERE, now=None, via="command"):
    if not isinstance(by, str) or not by.strip():
        raise PauseRefused(None, "pausing needs --by with a name")
    if by not in REASONS.allowed_approvers(root):                             # AM12
        raise PauseRefused("approver_not_allowed", f"{by!r} is not on the approver list (config/approvers.json)")
    cfg, paused, _ = paths(root)
    cfg.mkdir(parents=True, exist_ok=True)
    rec = {"event": "pause", "by": by, "at": now or now_utc(), "reason": reason or "", "via": via}
    try:
        with open(paused, "x", encoding="utf-8") as f:        # create-only: pausing twice is refused
            f.write(json.dumps(rec, sort_keys=True, ensure_ascii=False) + "\n")
    except FileExistsError:
        raise PauseRefused(None, "already paused: config/PAUSED exists")
    _log(root, rec)                                            # if this fails, the file alone keeps it paused
    return rec


def resume(by, reason, root=HERE, now=None):
    if by not in REASONS.allowed_approvers(root):
        raise PauseRefused("approver_not_allowed", f"{by!r} is not on the approver list (config/approvers.json)")
    problem = REASONS.reason_problem(reason)
    if problem:
        raise PauseRefused(problem, f"resuming needs a reason of at least {REASONS.MIN_REASON_CHARS} characters ({problem})")
    s, detail = state(root)
    if s == "running":
        raise PauseRefused(None, "not paused: there is nothing to resume")
    if s == "unreadable":
        raise PauseRefused(None, f"the pause state cannot be read, so it cannot be resumed safely: {detail}")
    _, paused, _ = paths(root)
    try:
        pause_record = paused.read_text(encoding="utf-8").strip() if os.path.lexists(paused) else None
    except OSError:
        pause_record = None
    rec = {"event": "resume", "by": by, "at": now or now_utc(), "reason": reason, "via": "command",
           "pause_file": "present" if pause_record is not None else "missing", "pause_record": pause_record}
    _log(root, rec)                                            # logged first: if removal fails, it stays paused
    if os.path.lexists(paused):
        paused.unlink()
    return rec


def command(argv, root=HERE, now=None):
    """Run one pause command. Returns {"exit": 0|1|2, "code": reason code or None, "message": str, "record": dict|None}."""
    ap = argparse.ArgumentParser(prog="pause.py", description="Pause and resume (fail-closed).")
    ap.add_argument("action", choices=["status", "pause", "resume"])
    ap.add_argument("--by")
    ap.add_argument("--reason", default="")
    a = ap.parse_args(argv)
    if a.action == "status":
        s, detail = state(root)
        return {"exit": 0 if s == "running" else 1, "code": None, "message": f"{s} {detail}".strip(), "record": None}
    if not a.by:
        return {"exit": 2, "code": None, "message": "REFUSED: --by is required", "record": None}
    try:
        if a.action == "pause":
            rec = pause(a.by, a.reason, root=root, now=now)
        else:
            rec = resume(a.by, a.reason, root=root, now=now)
    except PauseRefused as e:
        return {"exit": 2, "code": e.code, "message": f"REFUSED: {e}", "record": None}
    return {"exit": 0, "code": None, "message": json.dumps(rec, ensure_ascii=False), "record": rec}


def main(argv=None):
    out = command(sys.argv[1:] if argv is None else argv)
    print(out["message"], file=sys.stderr if out["exit"] == 2 else sys.stdout)
    return out["exit"]


if __name__ == "__main__":
    sys.exit(main())
