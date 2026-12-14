"""The approval gate (APPROVAL.md §2–§4). Claude proposes; this file constrains.

    python3 -m js5.gate check   proposals/<p>.json [--live]     # verdict; --live runs the A7 recheck (network)
    python3 -m js5.gate decide  proposals/<p>.json --decision approve|refuse|defer|escalate|revoke \
                                --as "Omkar Salian" --reason "..."   # needs a terminal (A8)
    python3 -m js5.gate release proposals/<p>.json               # recheck, and write approved/ only if APPROVED
    python3 -m js5.gate decisions                                # every decision on file

Exit codes: 0 APPROVED · 10 REFUSED · 11 DEFERRED · 12 ESCALATED · 2 usage/error.
Every `check` and `release` writes gate-log/<fp16>-<utc>-<what>.json. Nothing is overwritten.
"""
import argparse
import datetime as dt
import json
import os
import sys
from pathlib import Path

from js3.js2 import ats, policy, transport
from js4 import collect

from . import canon, proposal as P, store

VERDICTS = ("REFUSED", "ESCALATED", "DEFERRED", "APPROVED")  # precedence: the first that fires wins
EXIT = {"APPROVED": 0, "REFUSED": 10, "DEFERRED": 11, "ESCALATED": 12}
DECISIONS = ("approve", "refuse", "defer", "escalate", "revoke")
DECISIONS_FILE = os.path.join("approvals", "decisions.jsonl")


def load_cfg(base=store.BASE):
    return json.loads(Path(base, "config", "gate.json").read_text(encoding="utf-8"))


def is_approver(name, cfg):
    n = canon.norm(name)
    if not n or n.lower() in {x.lower() for x in cfg.get("never_approvers", [])}:
        return False
    return n in cfg["approvers"]


# ---------------------------------------------------------------- the recheck (A7) — the independent route
def _one_posting(src_ats, body):
    data = json.loads(body.decode("utf-8"))
    parsed = ats.parse(src_ats, {"greenhouse": json.dumps({"jobs": [data]}),
                                 "lever": json.dumps([data])}[src_ats].encode("utf-8"))
    return parsed[0]


def recheck(prop, cfg, get=transport.get):
    """Fresh observation of every item, NOT reading the proposal's own liveness or clock.
    greenhouse/lever: GET the per-posting endpoint (a different endpoint from the board list that made the
    shortlist). ashby: no per-posting endpoint on the allow-list -> a fresh board list, membership only (weaker). v2: also the recheck text's closed_text. -> {key: {"status": live|changed|gone|unknown, "http_status", "observed_utc", "content_sha256", "method", "why"}}"""
    rc = cfg["recheck"]
    used = 0
    boards_cache, out = {}, {}
    for it in prop["items"]:
        src_ats, slug, pid = it["key"].split(":", 2)
        row = {"observed_utc": P.utcnow()}
        try:
            if used >= rc["max_requests"]:
                out[it["key"]] = dict(row, status="unknown", method="none", why="recheck request budget used up")
                continue
            if src_ats in ("greenhouse", "lever"):
                url = collect.lookup_url(src_ats, slug, pid)
                used += 1
                resp = get(url, rc["request_timeout_seconds"], rc["max_response_bytes"])
                row.update(method="per-posting lookup", url=url, http_status=getattr(resp, "status", None),
                           observed_utc=P.utcnow())
                if resp is not None and resp.status == 200 and not resp.error_kind:
                    post = _one_posting(src_ats, resp.body)
                    if str(post["id"]) != pid:
                        row.update(status="unknown", why="200 but a different posting id")
                    else:
                        h = P.content_sha256(post)
                        row.update(content_sha256=h, status="live" if h == it["content_sha256"] else "changed",
                                   why="same content" if h == it["content_sha256"] else "content differs from the proposal", closed_text=P.closed_text(P.textutil.clean(post.get("content"))))
                elif resp is not None and resp.status == 404:
                    row.update(status="gone", why="HTTP 404 from the per-posting endpoint")
                else:
                    row.update(status="unknown", why=(getattr(resp, "error_kind", None) or f"HTTP {getattr(resp, 'status', None)}"))
            elif src_ats == "ashby":
                if slug not in boards_cache:
                    used += 1
                    resp = get(ats.board_url("ashby", slug), rc["request_timeout_seconds"], rc["max_response_bytes"])
                    boards_cache[slug] = (resp, {p["id"]: p for p in ats.parse("ashby", resp.body)}
                                          if resp is not None and resp.status == 200 and not resp.error_kind else None)
                resp, posts = boards_cache[slug]
                row.update(method="board list membership (ashby: weaker, no per-posting endpoint)",
                           http_status=getattr(resp, "status", None), observed_utc=P.utcnow())
                if posts is None:
                    row.update(status="unknown", why="board list could not be read")
                elif pid not in posts:
                    row.update(status="gone", why="not in a fresh, readable board list (list membership only)")
                else:
                    h = P.content_sha256(posts[pid])
                    row.update(content_sha256=h, status="live" if h == it["content_sha256"] else "changed",
                               why="listed, same content" if h == it["content_sha256"] else "listed, content differs", closed_text=P.closed_text(P.textutil.clean(posts[pid].get("content"))))
            else:
                row.update(status="unknown", method="none", why=f"unknown ATS {src_ats}")
        except policy.PolicyDenied as e:
            row.update(status="unknown", why=f"policy: {e}")
        except (ats.BadResponse, ValueError, json.JSONDecodeError, UnicodeDecodeError) as e:
            row.update(status="unknown", why=f"{e.__class__.__name__}: {e}")
        out[it["key"]] = row
    return out


