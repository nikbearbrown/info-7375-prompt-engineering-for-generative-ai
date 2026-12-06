"""S3: reconcile the shared notes with the raw bytes, normalize, filter, make claims, compute the diff.

These are the PRODUCER's claims. The checks (S4, checks.py + rawread.py) re-read the raw bytes through a
different parser and never import this module or greenhouse.py.
"""
from __future__ import annotations

import re
from pathlib import Path

from . import greenhouse
from .canon import bytes_hash
from .filter import KEEP, Filter, load_config
from .textnorm import normalize

_MONEY = r"\$\s?(\d{1,3}(?:,\d{3})+|\d+(?:\.\d+)?)\s?(k)?"
_RANGE = re.compile(_MONEY + r"\s*(?:-|–|—|to)\s*\$?\s?(\d{1,3}(?:,\d{3})+|\d+(?:\.\d+)?)\s?(k)?\s*(usd|cad|eur|gbp)?")
_PAY_CONTEXT = re.compile(r"salary|compensation|pay|base|wage|\bote\b|range")
_SPONSOR = re.compile(r"sponsor|visa|work authoriz|authorized to work|work permit|immigration")


def _amount(num: str, k: str) -> int:
    v = float(num.replace(",", ""))
    return int(round(v * 1000)) if k else int(round(v))


def pay_ranges(content: str) -> list:
    text = normalize(content)
    out = []
    for m in _RANGE.finditer(text):
        before = text[max(0, m.start() - 250): m.start()]
        if not _PAY_CONTEXT.search(before):
            continue
        window = text[max(0, m.start() - 250): m.end() + 80]
        unit = ("hour" if re.search(r"per hour|/hour|hourly|/hr", window)
                else "year" if re.search(r"annual|per year|/year|yearly|per annum", window) else None)
        out.append({"min": _amount(m.group(1), m.group(2)), "max": _amount(m.group(3), m.group(4)),
                    "currency": m.group(5).upper() if m.group(5) else None, "unit": unit})
    return out


def sponsorship_sentences(content: str) -> list:
    text = normalize(content)
    sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if _SPONSOR.search(s)]
    return [s[:300] for s in sents[:3]]


def reconcile(run_dir: Path, notes: dict, board: str, run_id: str) -> dict:
    """A board is usable only if its note is from this run, complete, and matches the raw bytes exactly."""
    bk = f"greenhouse/{board}"
    note = notes["boards"].get(bk)
    why = []
    if note is None:
        why.append("no note for this board")
    elif note["run_id"] != run_id:
        why.append(f"note is from run {note['run_id']}, not this run")
    elif note["status"] != "complete":
        why.append(f"watcher status {note['status']}: {'; '.join(note['problems'][:3])}")
    if why:
        return {"usable": False, "why": why, "note": note, "postings": []}
    raw = (run_dir / note["source_raw"]).read_bytes()
    if bytes_hash(raw) != note["source_sha256"]:
        return {"usable": False, "why": ["raw bytes do not match the note's sha256"], "note": note, "postings": []}
    parsed = greenhouse.parse_list(raw, board)
    keys_raw = {p["key"]: p for p in parsed["postings"]}
    keys_notes = {k: v for k, v in notes["postings"].items() if v["board"] == board}
    if set(keys_raw) != set(keys_notes):
        return {"usable": False, "why": [f"notes list {len(keys_notes)} postings, raw has {len(keys_raw)}"],
                "note": note, "postings": []}
    bad = [k for k, v in keys_notes.items() if v["title"] != keys_raw[k]["title"] or v["source_sha256"] != note["source_sha256"]]
    if bad:
        return {"usable": False, "why": [f"{len(bad)} notes disagree with raw (e.g. {bad[0]})"], "note": note,
                "postings": []}
    return {"usable": True, "why": [], "note": note, "postings": parsed["postings"]}


def anomaly(baseline: dict, board: str, count: int, drop_fraction: float):
    prev = (baseline["boards"].get(f"greenhouse/{board}") or {}).get("last_complete")
    if prev and prev["count"] and count < prev["count"] * (1 - drop_fraction):
        return (f"count fell from {prev['count']} to {count} (more than {int(drop_fraction * 100)}%): "
                "anomaly flag; board frozen")
    return None


def diff_board(baseline: dict, board: str, postings: list) -> dict:
    current = {p["key"] for p in postings}
    remembered = {k for k, v in baseline["postings"].items() if v["board"] == board}
    return {"new": sorted(current - remembered), "still_listed": sorted(current & remembered),
            "not_observed": sorted(k for k in remembered - current
                                   if baseline["postings"][k]["status"] != "verified-not-listed")}


