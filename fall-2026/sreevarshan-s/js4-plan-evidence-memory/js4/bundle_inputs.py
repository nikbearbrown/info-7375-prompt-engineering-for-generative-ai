"""Bundle the JS2/JS3 inputs JS4 needs, so the project runs from a clean extraction.

The originals stay where they are and are only read:
  eng_job_3/output/filter_results.json      -> inputs/js3/filter_results_passed.json
  eng_job_3/js3/scorer.py                   -> inputs/js3/scorer.py            (byte-for-byte copy)
  eng_job_3/output/shortlist_packet.json    -> inputs/js3/shortlist_postings.json
  eng_job 2/output/raw/<three raw files>    -> inputs/js2_raw/<same names>

Each bundled file is the smallest part of its original that JS4 uses:
  - filter results: only the rows with passed = true (47), each row unchanged
  - JS2 raw files: only the records whose id is one of the 47 passed postings, each
    record unchanged, in the original order. Greenhouse files keep their original
    "meta" object, so meta.total is the original board total, not the subset size.
  - shortlist packet: only n, board, id and title of each posting. The persona and
    claim sections are left out.
  - scorer: the whole file, unchanged

inputs/MANIFEST.json records, for every bundled file, the original's path, size and
sha256, how the subset was made, and the bundled file's sha256.

  python3 -m js4.bundle_inputs           build inputs/ from the originals
  python3 -m js4.bundle_inputs --check   re-derive from the originals and compare with
                                         inputs/ byte for byte; writes nothing
"""
from __future__ import annotations

import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
HOME = REPO.parent
INPUTS = REPO / "inputs"
MANIFEST = INPUTS / "MANIFEST.json"

ORIG_FILTER = HOME / "eng_job_3" / "output" / "filter_results.json"
ORIG_SCORER = HOME / "eng_job_3" / "js3" / "scorer.py"
ORIG_SHORTLIST = HOME / "eng_job_3" / "output" / "shortlist_packet.json"
ORIG_RAW_DIR = HOME / "eng_job 2" / "output" / "raw"
RAW_FILES = {
    "databricks": ("greenhouse", "20261106T191045895303Z-greenhouse-databricks.json"),
    "stripe": ("greenhouse", "20261106T191046089299Z-greenhouse-stripe.json"),
    "spotify": ("lever", "20261106T191046946413Z-lever-spotify.json"),
}


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _dump(obj) -> bytes:
    return (json.dumps(obj, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


def _passed_ids(filter_results: dict) -> dict[str, set[str]]:
    return {board: {str(r["id"]) for r in rows if r.get("passed") is True}
            for board, rows in filter_results.items()}


def derive() -> list[dict]:
    """Build every bundled file in memory from the originals. Returns a list of entries."""
    filter_results = json.loads(ORIG_FILTER.read_text(encoding="utf-8"))
    passed = _passed_ids(filter_results)
    entries = []

    subset = {board: [r for r in rows if r.get("passed") is True] for board, rows in filter_results.items()}
    entries.append({"bundled": "inputs/js3/filter_results_passed.json", "original": ORIG_FILTER,
                    "data": _dump(subset), "records": sum(len(v) for v in subset.values()),
                    "derivation": "rows with passed = true, unchanged and in original order"})

    entries.append({"bundled": "inputs/js3/scorer.py", "original": ORIG_SCORER,
                    "data": ORIG_SCORER.read_bytes(), "records": None,
                    "derivation": "byte-for-byte copy"})

    packet = json.loads(ORIG_SHORTLIST.read_text(encoding="utf-8"))
    slim = {"postings": [{"n": p["n"], "board": p["board"], "id": p["id"], "title": p["title"]}
                         for p in packet["postings"]]}
    entries.append({"bundled": "inputs/js3/shortlist_postings.json", "original": ORIG_SHORTLIST,
                    "data": _dump(slim), "records": len(slim["postings"]),
                    "derivation": "n, board, id and title of each posting; persona and claims left out"})

    for board, (ats, name) in RAW_FILES.items():
        original = ORIG_RAW_DIR / name
        raw = json.loads(original.read_text(encoding="utf-8"))
        keep = passed[board]
        if ats == "greenhouse":
            out = {"jobs": [j for j in raw["jobs"] if str(j["id"]) in keep], "meta": raw.get("meta")}
            n = len(out["jobs"])
        else:
            out = [j for j in raw if str(j["id"]) in keep]
            n = len(out)
        if n != len(keep):
            raise SystemExit(f"{name}: found {n} of {len(keep)} passed ids")
        entries.append({"bundled": f"inputs/js2_raw/{name}", "original": original, "data": _dump(out),
                        "records": n,
                        "derivation": f"records whose id is one of the {len(keep)} passed {board} postings, "
                                      "unchanged and in original order"
                                      + ("; original meta kept" if ats == "greenhouse" else "")})
    for e in entries:
        raw_bytes = Path(e["original"]).read_bytes()
        e["original_sha256"] = sha256(raw_bytes)
        e["original_bytes"] = len(raw_bytes)
        e["bundled_sha256"] = sha256(e["data"])
    return entries


def _manifest(entries, built_at: str) -> dict:
    return {
        "built_at": built_at,
        "built_by": "python3 -m js4.bundle_inputs",
        "note": "Subsets of JS2/JS3 files, read from the originals, which were not modified. "
                "Original paths are relative to the folder that holds eng_job_4 on the author's machine.",
        "files": [{"bundled": e["bundled"], "original": str(Path(e["original"]).relative_to(HOME)),
                   "original_bytes": e["original_bytes"], "original_sha256": e["original_sha256"],
                   "derivation": e["derivation"], "records": e["records"],
                   "bundled_sha256": e["bundled_sha256"]} for e in entries],
    }


def build() -> int:
    entries = derive()
    for e in entries:
        path = REPO / e["bundled"]
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(e["data"])
    MANIFEST.write_bytes(_dump(_manifest(entries, datetime.now(timezone.utc).isoformat(timespec="seconds"))))
    for e in entries:
        print(f"{e['bundled']}: {len(e['data'])} bytes from {e['original_bytes']} ({e['derivation']})")
    return 0


def check() -> int:
    entries = derive()
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    listed = {f["bundled"]: f for f in manifest["files"]}
    ok = True
    for e in entries:
        path = REPO / e["bundled"]
        same = path.exists() and path.read_bytes() == e["data"]
        m = listed.get(e["bundled"], {})
        same_manifest = (m.get("original_sha256") == e["original_sha256"]
                         and m.get("bundled_sha256") == e["bundled_sha256"])
        ok &= same and same_manifest
        print(f"{'OK  ' if same and same_manifest else 'FAIL'} {e['bundled']}: "
              f"re-derived from original {'matches' if same else 'DIFFERS'}; "
              f"manifest hashes {'match' if same_manifest else 'DIFFER'}")
    print("all bundled inputs match their originals" if ok else "MISMATCH")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(check() if "--check" in sys.argv[1:] else build())