# ---------------------------------------------------------------- the rules
def evaluate(prop, decisions, cfg, now, recheck_result=None, rederive=None, allow_list=None, paused=None):
    """-> {"verdict", "fired": [ {rule, verdict, why} ], "fingerprint", "decision"}.
    prop: the proposal as read from its file. rederive: callable -> proposal rebuilt from the run's records
    (A3, second half) or None to skip. recheck_result: recheck() output, or None if the recheck was not run."""
    fired = []

    def fire(rule, verdict, why):
        fired.append({"rule": rule, "verdict": verdict, "why": why})

    if paused is not None:  # REGISTER.md "Owners": anyone with the folder can pause; only Omkar un-pauses
        fire("R-paused", "DEFERRED", f"the agent is paused (PAUSED file): {canon.norm(paused)[:200] or 'no reason given'}")
    fp = P.fingerprint(prop)  # recomputed from the file's content; the stored field is not trusted
    if prop.get("fingerprint") != fp:
        fire("A3-file", "REFUSED", f"the file's stored fingerprint {str(prop.get('fingerprint'))[:16]} does not match "
                                   f"its content ({fp[:16]}): the file was edited after it was built")
    if rederive is not None:
        try:
            again = rederive()
            if again["fingerprint"] != fp:
                diff = sorted({i["key"] for i in again["items"]} ^ {i["key"] for i in prop["items"]})
                fire("A3-records", "REFUSED", f"the proposal does not match the run it names: rebuilt from the records "
                                              f"it is {again['fingerprint'][:16]}, the file is {fp[:16]}"
                                              + (f"; keys differ: {diff}" if diff else "; same keys, different content"))
        except Exception as e:  # missing run files etc.: cannot confirm -> not yet
            fire("A3-records", "DEFERRED", f"could not rebuild from the run's records: {e.__class__.__name__}: {e}")

    allow = allow_list if allow_list is not None else set(prop["scope"]["boards"])
    for it in prop["items"]:
        src = it["key"].rsplit(":", 1)[0]
        if src not in allow or src not in prop["scope"]["boards"]:
            fire("A6-scope", "REFUSED", f"{it['key']}: board {src} is not on the allow-list or not in scope")
        if it["liveness"]["observed_utc"][:10] != prop["scope"]["date"]:
            fire("A6-scope", "REFUSED", f"{it['key']}: observed {it['liveness']['observed_utc']}, outside scope date {prop['scope']['date']}")
        for c in it["claims"]:
            if c["claim"] == "live" and c["result"] == "contradicted":
                fire("R-live-contradicted", "REFUSED", f"{it['key']}: the run's own check contradicted 'live'")
        if it.get("closed_text"):
            fire("R-closed-text", "REFUSED", f"{it['key']}: the employer's own text says it is closed: {it['closed_text']!r}")
        if it.get("auth_flags") and not cfg.get("persona_work_authorization"):
            fire("E-owner-fact", "ESCALATED", f"{it['key']}: the posting states {', '.join(it['auth_flags'])}; the persona "
                                              f"does not state work authorization; only Omkar can decide (config/gate.json)")

    if len(prop["items"]) > int(cfg["attention_budget"]):
        fire("A5-attention", "DEFERRED", f"{len(prop['items'])} items > attention budget {cfg['attention_budget']}")
    if prop.get("waiting"):
        fire("A5-waiting", "NOTE", f"{len(prop['waiting'])} more waiting outside this proposal; not covered by its yes")

    if recheck_result is None:
        fire("A7-recheck", "DEFERRED", "the recheck was not run (offline check); a yes cannot be released without it")
    else:
        for it in prop["items"]:
            r = recheck_result.get(it["key"]) or {"status": "unknown", "why": "no recheck row"}
            if r["status"] == "gone":
                fire("A7-recheck", "REFUSED", f"{it['key']}: {r['why']} at {r.get('observed_utc')}")
            elif r["status"] == "changed":
                fire("A7-recheck", "DEFERRED", f"{it['key']}: {r['why']} (recheck {str(r.get('content_sha256'))[:16]} vs "
                                               f"proposal {it['content_sha256'][:16]}); rebuild and ask again")
            elif r["status"] != "live":
                fire("A7-recheck", "DEFERRED", f"{it['key']}: recheck {r['status']}: {r.get('why')}")
            if r.get("closed_text"):  # v2 (2026-12-13, Omkar's APPROVAL §10 item 5, case S6): the RECHECK text too
                fire("R-closed-text", "REFUSED", f"{it['key']}: at recheck the employer's own text says it is closed: "
                                                 f"{r['closed_text']!r}")

    nowt = P.parse_utc(now)
    if nowt >= P.parse_utc(prop["expires_utc"]):
        fire("A4-expiry", "DEFERRED", f"expired at {prop['expires_utc']} (now {now})")

    mine = [d for d in decisions if d.get("fingerprint") == fp]
    others = sorted({d["fingerprint"][:16] for d in decisions
                     if d.get("fingerprint") != fp and d.get("run") == prop["scope"]["run"]})
    latest = mine[-1] if mine else None
    if latest is None:
        fire("A1-decision", "DEFERRED", "no decision for this proposal"
             + (f"; decisions exist for other fingerprints of the same run {others}: a yes to a different list does not carry"
                if others else ""))
    else:
        who = latest.get("approver", "")
        if not is_approver(who, cfg):
            fire("A2-approver", "ESCALATED", f"latest decision ({latest['decision']}) is by {who!r}, who is not an "
                                             f"approver; it goes to {cfg['approvers']}")
        elif latest["decision"] == "refuse":
            fire("A1-decision", "REFUSED", f"refused by {who} at {latest['decided_utc']}: {latest.get('reason', '')}")
        elif latest["decision"] == "escalate":
            fire("A1-decision", "ESCALATED", f"escalated by {who}: {latest.get('reason', '')}")
        elif latest["decision"] in ("defer", "revoke"):
            fire("A1-decision", "DEFERRED", f"{latest['decision']} by {who}: {latest.get('reason', '')}")
        elif latest["decision"] == "approve":
            t = P.parse_utc(latest["decided_utc"])
            if not (P.parse_utc(prop["created_utc"]) <= t < P.parse_utc(prop["expires_utc"])):
                fire("A4-expiry", "DEFERRED", f"approved at {latest['decided_utc']}, outside [{prop['created_utc']}, "
                                              f"{prop['expires_utc']})")
            if latest.get("via") != "tty":
                fire("A8-tty", "DEFERRED", "the approval was not typed at a terminal")
    verdict = "APPROVED"
    for v in VERDICTS:
        if any(f["verdict"] == v for f in fired):
            verdict = v
            break
    if verdict == "APPROVED" and not (latest and latest["decision"] == "approve"):
        verdict = "DEFERRED"  # defensive: APPROVED needs a positive yes, never just an absence of objections
    return {"verdict": verdict, "fingerprint": fp, "fp16": fp[:16], "fired": fired, "decision": latest,
            "checked_utc": now, "recheck": recheck_result}


