"""The final-project agent (FINAL-PLAN.md). One loop, one human gate.

python -m agent.final run --run NAME [--fixture fixtures/demo] [--rules v5|v4]   observe -> decide -> act -> record -> stop
python -m agent.final set-passphrase                                             the approver, in their own terminal
python -m agent.final decide --run NAME --decision approve|refuse|defer|escalate --confirm FP12 [--reject-items 1,4] [--note ...]
python -m agent.final check  --run NAME [--recheck]                              APPROVED / REFUSED / DEFERRED / ESCALATED

There is no language model in this loop. It stops on a budget or an exit listed in EXITS, never because something
"said it was done". Every fetch, and every write of the loop, goes through agent.policy.Policy. Not checked by Policy:
set-passphrase (writes config/), the memory store's own files, and the approved shortlist (review finding 17).
"""
import argparse
import datetime as dt
import getpass
import hashlib
import hmac
import json
import os
import re
import sys
import time

from agent import ats
from agent import checks as C
from agent import filter as F
from agent import gate as G
from agent import rules5 as R
from agent.policy import Policy, Refused
from agent.rule import plain
from agent.store import VersionedStore
from agent.tools import http_get

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIMITS = {"max_requests": 12, "max_lookups": 15, "max_seconds": 180, "attention_budget": 10}
EXITS = {"finished": 0, "attention-full": 0, "budget-exhausted": 3, "no-board-refreshed": 2}   # gate refusal: 5
NOT_APPROVERS = {"claude", "agent", "assistant"}
ITERATIONS = 200_000


def utc(t):
    return t.strftime("%Y-%m-%dT%H:%M:%SZ")


def path(*p):
    return os.path.join(ROOT, *p)


def rjson(f):
    with open(f, encoding="utf-8") as fh:
        return json.load(fh)


def wjson(f, obj, indent=1):
    with open(f, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, ensure_ascii=False, indent=indent)


def wtext(f, s, mode="w"):
    with open(f, mode, encoding=None if "b" in mode else "utf-8") as fh:
        fh.write(s)


def load(*p):
    return rjson(path(*p))


def limits(override=None):
    lim = dict(LIMITS)
    g = load("config", "gate.json")
    lim["attention_budget"], lim["max_lookups"] = g["attention_budget"], g["max_lookups"]
    if os.path.exists(path("config", "budget.json")):
        b = load("config", "budget.json")
        lim["max_requests"], lim["max_seconds"] = b["max_requests"], b["max_seconds"]
    for k, v in (override or {}).items():
        if k not in lim:
            raise ValueError(f"unknown limit {k}")
        if v > lim[k]:
            raise ValueError(f"{k}={v} is above the configured {lim[k]}: a limit may be lowered here, never raised")
        lim[k] = v
    return lim


class Log:
    """runs/NAME/loop.jsonl: one line per step. The stop line is written exactly once, last."""
    def __init__(self, file, policy, t0):
        self.file, self.t0 = file, t0
        policy.check_write(file)
        os.makedirs(os.path.dirname(file), exist_ok=True)
        wtext(file, "")

    def __call__(self, step, **e):
        with open(self.file, "a", encoding="utf-8") as fh:
            fh.write(json.dumps({"t": round(time.monotonic() - self.t0, 3), "step": step, **e}, ensure_ascii=False) + "\n")


def memory_store(fixture=False):
    """Live runs and synthetic fixture runs keep separate memories, so a demo never changes what a live run skips."""
    return VersionedStore(path("runs", "final-state-fixture" if fixture else "final-state", "memory.json"), "final-memory")


def text_sha(t):
    return hashlib.sha256((t or "").encode("utf-8")).hexdigest()


