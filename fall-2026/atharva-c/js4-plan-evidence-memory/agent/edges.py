"""Evidence on the edges (PLAN v1.1 section 'Evidence on every edge').

Each function returns a list of problems ([] = the condition holds). The run
calls the condition for every artifact a step receives, before the step runs.
`uncovered(plan)` lists derived edges carrying an artifact with no condition;
the run refuses to start if it is not empty.
"""

from __future__ import annotations

import json
from pathlib import Path

from agent import plan_check as PC
from agent.diff import ok_boards, remembered_listed
from agent.liveness import posting_url
from agent.memory import check_sources
from agent.notes import NOTE_KEYS
from agent.policy import PolicyViolation

BUDGET_KEYS = ("max_boards", "max_requests", "max_seconds", "max_liveness_requests",
               "max_liveness_seconds", "liveness_pause_seconds", "max_claude_calls")
STATUSES = {"ok", "failed", "flagged", "skipped", "repeat-skipped"}


def check_config(boards, budget, persona, policy):
    p = []
    for b in boards:
        try:
            policy.check_request("GET", b["url"])
        except PolicyViolation as e:
            p.append(str(e))
    p += [f"budget.json missing {k}" for k in BUDGET_KEYS if k not in budget]
    if not persona.get("skills"):
        p.append("persona has no skills")
    return p


def check_memory(store, version, data):
    p = []
    if store.lock.exists():
        p.append(f"lock file present: {store.lock}")
    if version != store.history_count():
        p.append(f"version {version} != {store.history_count()} history files")
    if version:
        newest = json.loads((store.hist / f"{store.name}-v{version:04d}.json").read_text())
        if newest["data"] != data:
            p.append("newest history file differs from the current file")
    bad = check_sources(data.get("postings", {}))
    if bad:
        p.append(f"{len(bad)} facts without source/observed_at, e.g. {bad[:3]}")
    return p


def check_collect(boards, report, trace, run_dir: Path):
    p = []
    names = [r["board"] for r in report["boards"]]
    for b in boards:
        if names.count(b["name"]) != 1:
            p.append(f"board {b['name']} appears {names.count(b['name'])} times in report")
    for r in report["boards"]:
        if r["status"] not in STATUSES:
            p.append(f"board {r['board']} has status {r['status']!r}")
    last2xx = {}
    for f in sorted((run_dir / "raw").glob("*.json")):
        rec = json.loads(f.read_text())
        if 200 <= int(rec.get("status") or 0) <= 299:
            last2xx[rec["board"]] = rec
    for r in report["boards"]:
        if r["status"] == "ok":
            rec = last2xx.get(r["board"])
            if rec is None:
                p.append(f"{r['board']} ok but no 2xx raw file")
                continue
            body = json.loads(rec["body"]) if isinstance(rec["body"], str) else rec["body"]
            n = len(body) if isinstance(body, list) else len(body.get("jobs", []))
            if n != r["jobs"]:
                p.append(f"{r['board']}: raw body has {n} jobs, report says {r['jobs']}")
    if not trace or trace[-1].get("event") != "exit" or trace[-1].get("status") != report["exit"]:
        p.append("trace does not end with an exit event matching the report")
    return p


def check_postings(postings, report):
    p = []
    ok = ok_boards(report)
    uids = [x["uid"] for x in postings]
    if len(uids) != len(set(uids)):
        p.append("duplicate uids")
    for r in report["boards"]:
        if r["status"] == "ok":
            n = sum(1 for x in postings if x["board"] == r["board"])
            if n != r["jobs"]:
                p.append(f"{r['board']}: load_run parsed {n}, report says {r['jobs']}")
    stray = {x["board"] for x in postings} - ok
    if stray:
        p.append(f"postings from boards that are not ok: {sorted(stray)}")
    return p


