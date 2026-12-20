"""Small shared helpers: hashing, JSON files (written only through policy.check_write), clocks, keys."""
import datetime as dt
import hashlib
import json
import os
import re
import tempfile
import time
from pathlib import Path

from sponsorscout import policy

ROOT = Path(__file__).resolve().parent.parent


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha256_text(s: str) -> str:
    return sha256_bytes(s.encode("utf-8"))


def sha256_file(path) -> str:
    return sha256_bytes(Path(path).read_bytes())


def canonical(obj) -> str:
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def company_key(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", (name or "").lower()).strip("-")[:80] or "company"


# Windows: a virus scanner or file watcher can hold a just-written file open for a moment, and replacing it then
# fails with "Access is denied" (live-1 and live-2, 2026-12-20). Retry for up to about 10 seconds before giving up.
RETRIES = 40
RETRY_SLEEP = 0.25


def _retry(fn):
    for i in range(RETRIES):
        try:
            return fn()
        except PermissionError:
            if i == RETRIES - 1:
                raise
            time.sleep(RETRY_SLEEP)


def write_bytes(path, data: bytes, out_root) -> Path:
    p = policy.check_write(path, out_root)
    p.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=p.parent, prefix=".tmp-")
    with os.fdopen(fd, "wb") as f:
        f.write(data)
    try:
        _retry(lambda: os.replace(tmp, p))
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)
    return p


def write_json(path, obj, out_root) -> Path:
    return write_bytes(path, (json.dumps(obj, indent=1, ensure_ascii=False) + "\n").encode("utf-8"), out_root)


def append_jsonl(path, obj, out_root) -> None:
    p = policy.check_write(path, out_root)
    p.parent.mkdir(parents=True, exist_ok=True)
    line = json.dumps(obj, ensure_ascii=False) + "\n"

    def append():
        with p.open("a", encoding="utf-8") as f:
            f.write(line)
    _retry(append)


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def read_jsonl(path) -> list:
    p = Path(path)
    if not p.exists():
        return []
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]


class Clock:
    """Real time. Tests use FakeClock with the same three methods."""
    def now(self) -> dt.datetime:
        return dt.datetime.now(dt.timezone.utc)

    def mono(self) -> float:
        return time.monotonic()

    def sleep(self, s: float) -> None:
        if s > 0:
            time.sleep(s)


class FakeClock:
    def __init__(self, now: dt.datetime | None = None):
        self._now = now or dt.datetime(2026, 12, 19, 12, 0, tzinfo=dt.timezone.utc)
        self._mono = 0.0

    def now(self):
        return self._now + dt.timedelta(seconds=self._mono)

    def mono(self):
        return self._mono

    def sleep(self, s):
        self.advance(s)

    def advance(self, s):
        self._mono += max(0.0, s)


def iso(t: dt.datetime) -> str:
    return t.astimezone(dt.timezone.utc).isoformat(timespec="seconds")