# ================================================================ the loop
def run(name, fixture=None, rules="v5", fetcher=http_get, now=None, limits_override=None, limits=None):
    lim = globals()["limits"](limits or limits_override)
    now = now or dt.datetime.now(dt.timezone.utc)
    t0 = time.monotonic()
    hosts = load("config", "allowlist.json")["hosts"]
    policy = Policy(ROOT, hosts)
    d = path("runs", name)
    log = Log(os.path.join(d, "loop.jsonl"), policy, t0)
    mem = memory_store(bool(fixture))
    version, data = mem.read(first_run=True)
    rejected = data.get("rejected", {})
    if fixture:
        fx = os.path.abspath(fixture)
        boards = rjson(os.path.join(fx, "boards.json"))["boards"]
        lookups = rjson(os.path.join(fx, "lookups.json"))
    else:
        wk = load("config", "workers.json")
        boards = [b for w in ("A", "B") for b in wk[w]]
        lookups = None
    mode = "fixture (SYNTHETIC)" if fixture else "live"
    log("observe", event="start", run=name, mode=mode, rules=rules, boards=[f"{b[0]}/{b[1]}" for b in boards],
        memory_version=version, remembered_rejections=len(rejected), limits=lim)

    # ---------------------------------------------------------- OBSERVE: one board per iteration
    exit_reason, requests, fetched, posts, times = None, 0, [], {}, []
    for b in boards:
        system, board = b[0], b[1]
        if requests >= lim["max_requests"] or time.monotonic() - t0 > lim["max_seconds"]:
            exit_reason = "budget-exhausted"
            log("observe", event="budget-exhausted", board=f"{system}/{board}", requests=requests,
                seconds=round(time.monotonic() - t0, 1))
            break
        try:
            url = ats.url(system, board)
            policy.check_fetch(url)
        except (Refused, ats.BadShape) as e:
            log("observe", event="refused", board=f"{system}/{board}", reason=str(e))
            continue
        requests += 1
        if fixture:
            with open(os.path.join(fx, b[2]), "rb") as fh:
                status, raw = 200, fh.read()
        else:
            try:
                status, raw = fetcher(url, 30)
            except OSError as e:
                status, raw = None, str(e).encode()
        at = utc(dt.datetime.now(dt.timezone.utc)) if not fixture else utc(now)
        log("observe", event="fetch", board=f"{system}/{board}", url=url, status=status, bytes=len(raw or b""),
            sha256=hashlib.sha256(raw or b"").hexdigest())
        if status != 200:
            continue
        ev = os.path.join(d, "evidence", f"{system}-{board}.json")
        policy.check_write(ev)
        os.makedirs(os.path.dirname(ev), exist_ok=True)
        wtext(ev, raw, "wb")
        try:
            parsed = ats.parse(system, raw)
        except ats.BadShape as e:
            log("observe", event="parse-failed", board=f"{system}/{board}", reason=str(e))
            continue
        fetched.append(f"{system}/{board}")
        times.append(at)
        for p in parsed:
            key = f"{system}/{board}/{p['id']}"
            posts[key] = {"key": key, "board": f"{system}/{board}", "id": str(p["id"]), "title": (p["title"] or "").strip(),
                          "location": (p.get("location") or {}).get("name", "") or "", "url": p.get("absolute_url", ""),
                          "text": plain(p.get("content", ""))}
        log("observe", event="parsed", board=f"{system}/{board}", postings=len(parsed))

    # ---------------------------------------------------------- DECIDE: the rules, per posting
    run_date = now.date()
    cfg = F.load(path("filter", "filter-v4.json"))
    skipped, escalated, cands = {}, [], []
    for key, p in posts.items():
        o = R.outcome(p, run_date, rules=rules, rejected=rejected, cfg=cfg)
        if o["outcome"] == "skip":
            skipped[key] = o["reasons"]
        elif o["outcome"] == "escalate":
            escalated.append({"key": key, "title": p["title"], "url": p["url"], "reasons": o["reasons"]})
        else:
            cands.append((o["scored"]["score"], p["title"], key, o["scored"]))
    cands.sort(key=lambda x: (-x[0], x[1], x[2]))
    log("decide", rules=rules, run_date=run_date.isoformat(), evaluated=len(posts), skipped=len(skipped),
        escalated=len(escalated), candidates=len(cands))

    # ---------------------------------------------------------- ACT: live lookups until the attention budget is full
    items, used, trace = [], 0, []
    for score, title, key, scored in cands:
        if len(items) >= lim["attention_budget"]:
            break
        if time.monotonic() - t0 > lim["max_seconds"]:          # review finding 11: the time limit also bounds ACT
            exit_reason = exit_reason or "budget-exhausted"
            log("act", event="budget-exhausted", reason="seconds", seconds=round(time.monotonic() - t0, 1))
            break
        system = key.split("/", 1)[0]
        if fixture:
            if used >= lim["max_lookups"]:
                liv = {"kind": "not-checked (lookup budget used)", "status": None, "at": utc(now), "url": None}
            else:
                used += 1
                liv = {"kind": "lookup (fixture)", "status": lookups.get(key, 200), "at": utc(now), "url": None}
        else:
            c = [used]
            liv = G.lookup(key, fetcher, policy, c, lim["max_lookups"])
            used = c[0]
        log("act", event="lookup", key=key, kind=liv["kind"], status=liv["status"])
        trace.append({"key": key, **liv})
        if liv["kind"].startswith("not-checked"):            # review finding 12: unchecked stays in the queue
            exit_reason = exit_reason or "budget-exhausted"
            log("act", event="budget-exhausted", reason="lookups")
            break
        ok = liv["status"] == 200 or (liv["kind"] == "listing-only")
        if not ok:
            skipped[key] = [f"liveness: {liv['kind']} {liv['status']}"]
            continue
        p = posts[key]
        items.append({"key": key, "title": p["title"], "location": p["location"], "url": p["url"],
                      "decision": scored["decision"], "score": scored["score"], "text_sha256": text_sha(p["text"]),
                      "text": p["text"], "liveness": liv,
                      "claims": [{"claim": c["claim"], "label": c["label"], "evidence": c["evidence"]} for c in scored["claims"]]})
    if exit_reason is None and len(items) >= lim["attention_budget"]:
        exit_reason = "attention-full"
    if exit_reason is None and not fetched:
        exit_reason = "no-board-refreshed"
    in_items = {it["key"] for it in items}
    queue = [k for *_, k, _s in cands if k not in in_items and k not in skipped]
    g = load("config", "gate.json")
    proposal = {"created_at": utc(now), "expires_at": utc(now + dt.timedelta(hours=g["expiry_hours"])),
                "scope": {"run": name, "mode": mode, "rules": rules, "boards": sorted(fetched),
                          "fetched_at": min(times) if times else None,
                          "partial": len(set(fetched)) < len({f"{b[0]}/{b[1]}" for b in boards}),   # review finding 10
                          "boards_not_read": sorted({f"{b[0]}/{b[1]}" for b in boards} - set(fetched))},
                "attention_budget": lim["attention_budget"], "items": items, "escalated": escalated,
                "queue": {"count": len(queue), "keys": queue}, "evaluated": len(posts),
                "skipped_count": len(skipped), "skipped": skipped, "lookups_used": used, "lookup_trace": trace}
    proposal["fingerprint"] = G.fingerprint(proposal)
    pp = os.path.join(d, "proposal.json")
    policy.check_write(pp)
    wjson(pp, proposal)
    sheet = review_sheet(proposal, os.path.join(d, "REVIEW-SHEET.md"), policy)
    log("act", event="write", proposal=os.path.relpath(pp, ROOT).replace("\\", "/"), items=len(items),
        fingerprint=proposal["fingerprint"])

    # ---------------------------------------------------------- RECORD: memory (first-seen dates; rejections kept)
    def change(data):
        data = dict(data)
        seen = dict(data.get("seen", {}))
        for k in posts:
            seen.setdefault(k, run_date.isoformat())
        data["seen"] = seen
        data.setdefault("rejected", {})
        data["last_run"] = {"run": name, "at": utc(now), "mode": mode}
        return data
    if version == 0 and not os.path.exists(mem.path):
        new_version = mem.write(change({}), 0, f"run:{name}")
    else:
        new_version = mem.update(f"run:{name}", change)
    log("record", memory=os.path.relpath(mem.path, ROOT).replace("\\", "/"), memory_version_before=version,
        memory_version_after=new_version, seen_total=len(mem.read()[1]["seen"]))

    # ---------------------------------------------------------- STOP
    exit_reason = exit_reason or "finished"
    log("stop", exit=exit_reason, requests=requests, lookups=used, items=len(items),
        seconds=round(time.monotonic() - t0, 1))
    return {"exit": exit_reason, "proposal": pp, "sheet": sheet, "proposal_doc": proposal,
            "memory_version": new_version}


