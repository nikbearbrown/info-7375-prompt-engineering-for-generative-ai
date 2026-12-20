"""The approval gate (APPROVAL.md). Three commands:

python -m agent.gate propose --run <run>                    # proposal.json from today's live run
python -m agent.gate decide  --proposal P --as yudan --decision approve|refuse|defer|escalate --confirm <fp[:12]> [--note ...]
python -m agent.gate check   --proposal P [--recheck]       # APPROVED / REFUSED / DEFERRED / ESCALATED

--from-memory M --seed-dead KEY   builds a proposal the WRONG way (from memory, no lookups), only for the
                                  controlled failure in FAILURE.md. Its items are labelled liveness kind "memory".
"""
import argparse
import datetime as dt
import hashlib
import json
import os
import re
import sys

from agent import checks as C
from agent import filter as F
from agent.policy import Policy, Refused
from agent.tools import http_get

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOOKUP = {"greenhouse": "https://boards-api.greenhouse.io/v1/boards/{b}/jobs/{i}",
          "lever": "https://api.lever.co/v0/postings/{b}/{i}"}
# fix for review finding 22 (2026-12-13): add H-1B and the spelled-out names; do not match "OPT-in"/"OPT-out"
AUTH_WORDS = re.compile(r"(?<![A-Za-z])(F-1|STEM OPT|OPT|CPT|H-1B|Optional Practical Training|Curricular Practical Training)(?![A-Za-z-])")
FP_FIELDS = ("key", "title", "location", "url", "decision", "text_sha256")
NOT_APPROVERS = {"claude", "agent", "assistant"}


def utc(t=None):
    return (t or dt.datetime.now(dt.timezone.utc)).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse(s):
    return dt.datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc)


def cfg():
    return json.load(open(os.path.join(ROOT, "config", "gate.json"), encoding="utf-8"))


def approvers():
    return set(json.load(open(os.path.join(ROOT, "config", "approvers.json"), encoding="utf-8"))["approvers"])


def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def fingerprint(proposal):
    body = {"scope": proposal["scope"], "expires_at": proposal["expires_at"],
            "items": sorted(({f: it[f] for f in FP_FIELDS} for it in proposal["items"]), key=lambda x: x["key"])}
    return hashlib.sha256(canonical(body)).hexdigest()


# ---------------------------------------------------------------- item rules (APPROVAL §5)
def offline_rules(posting, scored):
    """Rules that need no network. Returns (skip_reasons, escalate_reasons)."""
    skip, esc = [], []
    if scored["decision"] == "reject":
        skip.append(f"filter v4 rejected it (score {scored['score']})")
    if scored["parts"]["citizen"]:
        skip.append(f"requires citizenship or clearance: {scored['parts']['citizen']}")
    loc = C.location_check(posting.get("location") or "")
    if loc != "us":
        skip.append(f"location check says '{loc}' for '{posting.get('location')}'")
    sp = next(c for c in scored["claims"] if c["claim"] == "the posting does not rule out sponsorship")
    if sp["label"] == "supported":
        esc.append(f"the only evidence of sponsorship is the posting's own sentence {sp['evidence']} (JS4 R5)")
    m = AUTH_WORDS.search(posting.get("text") or "")
    if m:
        esc.append(f"the posting names '{m.group(1)}': whether it applies to Mira is for the international student office")
    return skip, esc


def lookup(key, fetcher, policy, counter, limit):
    system, board, pid = key.split("/", 2)
    if system not in LOOKUP:
        return {"kind": "listing-only", "status": None, "at": utc(), "url": None}
    if counter[0] >= limit:
        return {"kind": "not-checked (lookup budget used)", "status": None, "at": utc(), "url": None}
    url = LOOKUP[system].format(b=board, i=pid)
    policy.check_fetch(url)
    counter[0] += 1
    try:
        status, _ = fetcher(url, 30)
    except OSError as e:
        status = None
        url += f" ({e.__class__.__name__})"
    return {"kind": "lookup", "status": status, "at": utc(), "url": url}


