"""Fingerprints (APPROVAL.md section 3).

A batch fingerprint is sha256 over canonical JSON of {scope, expires_at, items}:
keys sorted, items sorted by uid, no whitespace. Each item also gets its own
hash so a changed fingerprint can be traced to the item that changed.
"""

from __future__ import annotations

import hashlib
import json


def canonical(obj) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def sha(text: str) -> str:
    return hashlib.sha256((text or "").encode("utf-8")).hexdigest()


def item_hash(item: dict) -> str:
    return sha(canonical(item))


def batch(scope: dict, expires_at: str, items: list[dict]) -> tuple[str, dict]:
    """(fingerprint, {uid: item_hash})."""
    ordered = sorted(items, key=lambda i: i["uid"])
    hashes = {i["uid"]: item_hash(i) for i in ordered}
    fp = sha(canonical({"scope": scope, "expires_at": expires_at, "items": ordered}))
    return fp, hashes


def changed(old: dict, new: dict) -> list[str]:
    """uids whose hash differs, or that are in only one of the two."""
    return sorted(u for u in set(old) | set(new) if old.get(u) != new.get(u))
