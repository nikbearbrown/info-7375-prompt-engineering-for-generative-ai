#!/usr/bin/env python3
"""The gate (APPROVAL.md section 3). It checks; it never approves.

    python3 gate.py show   --proposal prop-<run> --batch 1      read-only: what I review, with the confirm prefix
    python3 gate.py status --proposal prop-<run>                read-only: each item's state, the deferred queue
    python3 gate.py apply  --proposal prop-<run> --live         P1-P7, then add passing items to my shortlist

For every item, at the moment it acts, the gate RECOMPUTES the proposal fingerprint from the
proposal file and checks P1-P6 against the approval records on disk (never trusting stored values),
then P7 liveness with at most 14 allow-listed GET requests:
  live (in the fresh listing, or an Anthropic lookup answers 200)  -> added
  confirmed removed (an Anthropic lookup answers 404)              -> refused
  anything inconclusive (timeout, 429, 5xx, redirect, parse error, suspicious drop, an OpenAI item
  missing from its listing, the request budget used up)            -> deferred `liveness unknown`
Shortlist versions are create-only (shortlist/approved.v<k>.json); approved.json is a copy of the
newest. Revocations are applied first and erase nothing. `apply` refuses while paused.
"""
import argparse
import datetime
import hashlib
import json
import os
import sys
import tempfile
import time
from pathlib import Path

import fingerprint as FP
import pause as PAUSE

HERE = Path(__file__).resolve().parent
MAX_BATCH = 10
APPROVAL_HOURS = 24
REQUEST_BUDGET = 14                  # JS4 PLAN section 6, unchanged (APPROVAL.md P7)
LISTING_ATTEMPTS = 2                 # per board: one, plus one retry after RETRY_WAIT, never after a 429
LOOKUP_BUDGET = 10
RETRY_WAIT = 5
TIMEOUT = 30
SUSPICIOUS_FRACTION = 0.5            # JS4's suspicious-drop rule
LISTING_URLS = {"anthropic": "https://boards-api.greenhouse.io/v1/boards/anthropic/jobs?content=true",
                "openai": "https://api.ashbyhq.com/posting-api/job-board/openai?includeCompensation=true"}
LOOKUP_URL = "https://boards-api.greenhouse.io/v1/boards/anthropic/jobs/{id}"


def iso(dt):
    return dt.astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_iso(s):
    return datetime.datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=datetime.timezone.utc)


def sha256(b):
    return hashlib.sha256(b).hexdigest()


def log(root, rec):
    p = Path(root) / "shortlist" / "log.jsonl"
    p.parent.mkdir(exist_ok=True)
    fd = os.open(p, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o644)
    try:
        os.write(fd, (json.dumps(rec, sort_keys=True, ensure_ascii=False) + "\n").encode("utf-8"))
        os.fsync(fd)
    finally:
        os.close(fd)


def load(root, proposal_id):
    root = Path(root)
    prop = json.loads((root / "proposals" / f"{proposal_id}.json").read_text(encoding="utf-8"))
    cfg = json.loads((root / "config" / "gate.json").read_text(encoding="utf-8"))
    approvals, revocations = {}, {}
    for p in sorted((root / "approvals").glob(f"{proposal_id}.*.json")):
        raw = p.read_bytes()
        rest = p.name[len(proposal_id) + 1:]
        if rest.endswith(".revoked.json"):
            rec = json.loads(raw)
            revocations[int(rest.split(".")[0])] = rec
        else:
            approvals[int(rest.split(".")[0])] = {"rec": json.loads(raw), "sha256": sha256(raw), "file": f"approvals/{p.name}"}
    return prop, cfg, approvals, revocations


