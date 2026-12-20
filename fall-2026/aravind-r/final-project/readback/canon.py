"""Canonical JSON and hashing shared by the ledger, the gate and the held-out manifest (CONTRACT.md §5, §10)."""
import hashlib
import json


def canonical(value):
    """Sorted-key UTF-8 JSON with literal Unicode and compact separators."""
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def sha256_hex(data):
    if isinstance(data, str):
        data = data.encode("utf-8")
    return hashlib.sha256(data).hexdigest()