def live_rule(liveness, listed_today):
    if liveness["kind"] == "lookup":
        return [] if liveness["status"] == 200 else [f"own URL returned {liveness['status']}: dead or unreachable"]
    if liveness["kind"] == "listing-only":
        return [] if listed_today else ["not in today's listing"]
    return [f"liveness not verified today ({liveness['kind']})"]


# ---------------------------------------------------------------- inputs
def run_postings(run):
    out = {}
    for w in ("A", "B"):
        d = json.load(open(os.path.join(ROOT, "runs", run, f"worker-{w}.json"), encoding="utf-8"))
        ps = d["postings"].values() if isinstance(d["postings"], dict) else d["postings"]
        for p in ps:
            out[f"{p['board']}/{p['id']}"] = p
        scope_boards = [f"{b['system']}/{b['board']}" for b in d["boards"]]
        times = [b["fetched_at"] for b in d["boards"]]
        out.setdefault("__scope__", {"boards": [], "fetched_at": []})
        out["__scope__"]["boards"] += scope_boards
        out["__scope__"]["fetched_at"] += times
        out.setdefault("__mode__", d["mode"])
    return out


def item_of(key, p, scored, liveness):
    return {"key": key, "title": p["title"].strip(), "location": p.get("location") or "", "url": p.get("url"),
            "decision": scored["decision"], "score": scored["score"],
            "text_sha256": hashlib.sha256((p.get("text") or "").encode("utf-8")).hexdigest(),
            "claims": [{"claim": c["claim"], "label": c["label"], "evidence": c["evidence"]} for c in scored["claims"]],
            "liveness": liveness}


