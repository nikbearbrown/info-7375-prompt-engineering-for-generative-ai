"""V2 -- hash the external givens of kind `record` (PLAN.md 2.2 and 2.3).

Deliberately does NOT hash the `human` given added by amendment A2. There is
nothing to compare SIGNOFF.md against until a human has written it, and a
hash recorded after the fact would be a hash that proves nothing. PLAN.md 2.4
says so where the given is; plan/shape.py refuses R-BADGIVEN if a `human`
given ever acquires one.
"""

from __future__ import annotations

import hashlib


def run(caps, plan, step) -> dict:
    rows = []
    for given in plan["givens"]:
        if given["kind"] != "record":
            continue
        data = caps.read_bytes(given["path"])
        digest = hashlib.sha256(data).hexdigest()
        rows.append({
            "path": given["path"], "sha256": digest, "bytes": len(data),
            "recorded_sha256": given["sha256"],
            "matches": digest == given["sha256"],
            "why": given["why"],
        })
    skipped = [g["path"] for g in plan["givens"] if g["kind"] == "human"]
    caps.write_json("evidence/given-verified.json", {
        "step": "V2",
        "files": rows,
        "all_match": all(r["matches"] for r in rows),
        "not_hashed": skipped,
        "why_not_hashed": "kind `human`: written after the run, so no hash "
                          "could have been recorded in advance (PLAN.md 2.4)",
    })
    return {"files": len(rows), "all_match": all(r["matches"] for r in rows),
            "not_hashed": skipped}
