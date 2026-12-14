"""The fingerprint (APPROVAL.md section 3): SHA-256 of the canonical JSON of the whole proposal.

Canonical means json.dumps(sort_keys=True, separators=(",", ":"), ensure_ascii=True). A proposal file holds exactly
these bytes and is named by their hash, so `shasum -a 256 proposals/<fp>.json` reproduces the name (MANUAL-01).
"""
import hashlib
import json


def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii")


def sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def fingerprint(obj):
    return sha256_bytes(canonical(obj))


def leaves(obj, prefix=""):
    """{json path: value} for every leaf. A list of postings is keyed by each posting's "key", so removing one posting
    names that posting instead of shifting every later index."""
    out = {}
    if isinstance(obj, dict):
        if not obj:
            out[prefix or "$"] = {}
        for k in sorted(obj):
            out.update(leaves(obj[k], f"{prefix}.{k}" if prefix else k))
    elif isinstance(obj, list):
        if not obj:
            out[prefix or "$"] = []
        keyed = all(isinstance(x, dict) and "key" in x for x in obj) and obj
        for i, x in enumerate(obj):
            out.update(leaves(x, f"{prefix}[{x['key']}]" if keyed else f"{prefix}[{i}]"))
    else:
        out[prefix or "$"] = obj
    return out


def changed_paths(old, new):
    """The JSON paths whose value differs, or that exist on one side only (a STALE result names these)."""
    a, b = leaves(old), leaves(new)
    return sorted(p for p in set(a) | set(b) if a.get(p, "<absent>") != b.get(p, "<absent>"))