KEY_SENT = re.compile(r"(degree|bachelor|master|graduat|enrolled|pursuing|years|experience|sponsor|visa|authoriz|citizen|"
                      r"clearance|deadline|appl(y|ication)|close|through|salary|\$\d|hourly|intern)", re.I)


def review_sheet(p, file, policy):
    L = [f"# Review sheet — run {p['scope']['run']} ({p['scope']['mode']}, rules {p['scope']['rules']})", "",
         f"Fingerprint `{p['fingerprint']}` · confirm code **`{p['fingerprint'][:12]}`** · expires {p['expires_at']}", "",
         f"Evaluated {p['evaluated']}, skipped {p['skipped_count']}, escalated {len(p['escalated'])}, "
         f"in this proposal {len(p['items'])} (attention budget {p['attention_budget']}), "
         f"queue not reviewed {p['queue']['count']}." + (" **PARTIAL: the request budget ran out.**" if p['scope']['partial'] else ""),
         "", "The sentences below were picked by a keyword search and **can miss the deciding sentence. Open each link.**",
         "Write your verdict per item. To reject items, use `--reject-items` with these numbers.", ""]
    for i, it in enumerate(p["items"], 1):
        L += [f"## {i}. {it['title']}", "", f"- {it['location']}", f"- <{it['url']}>",
              f"- `{it['key']}` · filter v4 {it['decision']}, score {it['score']} · liveness {it['liveness']['kind']} "
              f"{it['liveness']['status']}", ""]
        sents = [s for s in R.sentences(it["text"]) if KEY_SENT.search(s) and len(s) < 400][:10]
        L += [f"  - {s}" for s in sents] + ["", "My verdict: ______", ""]
    for e in p["escalated"]:
        L += [f"- ESCALATED `{e['key']}` {e['title']}: {'; '.join(e['reasons'])}"]
    policy.check_write(file)
    wtext(file, "\n".join(L) + "\n")
    return file


