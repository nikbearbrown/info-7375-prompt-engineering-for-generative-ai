"""Load the bundled inputs into one evidence record per (board, id) (APPROVAL.md 2.2, 14 C1/C2).

Reads only files under <root>/inputs. Ids become strings and liveness times become
YYYY-MM-DDTHH:MM:SSZ here, at the evidence boundary; nothing downstream converts.
"""
from __future__ import annotations

import importlib.util
import json
import re
import sys
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from agent.canonical import sha256_file

REPO = Path(__file__).resolve().parents[1]
RAW = {
    "databricks": ("greenhouse", "inputs/js2_raw/20261106T191045895303Z-greenhouse-databricks.json"),
    "stripe": ("greenhouse", "inputs/js2_raw/20261106T191046089299Z-greenhouse-stripe.json"),
    "spotify": ("lever", "inputs/js2_raw/20261106T191046946413Z-lever-spotify.json"),
}
LABELS = "inputs/js3/claim_labels.json"
FILTER = "inputs/js3/filter_results_passed.json"
SCORER = "inputs/js3/scorer.py"
LIVENESS = "inputs/js4/liveness_results.json"
CANDIDATE = "inputs/candidate_scope.json"
SOURCE_FILES = (LABELS, FILTER, SCORER, LIVENESS, CANDIDATE, *(p for _, p in RAW.values()))


class EvidenceError(Exception):
    pass


@dataclass
class Snapshot:
    postings: list[dict]
    started_at: str                     # liveness run start, YYYY-MM-DDTHH:MM:SSZ
    files: dict[str, str]               # relative path -> sha256, as read
    root: Path | None
    synthetic: bool = False
    notes: list[str] = field(default_factory=list)


def to_z(value) -> str | None:
    """'2026-11-30T16:59:42+00:00' -> '2026-11-30T16:59:42Z'. Refuses anything not UTC."""
    if value is None:
        return None
    if not isinstance(value, str):
        raise EvidenceError(f"time {value!r} is not a string")
    if value.endswith("Z"):
        dt = datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ")
    else:
        dt = datetime.fromisoformat(value)
        if dt.utcoffset() is None or dt.utcoffset().total_seconds() != 0:
            raise EvidenceError(f"time {value!r} is not UTC")
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


def _read(root: Path, rel: str):
    path = root / rel
    if not path.is_file():
        raise EvidenceError(f"missing input {rel}")
    return json.loads(path.read_text(encoding="utf-8"))


def _scorer(root: Path):
    spec = importlib.util.spec_from_file_location("js5_bundled_js3_scorer", root / SCORER)
    module = importlib.util.module_from_spec(spec)
    old = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec.loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = old
    return module.score_posting


def _strip_html(s: str) -> str:
    return re.sub(r"<[^>]+>", " ", s or "")


def lever_text(rec: dict) -> str:
    parts = [rec.get("descriptionPlain") or "", rec.get("additionalPlain") or ""]
    for item in rec.get("lists") or []:
        parts.append(item.get("text") or "")
        parts.append(_strip_html(item.get("content") or ""))
    return " ".join(" ".join(parts).split())


def load_snapshot(root: Path = REPO, liveness_rel: str = LIVENESS) -> Snapshot:
    root = Path(root)
    rels = [LABELS, FILTER, SCORER, liveness_rel, CANDIDATE, *(rel for _, rel in RAW.values())]
    missing = [rel for rel in rels if not (root / rel).is_file()]
    if missing:
        raise EvidenceError(f"missing input(s) {missing}")
    files = {rel: sha256_file(root / rel) for rel in rels}
    labels = _read(root, LABELS)
    filt = _read(root, FILTER)
    live = _read(root, liveness_rel)
    score_posting = _scorer(root)

    rows = {(b, str(r["id"])): r for b, rs in filt.items() for r in rs}
    raw = {}
    for board, (ats, rel) in RAW.items():
        data = _read(root, rel)
        for rec in (data["jobs"] if ats == "greenhouse" else data):
            raw[(board, str(rec["id"]))] = rec
    liveness = {(r["board"], str(r["id"])): r for r in live["results"]}

    postings, seen = [], set()
    for p in labels["postings"]:
        key = (p["board"], str(p["id"]))
        if key in seen:
            raise EvidenceError(f"duplicate posting {key}")
        seen.add(key)
        ats = RAW[p["board"]][0]
        rec = raw.get(key)
        if rec is None or key not in rows:
            raise EvidenceError(f"posting {key} has no raw record or filter row")
        lv = liveness.get(key)
        url = rec.get("absolute_url") if ats == "greenhouse" else rec.get("hostedUrl")
        loc = (rec.get("location") or {}).get("name") if ats == "greenhouse" else \
            (rec.get("categories") or {}).get("location")
        postings.append({
            "board": p["board"], "ats": ats, "id": key[1],
            "title": " ".join(str(p["title"]).split()),
            "url": url or p.get("source_url"),
            "labels": {c: v["my_label"] for c, v in p["claims"].items()},
            "liveness": None if lv is None else {"status": lv["status"], "checked_at": to_z(lv.get("checked_at"))},
            "text": lever_text(rec) if ats == "lever" else "",
            # Greenhouse records were saved without descriptions (APPROVAL.md C24, review R10)
            "text_available": ats == "lever" and bool(lever_text(rec).strip()),
            "location": loc or "",
            "score": score_posting(rows[key])["score"],
            "synthetic": False,
        })
    if len(postings) != len(rows):
        raise EvidenceError(f"{len(postings)} labelled postings but {len(rows)} filter rows")
    return Snapshot(postings=postings, started_at=to_z(live["run"]["started_at"]), files=files, root=root)
