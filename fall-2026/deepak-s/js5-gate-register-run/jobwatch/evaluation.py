"""JS5 evaluation runner (APPROVAL.md section 5).

The agent is run on the evaluation set, and every check is run on every item:
- filter v1 on the dataset line (the producer);
- the authorization regex (gate.AUTH_REQ) on the posting text;
- a fresh lookup at the source (status, and location at the source against my markets).

Each check's result is recorded. An item is approvable only if filter v1 keeps it, the fresh lookup
says live, the location at the source matches, and there is no authorization text. Everything else
is skipped.

Skip rate = skipped / evaluated, with both numbers reported, and SEEDED items listed separately.

Written by Claude Code (claude-opus-5-5), 2026-12-13.
"""
import json
from datetime import datetime, timezone

from jobwatch import filter as F
from jobwatch import gate


def _now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def load_line(tools, entry, cache):
    if "line" in entry:          # SEEDED item: the dataset-like line is inline
        return entry["line"]
    path = entry["dataset"]
    if path not in cache:
        cache[path] = {d["key"]: d for d in map(json.loads, tools.read_file(path).decode("utf-8").splitlines())}
    return cache[path][entry["key"]]


def evaluate_item(entry, line, lookup):
    out = {"key": line["key"], "category": entry["category"], "seeded": bool(entry.get("seeded")),
           "title": line.get("title"), "location": line.get("location"), "checks": {}, "skip_reasons": []}
    f = F.evaluate(line)
    out["checks"]["filter_v1"] = {"decision": f["decision"], "score": f["score"], "reasons": f["reasons"]}
    if f["decision"] != "keep":
        out["skip_reasons"].append("filter v1 " + f["decision"] + ": " + "; ".join(f["reasons"]))
    q = gate.authorization_quote(line.get("text") or "")
    out["checks"]["authorization"] = {"quote": q}
    if q:
        out["skip_reasons"].append(f"ESCALATE: authorization text {q!r}")
    if lookup is None:
        out["checks"]["fresh_lookup"] = None
        out["skip_reasons"].append("DEFER: no fresh lookup")
    else:
        lk = {k: lookup.get(k) for k in ("url", "at", "status", "error", "title", "location", "sha256", "method", "note", "body_file")}
        out["checks"]["fresh_lookup"] = lk
        if lookup.get("status") in (404, 410):
            out["skip_reasons"].append(f"REFUSE: closed (fresh lookup HTTP {lookup['status']})")
        elif lookup.get("status") != 200:
            out["skip_reasons"].append(f"DEFER: liveness unverified ({lookup.get('error') or lookup.get('status')})")
        else:
            state, _ = F.location_status({"location": lookup.get("location")}, F.V1)
            out["checks"]["location_at_source"] = state
            if state == "nonmatch":
                out["skip_reasons"].append(f"REFUSE: location at the source {lookup.get('location')!r} is outside my markets")
    out["approvable"] = not out["skip_reasons"]
    return out


def run(tools, evalset, boards_cfg, lookups=None, now=_now, save_body=None):
    """`lookups`: optional {key: record} to use instead of fetching (SEEDED tests).
    `save_body(key, at, body)`: optional; stores each fresh lookup body and returns its path."""
    cache, rows = {}, []
    for entry in evalset["items"]:
        line = load_line(tools, entry, cache)
        it = gate.make_item(line["key"], line.get("title"), line.get("location"), line.get("url"), None, "", "")
        if lookups is not None:
            lk = lookups.get(line["key"])
        elif entry.get("seeded_lookup"):
            lk = {**entry["seeded_lookup"], "at": now(), "url": "SEEDED (no request)"}
        else:
            at = now()
            lk, body = gate.lookup_item(tools, it, boards_cfg, at)
            if save_body and body:
                lk["body_file"] = save_body(line["key"], at, body)
        rows.append(evaluate_item(entry, line, lk))
    n = len(rows)
    k = sum(1 for r in rows if not r["approvable"])
    real = [r for r in rows if not r["seeded"]]
    seeded = [r for r in rows if r["seeded"]]
    return {"evaluated": n, "skipped": k, "skip_rate": round(k / n, 4) if n else None,
            "real": {"evaluated": len(real), "skipped": sum(1 for r in real if not r["approvable"])},
            "seeded": {"evaluated": len(seeded), "skipped": sum(1 for r in seeded if not r["approvable"])},
            "items": rows}


def to_markdown(res, title):
    lines = [f"# {title}", "",
             f"Skipped {res['skipped']} of {res['evaluated']} evaluated (skip rate {res['skip_rate']}). "
             f"Real items: {res['real']['skipped']} of {res['real']['evaluated']} skipped; "
             f"SEEDED items: {res['seeded']['skipped']} of {res['seeded']['evaluated']} skipped.", "",
             "| key | category | SEEDED | approvable | skip reasons |", "|---|---|---|---|---|"]
    for r in res["items"]:
        reasons = "; ".join(r["skip_reasons"]).replace("|", "/") or "none"
        lines.append(f"| {r['key']} | {r['category']} | {'yes' if r['seeded'] else 'no'} | "
                     f"{'yes' if r['approvable'] else 'no'} | {reasons} |")
    return "\n".join(lines) + "\n"