def check_approval(prop, fp_now, rec, cfg, now):
    """P1-P4, plus P5's batch size, for one approval record. Returns the list of failures."""
    fails = []
    if rec.get("approver") not in cfg["approvers"]:
        fails.append(f"P1: {rec.get('approver')!r} is not an allowed approver")
    if rec.get("proposal_fingerprint") != fp_now:
        fails.append("P2: fingerprint mismatch (the proposal is not the version that was approved)")
    elif rec.get("confirm") != fp_now[:12]:
        fails.append("P2: the --confirm prefix does not match the proposal fingerprint")
    if rec.get("scope") != prop["scope"] or rec.get("observation_date") != prop["scope"]["observation_date"]:
        fails.append("P3: scope or observation date differs from the proposal")
    approved_at, prop_expires = parse_iso(rec["approved_at"]), parse_iso(prop["expires_at"])
    if approved_at >= prop_expires:
        fails.append("P4: the approval was given after the proposal expired")
    if now >= min(approved_at + datetime.timedelta(hours=APPROVAL_HOURS), prop_expires):
        fails.append("P4: expired (the earlier of 24 h after approval and the proposal's expiry has passed)")
    if len(rec.get("decisions", {})) > MAX_BATCH:
        fails.append(f"P5: the batch has {len(rec['decisions'])} decisions; at most {MAX_BATCH}")
    return fails


def item_state(prop, fp_now, cfg, approvals, revocations, key, now):
    """('approved'|'pending'|'refused'|'deferred'|'escalated', reason, approval-or-None) for one proposed item."""
    items = {it["key"]: it for it in prop["items"]}
    if key not in items:
        return "refused", "P6: skipped or escalated before review, or not in this proposal", None
    covering = sorted(n for n, a in approvals.items() if key in a["rec"].get("decisions", {}))
    if any(approvals[n]["rec"]["decisions"][key] == "escalate" for n in covering):
        return "escalated", "P6: escalated in this proposal; it can be proposed again only in a new proposal", None
    if not covering:
        return "pending", "no approval record covers it yet", None
    n = covering[-1]
    a = approvals[n]
    if n in revocations:
        return "refused", f"P6: approval {n} was revoked ({revocations[n].get('reason', '')})", a
    fails = check_approval(prop, fp_now, a["rec"], cfg, now)
    if a["rec"].get("item_fingerprints", {}).get(key) != FP.item_fingerprint(items[key]):
        fails.append("P2: the item's fingerprint differs from the approved item")
    if fails:
        return "refused", "; ".join(fails), a
    decision = a["rec"]["decisions"][key]
    if decision == "approve":
        return "approved", f"approval {n}", a
    return {"refuse": "refused", "defer": "deferred"}[decision], f"my decision in approval {n}: {decision}", a


def deferred_queue(prop, approvals, now):
    """Each deferred item's review status, computed from the records (the proposal is never edited)."""
    out = []
    for d in prop["deferred"]["items"]:
        covering = sorted(n for n, a in approvals.items() if d["key"] in a["rec"].get("decisions", {}))
        if covering:
            status = f"reviewed in approval {covering[-1]}: {approvals[covering[-1]]['rec']['decisions'][d['key']]}"
        elif now >= parse_iso(prop["expires_at"]):
            status = "expired unreviewed"
        else:
            status = "pending"
        out.append(dict(d, review_status=status))
    return out


def check_liveness(items, prop, get, sleep=time.sleep):
    """P7. Returns ({key: (result, detail)}, requests_used). Never more than REQUEST_BUDGET requests."""
    used, lookups, out = 0, 0, {}
    boards = sorted({it["key"].split(":")[0] for it in items})
    listed = {}
    for board in boards:
        listed[board], reason = None, None
        for attempt in range(1, LISTING_ATTEMPTS + 1):
            if used >= REQUEST_BUDGET:
                reason = "request budget used up"
                break
            used += 1
            r = get(LISTING_URLS[board], TIMEOUT)
            st = r.get("status")
            if st == 200:
                try:
                    ids = {str(j["id"]) for j in json.loads(r["body"])["jobs"]}
                except (ValueError, KeyError, TypeError):
                    reason = "the listing does not parse"
                    break
                expected = prop["sources"][board]["listed"]
                if not ids or len(ids) < SUSPICIOUS_FRACTION * expected:
                    reason = f"suspicious drop: {len(ids)} listed now, {expected} in the proposal"
                    break
                listed[board] = ids
                break
            if st is None and attempt < LISTING_ATTEMPTS:
                sleep(RETRY_WAIT)                       # a timeout or network error: one retry after the wait
                continue
            reason = {429: "HTTP 429 (not retried)", "redirect": "a redirect"}.get(st, f"listing status {st} {r.get('error', '')}".strip())
            break
        listed[board] = (listed[board], reason)
    for it in items:
        board, pid = it["key"].split(":", 1)
        ids, reason = listed[board]
        if ids is not None and pid in ids:
            out[it["key"]] = ("live", "in the fresh listing")
            continue
        why = f"not in the fresh listing" if ids is not None else f"listing inconclusive ({reason})"
        if board != "anthropic":
            out[it["key"]] = ("inconclusive", f"{why}; OpenAI has no lookup endpoint on the allow-list")
            continue
        if lookups >= LOOKUP_BUDGET or used >= REQUEST_BUDGET:
            out[it["key"]] = ("inconclusive", f"{why}; lookup budget used up")
            continue
        used += 1
        lookups += 1
        r = get(LOOKUP_URL.format(id=pid), TIMEOUT)
        st = r.get("status")
        if st == 200:
            out[it["key"]] = ("live", f"{why}, but the single-posting lookup answered 200")
        elif st == 404:
            out[it["key"]] = ("removed", f"{why}, and the single-posting lookup answered 404")
        else:
            out[it["key"]] = ("inconclusive", f"{why}; lookup status {st} {r.get('error', '')}".strip())
    return out, used


