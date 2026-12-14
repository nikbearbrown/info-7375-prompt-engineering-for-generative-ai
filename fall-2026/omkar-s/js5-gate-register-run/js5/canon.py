"""Canonical JSON and hashing: the one definition every fingerprint in JS5 uses (APPROVAL.md §3)."""
import hashlib
import json
import re

_WS = re.compile(r"\s+")


def canonical(obj):
    """Sorted keys, no spaces, UTF-8, NaN refused. Same object -> same bytes, on any machine."""
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode("utf-8")


def sha256(obj_or_bytes):
    b = obj_or_bytes if isinstance(obj_or_bytes, bytes) else canonical(obj_or_bytes)
    return hashlib.sha256(b).hexdigest()


def norm(s):
    """Whitespace-collapsed, stripped text. Case is kept: a changed capital is a changed posting."""
    return _WS.sub(" ", str(s or "")).strip()