# ================================================================ the human gate
def secret_path():
    return path("config", "approver-secret.json")


def _hash(pw, salt):
    return hashlib.pbkdf2_hmac("sha256", pw.encode("utf-8"), salt, ITERATIONS).hex()


def set_passphrase(name, ask=getpass.getpass, interactive=None):
    """Run by the approver in their own terminal. Writes config/approver-secret.json (git-ignored): a salted hash."""
    interactive = sys.stdin.isatty() if interactive is None else interactive
    if not interactive:
        raise Refused("refused: set-passphrase must be typed by the approver in an interactive terminal")
    if name not in approvers():
        raise Refused(f"refused: {name} is not in config/approvers.json")
    if os.path.exists(secret_path()):                          # review finding 2: no silent replacement
        old = rjson(secret_path())
        cur = ask(f"Current passphrase for {old['name']}: ")
        if not hmac.compare_digest(_hash(cur, bytes.fromhex(old["salt"])), old["hash"]):
            raise Refused("refused: a passphrase is already set and the current one was not given; nothing written")
    pw = ask(f"New passphrase for {name}: ")
    if len(pw) < 8 or ask("Type it again: ") != pw:
        raise Refused("refused: the passphrases differ or are shorter than 8 characters; nothing written")
    salt = os.urandom(16)
    doc = {"name": name, "salt": salt.hex(), "iterations": ITERATIONS, "hash": _hash(pw, salt),
           "set_at": utc(dt.datetime.now(dt.timezone.utc))}
    wjson(secret_path(), doc)
    return doc["hash"][:12]


def approvers():
    return set(load("config", "approvers.json")["approvers"])


