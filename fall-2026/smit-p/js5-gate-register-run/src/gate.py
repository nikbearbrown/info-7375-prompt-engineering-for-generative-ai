"""The human approval gate (APPROVAL.md v1.0).

    python3 src/gate.py evaluate --run-id live-20261203        # every posting -> propose/refuse/defer/escalate
    python3 src/gate.py propose  --run-id live-20261203        # write proposal.json with its fingerprint
    python3 src/gate.py verify   --run-id live-20261203 [--recheck-live]   # does the approval still count?

The gate never approves anything itself. approval.json is written only from Smit's recorded decision.
"""
import argparse
import datetime as dt
import hashlib
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import agent  # noqa: E402
import filter as flt  # noqa: E402

ROOT = agent.ROOT
APPROVER = "Smit P."
EXPIRY_HOURS = 72
ATTENTION_BUDGET = 10
AGENT_VERSION = "js5-1.0"
# Escalate only when the sentence is about work authorization or visas, not any "sponsor"
# (Job-Search Agent 4 found 11 of 19 "sponsor" sentences were about events or executives).
AUTH_TERMS = re.compile(r"\b(work authori[sz]ation|authori[sz]ed to work|visas?|h-?1b|opt|cpt|stem|immigration|"
                        r"sponsorship for employment|employment sponsorship|visa sponsorship)\b", re.I)
LEVEL_LATER = re.compile(r"(span more than one career level|varying seniority levels?|multiple levels|"
                         r"level(ing)? (is|will be) (determined|decided))", re.I)


def now():
    return dt.datetime.now(dt.timezone.utc)


