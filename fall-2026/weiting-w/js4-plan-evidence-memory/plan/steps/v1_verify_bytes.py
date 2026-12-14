"""V1 -- recompute the four capture hashes against PLAN.md 2.1.

The first step in the plan, and the only one whose failure means the corpus
is not the corpus the plan was written against. PLAN.md 9.3 says what this
does not establish: that JS2's bytes are what the four boards served. JS2
saved no response headers and no signature, so the chain of custody starts at
JS2's disk.
"""

from __future__ import annotations

import hashlib


def run(caps, plan, step) -> dict:
    rows = []
    for given in plan["givens"]:
        if given["kind"] != "capture":
            continue
        data = caps.read_bytes(given["path"])
        rows.append({
            "path": given["path"],
            "sha256": hashlib.sha256(data).hexdigest(),
            "bytes": len(data),
            "recorded_sha256": given["sha256"],
            "matches": hashlib.sha256(data).hexdigest() == given["sha256"],
        })
    caps.write_json("evidence/bytes-verified.json", {
        "step": "V1",
        "what": "PLAN.md 2.1, recomputed",
        "files": rows,
        "all_match": all(r["matches"] for r in rows),
        "chain_of_custody_starts_at": "JS2's disk, not the boards (PLAN.md 9.3)",
    })
    return {"files": len(rows), "all_match": all(r["matches"] for r in rows)}