def decide(proposal_path, who, decision, confirm, note="", reject_items=(), ask=getpass.getpass, interactive=None,
           now=None):
    p = rjson(proposal_path)
    fp = G.fingerprint(p)
    if who.lower() in NOT_APPROVERS or who not in approvers():
        raise Refused(f"refused: '{who}' is not an approver; nothing written")
    if decision not in ("approve", "refuse", "defer", "escalate"):
        raise Refused(f"refused: unknown decision {decision}")
    if reject_items and decision != "refuse":                 # review finding 18
        raise Refused("refused: --reject-items goes only with refuse; nothing written")
    if not confirm or len(confirm) < 12 or not fp.startswith(confirm):
        raise Refused(f"refused: --confirm must be the first 12 characters of the fingerprint on the review sheet; got "
                      f"'{confirm}'. Nothing written")
    n_items = len(p["items"])
    bad_n = [n for n in reject_items if not 1 <= n <= n_items]
    if bad_n:
        raise Refused(f"refused: --reject-items {bad_n} are not item numbers on this sheet (1..{n_items})")
    interactive = sys.stdin.isatty() if interactive is None else interactive
    if not interactive:
        raise Refused("refused: decide must be typed by the approver in an interactive terminal; nothing written")
    if not os.path.exists(secret_path()):
        raise Refused("refused: no passphrase is set on this machine. The approver runs "
                      "`python -m agent.final set-passphrase` in their own terminal first. Nothing written")
    sec = rjson(secret_path())
    if sec["name"] != who:
        raise Refused(f"refused: the passphrase on this machine belongs to {sec['name']}, not {who}")
    pw = ask(f"Passphrase for {who}: ")
    if not hmac.compare_digest(_hash(pw, bytes.fromhex(sec["salt"])), sec["hash"]):
        raise Refused("refused: wrong passphrase; nothing written")
    now = now or dt.datetime.now(dt.timezone.utc)
    rej = [{"n": n, "key": p["items"][n - 1]["key"], "title": p["items"][n - 1]["title"]} for n in reject_items]
    rec = {"run": p["scope"]["run"], "fingerprint": fp, "decision": decision, "by": who, "at": utc(now), "note": note,
           "passphrase_id": sec["hash"][:12], "rejected_items": rej,
           "proposal": os.path.relpath(proposal_path, ROOT).replace("\\", "/")}
    rec["proof"] = proof(rec, sec["hash"])
    out = path("runs", "approvals", f"{rec['run']}-{fp[:12]}-{rec['at'].replace(':', '')}.json")
    Policy(ROOT, []).check_write(out)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    wjson(out, rec)
    if rej:
        def change(data):
            data = dict(data)
            r = dict(data.get("rejected", {}))
            for x in rej:
                r[x["key"]] = {"by": who, "at": rec["at"], "fingerprint": fp, "n": x["n"], "title": x["title"],
                               "note": note, "record": os.path.relpath(out, ROOT).replace("\\", "/")}
            data["rejected"] = r
            return data
        mem = memory_store("fixture" in p["scope"]["mode"])
        v, data = mem.read(first_run=True)
        mem.write(change(data), v, f"decide:{who}")
    return out, rec


def proof(rec, secret_hash):
    """review finding 1: an HMAC over the decision, keyed by the passphrase hash, which is never published. A record
    written by hand (even with the published passphrase_id) has no valid proof."""
    body = {k: rec[k] for k in ("run", "fingerprint", "decision", "by", "at", "note")}
    body["rejected"] = [r["key"] for r in rec.get("rejected_items", [])]
    return hmac.new(bytes.fromhex(secret_hash), G.canonical(body), hashlib.sha256).hexdigest()


def records(run_name):
    d = path("runs", "approvals")
    if not os.path.isdir(d):
        return []
    out = []
    for f in sorted(os.listdir(d)):
        if f.endswith(".json") and f != "revoked.json":
            r = rjson(os.path.join(d, f))
            if r.get("run") == run_name:
                out.append(r)
    return sorted(out, key=lambda r: r["at"])