def fingerprint(proposal):
    body = {k: v for k, v in proposal.items() if k != "fingerprint"}
    return hashlib.sha256(json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()


def paused():
    return os.path.exists(os.path.join(ROOT, "config", "PAUSE"))


def load_postings(run_id):
    d = os.path.join(ROOT, "runs", run_id)
    with open(os.path.join(ROOT, "config", "boards.json"), encoding="utf-8") as f:
        boards = {b["board"]: b for b in json.load(f)["boards"]}
    out, scope = [], {}
    for fn in sorted(os.listdir(os.path.join(d, "raw"))):
        board = fn[:-5]
        with open(os.path.join(d, "raw", fn), "rb") as f:
            raw = f.read()
        try:
            body = json.loads(raw)
        except ValueError:
            continue
        scope[board] = {"sha256": hashlib.sha256(raw).hexdigest()}
        for p in agent.parse(boards[board]["ats"], board, body):
            out.append({**p, "board": board})
    return out, scope, boards


def judge_posting(p, boards, lookup):
    """-> (answer, reasons, claims). lookup(board, id) -> HTTP status or None (no lookup possible)."""
    skills = agent.SKILLS
    v = flt.judge(p, skills)
    sents = agent.sentences(p["text"])
    auth = [s for s in sents if AUTH_TERMS.search(s)]
    status, yq, ysent = flt.years_requirement(p["text"], flt.CURRENT["years_bound"])
    level = [s for s in sents if LEVEL_LATER.search(s)]
    claims = {
        "location": p["location"] or "not stated",
        "authorization": [{"quote": s, "direction": agent.sponsor_direction(s)} for s in auth] or "not stated",
        "pay": next((agent.PAY.search(s).group(0) for s in sents if agent.PAY.search(s)), "not stated"),
        "years": {"status": status, "quote": ysent} if ysent else "not stated",
        "level": level[0] if level else "not stated (no level sentence)",
        "skills": v["skills"],
    }
    if v["verdict"] == "reject":
        return "refuse", [f"filter {v['rule']}: {v['reason']}"], claims
    if v["verdict"] == "cannot_tell":
        return "defer", [f"filter {v['rule']}: {v['reason']}"], claims
    http = lookup(p["board"], p["id"])
    claims["live"] = {"lookup_http": http, "checked_at": now().isoformat(timespec="seconds")}
    if http is None:
        return "defer", ["cannot verify liveness (no single-posting lookup on this board)"], claims
    if http != 200:
        return "refuse", [f"dead: single-posting lookup returned HTTP {http}"], claims
    if any(a["direction"] == "says no sponsorship" for a in claims["authorization"] if isinstance(a, dict)):
        return "refuse", ["the posting says it will not sponsor"], claims
    if auth:
        return "escalate", ["the posting speaks about work authorization or visas; a TA decides, not the agent"], claims
    reasons = []
    if not ysent:
        reasons.append("years of experience not stated")
    if level:
        reasons.append("level decided later: «" + level[0][:80] + "»")
    if reasons:
        return "defer", reasons, claims
    return "propose", ["passes every gate check"], claims


def live_lookup(boards):
    cache = {}

    def lookup(board, pid):
        if (board, pid) not in cache:
            url = agent.single_lookup_url(boards[board], pid)
            cache[(board, pid)] = None if url is None else agent.http_get(url)[0]
        return cache[(board, pid)]
    return lookup


def evaluate(run_id, lookup=None):
    postings, scope, boards = load_postings(run_id)
    lookup = lookup or live_lookup(boards)
    rows = []
    for p in postings:
        # Only filter-kept postings cost a network lookup; judge_posting asks for one only then.
        answer, reasons, claims = judge_posting(p, boards, lookup)
        rows.append({"board": p["board"], "id": p["id"], "title": p["title"], "url": p["url"],
                     "answer": answer, "reasons": reasons, "claims": claims,
                     "score": flt.judge(p, agent.SKILLS)["score"]})
    counts = {a: sum(r["answer"] == a for r in rows) for a in ("propose", "refuse", "defer", "escalate")}
    out = {"run_id": run_id, "evaluated": len(rows), "counts": counts,
           "skip_rate": round(1 - counts["propose"] / len(rows), 4) if rows else None, "scope": scope, "rows": rows}
    with open(os.path.join(ROOT, "runs", run_id, "gate-evaluation.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1, ensure_ascii=False)
    return out


def propose(run_id):
    with open(os.path.join(ROOT, "runs", run_id, "gate-evaluation.json"), encoding="utf-8") as f:
        ev = json.load(f)
    passing = sorted((r for r in ev["rows"] if r["answer"] == "propose"), key=lambda r: (-(r["score"] or 0), r["board"], r["id"]))
    items, overflow = passing[:ATTENTION_BUDGET], passing[ATTENTION_BUDGET:]
    collected = {}
    for fn in sorted(os.listdir(os.path.join(ROOT, "runs", run_id))):
        if fn.startswith("trace-"):
            with open(os.path.join(ROOT, "runs", run_id, fn), encoding="utf-8") as f:
                for x in f:
                    t = json.loads(x)
                    if t["step"] == "S2" and t.get("status") == "collected":
                        collected[t["board"]] = t["fetched_at"]
    created = now()
    proposal = {
        "items": [{k: r[k] for k in ("board", "id", "title", "url", "claims")} for r in items],
        "deferred_for_attention_budget": [f"{r['board']}:{r['id']}" for r in overflow],
        "scope": {"run_id": run_id, "boards": {b: {**ev["scope"][b], "collected_at": collected.get(b)}
                                               for b in sorted(ev["scope"])}},
        "created_at": created.isoformat(timespec="seconds"),
        "expires_at": (created + dt.timedelta(hours=EXPIRY_HOURS)).isoformat(timespec="seconds"),
        "filter_version": flt.FILTER_VERSION, "agent_version": AGENT_VERSION,
    }
    proposal["fingerprint"] = fingerprint(proposal)
    with open(os.path.join(ROOT, "runs", run_id, "proposal.json"), "w", encoding="utf-8") as f:
        json.dump(proposal, f, indent=1, ensure_ascii=False)
    return proposal


def verify(run_id, at=None, recheck_live=False, proposal_path=None, approval_path=None):
    """Does the approval count right now? Returns {"counts": bool, "reasons": [...]}."""
    d = os.path.join(ROOT, "runs", run_id)
    with open(proposal_path or os.path.join(d, "proposal.json"), encoding="utf-8") as f:
        proposal = json.load(f)
    if not os.path.exists(approval_path or os.path.join(d, "approval.json")):
        return {"counts": False, "reasons": ["no approval recorded"]}
    with open(approval_path or os.path.join(d, "approval.json"), encoding="utf-8") as f:
        approval = json.load(f)
    at = at or now()
    why = []
    if approval.get("approver") != APPROVER:
        why.append(f"approver is {approval.get('approver')!r}, only {APPROVER!r} may approve")
    if approval.get("decision") != "approve":
        why.append(f"decision is {approval.get('decision')!r}, not 'approve'")
    recomputed = fingerprint(proposal)
    if approval.get("fingerprint") != recomputed:
        why.append(f"fingerprint mismatch: approved {str(approval.get('fingerprint'))[:12]}…, proposal is now {recomputed[:12]}…")
    if at >= dt.datetime.fromisoformat(proposal["expires_at"]):
        why.append(f"expired at {proposal['expires_at']}")
    want = sorted(f"{i['board']}:{i['id']}" for i in proposal["items"])
    if sorted(approval.get("items_reviewed", [])) != want:
        why.append("items_reviewed does not match the proposal's items")
    if len(want) > ATTENTION_BUDGET:
        why.append(f"{len(want)} items exceed the attention budget of {ATTENTION_BUDGET}")
    # Condition 6 (review finding 6): every item must have been answered "propose" by the gate. The
    # evaluation is read from beside the proposal, or from the run folder.
    ev_path = os.path.join(os.path.dirname(proposal_path or os.path.join(d, "proposal.json")), "gate-evaluation.json")
    ev_path = ev_path if os.path.exists(ev_path) else os.path.join(d, "gate-evaluation.json")
    if os.path.exists(ev_path):
        with open(ev_path, encoding="utf-8") as f:
            answers = {f"{r['board']}:{r['id']}": r["answer"] for r in json.load(f)["rows"]}
        for key in want:
            if answers.get(key) != "propose":
                why.append(f"{key} was not proposed by the gate (answer: {answers.get(key, 'not evaluated')})")
    else:
        why.append("no gate evaluation found for this proposal")
    # A second, differently computed binding (review finding 10): the SHA-256 of the proposal file's raw
    # bytes at approval time, when the approval records one. It shares no code with fingerprint().
    if "proposal_file_sha256" in approval:
        with open(proposal_path or os.path.join(d, "proposal.json"), "rb") as f:
            if hashlib.sha256(f.read()).hexdigest() != approval["proposal_file_sha256"]:
                why.append("proposal file bytes changed since approval")
    recheck = "not run"
    if recheck_live:
        with open(os.path.join(ROOT, "config", "boards.json"), encoding="utf-8") as f:
            boards = {b["board"]: b for b in json.load(f)["boards"]}
        recheck = {}
        for i in proposal["items"]:
            url = agent.single_lookup_url(boards[i["board"]], i["id"])
            http = agent.http_get(url)[0] if url else None
            recheck[f"{i['board']}:{i['id']}"] = {"url": url, "http": http, "at": now().isoformat(timespec="seconds")}
            if http != 200:
                why.append(f"{i['board']}:{i['id']} is not live at use time (HTTP {http})")
    return {"counts": not why, "reasons": why or ["all conditions hold"], "checked_at": at.isoformat(timespec="seconds"),
            "fingerprint_now": recomputed, "live_recheck": recheck}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["evaluate", "propose", "verify"])
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--recheck-live", action="store_true")
    a = ap.parse_args()
    if paused():
        raise SystemExit("PAUSED: config/PAUSE exists; the owner must remove it (REGISTER.md)")
    if a.cmd == "evaluate":
        ev = evaluate(a.run_id)
        print(json.dumps({k: ev[k] for k in ("evaluated", "counts", "skip_rate")}, indent=1))
    elif a.cmd == "propose":
        p = propose(a.run_id)
        print(json.dumps({"items": [f"{i['board']}:{i['id']} {i['title']}" for i in p["items"]],
                          "deferred_for_attention_budget": p["deferred_for_attention_budget"],
                          "expires_at": p["expires_at"], "fingerprint": p["fingerprint"]}, indent=1))
    else:
        print(json.dumps(verify(a.run_id, recheck_live=a.recheck_live), indent=1))


if __name__ == "__main__":
    main()
