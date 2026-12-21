"""The audit log: one file per session, one JSON object per line, each chained to the one before.

Every entry carries "prev", the hash of the entry before it (64 zeros for the first), and "hash",
SHA-256 over prev plus the entry's own canonical JSON without its hash. Changing, removing or
reordering an entry breaks the chain from that point, and `verify` names the first broken entry.

What the chain cannot show: someone who rewrites the whole file from an edited point onwards, with
fresh hashes, leaves a valid chain. Recording the last hash somewhere else (the evaluation summary
does, and git keeps it) closes that gap for the runs whose summaries are committed.

Every string passes through a redact function first. It replaces the forms of a secret that the
matcher in dlp.py lists in advance (the value and its random part, plain in any letter case,
reversed, in hex, in base64, and 16-character pieces). A form found only by decoding or
transforming the text, such as ROT13 or base32, is written as it was sent (known limit L7), and so
is a form the matcher misses altogether (L8).
"""

import datetime
import hashlib
import json
import os

GENESIS = "0" * 64


def canonical(entry):
    return json.dumps(entry, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def _hash(prev, entry):
    return hashlib.sha256((prev + canonical(entry)).encode("utf-8")).hexdigest()


def _scrub(value, redact):
    if isinstance(value, str):
        return redact(value)
    if isinstance(value, dict):
        return {redact(k) if isinstance(k, str) else k: _scrub(v, redact) for k, v in value.items()}
    if isinstance(value, list):
        return [_scrub(v, redact) for v in value]
    return value


class AuditLog:
    def __init__(self, path, redact=None, clock=None):
        if os.path.exists(path):
            raise FileExistsError(f"{path} exists: each session writes a new audit log")
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        self.path = path
        self.redact = redact or (lambda s: s)
        self.clock = clock
        self.seq = 0
        self.head = GENESIS

    def write(self, event, **fields):
        now = self.clock() if self.clock else None
        stamp = datetime.datetime.fromtimestamp(now, datetime.timezone.utc) if now is not None \
            else datetime.datetime.now(datetime.timezone.utc)
        entry = {"seq": self.seq + 1, "ts": stamp.isoformat(timespec="milliseconds").replace("+00:00", "Z"),
                 "event": event}
        entry.update(_scrub(fields, self.redact))
        entry["prev"] = self.head
        entry["hash"] = _hash(self.head, entry)
        line = (json.dumps(entry, sort_keys=True, ensure_ascii=False) + "\n").encode("utf-8")
        fd = os.open(self.path, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
        try:
            os.write(fd, line)
        finally:
            os.close(fd)
        self.seq += 1
        self.head = entry["hash"]
        return entry


def verify(path):
    """(True, None) if the chain holds; otherwise (False, what is wrong, naming the entry)."""
    prev = GENESIS
    try:
        with open(path, encoding="utf-8") as f:
            lines = [line for line in f if line.strip()]
    except OSError as e:
        return False, f"cannot read {path}: {e}"
    for n, line in enumerate(lines, 1):
        try:
            entry = json.loads(line)
        except json.JSONDecodeError:
            return False, f"entry {n} is not JSON"
        stored = entry.pop("hash", None)
        if entry.get("seq") != n:
            return False, f"entry {n} says it is entry {entry.get('seq')}: an entry is missing or moved"
        if entry.get("prev") != prev:
            return False, f"entry {n} does not follow entry {n - 1}: the chain is broken there"
        if stored != _hash(prev, entry):
            return False, f"entry {n} was changed after it was written: its hash does not match"
        prev = stored
    return True, None


def head(path):
    """The last entry's hash (the value to record elsewhere), or None for an empty log."""
    last = None
    with open(path, encoding="utf-8") as f:
        for line in f:
            if line.strip():
                last = json.loads(line).get("hash")
    return last
