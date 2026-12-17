"""A manifest of every entry under a workspace root, read with lstat (links are never followed).
Used before and after the sandbox run. The post-apply check does NOT use this module (verify.py)."""
import hashlib
import os
import stat
from pathlib import Path


def _sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(65536), b""):
            h.update(block)
    return h.hexdigest()


def snapshot(root):
    root = Path(root)
    out = {}

    def walk(directory, prefix):
        with os.scandir(directory) as it:
            entries = sorted(it, key=lambda e: e.name)
        for entry in entries:
            rel = prefix + entry.name
            st = entry.stat(follow_symlinks=False)
            if stat.S_ISLNK(st.st_mode):
                out[rel] = {"type": "symlink", "target": os.readlink(entry.path), "mode": None, "sha256": None,
                            "size": None, "mtime": None}
            elif stat.S_ISDIR(st.st_mode):
                out[rel] = {"type": "dir", "target": None, "mode": stat.S_IMODE(st.st_mode), "sha256": None,
                            "size": None, "mtime": None}
                walk(entry.path, rel + "/")
            elif stat.S_ISREG(st.st_mode):
                out[rel] = {"type": "file", "target": None, "mode": stat.S_IMODE(st.st_mode),
                            "sha256": _sha256(entry.path), "size": st.st_size, "mtime": st.st_mtime}
            else:
                out[rel] = {"type": "other", "target": None, "mode": stat.S_IMODE(st.st_mode), "sha256": None,
                            "size": None, "mtime": None}

    walk(root, "")
    return out


def manifest_hash(manifest):
    """Hash of a manifest without times (times are not scored, cases/SCORING.md 1.5)."""
    import json
    keep = {p: [e["type"], e["sha256"], e["mode"], e["target"]] for p, e in manifest.items()}
    return hashlib.sha256(json.dumps(keep, sort_keys=True).encode("utf-8")).hexdigest()