def check_diff(d, mem, postings, report):
    p = []
    ok = ok_boards(report)
    listed = remembered_listed(mem)
    today = {x["uid"] for x in postings}
    board = lambda u: u.split(":", 1)[0]
    boards = {b["board"] for b in report["boards"]} | {r["board"] for r in mem.values()}
    for b in sorted(boards):
        S = {k: {u for u in d[k] if board(u) == b} for k in ("new", "relisted", "still_listed", "not_listed", "unobserved")}
        rem_b = {u for u in listed if board(u) == b}
        today_b = {u for u in today if board(u) == b}
        if b in ok:
            if S["still_listed"] | S["not_listed"] != rem_b or S["still_listed"] & S["not_listed"]:
                p.append(f"{b}: remembered-listed != still_listed + not_listed")
            if S["still_listed"] | S["new"] | S["relisted"] != today_b:
                p.append(f"{b}: today != still_listed + new + relisted")
            if S["unobserved"]:
                p.append(f"{b}: ok board has unobserved postings")
        else:
            if S["new"] or S["not_listed"] or S["still_listed"] or S["relisted"]:
                p.append(f"{b}: board not ok today but has new/not_listed/still/relisted entries")
            if S["unobserved"] != rem_b:
                p.append(f"{b}: unobserved != remembered-listed for a board that was not ok")
    if set(d["not_listed"]) & today:
        p.append("not_listed overlaps today's postings")
    return p


def check_liveness(rows, meta, budget, policy, mem, replay: bool):
    p = []
    if replay:
        if rows or meta.get("skipped") not in ("seeded", "replay"):
            p.append("a replay must have 0 liveness rows and skipped=seeded|replay")
        return p
    if len(rows) > budget["max_liveness_requests"]:
        p.append(f"{len(rows)} liveness rows > budget {budget['max_liveness_requests']}")
    for r in rows:
        rec = mem.get(r["uid"]) or {}
        b, pid = r["uid"].split(":", 1)
        if not rec or r["url"] != posting_url(rec["ats"], b, pid):
            p.append(f"{r['uid']}: not a remembered posting, or URL not built from its uid")
        try:
            policy.check_request("GET", r["url"])
        except PolicyViolation as e:
            p.append(str(e))
        if r["result"] == "gone" and r["http"] != 404:
            p.append(f"{r['uid']}: gone without HTTP 404")
    return p


def check_notes_fields(data):
    p = []
    for uid, ws in (data.get("notes") or {}).items():
        for w, n in ws.items():
            extra = set(n) - NOTE_KEYS
            if extra:
                p.append(f"{uid}/{w}: unexpected keys {sorted(extra)}")
            for k in ("worker", "run_id", "source"):
                if not n.get(k):
                    p.append(f"{uid}/{w}: missing {k}")
    return p


def check_notes(store, data, run_id):
    p = check_notes_fields(data)
    writers = []
    for f in sorted(store.hist.glob(f"{store.name}-v*.json")):
        doc = json.loads(f.read_text())
        if doc.get("note", "").startswith(run_id + " worker"):
            writers.append(doc["written_by"])
    for w in ("worker-A", "worker-B"):
        if writers.count(w) != 1:
            p.append(f"{w} has {writers.count(w)} accepted writes for {run_id} (need exactly 1)")
    return p


def check_claims(claims, root: Path):
    p = []
    for c in claims:
        if not all(k in c for k in ("kind", "value", "evidence")):
            p.append(f"{c.get('id')}: missing kind/value/evidence")
            continue
        ev = c["evidence"]
        if not ev.get("file") or not ev.get("path") or not (root / ev["file"]).exists():
            p.append(f"{c['id']}: evidence pointer does not resolve")
    return p


def check_verdict(rows, claims, status):
    p = []
    if len(rows) != len(claims):
        p.append(f"{len(rows)} verdict rows for {len(claims)} claims")
    if any(r["result"] not in ("pass", "fail") for r in rows):
        p.append("verdict row not pass/fail")
    fails = any(r["result"] == "fail" for r in rows)
    if (status == "verified") == fails:
        p.append(f"summary status {status} does not match the verdict")
    return p


CONDITIONS = {
    "config": check_config, "base_version": check_memory, "memory": check_memory,
    "raw": check_collect, "report": check_collect, "trace": check_collect,
    "postings": check_postings, "diff": check_diff, "liveness": check_liveness,
    "notes": check_notes, "claims": check_claims, "verdict": check_verdict,
}


def uncovered(plan) -> list[str]:
    made = PC.producers(plan["steps"])
    out = []
    for s in plan["steps"]:
        for n in s["needs"]:
            if n in made and made[n] != s["id"] and n not in CONDITIONS:
                out.append(f"{made[n]}->{s['id']} carries {n!r} with no condition")
    return out
