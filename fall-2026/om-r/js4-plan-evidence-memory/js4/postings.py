"""Postings for one JS2 run: JS3's js3.postings.load_run (unchanged), plus

- meta.location / meta.workplace from the raw ATS record. This is the
  CLAIM SOURCE for check 3 (the ATS's structured location field), which the
  check then tests against the posting's body text.
    Greenhouse: location.name;  workplace: none in the public API
    Lever:      categories.location;  workplace: workplaceType
- a sha256 of every evidence file read, so a later check can prove it read
  the same bytes (PLAN.md edges S1->S3, S1->S5).
"""
import hashlib
import json
from pathlib import Path

from js4 import deps

_js3p = deps.js3("postings")
ATS = _js3p.ATS


def _meta(board, it):
    if ATS[board] == "greenhouse":
        return {"location": (it.get("location") or {}).get("name"), "workplace": None}
    return {"location": (it.get("categories") or {}).get("location"), "workplace": it.get("workplaceType")}


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load_run(report_path, root):
    """-> (report, postings, per_board, {evidence_file: sha256})"""
    root = Path(root)
    report, ps, per_board = _js3p.load_run(report_path, root)
    meta, hashes = {}, {}
    for board, entry in report["boards"].items():
        if entry.get("board_status") != "ok":
            continue
        for rel in entry["evidence_files"]:
            raw = (root / rel).read_bytes()
            hashes[rel] = hashlib.sha256(raw).hexdigest()
            data = json.loads(raw)
            for it in (data["jobs"] if ATS[board] == "greenhouse" else data):
                meta.setdefault((board, it.get("id")), _meta(board, it))
    for p in ps:
        p["meta"] = meta[(p["board"], p["id"])]
    return report, ps, per_board, hashes
