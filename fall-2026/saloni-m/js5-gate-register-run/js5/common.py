"""Shared paths and small helpers for JS5 (new code, 2026-12-13)."""
import datetime as dt
import hashlib
import json
import os

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(HERE, "out")
CONFIG = os.path.join(HERE, "config")
PAUSE_FILE = os.path.join(CONFIG, "PAUSED")


def utcnow():
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0)


def iso(t):
    return t.astimezone(dt.timezone.utc).isoformat(timespec="seconds")


def parse_iso(s):
    return dt.datetime.fromisoformat(s)


def stamp(t=None):
    return (t or utcnow()).strftime("%Y%m%dT%H%M%SZ")


def load_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def config(name):
    return load_json(os.path.join(CONFIG, name + ".json"))


def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def sha256_file(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def dumps(obj):
    return (json.dumps(obj, indent=1, ensure_ascii=False) + "\n").encode("utf-8")


def paused(pause_file=PAUSE_FILE):
    """REGISTER.md 'Owners': if config/PAUSED exists the agent proposes nothing and no approval counts."""
    if os.path.exists(pause_file):
        with open(pause_file, encoding="utf-8") as f:
            return f.read().strip() or "paused (config/PAUSED exists)"
    return None


def make_policy():
    from js5.policy import Policy
    src = config("sources")
    return Policy(HERE, OUT, src["allowed_hosts"], allowed_paths=src.get("allowed_paths"))