def build(run_dir: Path, notes: dict, baseline: dict, boards, run_id: str, drop_fraction: float,
          filter_config: Path = None) -> dict:
    flt = Filter(load_config(filter_config) if filter_config else load_config())
    out = {"boards": {}, "postings": [], "decisions": [], "claims": [], "diff": {}}
    for board in boards:
        bk = f"greenhouse/{board}"
        rec = reconcile(run_dir, notes, board, run_id)
        if rec["usable"]:
            prev = (baseline["boards"].get(bk) or {}).get("last_complete")
            if prev and rec["note"]["observed_utc"] < prev["observed_utc"]:  # R6: never replay backwards
                rec = dict(rec, usable=False, postings=[],
                           why=[f"source time goes backwards: memory has {prev['observed_utc']}, "
                                f"this observation is {rec['note']['observed_utc']}"])
        if rec["usable"]:
            why = anomaly(baseline, board, len(rec["postings"]), drop_fraction)
            if why:
                rec = dict(rec, usable=False, why=[why], postings=[])
        out["boards"][bk] = {"usable": rec["usable"], "why": rec["why"],
                             "observed_utc": rec["note"]["observed_utc"] if rec["note"] else None,
                             "source_raw": rec["note"]["source_raw"] if rec["note"] else None,
                             "source_sha256": rec["note"]["source_sha256"] if rec["note"] else None,
                             "meta_total": rec["note"]["meta_total"] if rec["note"] else None}
        if not rec["usable"]:
            continue
        d = diff_board(baseline, board, rec["postings"])
        out["diff"][bk] = d
        out["postings"].extend(rec["postings"])
        out["claims"].append({"claim_id": f"count-{board}", "posting_key": None, "kind": "count",
                              "value": {"observed": len(rec["postings"]), "new": len(d["new"]),
                                        "still_listed": len(d["still_listed"]),
                                        "not_observed": len(d["not_observed"])},
                              "source": {"raw": rec["note"]["source_raw"], "sha256": rec["note"]["source_sha256"]},
                              "semantics": "counts of board-qualified ids in this run's list response versus memory"})
        new_set = set(d["new"])
        for p in rec["postings"]:
            dec = flt.classify(p)
            out["decisions"].append({k: dec.get(k) for k in ("key", "title", "decision", "score", "reasons")})
            if dec["decision"] != KEEP:
                continue
            cid = f"{board}-{p['id']}"
            src = {"raw": rec["note"]["source_raw"], "sha256": rec["note"]["source_sha256"]}
            loc = p["location"]["name"]
            out["claims"] += [
                {"claim_id": f"{cid}-listed", "posting_key": p["key"], "kind": "listed",
                 "value": {"observed_in_list_utc": rec["note"]["observed_utc"]}, "source": src,
                 "semantics": "the id was in the board's list response at this time"},
                {"claim_id": f"{cid}-new", "posting_key": p["key"], "kind": "new",
                 "value": {"new_vs_memory": p["key"] in new_set, "memory_revision": baseline["revision"]},
                 "source": src, "semantics": "absent from the memory baseline; not 'newly published'"},
                {"claim_id": f"{cid}-location", "posting_key": p["key"], "kind": "location",
                 "value": {"location_name": loc}, "source": dict(src, field="location.name"),
                 "semantics": "the structured location field"},
                {"claim_id": f"{cid}-remote", "posting_key": p["key"], "kind": "remote",
                 "value": {"remote_in_location_field": bool(loc and "remote" in loc.lower())},
                 "source": dict(src, field="location.name"),
                 "semantics": "whether the location field says remote; the description is not read for this"},
                {"claim_id": f"{cid}-pay", "posting_key": p["key"], "kind": "pay",
                 "value": {"ranges": pay_ranges(p["content"])}, "source": dict(src, field="content"),
                 "semantics": "pay ranges stated in the description text; none found means unknown, not unpaid"},
                {"claim_id": f"{cid}-sponsorship", "posting_key": p["key"], "kind": "sponsorship",
                 "value": {"sentences": sponsorship_sentences(p["content"])}, "source": dict(src, field="content"),
                 "semantics": "employer wording only; what it means for Supriya needs human review"},
            ]
            out["shortlist"] = out.get("shortlist", []) + [{"key": p["key"], "title": p["title"], "score": dec["score"]}]
    out.setdefault("shortlist", [])
    return out