def current_shortlist(root):
    versions = sorted((Path(root) / "shortlist").glob("approved.v*.json"), key=lambda p: int(p.name[len("approved.v"):-5]))
    if not versions:
        return 0, {}
    doc = json.loads(versions[-1].read_text(encoding="utf-8"))
    return doc["version"], {e["key"]: e for e in doc["entries"]}


def write_shortlist(root, version, entries, removed, now):
    d = Path(root) / "shortlist"
    d.mkdir(exist_ok=True)
    doc = {"version": version, "created_at": iso(now), "entries": [entries[k] for k in sorted(entries)], "removed": removed,
           "note": "An entry is on my shortlist only because I approved it and P1-P7 held. A 'review' entry is unconfirmed: "
                   "it is not confirmed and not eligible by being here."}
    data = json.dumps(doc, indent=1, ensure_ascii=False, sort_keys=True) + "\n"
    with open(d / f"approved.v{version}.json", "x", encoding="utf-8") as f:     # create-only
        f.write(data)
    fd, tmp = tempfile.mkstemp(dir=d, prefix=".approved.", suffix=".tmp")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(data)
    os.replace(tmp, d / "approved.json")                                          # the current view = the newest version
    return d / f"approved.v{version}.json"


def apply(proposal_id, get, root=HERE, now=None, sleep=time.sleep):
    """P1-P7 for every proposed item; add the ones that pass. Returns a summary dict."""
    PAUSE.require_not_paused(root)
    now = now or datetime.datetime.now(datetime.timezone.utc)
    prop, cfg, approvals, revocations = load(root, proposal_id)
    fp_now = FP.proposal_fingerprint(prop)
    version, entries = current_shortlist(root)
    removed, changed = [], False
    for k, e in list(entries.items()):                       # revocations first: erase nothing, remove from the view
        if e["proposal_id"] == proposal_id and e["approval_n"] in revocations:
            removed.append({"key": k, "reason": f"approval {e['approval_n']} revoked: {revocations[e['approval_n']].get('reason', '')}",
                            "entry": e})
            del entries[k]
            changed = True
            log(root, {"t": iso(now), "event": "removed (revoked)", "key": k, "proposal": proposal_id})
    states, candidates = {}, []
    for it in prop["items"]:
        state, reason, a = item_state(prop, fp_now, cfg, approvals, revocations, it["key"], now)
        states[it["key"]] = (state, reason)
        if state == "approved":
            if it["key"] in entries and entries[it["key"]]["item_fingerprint"] == FP.item_fingerprint(it):
                states[it["key"]] = ("already on the shortlist", reason)
                log(root, {"t": iso(now), "event": "duplicate not added", "key": it["key"], "proposal": proposal_id})
            else:
                candidates.append((it, a))
        elif state in ("refused", "deferred", "escalated") and a is not None:
            log(root, {"t": iso(now), "event": state, "key": it["key"], "proposal": proposal_id, "reason": reason})
    live, used = check_liveness([c[0] for c in candidates], prop, get, sleep) if candidates else ({}, 0)
    for it, a in candidates:
        result, detail = live[it["key"]]
        if result == "live":
            n = a["rec"]["n"]
            entries[it["key"]] = {"key": it["key"], "category": it["category"], "item_fingerprint": FP.item_fingerprint(it),
                                  "proposal_id": proposal_id, "proposal_fingerprint": fp_now, "approval_file": a["file"],
                                  "approval_n": n, "approval_sha256": a["sha256"], "added_at": iso(now),
                                  "p7": {"result": "live", "detail": detail}, "title_untrusted": it["quoted_untrusted"]["title"]}
            states[it["key"]] = ("added", detail)
            changed = True
            log(root, {"t": iso(now), "event": "added", "key": it["key"], "proposal": proposal_id, "p7": detail})
        elif result == "removed":
            states[it["key"]] = ("refused", f"P7: confirmed removed: {detail}")
            log(root, {"t": iso(now), "event": "refused", "key": it["key"], "proposal": proposal_id, "reason": f"P7: {detail}"})
        else:
            states[it["key"]] = ("deferred", f"P7: liveness unknown: {detail}")
            log(root, {"t": iso(now), "event": "deferred", "key": it["key"], "proposal": proposal_id, "reason": f"liveness unknown: {detail}"})
    path = None
    if changed:
        path = write_shortlist(root, version + 1, entries, removed, now)
        log(root, {"t": iso(now), "event": "shortlist version", "file": f"shortlist/{path.name}", "entries": len(entries)})
    return {"proposal": proposal_id, "fingerprint": fp_now, "states": states, "requests_used": used,
            "shortlist_version": version + 1 if changed else version, "shortlist_file": str(path) if path else None}


