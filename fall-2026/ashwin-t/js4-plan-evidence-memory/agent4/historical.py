"""An evidence-only historical memory built from JS1's klaviyo state (PLAN.md section 7, "Fresh-is-not-true").

Source: fall-2026/ashwin-t/js1-contract-and-watch/state/seen_ids.json, unchanged since JS1's commit d95f05e and
copied byte-for-byte into historical/js1-klaviyo-2026-10-31/source-seen_ids.json. It holds ids only: no title, no
text, and no past liveness check. Each id is labeled "remembered-seen", observed at or before JS1's last
successful run. This memory never becomes live state; runs only read it.
"""
from __future__ import annotations

import json
from pathlib import Path

from . import schema
from .canon import file_hash
from .store import VersionedStore

SRC_IN_REPO = "../js1-contract-and-watch/state/seen_ids.json"
DIR = "historical/js1-klaviyo-2026-10-31"


def import_js1(root: Path) -> int:
    root = Path(root)
    dest = root / DIR / "source-seen_ids.json"
    src = root / SRC_IN_REPO
    if not dest.exists():
        if not src.exists():
            print(f"missing {src}; the zip already contains {dest} if it was imported")
            return 2
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(src.read_bytes())
    data = json.loads(dest.read_text())
    assert data["board"] == "klaviyo" and data["schema_version"] == 1
    when = data["last_successful_run"]
    sha = file_hash(dest)
    ref = {"run_id": "js1-" + when.replace(":", "-"), "mode": "historical", "observed_utc": when, "source_sha256": sha}
    doc = schema.empty("historical-js1")
    doc["revision"] = 1
    for i in data["seen_ids"]:
        key = f"greenhouse/klaviyo/{i}"
        doc["postings"][key] = {
            "key": key, "board": "klaviyo", "id": str(i), "title": None, "status": "remembered-seen",
            "first_observed": ref, "last_observed": None, "not_observed_since": None, "verified_live_at": None,
            "verified_absent_at": None,
            "source_note": f"JS1 state/seen_ids.json (commit d95f05e, sha256 {sha[:16]}): id only, seen at or before {when}; "
                           "no title, text or liveness check was remembered"}
    store = VersionedStore(root / DIR / "memory.json", schema.validate_memory)
    cur, rev, h = store.read()
    if cur is not None:
        print(f"already imported at revision {rev}")
        return 0
    store.commit(doc, 0, h, actor="import-js1")
    print(f"historical memory written: {len(doc['postings'])} ids, seen at or before {when}")
    return 0
