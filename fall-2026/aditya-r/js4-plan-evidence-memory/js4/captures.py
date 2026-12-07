"""Saved board responses: find a capture's record, re-hash its body, refuse a mismatch (PLAN E3, E6).

A capture is described either by raw/CAPTURES.json (the JS1/JS2 captures, copied from JS3) or by a
sidecar `<file>.meta.json` written at capture time (JS4 live captures, constructed test inputs).
A file with neither is refused: an unlabeled capture is never read.
"""
import gzip
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SIDECAR_KEYS = ("file", "provider", "board", "observed_utc", "status", "body_sha256", "origin")


class CaptureError(Exception):
    pass


def _manifest(root):
    p = Path(root) / "raw" / "CAPTURES.json"
    if not p.exists():
        return {}
    out = {}
    for c in json.loads(p.read_text(encoding="utf-8"))["captures"]:
        out[c["file"]] = {"file": c["file"], "provider": c["provider"], "board": c["board"],
                          "observed_utc": c["captured_utc"], "status": c["status"],
                          "body_sha256": c["body_sha256"], "origin": c["collector"]}
    return out


def meta_for(root, rel):
    m = _manifest(root).get(rel)
    if m:
        return m
    side = Path(root) / (rel + ".meta.json")
    if not side.exists():
        raise CaptureError(f"{rel}: no CAPTURES.json entry and no sidecar; refusing an unlabeled capture")
    m = json.loads(side.read_text(encoding="utf-8"))
    missing = [k for k in SIDECAR_KEYS if k not in m]
    if missing or m["file"] != rel:
        raise CaptureError(f"{side}: sidecar lacks {missing} or names another file")
    return m


def load_file(root, rel):
    """Return {meta, body (uncompressed bytes), sha256, rel, capture_id}. Raises CaptureError on a hash mismatch.

    capture_id = sha256(file, observed_utc, body sha256). Two captures made at different times can have
    byte-identical bodies (an unchanged board); they are still two observations, so the body hash alone
    cannot be the key."""
    meta = meta_for(root, rel)
    raw = (Path(root) / rel).read_bytes()
    body = gzip.decompress(raw) if raw[:2] == b"\x1f\x8b" else raw
    sha = hashlib.sha256(body).hexdigest()
    if sha != meta["body_sha256"]:
        raise CaptureError(f"{rel}: body sha256 {sha} differs from the recorded {meta['body_sha256']}")
    cid = hashlib.sha256(f"{rel}\n{meta['observed_utc']}\n{sha}".encode()).hexdigest()
    return {"meta": meta, "body": body, "sha256": sha, "rel": rel, "capture_id": cid}


def board_captures(root):
    """Every board capture on disk (manifest + raw/live sidecars), sorted by original observation time."""
    root = Path(root)
    found = list(_manifest(root).values())
    live = root / "raw" / "live"
    if live.exists():
        for side in sorted(live.glob("*.json.gz.meta.json")):
            found.append(json.loads(side.read_text(encoding="utf-8")))
    return sorted(found, key=lambda m: (m["observed_utc"], m["file"]))