# ---------------------------------------------------------------- commands
def _load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _rederiver(prop, base):
    run_dir = os.path.join(base, prop["run_dir"])
    return lambda: P.build(run_dir, now=prop["created_utc"], plant=prop.get("planted"), base=base)


def _allow(base):
    return {f"{s['ats']}:{s['slug']}" for s in _load(os.path.join(base, "config", "sources.json"))["sources"]}


def check(path, live=False, base=store.BASE, get=transport.get, now=None, log_as="check"):
    prop, cfg = _load(path), load_cfg(base)
    rc = recheck(prop, cfg, get) if live else None
    pf = os.path.join(base, "PAUSED")
    paused = Path(pf).read_text(encoding="utf-8") if os.path.exists(pf) else None
    res = evaluate(prop, store.read_jsonl(os.path.join(base, DECISIONS_FILE)), cfg, now or P.utcnow(), rc,
                   _rederiver(prop, base), _allow(base), paused)
    res["proposal"] = os.path.relpath(os.path.abspath(path), base)
    res["planted"] = prop.get("planted")
    stamp = res["checked_utc"].replace(":", "-")
    name = f"{res['fp16']}-{stamp}-{log_as}{'-live' if live else ''}"
    n = 1
    while os.path.exists(os.path.join(base, "gate-log", f"{name}{'' if n == 1 else f'-{n}'}.json")):
        n += 1  # two checks in one second: a new file, never an overwrite
    store.write_json(os.path.join("gate-log", f"{name}{'' if n == 1 else f'-{n}'}.json"), res, base)
    return res


