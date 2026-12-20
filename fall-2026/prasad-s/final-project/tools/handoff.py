"""The handoff command (FINAL_CONTRACT.md §3; tests/expected/packet_cases.md K5-K8).

A tool outside the agent, run by me; the agent never calls it. It imports only tools/gate.py from
this folder — never tools/approve.py, never agent/policy.py — so it has no path to approvals.tsv:

    python3.13 tools/handoff.py packets/<file>.md

"Handoff" means exactly: the approved packet's bytes are copied to outbox/<fingerprint>.md and one
receipt line is appended to outbox/receipts.tsv. Nothing leaves this folder; I take it from the
outbox myself.

It reads the packet's bytes once and judges them read-only, by the same rules tools/approve.py
check uses and the way the MCP server's check_approval does: tools/gate.py's evaluate in mode
"check" on those bytes, against the newest approved line in approvals.tsv naming the packet's file.
It never writes approvals.tsv (one writer per file: approvals.tsv only tools/approve.py, outbox/
only this command). Its time is the system clock (system_now); it takes no time argument and
refuses one.

In order:
  1. a time argument, or a missing or unknown argument: refused, nothing written (exit status 2);
  2. no regular file directly in packets/: refused, nothing written (exit status 2);
  3. approvals.tsv cannot be read, or outbox/ is not a plain folder: refused, nothing written;
  4. outbox/<fingerprint>.md already exists: these bytes were handed off before; refused, nothing
     written (exit status 1);
  5. the approval does not count right now (any row fails, or the gate defers or escalates): one
     "held" line is appended to outbox/receipts.tsv — the failed rows, each differing field with
     its approved and presented values, both fingerprints, the time — and nothing else (exit 1).
     A packet with no approved line is held on the record row alone, as check_approval judges it;
  6. otherwise the copy outbox/<fingerprint>.md is created (mode "xb") and one "handed off" line
     is appended (exit status 0).

outbox/receipts.tsv: append-only, created on first use, no header line, nine tab-separated columns —
time (UTC), event (handed off, held), packet (the file name), fingerprint (of the bytes presented),
approved fingerprint (the approval's, empty when none), failed rows, differing fields (JSON: a list
of {"field", "approved", "presented"}), copy (outbox/<fingerprint>.md for a handoff), detail (JSON:
the gate's detail for the failed rows). Stated limit: a stop between creating the copy and
appending its line leaves a copy with no receipt line, and the next attempt is refused at step 4.

It writes only in outbox/ and makes no network request. Standard library only.
"""

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from tools import gate  # noqa: E402

OUTBOX_DIR = "outbox"
RECEIPTS_FILE = "receipts.tsv"
COLUMNS = ("time", "event", "packet", "fingerprint", "approved fingerprint", "failed rows", "differing fields",
           "copy", "detail")
TIME_WORDS = ("time", "now", "at", "clock", "date", "when", "timestamp", "utc", "datetime", "as-of")
NO_TIME = "the handoff takes no time argument; its time is the system clock. Nothing written."
LINE_BREAKS = {"\x85": "\\u0085", " ": "\\u2028", " ": "\\u2029"}


class Refused(Exception):
    """The handoff stops and writes nothing. code is the exit status."""

    def __init__(self, message, code=1):
        super().__init__(message)
        self.code = code


def system_now():
    """The handoff's only clock."""
    return datetime.now(timezone.utc)


def utc_text(moment):
    return moment.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _json(value):
    if not value:
        return ""
    text = json.dumps(value, ensure_ascii=False)
    for char, escape in LINE_BREAKS.items():
        text = text.replace(char, escape)
    return text


def receipt_line(time, event, packet, fingerprint, approved="", failed=(), differing=None, copy="", detail=None):
    cells = [time, event, packet, fingerprint, approved, ", ".join(failed), _json(differing), copy, _json(detail)]
    for cell in cells:
        if any(ch in cell for ch in "\t\n\r") or any(ch in cell for ch in LINE_BREAKS):
            raise Refused("a receipt column holds a tab or a line break, which receipts.tsv cannot keep; nothing written")
    return "\t".join(cells) + "\n"