def check(proposal_path, recheck=False, fetcher=http_get, now=None, write=True):
    """The gate's own check, at decision/use time. Independent of the run: it re-reads each item's stored text,
    verifies its hash (P7), and re-applies the deadline on the CHECK date (P6)."""
    p = rjson(proposal_path)
    g = load("config", "gate.json")
    now = now or dt.datetime.now(dt.timezone.utc)
    fp = G.fingerprint(p)
    reasons, fails = [], {}
    wk = load("config", "workers.json")
    allowed = {f"{s}/{b}" for w in ("A", "B") for s, b in wk[w]}
    bad = [b for b in p["scope"]["boards"] if b not in allowed]
    if bad:
        reasons.append(f"P4: boards outside the allow-list: {bad}")
    if p["scope"].get("mode") != "live":
        reasons.append(f"P4: not a live run (mode: {p['scope'].get('mode')}); a synthetic proposal can never be approved")
    if p["scope"].get("rules") != "v5":                       # review finding 9
        reasons.append(f"P4: built with rules {p['scope'].get('rules')}; only v5 (with my rejections) can be approved")
    if p["scope"].get("partial"):
        reasons.append(f"P4: partial run; boards not read: {p['scope'].get('boards_not_read')}")
    recs = records(p["scope"]["run"])
    mine = [r for r in recs if r["fingerprint"] == fp]
    others = [r for r in recs if r["fingerprint"] != fp]
    rec = mine[-1] if mine else None
    if rec is not None and rec["decision"] == "approve":
        recheck = True
    policy, counter, rechecks = Policy(ROOT, load("config", "allowlist.json")["hosts"]), [0], []
    tampered = []
    for it in p["items"]:
        why = []
        if text_sha(it.get("text")) != it["text_sha256"]:
            tampered.append(it["key"])
            why.append("P7: stored text does not match its hash")
        dl = R.deadline(it.get("text") or "", now.date())
        if dl and dl["closed"]:
            why.append(f"deadline passed on {dl['date']} (checked {now.date()}): \"{dl['quote']}\"")
        if C.location_check(it["location"]) != "us":
            why.append(f"location check says '{C.location_check(it['location'])}'")
        if recheck and "fixture" not in p["scope"]["mode"]:
            liv = G.lookup(it["key"], fetcher, policy, counter, g["max_lookups"])
            rechecks.append({"key": it["key"], **liv})
            if liv["kind"] == "lookup" and liv["status"] != 200:
                why.append(f"recheck: own URL returned {liv['status']}")
        if why:
            fails[it["key"]] = {"title": it["title"], "why": why}
    if tampered:
        reasons.append(f"P7: {len(tampered)} item text(s) changed after the proposal was made: {tampered}")
    if fails:
        reasons.append(f"P6: {len(fails)} item(s) fail the item checks")
    if rec is None:
        if others:
            reasons.append(f"P1: proposal changed since the last decision ({others[-1]['decision']} by {others[-1]['by']} "
                           f"for {others[-1]['fingerprint'][:12]}; this is {fp[:12]})")
            verdict = "REFUSED"
        else:
            verdict = "REFUSED" if reasons else "DEFERRED"
            reasons.append("no decision recorded for this proposal yet")
    elif rec["decision"] in ("refuse", "defer", "escalate"):
        verdict = {"refuse": "REFUSED", "defer": "DEFERRED", "escalate": "ESCALATED"}[rec["decision"]]
        reasons.append(f"{rec['decision']} by {rec['by']} at {rec['at']}: {rec['note']}")
    else:
        if rec["by"] not in approvers() or rec["by"].lower() in NOT_APPROVERS:
            reasons.append(f"P2: {rec['by']} is not an approver")
        if not os.path.exists(secret_path()):
            reasons.append("P2: no passphrase on this machine, so the approval cannot be verified")
        elif not hmac.compare_digest(rec.get("proof", ""), proof(rec, rjson(secret_path())["hash"])):
            reasons.append("P2: the approval's proof does not match the passphrase on this machine (hand-written or altered record)")
        if G.parse(rec["at"]) > G.parse(p["expires_at"]) or now > G.parse(p["expires_at"]):
            reasons.append(f"P3: expired at {p['expires_at']}")
        rv = path("runs", "approvals", "revoked.json")
        if os.path.exists(rv) and any(len(r) >= 12 and fp.startswith(r) for r in rjson(rv)):
            reasons.append("P5: revoked")
        verdict = "REFUSED" if reasons else "APPROVED"
        if verdict == "APPROVED":
            reasons.append(f"P1–P7 hold: approved by {rec['by']} at {rec['at']} for {fp[:12]}")
    result = {"checked_at": utc(now), "proposal": os.path.relpath(proposal_path, ROOT).replace("\\", "/"),
              "fingerprint": fp, "verdict": verdict, "reasons": reasons, "failing_items": fails,
              "escalated_items": [e["key"] for e in p.get("escalated", [])], "rechecks": rechecks}
    if write:
        d = os.path.dirname(proposal_path)
        out = os.path.join(d, f"gate-check-{result['checked_at'].replace(':', '')}.json")
        Policy(ROOT, []).check_write(out)
        wjson(out, result)
        if verdict == "APPROVED":
            L = [f"# Approved shortlist — {p['scope']['run']}", "",
                 f"Approved by {rec['by']} at {rec['at']} · fingerprint `{fp}` · expires {p['expires_at']}.",
                 "The agent does nothing with this list. Any application is made by a person.", "",
                 "| # | Posting | Location |", "|---|---|---|"]
            L += [f"| {i} | [{it['title']}]({it['url']}) | {it['location']} |" for i, it in enumerate(p["items"], 1)]
            wtext(os.path.join(d, "approved-shortlist.md"), "\n".join(L) + "\n")
    return result


