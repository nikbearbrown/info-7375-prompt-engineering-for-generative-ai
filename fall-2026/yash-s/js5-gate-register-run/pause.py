#!/usr/bin/env python3
"""Fail-closed pause (REGISTER.md, Owners; packet/gates.md, gate PA).

While `config/PAUSED` exists, or if the pause state cannot be read, every entry point that runs a
supervised run, processes an approval or changes the shortlist refuses, by calling
`require_not_paused()` first. Each pause and each resume by the sole owner is appended to
`config/pause-log.jsonl`. Removing the file by hand resumes nothing that is recorded: only
`resume` logs an authorized resumption.

    python3 pause.py status
    python3 pause.py pause  --by "Yash Saraf" --reason "<why>"
    python3 pause.py resume --by "Yash Saraf" --reason "<why>"
"""
import argparse
import datetime
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


class Paused(Exception):
    """Raised when the system is paused, or when the pause state cannot be read (fail-closed)."""


def now_utc():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def paths(root=HERE):
    root = Path(root)
    return root / "config", root / "config" / "PAUSED", root / "config" / "pause-log.jsonl"


def owner(root=HERE):
    cfg, _, _ = paths(root)
    return json.loads((cfg / "gate.json").read_text(encoding="utf-8"))["owner"]


def state(root=HERE):
    """'running' only if the config folder is readable and PAUSED does not exist. Anything else is paused."""
    cfg, paused, _ = paths(root)
    try:
        if not cfg.is_dir():
            return "unreadable", f"{cfg.name}/ is missing or not a folder"
        os.listdir(cfg)
        if os.path.lexists(paused):
            try:
                detail = paused.read_text(encoding="utf-8")
            except OSError as e:
                detail = f"(cannot read: {e})"
            return "paused", detail
        return "running", ""
    except OSError as e:
        return "unreadable", str(e)


def require_not_paused(root=HERE):
    s, detail = state(root)
    if s == "paused":
        raise Paused(f"paused: config/PAUSED exists ({detail.strip()[:200]})")
    if s != "running":
        raise Paused(f"paused (fail-closed): the pause state cannot be read: {detail}")


def _log(root, rec):
    _, _, log = paths(root)
    fd = os.open(log, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o644)
    try:
        os.write(fd, (json.dumps(rec, sort_keys=True) + "\n").encode("utf-8"))
        os.fsync(fd)
    finally:
        os.close(fd)


def pause(by, reason, root=HERE, now=None):
    if by != owner(root):
        raise PermissionError(f"only the owner may pause; {by!r} is not the owner")
    _, paused, _ = paths(root)
    rec = {"event": "pause", "by": by, "at": now or now_utc(), "reason": reason}
    with open(paused, "x", encoding="utf-8") as f:          # create-only: pausing twice is an error
        f.write(json.dumps(rec, sort_keys=True) + "\n")
    _log(root, rec)
    return rec


def resume(by, reason, root=HERE, now=None):
    if by != owner(root):
        raise PermissionError(f"only the owner may resume; {by!r} is not the owner")
    _, paused, _ = paths(root)
    if not os.path.lexists(paused):
        raise FileNotFoundError("not paused: there is no config/PAUSED")
    rec = {"event": "resume", "by": by, "at": now or now_utc(), "reason": reason,
           "pause_record": paused.read_text(encoding="utf-8").strip()}
    _log(root, rec)                                          # logged first: if removal fails, it stays paused
    paused.unlink()
    return rec


def main(argv=None):
    ap = argparse.ArgumentParser(description="Pause and resume (fail-closed).")
    ap.add_argument("action", choices=["status", "pause", "resume"])
    ap.add_argument("--by")
    ap.add_argument("--reason", default="")
    a = ap.parse_args(argv)
    if a.action == "status":
        s, detail = state()
        print(s, detail.strip())
        return 0 if s == "running" else 1
    if not a.by or not a.reason:
        ap.error("pause and resume need --by and --reason")
    try:
        rec = (pause if a.action == "pause" else resume)(a.by, a.reason)
    except (PermissionError, FileExistsError, FileNotFoundError) as e:
        print(f"REFUSED: {e}", file=sys.stderr)
        return 2
    print(json.dumps(rec))
    return 0


if __name__ == "__main__":
    sys.exit(main())
