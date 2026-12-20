"""What the JS5 gate shares: the folder, APPROVAL.md's numbers, canonical JSON, hashes and times."""

import hashlib
import json
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

APPROVER = "Varnika M"          # APPROVAL.md section 2: the only person who may decide
BUDGET = 10                      # section 6: one review covers at most 10 postings
EXPIRY = timedelta(hours=24)     # section 1: expires_at = created_at + 24 hours
ALLOWED_BOARDS = ("greenhouse/anthropic", "lever/palantir", "ashby/linear")  # section 1, the allow-listed three
PERSONA = Path("persona") / "aarav-patel.resume.example.json"
FILTER = "FILTER.md v1.1 (JS3)"
DECISIONS = ("approve", "refuse", "defer", "escalate")


def canonical(value):
    """Keys sorted, no extra spaces, UTF-8 (APPROVAL.md section 3)."""
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def now_utc():
    return datetime.now(timezone.utc).replace(microsecond=0)


def iso(moment):
    return moment.astimezone(timezone.utc).isoformat(timespec="seconds")


def parse_time(text):
    return datetime.fromisoformat(text.replace("Z", "+00:00"))


def run_time(run_id):
    """JS2's run ids are UTC start times: 2026-12-14T004551Z."""
    return datetime.strptime(run_id, "%Y-%m-%dT%H%M%SZ").replace(tzinfo=timezone.utc)


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def append_log(root, entry):
    path = Path(root) / "state" / "gate-log.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False, sort_keys=True) + "\n")
