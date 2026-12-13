"""Build a shortlist proposal from saved listings and fingerprint it (APPROVAL.md sections 1, 6).

The proposal is the exact thing a person says yes to. Its fingerprint covers items, scope and expiry, so any change
(one title, one dropped posting, a later expiry) is a different proposal.
"""
import hashlib
import json
from datetime import timedelta
from pathlib import Path

from earlybird import boards as boardmod, claims, rule
from earlybird.resume import load_resume

from . import limits as load_limits

SCHEMA = "js5-proposal/1"
RULE_VERSION = "js3 R1-R5 + claim labeler"
PERSONA = "rohan-desai"
QUOTE_CAP = 300


def iso(dt):
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


def item_key(item):
    return f"{item['board']}#{item['id']}"


def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def fingerprint(p):
    items = sorted(p["items"], key=lambda i: (i["board"], str(i["id"])))
    return hashlib.sha256(canonical({"items": items, "scope": p["scope"], "expires_at": p["expires_at"]})).hexdigest()


def _rank(item):
    supported = sum(1 for c in item["claims"] if c["label"] == "supported")
    return (-supported, item["board"], str(item["id"]))   # documented order: most supported claims first, then board, then id


def build(root, day, now, limit=None, resume_file="data/resume/rohan-desai.example.json"):
    root = Path(root)
    limit = limit if limit is not None else load_limits()["items_per_review"]
    hours = load_limits()["expiry_hours"]
    resume = load_resume(root / resume_file)
    raw_dir = root / "data" / "raw" / day
    evaluated = kept = 0
    candidates, board_keys, errors = [], [], []
    for f in sorted(raw_dir.glob("*.json")):
        platform, name = f.stem.split("_", 1)
        key = f"{platform}:{name}"
        data = f.read_bytes()
        try:
            postings = boardmod.parse(platform, data)
        except boardmod.ShapeError as e:
            errors.append(f"{key}: {e}")
            continue
        board_keys.append(key)
        sha = hashlib.sha256(data).hexdigest()
        rel = f"data/raw/{day}/{f.name}"
        for p in postings:
            evaluated += 1
            verdict = rule.judge(p, resume)["verdict"]
            if verdict == "not_relevant":
                continue
            kept += 1
            cl = [{"claim": c["claim"], "label": c["label"], "quote": (c.get("quote") or "")[:QUOTE_CAP]}
                  for c in claims.label_claims(p, resume)]
            candidates.append({"board": key, "id": str(p["id"]), "title": p["title"], "url": p.get("url"),
                               "verdict": verdict, "claims": cl, "source": {"path": rel, "sha256": sha}})
    candidates.sort(key=_rank)
    items, rest = candidates[:limit], candidates[limit:]
    prop = {"schema": SCHEMA, "items": items,
            "scope": {"boards": sorted(board_keys), "day": day, "persona": PERSONA, "rule_version": RULE_VERSION},
            "created_at": iso(now), "expires_at": iso(now + timedelta(hours=hours))}
    report = {"day": day, "evaluated": evaluated, "kept": kept, "skipped": evaluated - kept,
              "skip_rate": (evaluated - kept) / evaluated if evaluated else 0.0, "reviewed": len(items),
              "not_reviewed": [item_key(i) for i in rest], "errors": errors, "limit": limit}
    return {"proposal": prop, "report": report}
