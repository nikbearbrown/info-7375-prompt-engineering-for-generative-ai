"""Canonical encoding and the proposal fingerprint (APPROVAL.md section 5).

fingerprint(P) = sha256 hex of json.dumps(P, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
encoded as UTF-8, after NFC-normalizing every string. Only str/int/bool/None/list/dict with str keys
are allowed. Floats are refused, so number formatting cannot drift.
"""
import hashlib
import json
import unicodedata


class CanonError(ValueError):
    pass


def normalize(obj, path="$"):
    """Return a copy with every string NFC-normalized; refuse types the canonical form does not define."""
    if isinstance(obj, bool) or obj is None:
        return obj
    if isinstance(obj, int):
        return obj
    if isinstance(obj, float):
        raise CanonError(f"{path}: floats are not allowed in a proposal (number formatting is not canonical)")
    if isinstance(obj, str):
        return unicodedata.normalize("NFC", obj)
    if isinstance(obj, list):
        return [normalize(v, f"{path}[{i}]") for i, v in enumerate(obj)]
    if isinstance(obj, dict):
        out = {}
        for k, v in obj.items():
            if not isinstance(k, str):
                raise CanonError(f"{path}: non-string key {k!r}")
            nk = unicodedata.normalize("NFC", k)
            if nk in out:
                raise CanonError(f"{path}: two keys normalize to {nk!r}")
            out[nk] = normalize(v, f"{path}.{nk}")
        return out
    raise CanonError(f"{path}: type {type(obj).__name__} is not allowed")


def canonical_bytes(obj):
    return json.dumps(normalize(obj), sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def fingerprint(obj):
    return hashlib.sha256(canonical_bytes(obj)).hexdigest()


def leaves(obj, path="$"):
    """(path, value) for every scalar leaf, in a stable order."""
    if isinstance(obj, dict):
        for k in sorted(obj):
            yield from leaves(obj[k], f"{path}.{k}")
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from leaves(v, f"{path}[{i}]")
    else:
        yield path, obj


def diff_paths(a, b):
    """Every JSON path whose value differs between two proposals (added, removed or changed)."""
    la, lb = dict(leaves(normalize(a))), dict(leaves(normalize(b)))
    out = []
    for p in sorted(set(la) | set(lb)):
        if p not in la:
            out.append({"path": p, "change": "added", "new": lb[p]})
        elif p not in lb:
            out.append({"path": p, "change": "removed", "old": la[p]})
        elif la[p] != lb[p] or type(la[p]) is not type(lb[p]):
            out.append({"path": p, "change": "changed", "old": la[p], "new": lb[p]})
    return out


def dump(obj):
    """Readable, deterministic JSON for files on disk (not the canonical bytes)."""
    return json.dumps(normalize(obj), sort_keys=True, indent=1, ensure_ascii=False) + "\n"
