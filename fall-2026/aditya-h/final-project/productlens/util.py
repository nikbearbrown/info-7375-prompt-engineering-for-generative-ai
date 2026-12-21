"""Small shared helpers: hashing, canonical JSON, time, whitespace."""

import hashlib
import json
import re
from datetime import datetime, timezone

WS = re.compile(r"\s+")


def norm_ws(text):
    """Collapse runs of whitespace; the only normalisation quotes are allowed."""
    return WS.sub(" ", text or "").strip()


def canonical(obj):
    """Deterministic JSON used for every hash."""
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def sha256_text(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def sha256_obj(obj):
    return sha256_text(canonical(obj))


def now_utc():
    return datetime.now(timezone.utc)


def iso(dt=None):
    return (dt or now_utc()).isoformat(timespec="seconds")


def parse_iso(text):
    return datetime.fromisoformat(text)
