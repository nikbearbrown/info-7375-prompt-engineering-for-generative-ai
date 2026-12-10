"""Canonical serialization and the content fingerprint (APPROVAL.md §3, Ch13 L74-106)."""
from __future__ import annotations

import hashlib
import json

FINGERPRINT_EXCLUDED = ("fingerprint",)   # the only key left out: the digest cannot contain itself


def canonical(obj) -> bytes:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha256_file(path) -> str:
    with open(path, "rb") as f:
        return sha256_bytes(f.read())


def proposal_core(proposal: dict) -> dict:
    """The WHOLE proposal minus the fingerprint field. Never a list of named fields (Ch13 L211 wrong version 1)."""
    return {k: v for k, v in proposal.items() if k not in FINGERPRINT_EXCLUDED}


def fingerprint(proposal: dict) -> str:
    return sha256_bytes(canonical(proposal_core(proposal)))
