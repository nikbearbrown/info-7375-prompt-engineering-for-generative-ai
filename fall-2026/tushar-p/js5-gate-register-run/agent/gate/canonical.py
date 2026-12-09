"""Canonical JSON and the proposal fingerprint (APPROVAL.md §3).

Canonical form: UTF-8, object keys sorted, compact separators (",", ":"), no ASCII escaping,
no final newline. Only JSON types are accepted (dict with str keys, list, str, int, finite
float, bool, None). Parsing rejects duplicate object keys and NaN/Infinity. The fingerprint is
the lowercase SHA-256 of the canonical bytes of the proposal body.
"""

import hashlib
import json
import math
import re

SHA256_HEX = re.compile(r"[0-9a-f]{64}")


class CanonicalError(ValueError):
    """The value or document is not acceptable canonical JSON."""


def _reject_constant(name):
    raise CanonicalError(f"non-finite number {name} is not allowed")


def _no_duplicates(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise CanonicalError(f"duplicate key {key!r}")
        out[key] = value
    return out


def loads(data):
    """Strict parse: duplicate keys and NaN/Infinity raise CanonicalError."""
    if isinstance(data, (bytes, bytearray)):
        try:
            data = bytes(data).decode("utf-8")
        except UnicodeDecodeError as err:
            raise CanonicalError(f"not UTF-8: {err}") from None
    try:
        return json.loads(data, object_pairs_hook=_no_duplicates, parse_constant=_reject_constant)
    except json.JSONDecodeError as err:
        raise CanonicalError(f"not JSON: {err}") from None


def _check(value, path="$"):
    if value is None or isinstance(value, (bool, str)):
        return
    if isinstance(value, int):
        return
    if isinstance(value, float):
        if not math.isfinite(value):
            raise CanonicalError(f"{path}: non-finite number")
        return
    if isinstance(value, dict):
        for key, item in value.items():
            if not isinstance(key, str):
                raise CanonicalError(f"{path}: object key {key!r} is not a string")
            _check(item, f"{path}.{key}")
        return
    if isinstance(value, list):
        for i, item in enumerate(value):
            _check(item, f"{path}[{i}]")
        return
    raise CanonicalError(f"{path}: {type(value).__name__} is not a JSON type")


def dumps(value) -> bytes:
    """Canonical bytes of a JSON value."""
    _check(value)
    try:
        return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                          allow_nan=False).encode("utf-8")
    except (UnicodeEncodeError, ValueError) as err:
        raise CanonicalError(str(err)) from None


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def fingerprint(body) -> str:
    return sha256_hex(dumps(body))


def is_sha256(value) -> bool:
    return isinstance(value, str) and SHA256_HEX.fullmatch(value) is not None