def main(argv=None):
    ap = argparse.ArgumentParser(description="The gate: show, status, apply.")
    ap.add_argument("action", choices=["show", "status", "apply"])
    ap.add_argument("--proposal", required=True)
    ap.add_argument("--batch", type=int, default=1)
    ap.add_argument("--live", action="store_true", help="apply: make the P7 liveness requests (allow-listed GETs)")
    ap.add_argument("--root", default=str(HERE),
                    help="show/status: read another project folder's records, e.g. a PM1 demonstration copy. "
                         "apply --live acts only on this project's own records")
    a = ap.parse_args(argv)
    root = Path(a.root).resolve()
    now = datetime.datetime.now(datetime.timezone.utc)
    if a.action == "apply" and root != HERE:
        # apply --live makes real requests and writes a shortlist. A copy is applied only through pm1_demo.py,
        # with a SYNTHETIC network and a fixed time; never through the live gate.
        print(f"REFUSED: apply --live acts only on this project's own records, not on {root}", file=sys.stderr)
        return 2
    prop, cfg, approvals, revocations = load(root, a.proposal)
    fp = FP.proposal_fingerprint(prop)
    if a.action == "show":
        print(f"proposal {a.proposal}  fingerprint {fp}  confirm prefix {fp[:12]}  expires {prop['expires_at']}")
        print(f"counts {json.dumps(prop['counts'])}")
        for it in (i for i in prop["items"] if i["batch"] == a.batch):
            q = it["quoted_untrusted"]
            print(f"\n{it['key']}  [{it['category']}]  score {it['score']}\n  title (untrusted): {q['title']}\n  location (untrusted): {q['location']}"
                  f"\n  url: {q['url']}\n  authorization: {it['authorization']}\n  pay: {it['claims'].get('pay', {}).get('value')}"
                  f"\n  remote: {it['claims'].get('remote', {}).get('status')}  reasons: {'; '.join(it['reasons']) or '-'}")
        return 0
    if a.action == "status":
        for it in prop["items"]:
            s, why, _ = item_state(prop, fp, cfg, approvals, revocations, it["key"], now)
            print(f"{it['key']:<48} batch {it['batch']}  {s:<9} {why}")
        print(json.dumps({"deferred_queue": deferred_queue(prop, approvals, now)}, indent=1))
        return 0
    if not a.live:
        print("REFUSED: apply makes P7 liveness requests; run it with --live", file=sys.stderr)
        return 2
    try:
        import reuse
        mods = reuse.js4()
        get = mods["watcher"].live_get(mods["policy"])
        summary = apply(a.proposal, get)
    except (PAUSE.Paused, FileExistsError) as e:
        print(f"REFUSED: {e}", file=sys.stderr)
        return 2
    print(json.dumps(summary, indent=1, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