# ---------------------------------------------------------------- propose
def propose(run, fetcher=http_get, from_memory=None, seed_dead=None, out_name="proposal.json", now=None):
    g = cfg()
    fcfg = F.load(os.path.join(ROOT, "filter", "filter-v4.json"))
    hosts = json.load(open(os.path.join(ROOT, "config", "allowlist.json")))["hosts"]
    policy = Policy(ROOT, hosts)
    now = now or dt.datetime.now(dt.timezone.utc)
    trace = []
    if from_memory:
        mem = json.load(open(from_memory, encoding="utf-8"))
        texts = {}
        for e in mem["data"].values():
            r = e["last_listed"]["run"]
            if r not in texts:
                texts[r] = run_postings(r)
        posts = {k: {**texts[e["last_listed"]["run"]].get(k, {}), "board": e["board"], "id": e["id"], "title": e["title"],
                     "location": e["location"], "url": e["url"]}
                 for k, e in mem["data"].items() if e["status"] == "listed"}
        if seed_dead:
            e = mem["data"][seed_dead]
            posts[seed_dead] = {**texts[e["last_listed"]["run"]].get(seed_dead, {}), "board": e["board"], "id": e["id"],
                                "title": e["title"], "location": e["location"], "url": e["url"]}
        scope = {"run": run, "mode": "memory (WRONG WAY, controlled failure)", "boards": sorted({p["board"] for p in posts.values()}),
                 "fetched_at": f"memory version {mem['version']}"}
        expires = utc(now + dt.timedelta(hours=g["expiry_hours"]))
        listed_today = set()
    else:
        allp = run_postings(run)
        sc = allp.pop("__scope__")
        mode = allp.pop("__mode__")
        posts = allp
        listed_today = set(posts)
        first = min(sc["fetched_at"])
        scope = {"run": run, "mode": mode, "boards": sorted(sc["boards"]), "fetched_at": first}
        expires = utc(parse(first) + dt.timedelta(hours=g["expiry_hours"]))
    evaluated, offline_pass, skipped, escalated = 0, [], {}, []
    for key, p in posts.items():
        if not p.get("text") and not from_memory:
            continue
        evaluated += 1
        s = F.score({"key": key, "title": p["title"], "location": p.get("location") or "", "text": p.get("text") or ""}, fcfg)
        skip, esc = offline_rules(p, s)
        if skip:
            skipped[key] = skip
        elif esc:
            escalated.append({"key": key, "title": p["title"].strip(), "url": p.get("url"), "reasons": esc})
        else:
            offline_pass.append((s["score"], p["title"].strip(), key, p, s))
    offline_pass.sort(key=lambda x: (-x[0], x[1], x[2]))
    if seed_dead and all(k != seed_dead for *_, k, _p, _s in offline_pass):
        e = posts[seed_dead]
        s = F.score({"key": seed_dead, "title": e["title"], "location": e["location"], "text": e.get("text") or ""}, fcfg)
        offline_pass.insert(0, (s["score"], e["title"], seed_dead, e, s))
        skipped.pop(seed_dead, None)
    items, counter = [], [0]
    for score, title, key, p, s in offline_pass:
        if len(items) >= g["attention_budget"]:
            break
        if from_memory:
            liv = {"kind": "memory", "status": "listed", "at": None, "url": None,
                   "note": "SEEDED dead posting" if key == seed_dead else "memory says listed"}
            items.append(item_of(key, p, s, liv))
            continue
        liv = lookup(key, fetcher, policy, counter, g["max_lookups"])
        trace.append({"key": key, **liv})
        dead = live_rule(liv, key in listed_today)
        if dead:
            skipped[key] = dead
            continue
        items.append(item_of(key, p, s, liv))
    in_items = {it["key"] for it in items}
    queue = [k for *_, k, _p, _s in offline_pass if k not in in_items and k not in skipped]
    proposal = {"created_at": utc(now), "expires_at": expires, "scope": scope,
                "attention_budget": g["attention_budget"], "items": items, "escalated": escalated,
                "queue": {"count": len(queue), "keys": queue},
                "evaluated": evaluated, "skipped_count": len(skipped), "skipped": skipped,
                "lookups_used": counter[0], "lookup_trace": trace}
    proposal["fingerprint"] = fingerprint(proposal)
    path = os.path.join(ROOT, "runs", run, out_name)
    policy.check_write(path)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    json.dump(proposal, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return path, proposal


# ---------------------------------------------------------------- decide
def decide(proposal_path, who, decision, confirm, note="", now=None):
    p = json.load(open(proposal_path, encoding="utf-8"))
    fp = fingerprint(p)
    if who.lower() in NOT_APPROVERS or who not in approvers():
        raise Refused(f"refused: '{who}' is not an approver (config/approvers.json); nothing written")
    if decision not in ("approve", "refuse", "defer", "escalate"):
        raise Refused(f"refused: unknown decision {decision}")
    if not confirm or not fp.startswith(confirm) or len(confirm) < 12:
        raise Refused(f"refused: --confirm must be the first 12 characters of the fingerprint shown in the review; "
                      f"got '{confirm}'. Nothing written")
    now = now or dt.datetime.now(dt.timezone.utc)
    rec = {"run": p["scope"]["run"], "fingerprint": fp, "decision": decision, "by": who, "at": utc(now), "note": note,
           "proposal": os.path.relpath(proposal_path, ROOT).replace("\\", "/")}
    d = os.path.join(ROOT, "runs", "approvals")
    path = os.path.join(d, f"{p['scope']['run']}-{fp[:12]}-{rec['at'].replace(':', '')}.json")
    Policy(ROOT, []).check_write(path)
    os.makedirs(d, exist_ok=True)
    json.dump(rec, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return path, rec


def records_for(run):
    d = os.path.join(ROOT, "runs", "approvals")
    if not os.path.isdir(d):
        return []
    recs = [json.load(open(os.path.join(d, f), encoding="utf-8")) for f in sorted(os.listdir(d))
            if f.endswith(".json") and f != "revoked.json"]
    return sorted((r for r in recs if r["run"] == run), key=lambda r: r["at"])


def revoked():
    p = os.path.join(ROOT, "runs", "approvals", "revoked.json")
    return set(json.load(open(p, encoding="utf-8"))) if os.path.exists(p) else set()


# ---------------------------------------------------------------- check
def check(proposal_path, recheck=False, fetcher=http_get, now=None, write=True):
    p = json.load(open(proposal_path, encoding="utf-8"))
    g = cfg()
    now = now or dt.datetime.now(dt.timezone.utc)
    fp = fingerprint(p)
    reasons, item_fail = [], {}
    wk = json.load(open(os.path.join(ROOT, "config", "workers.json"), encoding="utf-8"))
    allowed = {f"{s}/{b}" for w in ("A", "B") for s, b in wk[w]}
    # P4 scope
    bad = [b for b in p["scope"]["boards"] if b not in allowed]
    if bad:
        reasons.append(f"P4: boards outside the allow-list: {bad}")
    if p["scope"].get("mode") != "live":
        reasons.append(f"P4: the proposal was not built from a live run of today (mode: {p['scope'].get('mode')})")
    # decision records (read first: an approval forces a fresh recheck, review finding 2)
    recs = records_for(p["scope"]["run"])
    mine = [r for r in recs if r["fingerprint"] == fp]
    others = [r for r in recs if r["fingerprint"] != fp]
    rec = mine[-1] if mine else None
    if rec is not None and rec["decision"] == "approve":
        recheck = True
    # P6 items
    hosts = json.load(open(os.path.join(ROOT, "config", "allowlist.json")))["hosts"]
    policy, counter, rechecks = Policy(ROOT, hosts), [0], []
    for it in p["items"]:
        liv = it["liveness"]
        if recheck:
            liv = lookup(it["key"], fetcher, policy, counter, g["max_lookups"])
            if liv["kind"] == "listing-only":
                liv = {**liv, "kind": "listing-only" if it["liveness"]["kind"] == "listing-only" else "not verified"}
            rechecks.append({"key": it["key"], **liv})
        fails = live_rule(liv, it["liveness"]["kind"] == "listing-only")
        if C.location_check(it["location"]) != "us":
            fails.append(f"location check says '{C.location_check(it['location'])}'")
        if it["decision"] == "reject":
            fails.append("filter v4 rejected it")
        if fails:
            item_fail[it["key"]] = {"title": it["title"], "why": fails}
    if item_fail:
        reasons.append(f"P6: {len(item_fail)} item(s) fail the item rules")
    if reasons:
        verdict = "REFUSED"
    elif rec is None:
        if others:
            verdict = "REFUSED"
            reasons.append(f"P1: proposal changed since the last decision: that decision was for fingerprint "
                           f"{others[-1]['fingerprint'][:12]} ({others[-1]['decision']} by {others[-1]['by']}), "
                           f"this proposal is {fp[:12]}")
        else:
            verdict = "DEFERRED"
            reasons.append("no decision recorded for this proposal yet")
    elif rec["decision"] == "refuse":
        verdict = "REFUSED"
        reasons.append(f"refused by {rec['by']} at {rec['at']}: {rec['note']}")
    elif rec["decision"] == "defer":
        verdict = "DEFERRED"
        reasons.append(f"deferred by {rec['by']} at {rec['at']}: {rec['note']}")
    elif rec["decision"] == "escalate":
        verdict = "ESCALATED"
        reasons.append(f"escalated by {rec['by']} at {rec['at']}: {rec['note']}")
    else:
        if rec["by"] not in approvers():
            reasons.append(f"P2: {rec['by']} is not an approver")
        if parse(rec["at"]) > parse(p["expires_at"]) or now > parse(p["expires_at"]):
            reasons.append(f"P3: expired at {p['expires_at']}")
        if any(len(r) >= 12 and fp.startswith(r) for r in revoked()):  # prefix accepted (review finding 10)
            reasons.append("P5: this approval was revoked")
        verdict = "REFUSED" if reasons else "APPROVED"
        if verdict == "APPROVED":
            reasons.append(f"P1–P6 hold: approved by {rec['by']} at {rec['at']} for fingerprint {fp[:12]}")
    result = {"checked_at": utc(now), "proposal": os.path.relpath(proposal_path, ROOT).replace("\\", "/"),
              "fingerprint": fp, "verdict": verdict, "reasons": reasons, "failing_items": item_fail,
              "escalated_items": [e["key"] for e in p.get("escalated", [])],
              "queue_not_reviewed": p.get("queue", {}).get("count", 0), "rechecks": rechecks}
    if write:
        d = os.path.dirname(proposal_path)
        out = os.path.join(d, f"gate-check-{os.path.basename(proposal_path).replace('.json', '')}-{result['checked_at'].replace(':', '')}.json")
        Policy(ROOT, []).check_write(out)
        json.dump(result, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        if verdict == "APPROVED":
            lines = [f"# Approved shortlist — {p['scope']['run']}", "",
                     f"Approved by {rec['by']} at {rec['at']} · fingerprint `{fp}` · expires {p['expires_at']}.",
                     "The agent does nothing with this list. Any application is made by a person.", "",
                     "| # | Posting | Location | Liveness | Score |", "|---|---|---|---|---|"]
            for i, it in enumerate(p["items"], 1):
                lv = it["liveness"]
                lines.append(f"| {i} | [{it['title']}]({it['url']}) (`{it['key']}`) | {it['location']} | "
                             f"{lv['kind']} {lv['status'] or ''} {lv['at'] or ''} | {it['score']} |")
            open(os.path.join(d, "approved-shortlist.md"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
    return result


def show(p):
    print(f"Proposal for run {p['scope']['run']} ({p['scope']['mode']}); listings fetched {p['scope']['fetched_at']}; "
          f"expires {p['expires_at']}")
    print(f"Evaluated {p['evaluated']}, skipped {p['skipped_count']}, escalated {len(p['escalated'])}, "
          f"in this proposal {len(p['items'])} (attention budget {p['attention_budget']}), queue not reviewed {p['queue']['count']}")
    for i, it in enumerate(p["items"], 1):
        lv = it["liveness"]
        print(f" {i:2}. [{it['score']}] {it['title']} | {it['location']} | {it['key']} | {lv['kind']} {lv['status']}")
    for e in p["escalated"]:
        print(f" ESCALATED {e['key']} {e['title']}: {'; '.join(e['reasons'])}")
    print(f"FINGERPRINT {p['fingerprint']}")


def main(argv=None):
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    a1 = sub.add_parser("propose")
    a1.add_argument("--run", required=True)
    a1.add_argument("--from-memory")
    a1.add_argument("--seed-dead")
    a1.add_argument("--out", default="proposal.json")
    a2 = sub.add_parser("decide")
    a2.add_argument("--proposal", required=True)
    a2.add_argument("--as", dest="who", required=True)
    a2.add_argument("--decision", required=True)
    a2.add_argument("--confirm", default="")
    a2.add_argument("--note", default="")
    a3 = sub.add_parser("check")
    a3.add_argument("--proposal", required=True)
    a3.add_argument("--recheck", action="store_true")
    a = ap.parse_args(argv)
    if a.cmd == "propose":
        path, p = propose(a.run, from_memory=a.from_memory, seed_dead=a.seed_dead, out_name=a.out)
        show(p)
        print("written", os.path.relpath(path, ROOT))
    elif a.cmd == "decide":
        try:
            path, rec = decide(a.proposal, a.who, a.decision, a.confirm, a.note)
        except Refused as e:
            print(e)
            return 2
        print(f"recorded: {rec['decision']} by {rec['by']} at {rec['at']} for fingerprint {rec['fingerprint'][:12]} -> "
              f"{os.path.relpath(path, ROOT)}")
    else:
        r = check(a.proposal, recheck=a.recheck)
        print(json.dumps({k: v for k, v in r.items() if k != "rechecks"}, ensure_ascii=False, indent=1))
        for x in r["rechecks"]:
            print("recheck", x["key"], x["kind"], x["status"])
        return 0 if r["verdict"] == "APPROVED" else 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
