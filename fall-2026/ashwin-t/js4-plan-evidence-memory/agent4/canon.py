"""Canonical JSON bytes and hashes (PLAN.md section 2, "Serialization and locking").

Canonical within this project only: UTF-8, sorted keys, compact separators, ensure_ascii=False,
allow_nan=False. It is not a universal JSON canonicalization standard.
"""
from __future__ import annotations

import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path


def canonical_bytes(obj) -> bytes:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                      allow_nan=False).encode("utf-8")


def doc_hash(obj) -> str:
    return hashlib.sha256(canonical_bytes(obj)).hexdigest()


def bytes_hash(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def file_hash(path) -> str:
    return bytes_hash(Path(path).read_bytes())


def pretty_bytes(obj) -> bytes:
    """What is written to disk for people to read. Hashes are always taken over canonical_bytes."""
    return (json.dumps(obj, sort_keys=True, indent=1, ensure_ascii=False, allow_nan=False) + "\n").encode("utf-8")


def write_json(path, obj) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    tmp.write_bytes(pretty_bytes(obj))
    os.replace(tmp, path)


def append_jsonl(path, obj) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "ab") as fh:
        fh.write(canonical_bytes(obj) + b"\n")


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
