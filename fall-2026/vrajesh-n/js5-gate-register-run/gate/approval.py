"""Approve, revoke and decide (APPROVAL.md sections 2, 3, 5, 7).

decide() re-evaluates the whole predicate every time and never caches "approved".
Precedence when several things are true at once: REFUSED > ESCALATED > DEFERRED > APPROVED.
Reason: a hard no stands whatever else is missing; an escalation cannot be cured by waiting, so it outranks a deferral.
"""
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path

from earlybird import verify as v

from . import limits as load_limits
from .proposal import fingerprint, iso, item_key

EMAIL = re.compile(r"[\w.+-]+@(?!example\.(?:com|org|invalid))[\w-]+\.[\w.-]+")
PHONE = re.compile(r"(?<!\d)\(?\d{3}\)?[ .-]\d{3}[ .-]\d{4}(?!\d)")


class NotAnApprover(Exception):
    pass


class UnknownItem(Exception):
    pass


def approvers(root):
    return json.loads((Path(root) / "config" / "approvers.json").read_text(encoding="utf-8"))["approvers"]


def _parse(ts):
    return datetime.strptime(ts, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


def approve(root, p, who, now, accept_unrechecked=()):
    root = Path(root)
    if who not in approvers(root):
        raise NotAnApprover(f"{who!r} is not in config/approvers.json")
    keys = {item_key(i) for i in p["items"]}
    for k in accept_unrechecked:
        if k not in keys:
            raise UnknownItem(k)
    rec = {"schema": "js5-approval/1", "decision": "approve", "approver": who, "fingerprint": fingerprint(p),
           "approved_at": iso(now), "accepted_unrechecked": sorted(accept_unrechecked)}
    d = root / "approvals"
    d.mkdir(exist_ok=True)
    (d / f"{rec['fingerprint'][:16]}.json").write_text(json.dumps(rec, indent=1), encoding="utf-8")
    return rec


def revoke(root, fp, who, now):
    root = Path(root)
    if who not in approvers(root):
        raise NotAnApprover(who)
    d = root / "approvals"
    d.mkdir(exist_ok=True)
    f = d / "revoked.json"
    cur = json.loads(f.read_text(encoding="utf-8")) if f.exists() else []
    cur.append({"fingerprint": fp, "by": who, "at": iso(now)})
    f.write_text(json.dumps(cur, indent=1), encoding="utf-8")


def _sources(root, p):
    """Independent re-read of each item against its raw file (earlybird.verify readers, not the proposal builder)."""
    refuse, escalate = [], []
    cache = {}
    for it in p["items"]:
        key = item_key(it)
        src = it["source"]
        f = Path(root) / src["path"]
        if not f.is_file():
            refuse.append(f"source file missing for {key}: {src['path']}")
            continue
        data = cache.setdefault(src["path"], f.read_bytes())
        if hashlib.sha256(data).hexdigest() != src["sha256"]:
            refuse.append(f"source changed since the proposal: {src['path']} no longer matches its sha256")
            continue
        plat = it["board"].split(":", 1)[0]
        try:
            raw = json.loads(data)
        except ValueError:
            refuse.append(f"source for {key} is not JSON")
            continue
        listing = raw["jobs"] if isinstance(raw, dict) else raw
        row = next((x for x in listing if str(x.get("id")) == str(it["id"])), None)
        if row is None:
            refuse.append(f"{key} is not in its source listing")
            continue
        if v._title(plat, row) != it["title"]:
            refuse.append(f"title of {key} differs from its source")
            continue
        hay = " ".join((v._title(plat, row), v._location(plat, row) or "", v._text(plat, row)))
        for c in it["claims"]:
            if c["quote"] and not v._quote_in(c["quote"], hay):
                escalate.append(f"quote for {key} claim {c['claim']} is not found in its source")
    return refuse, escalate


def decide(root, p, rec, rechecks, now):
    root = Path(root)
    fp = fingerprint(p)
    refuse, escalate, defer = [], [], []
    lim = load_limits()

    if len(p["items"]) > lim["items_per_review"]:
        refuse.append(f"over the attention budget: {len(p['items'])} items, one review covers {lim['items_per_review']}")
    if (root / "PAUSE").exists():
        refuse.append("paused: a PAUSE file exists")
    boards = set(p["scope"]["boards"])
    for it in p["items"]:
        if it["board"] not in boards:
            refuse.append(f"scope: {item_key(it)} is on a board outside the approved scope")
    if now >= _parse(p["expires_at"]):
        refuse.append(f"expired at {p['expires_at']}")

    accepted = set()
    if rec is None:
        defer.append("no approval has been given for this proposal")
    else:
        if rec.get("approver") not in approvers(root):
            refuse.append(f"approver {rec.get('approver')!r} is not allowed to approve")
        if rec.get("fingerprint") != fp:
            refuse.append("fingerprint mismatch: the proposal is not the one that was approved")
        revoked = root / "approvals" / "revoked.json"
        if revoked.exists() and any(r["fingerprint"] == fp for r in json.loads(revoked.read_text(encoding="utf-8"))):
            refuse.append("this approval was revoked")
        accepted = set(rec.get("accepted_unrechecked", []))

    r2, e2 = _sources(root, p)
    refuse += r2
    escalate += e2
    for it in p["items"]:
        key = item_key(it)
        if it["verdict"] == "cannot_tell":
            escalate.append(f"{key} is cannot_tell on a gating rule: a person has to decide")
        text = " ".join([it["title"]] + [c["quote"] for c in it["claims"]])
        if EMAIL.search(text) or PHONE.search(text):
            escalate.append(f"{key} carries what looks like personal contact data")
        res = rechecks.get(key)
        if res is None:
            defer.append(f"{key} was not rechecked")
        elif res["status"] == "gone":
            refuse.append(f"{key} is gone: the board's own endpoint answered HTTP {res.get('http')}")
        elif res["status"] == "failed":
            defer.append(f"{key} recheck failed ({res.get('why')}): not a pass")
        elif res["status"] == "not-rechecked" and key not in accepted:
            defer.append(f"{key} could not be rechecked ({res.get('why')}) and was not accepted by name")

    answer = "REFUSED" if refuse else "ESCALATED" if escalate else "DEFERRED" if defer else "APPROVED"
    out = {"answer": answer, "fingerprint": fp, "decided_at": iso(now), "reasons": refuse + escalate + defer}
    if answer == "ESCALATED":
        out["hand_off"] = ("A person must decide before this proposal can move: " + "; ".join(escalate)
                           + ". Decider: Vrajesh Mathurbhai Nasit (no second person is recorded in REGISTER.md).")
    return out
