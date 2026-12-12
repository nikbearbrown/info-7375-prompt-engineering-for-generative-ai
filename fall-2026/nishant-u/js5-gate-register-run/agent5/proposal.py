"""Build the proposal APPROVAL.md describes, from a memory v6 record set and one named run.

Entries: postings with status "live", filter_verdict "accept" and filter_version 2, sorted by key,
each with its JS4 claims (facts) verbatim, the raw list body's sha256, status and last_seen.
"""
import copy
import json
from datetime import timedelta
from pathlib import Path

FILTER_VERSION = 2
EXPIRY = timedelta(hours=48)


def _location(record):
    for fact in record.get("facts") or []:
        if fact.get("claim") == "location":
            return fact.get("value")
    return None


def build(memory, run, created_at):
    if created_at.tzinfo is None:
        raise ValueError("created_at must be timezone-aware")
    shas = run["body_sha256"]
    entries = []
    for key in sorted(memory["postings"]):
        rec = memory["postings"][key]
        if not (rec.get("status") == "live" and rec.get("filter_verdict") == "accept"
                and rec.get("filter_version") == FILTER_VERSION):
            continue
        source = rec.get("source")
        if source not in shas:
            raise ValueError(f"{key}: no raw body sha256 for its source {source!r} in run {run['run_id']}")
        entries.append({
            "key": key,
            "title": rec.get("title"),
            "location": _location(rec),
            "body_sha256": shas[source],
            "source": source,
            "filter_verdict": rec["filter_verdict"],
            "filter_version": rec["filter_version"],
            "claims": copy.deepcopy(rec.get("facts") or []),
            "status": rec["status"],
            "last_seen": rec.get("last_seen"),
        })
    return {
        "run_id": run["run_id"],
        "run_date": run["date"],
        "scope": {"boards": list(run["boards"]), "run_id": run["run_id"]},
        "memory_version": memory.get("version"),
        "created_at": created_at.isoformat(),
        "expires_at": (created_at + EXPIRY).isoformat(),
        "entries": entries,
    }


def run_info(run_dir):
    """The run's id, date, boards and raw body hashes, read from its saved *.meta.json files."""
    run_dir = Path(run_dir)
    metas = sorted(run_dir.glob("W-*/raw/*.meta.json"))
    if not metas:
        raise ValueError(f"no saved raw bodies under {run_dir}")
    shas, boards, dates = {}, [], []
    for m in metas:
        meta = json.loads(m.read_text(encoding="utf-8"))
        if meta.get("http_status") != 200:
            continue
        shas[meta["url"]] = meta["sha256"]
        stem = m.name.split("-", 1)[1].rsplit(".meta.json", 1)[0]      # e.g. greenhouse-faire
        system, board = stem.split("-", 1)
        boards.append(f"{system}:{board}")
        dates.append(meta["fetched_at"][:10])
    return {"run_id": run_dir.name, "date": min(dates), "boards": sorted(set(boards)), "body_sha256": shas}