# ================================================================ CLI
def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m agent.final")
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("run")
    a.add_argument("--run", required=True)
    a.add_argument("--fixture")
    a.add_argument("--rules", default="v5", choices=["v5", "v4"])
    sub.add_parser("set-passphrase").add_argument("--as", dest="who", default="yudan")
    b = sub.add_parser("decide")
    b.add_argument("--run", required=True)
    b.add_argument("--as", dest="who", default="yudan")
    b.add_argument("--decision", required=True)
    b.add_argument("--confirm", default="")
    b.add_argument("--reject-items", default="")
    b.add_argument("--note", default="")
    c = sub.add_parser("check")
    c.add_argument("--run", required=True)
    c.add_argument("--recheck", action="store_true")
    x = ap.parse_args(argv)
    try:
        if x.cmd == "run":
            out = run(x.run, fixture=x.fixture, rules=x.rules)
            p = out["proposal_doc"]
            print(f"run {x.run} ({p['scope']['mode']}, rules {x.rules}): exit {out['exit']}")
            print(f"  boards read {p['scope']['boards']}; evaluated {p['evaluated']}, skipped {p['skipped_count']}, "
                  f"escalated {len(p['escalated'])}, proposed {len(p['items'])}, queue {p['queue']['count']}, "
                  f"lookups {p['lookups_used']}; memory v{out['memory_version']}")
            for i, it in enumerate(p["items"], 1):
                print(f"  {i:2}. [{it['score']}] {it['title']} | {it['location']} | {it['key']}")
            print(f"  review sheet: {os.path.relpath(out['sheet'], ROOT)}")
            print(f"  FINGERPRINT {p['fingerprint']}  (confirm code {p['fingerprint'][:12]})")
            return EXITS[out["exit"]]
        if x.cmd == "set-passphrase":
            print("passphrase set; id", set_passphrase(x.who))
            return 0
        pp = path("runs", x.run, "proposal.json")
        if x.cmd == "decide":
            items = [int(n) for n in re.split(r"[,\s]+", x.reject_items.strip()) if n]
            out, rec = decide(pp, x.who, x.decision, x.confirm, x.note, items)
            print(f"recorded: {rec['decision']} by {rec['by']} at {rec['at']} for {rec['fingerprint'][:12]}"
                  f"{'; rejected items ' + str([r['n'] for r in rec['rejected_items']]) if rec['rejected_items'] else ''}"
                  f" -> {os.path.relpath(out, ROOT)}")
            return 0
        r = check(pp, recheck=x.recheck)
        print(json.dumps({k: v for k, v in r.items() if k != "rechecks"}, ensure_ascii=False, indent=1))
        return 0 if r["verdict"] == "APPROVED" else 1
    except Refused as e:
        print(e)
        return 5                                              # review finding 21: 2 means "no board refreshed"


if __name__ == "__main__":
    sys.exit(main())
