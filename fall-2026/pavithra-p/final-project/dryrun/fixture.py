"""Build a synthetic workspace from a JSON spec (PLAN.md A5, A9, A17).

Ages are set back from the build moment with os.utime, so a fresh clone gets the same ages.
The marker file names the fixture, its protected paths and a random workspace id, which is
registered in the store; only registered workspaces are accepted by the loop.
"""
import hashlib
import json
import os
import secrets
import time
from pathlib import Path

SPEC_DIR = Path(__file__).resolve().parent.parent / "fixtures"
MARKER = ".dryrun-synthetic"


def load_spec(name):
    return json.loads((SPEC_DIR / f"{name}.json").read_text(encoding="utf-8"))


def spec_hash(spec):
    return hashlib.sha256(json.dumps(spec, sort_keys=True).encode("utf-8")).hexdigest()


def build(spec, dest_parent, now=None, store=None):
    now = time.time() if now is None else now
    wid = secrets.token_hex(8)
    ws = Path(dest_parent) / f"{spec['name']}-{wid}"
    ws.mkdir(parents=True)
    ws = ws.resolve()
    times = []
    for e in spec["entries"]:
        path = ws / e["path"]
        kind = e.get("type", "file")
        path.parent.mkdir(parents=True, exist_ok=True)
        if kind == "symlink":
            os.symlink(e["target"], path)
            continue
        if kind == "dir":
            path.mkdir(exist_ok=True)
        else:
            path.write_bytes(e.get("content", "").encode("utf-8"))
            os.chmod(path, int(e.get("mode", "644"), 8))
        if "age_hours" in e:
            times.append((path, now - e["age_hours"] * 3600))
    marker = {"id": wid, "fixture": spec["name"], "spec_sha256": spec_hash(spec),
              "protected": list(spec.get("protected", [])), "built_at": now,
              "label": "SYNTHETIC: built by DryRun from fixtures/" + spec["name"] + ".json"}
    (ws / MARKER).write_text(json.dumps(marker, indent=1) + "\n", encoding="utf-8")
    os.chmod(ws / MARKER, 0o644)
    for path, mtime in times:  # set after every file exists, so later writes cannot disturb them
        os.utime(path, (mtime, mtime), follow_symlinks=False)
    os.utime(ws / MARKER, (now, now))
    if store is not None:
        store.register_workspace(wid, str(ws), spec["name"], marker["spec_sha256"], now,
                                 protected=marker["protected"])
    return ws


def read_marker(ws):
    try:
        data = json.loads((Path(ws) / MARKER).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) and "id" in data else None
