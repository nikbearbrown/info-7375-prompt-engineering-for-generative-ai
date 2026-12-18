"""Build the proposal APPROVAL.md describes, from a memory v6 record set and one named run.

Entries: postings with status "live", filter_verdict "accept" and filter_version 2, sorted by key,
each with its JS4 claims (facts) verbatim, the raw list body's sha256, status and last_seen.

Refused keys (decision by Nishant U, 2026-12-12): every key named in a "refuse" record's entries is left
out, and the proposal's "excluded" list says which keys, by which refusals (time, fingerprints, who) and why.

Work authorization at propose time (CONTRACT-FINAL.md item 2, Nishant U, 2026-12-17): each candidate's text,
from the run's saved raw body, goes through agent5.evaluate.check_authorization. A posting that restricts
work authorization (e.g. "must be authorized to work in the US without sponsorship") is skipped and recorded
under "authorization"/"skipped" with REGISTER.md's escalation: ask a school international-student adviser
(DSO). A candidate with no saved text stays in, listed under "not_checked". propose and apply read the same
saved bodies, so apply rebuilds the same proposal.
"""
import copy
import json
from datetime import timedelta
from pathlib import Path

from agent5 import evaluate

FILTER_VERSION = 2
DSO_TO = "school international-student adviser (DSO)"
EXPIRY = timedelta(hours=48)


def _location(record):
    for fact in record.get("facts") or []:
        if fact.get("claim") == "location":
            return fact.get("value")
    return None


def _refusals_by_key(records):
    out = {}
    for r in records or ():
        if r.get("outcome") != "refuse":
            continue
        summary = {"at": r.get("at"), "fingerprint": r.get("fingerprint"),
                   "batch_fingerprint": r.get("batch_fingerprint"), "decided_by": r.get("decided_by"),
                   "reason": r.get("reason")}
        for k in r.get("entries") or ():
            out.setdefault(k, []).append(summary)
    for k in out:
        out[k].sort(key=lambda x: x["at"] or "")
    return out


def texts_from_run(run_dir):
    """{key: posting text} from the run's saved 200 raw list bodies (the text FILTER v2 reads)."""
    from agent5.recheck import saved_postings
    return {k: p.get("text") for k, p in saved_postings(run_dir).items() if p.get("text")}


def build(memory, run, created_at, refusals=(), texts=None):
    if created_at.tzinfo is None:
        raise ValueError("created_at must be timezone-aware")
    shas = run["body_sha256"]
    refused = _refusals_by_key(refusals)
    entries, excluded = [], []
    checked, not_checked, skipped = [], [], []
    for key in sorted(memory["postings"]):
        rec = memory["postings"][key]
        if not (rec.get("status") == "live" and rec.get("filter_verdict") == "accept"
                and rec.get("filter_version") == FILTER_VERSION):
            continue
        if key in refused:
            excluded.append({"key": key, "refusals": refused[key]})
            continue
        text = (texts or {}).get(key)
        if text is None:
            not_checked.append(key)
        else:
            why = evaluate.check_authorization({"text": text})
            if why:
                skipped.append({"key": key, "title": rec.get("title"), "check": "authorization", "wording": why,
                                "escalate": {"to": DSO_TO, "question": evaluate.DSO}})
                continue
            checked.append(key)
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
        "excluded": excluded,
        "authorization": {"rule": "agent5.evaluate.check_authorization on the saved posting text",
                          "checked": checked, "not_checked": not_checked, "skipped": skipped},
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
