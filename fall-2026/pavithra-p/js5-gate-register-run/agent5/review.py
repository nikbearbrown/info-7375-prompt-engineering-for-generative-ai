"""P6: my review, in my own Terminal app (APPROVAL.md section 6).

It reads and writes /dev/tty, the terminal I am sitting at, not standard input. A command run through Claude Code's
tool has no terminal, so there the review stops and records nothing. That is a speed bump, not a proof: approvers are
listed, not authenticated (APPROVAL.md section 11).
"""
import time
from datetime import datetime, timezone
from pathlib import Path

from . import canon, gate, paths, proposal as prop


class NoTerminal(Exception):
    pass


class TTY:
    """/dev/tty opened twice, once to read and once to write. One handle opened "r+" in text mode fails on every real
    terminal ("not seekable"); found on 2026-12-13 when my first real review was refused."""

    def __init__(self):
        self.r = open("/dev/tty", "r", encoding="utf-8")
        self.w = open("/dev/tty", "w", encoding="utf-8")

    def write(self, text):
        self.w.write(text)

    def flush(self):
        self.w.flush()

    def readline(self):
        self.w.flush()
        return self.r.readline()


def open_tty():
    try:
        return TTY()
    except OSError:
        return None


def ask(tty, prompt, valid=None):
    while True:
        tty.write(prompt)
        tty.flush()
        line = tty.readline()
        if line == "":
            raise NoTerminal("the terminal closed before an answer; nothing recorded")
        answer = line.strip()
        if valid is None or answer in valid:
            return answer
        tty.write(f"  please answer one of: {', '.join(valid)}\n")


def review(path, root=None, tty=None, now_fn=lambda: datetime.now(timezone.utc), clock=time.monotonic,
           approvers=None):
    """Returns the recorded decision, or None when nothing was recorded (and says why on the terminal)."""
    root = Path(root or paths.ROOT)
    tty = tty or open_tty()
    if tty is None:
        raise NoTerminal("review needs a person at a terminal: /dev/tty could not be opened, so nothing was recorded")
    approvers = approvers or gate.load_approvers(root / "config" / "approvers.json")
    obj, fp, is_canonical = prop.load(path)
    now = now_fn()
    if paths.paused(root):
        tty.write("PAUSED: config/PAUSE exists; nothing can be reviewed or released.\n")
        return None
    if not is_canonical:
        tty.write("REFUSED: the file is not in canonical form, so it is not what was fingerprinted.\n")
        return None
    if obj.get("kind") != "batch":
        tty.write("DEFERRED: this is a parent proposal over my attention budget; review its batches instead.\n")
        return None
    if prop.is_expired(obj, now):
        tty.write(f"EXPIRED: this proposal expired at {obj.get('expires_at')}; it must be rebuilt from a new run.\n")
        return None
    shown_at = clock()
    tty.write(prop.view(obj, fp) + "\n\n")
    name = ask(tty, "Your approver name (as listed in config/approvers.json): ")
    if not gate.may(approvers, name, "approve"):
        tty.write(f"REFUSED: {name!r} is not listed as a person who may decide; nothing recorded.\n")
        return None
    typed = ask(tty, "Type the first 12 characters of the fingerprint shown at the top: ")
    if typed != fp[:12]:
        tty.write("The fingerprint does not match what is on screen; nothing recorded.\n")
        return None
    choices = {}
    for n, item in enumerate(obj["items"], 1):
        a = ask(tty, f"[{n}] {item['title']} | {item['location']}\n    approve, refuse or defer? (a/r/d): ", ("a", "r", "d"))
        choices[item["key"]] = {"a": "approve", "r": "refuse", "d": "defer"}[a]
    note = ask(tty, "A note for the record (optional, Enter to skip): ")
    tty.write("\n".join(f"  {c:7}  {k}" for k, c in choices.items()) + "\n")
    if ask(tty, "Type yes to record this decision, anything else to record nothing: ") != "yes":
        tty.write("Nothing recorded.\n")
        return None
    at = now_fn()
    decision = {
        "decision_id": f"d-{fp[:12]}-{at.strftime('%Y%m%dT%H%M%SZ')}",
        "fingerprint": fp,
        "approver": name,
        "approver_kind": approvers[name]["kind"],
        "at": paths.iso(at),
        "expires_at": gate.decision_expiry(at, obj),
        "items": choices,
        "note": note,
        "scope": obj["scope"],
        "seconds_on_screen": round(clock() - shown_at, 1),
        "entered_via": "/dev/tty",
        "typed_prefix": typed,
    }
    paths.write_bytes(root / "approvals" / "snapshots" / f"{fp}.json", Path(path).read_bytes(), root)
    paths.append_jsonl(root / "approvals" / "decisions.jsonl", decision, root)
    tty.write(f"Recorded {decision['decision_id']}: {sum(c == 'approve' for c in choices.values())} approved, "
              f"valid until {decision['expires_at']}.\n")
    return decision