def record_decision(path, decision, approver, reason, typed, tty, base=store.BASE, now=None):
    """The only way a decision enters approvals/. A8: needs a terminal and the fingerprint typed back."""
    prop = _load(path)
    fp = P.fingerprint(prop)
    if decision not in DECISIONS:
        raise SystemExit(f"decision must be one of {DECISIONS}")
    if not tty:
        raise SystemExit("refused: `decide` must be typed at a terminal (A8). An agent or a pipe cannot record a decision.")
    if (typed or "").strip().lower() != fp[:8]:
        raise SystemExit(f"refused: the typed prefix {typed!r} is not this proposal's fingerprint")
    row = {"fingerprint": fp, "fp16": fp[:16], "run": prop["scope"]["run"], "proposal": os.path.basename(path),
           "decision": decision, "approver": canon.norm(approver), "reason": canon.norm(reason),
           "decided_utc": now or P.utcnow(), "via": "tty"}
    store.append_jsonl(DECISIONS_FILE, row, base)
    return row


def release(path, base=store.BASE, get=transport.get, now=None):
    res = check(path, live=True, base=base, get=get, now=now, log_as="release")
    if res["verdict"] != "APPROVED":
        return res, None
    prop = _load(path)
    d = res["decision"]
    lines = [f"# Reading list {prop['scope']['date']} · proposal {res['fp16']}", "",
             f"Approved by {d['approver']} at {d['decided_utc']} ({d.get('reason', '')}). Released {res['checked_utc']} "
             f"after a recheck of every item. Persona: {prop['persona']}. This list applies to nothing: Omkar reads.", ""]
    for it in prop["items"]:
        r = res["recheck"][it["key"]]
        lines.append(f"- **{it['title']}**, {it['company']} ({it['location']}): {it['url']}  \n"
                     f"  recheck: {r['status']} by {r['method']} at {r['observed_utc']}; claims: "
                     + "; ".join(f"{c['claim']} = {c['result']}" for c in it["claims"]))
    if prop.get("waiting"):
        lines += ["", f"{len(prop['waiting'])} more waiting (not approved by this yes): " + ", ".join(prop["waiting"])]
    out = store.write_text(os.path.join("approved", f"{prop['scope']['date']}-{res['fp16']}.md"), "\n".join(lines) + "\n", base)
    return res, out


def summary(res):
    lines = [f"{res['verdict']}  proposal {res['fp16']}" + (f"  (PLANTED: {res['planted']})" if res.get("planted") else "")]
    for f in res["fired"]:
        lines.append(f"  [{f['verdict']:9}] {f['rule']}: {f['why']}")
    if res.get("recheck"):
        for k, r in res["recheck"].items():
            lines.append(f"  recheck {k}: {r['status']} (HTTP {r.get('http_status')}, {r.get('method')}, {r['observed_utc']})")
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python3 -m js5.gate")
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check")
    c.add_argument("proposal")
    c.add_argument("--live", action="store_true")
    d = sub.add_parser("decide")
    d.add_argument("proposal")
    d.add_argument("--decision", required=True, choices=DECISIONS)
    d.add_argument("--as", dest="approver", required=True)
    d.add_argument("--reason", required=True)
    r = sub.add_parser("release")
    r.add_argument("proposal")
    sub.add_parser("decisions")
    a = ap.parse_args(argv)
    if a.cmd == "check":
        res = check(a.proposal, live=a.live)
        print(summary(res))
        return EXIT[res["verdict"]]
    if a.cmd == "decide":
        prop = _load(a.proposal)
        print(P.show(prop))
        tty = sys.stdin.isatty() and sys.stdout.isatty()
        typed = input(f"\nType the first 8 characters of the fingerprint to record '{a.decision}' as {a.approver!r}: ") if tty else ""
        row = record_decision(a.proposal, a.decision, a.approver, a.reason, typed, tty)
        print(f"recorded: {row['decision']} by {row['approver']} at {row['decided_utc']} on {row['fp16']}")
        return 0
    if a.cmd == "release":
        res, out = release(a.proposal)
        print(summary(res))
        print(f"-> {os.path.relpath(out, store.BASE)}" if out else "nothing released")
        return EXIT[res["verdict"]]
    for row in store.read_jsonl(os.path.join(store.BASE, DECISIONS_FILE)):
        print(f"{row['decided_utc']}  {row['fp16']}  {row['decision']:8}  {row['approver']}  {row['reason']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
