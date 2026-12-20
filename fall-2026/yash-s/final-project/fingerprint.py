"""Canonical JSON and its SHA-256 fingerprint (APPROVAL.md section 2).

Canonical form: UTF-8, keys sorted, no insignificant whitespace (separators "," and ":"),
non-ASCII kept as characters. The proposal's fingerprint covers the ENTIRE proposal object: there is
no field outside it, and no fingerprint is stored inside the proposal (the gate always recomputes).
"""
import hashlib
import json


def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode("utf-8")


def fingerprint(obj):
    return hashlib.sha256(canonical(obj)).hexdigest()


def proposal_fingerprint(proposal):
    return fingerprint(proposal)


def item_fingerprint(item):
    return fingerprint(item)
