"""Where JS5 keeps its files. The gate writes only under proposals/, approvals/, out/ and drills/."""
import json
import os
import threading
from datetime import datetime, timedelta, timezone
from pathlib import Path

from agent4 import common

ROOT = common.ROOT
PROPOSALS = ROOT / "proposals"
APPROVALS = ROOT / "approvals"
OUT = ROOT / "out"
DRILLS = ROOT / "drills"
PAUSE = ROOT / "config" / "PAUSE"
APPROVERS = ROOT / "config" / "approvers.json"
HOSTS = ROOT / "config" / "hosts.json"
WRITE_DIRS = ("proposals", "approvals", "out", "drills")
WRITE_FILES = ("evalset/results.json", "evalset/results.md")  # the eval run's output; it never writes cases.json

PROPOSAL_HOURS = 48   # a proposal lasts 48 h from its earliest source fetch (APPROVAL.md section 2)
APPROVAL_HOURS = 24   # an approval lasts 24 h from the yes, never past the proposal's expiry
ATTENTION_BUDGET = 4  # my number, PREDICTIONS.md section 5


def iso(dt):
    return dt.astimezone(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def parse_iso(text):
    return datetime.fromisoformat(text.replace("Z", "+00:00"))


def from_stamp(stamp):
    """20261207T015823Z -> datetime (the stamp every raw file name starts with)."""
    return datetime.strptime(stamp, "%Y%m%dT%H%M%SZ").replace(tzinfo=timezone.utc)


def stamp_of_raw(raw_path):
    return from_stamp(Path(raw_path).name[:16])


def plus_hours(dt, hours):
    return dt + timedelta(hours=hours)


def guarded(path, root=None):
    """Refuse a write outside the gate's own folders."""
    root = Path(root or ROOT).resolve()
    rel = Path(path).resolve().relative_to(root)
    if rel.parts[0] not in WRITE_DIRS and rel.as_posix() not in WRITE_FILES:
        raise PermissionError(f"the gate does not write to {rel}")
    return Path(path)


def write_bytes(path, data, root=None):
    path = guarded(path, root)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f"{path.name}.{os.getpid()}.{threading.get_ident()}.tmp")  # unique: two writers never share it
    tmp.write_bytes(data)
    os.replace(tmp, path)
    return path


def append_jsonl(path, record, root=None):
    path = guarded(path, root)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(record, sort_keys=True, ensure_ascii=True) + "\n")


def read_jsonl(path):
    path = Path(path)
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def paused(root=None):
    return (Path(root or ROOT) / "config" / "PAUSE").exists()