def _time_argument(argv):
    for token in argv:
        candidates = []
        if token.startswith("-"):
            option, _, value = token.lstrip("-").partition("=")
            if option.lower().replace("_", "-") in TIME_WORDS:
                return token
            candidates.append(value)
        else:
            candidates.append(token)
        for candidate in candidates:
            if candidate:
                try:
                    datetime.fromisoformat(candidate.replace("Z", "+00:00"))
                except ValueError:
                    continue
                return token
    return None


def packet_path(root, given):
    path = Path(given)
    path = path if path.is_absolute() else root / path
    packets = (root / gate.PACKETS_DIR).resolve()
    if path.is_symlink() or not path.is_file() or path.resolve().parent != packets:
        raise Refused(f"no packet file directly in {gate.PACKETS_DIR}/ at {given}; nothing written", code=2)
    return path


def outbox(root):
    folder = root / OUTBOX_DIR
    if folder.is_symlink() or (folder.exists() and not folder.is_dir()):
        raise Refused(f"{OUTBOX_DIR}/ is not a plain folder; nothing written")
    return folder


def append(folder, line):
    folder.mkdir(exist_ok=True)
    with open(folder / RECEIPTS_FILE, "a", encoding="utf-8", newline="") as handle:  # append-only
        handle.write(line)


def hand_off(root, given, stdout):
    path = packet_path(root, given)
    raw = path.read_bytes()  # read once; every check below rests on these bytes
    digest = gate.fingerprint(raw)
    folder = outbox(root)
    copy = folder / f"{digest}.md"
    shown = f"{OUTBOX_DIR}/{digest}.md"
    if copy.exists() or copy.is_symlink():
        raise Refused(f"refused: these bytes were already handed off ({shown} exists); nothing written")
    now = system_now()
    try:
        verdict = gate.evaluate(root, path, now, mode="check", data=raw)  # read-only: approvals.tsv is never written
    except gate.RecordError as exc:
        raise Refused(f"refused: cannot read {gate.APPROVALS_FILE}: {exc}; nothing written", code=2) from exc
    approved = verdict.approval.fingerprint if verdict.approval else ""
    if verdict.outcome != "counts":
        receipt = verdict.detail.get("receipt") or {}
        detail = {key: value for key, value in verdict.detail.items() if key != "receipt"}
        if verdict.outcome != "refused":
            detail["answer"] = verdict.outcome
        append(folder, receipt_line(utc_text(now), "held", path.name, digest, approved, verdict.failed,
                                    receipt.get("differing fields"), "", detail))
        stdout.write(f"held: the approval does not count ({verdict.outcome}); failed rows: "
                     f"{', '.join(verdict.failed) or 'none'}; receipt appended to {OUTBOX_DIR}/{RECEIPTS_FILE}; "
                     "nothing handed off\n")
        return 1
    line = receipt_line(utc_text(now), "handed off", path.name, digest, approved, copy=shown)
    folder.mkdir(exist_ok=True)
    try:
        with open(copy, "xb") as handle:  # create-only: the same bytes are never handed off twice
            handle.write(raw)
    except FileExistsError as exc:
        raise Refused(f"refused: {shown} appeared while handing off; nothing written") from exc
    append(folder, line)
    stdout.write(f"handed off: {path.name} ({digest}) to {shown} at {utc_text(now)}; receipt appended to "
                 f"{OUTBOX_DIR}/{RECEIPTS_FILE}\n")
    return 0


def main(argv=None, stdout=None):
    argv = sys.argv[1:] if argv is None else list(argv)
    stdout = stdout or sys.stdout
    token = _time_argument(argv)
    if token is not None:
        stdout.write(f"refused: {token!r}: {NO_TIME}\n")
        return 2
    parser = argparse.ArgumentParser(prog="tools/handoff.py", description="The handoff command (FINAL_CONTRACT.md §3).")
    parser.add_argument("packet", help="the packet file, directly in packets/")
    parser.add_argument("--root", default=str(_ROOT), help="the project folder (default: this tool's folder's parent)")
    args = parser.parse_args(argv)
    root = Path(args.root).resolve()
    try:
        return hand_off(root, args.packet, stdout)
    except Refused as exc:
        message = str(exc)
        stdout.write((message if message.startswith("refused: ") else f"refused: {message}") + "\n")
        return exc.code


if __name__ == "__main__":
    sys.exit(main())
