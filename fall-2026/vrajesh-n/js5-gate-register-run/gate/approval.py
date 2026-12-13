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

from earlybird import boards as boardmod, claims as claimmod, rule, verify as v
from earlybird.resume import load_resume

from . import limits as load_limits
from .proposal import canonical, fingerprint, iso, item_key

EMAIL = re.compile(r"[\w.+-]+@(?!example\.(?:com|org|invalid))[\w-]+\.[\w.-]+")
PHONE = re.compile(r"(?<!\d)\(?\d{3}\)?[ .-]\d{3}[ .-]\d{4}(?!\d)")


MIN_PIECE = 8


def _norm(t):
    return re.sub(r"\s+", " ", t or "").strip()


def quote_ok(quote, hay, fields=None):
    """Gate-time quote check, stricter than earlybird.verify: whitespace collapses to ONE space (it is not deleted), each
    piece must be a contiguous substring of at least MIN_PIECE characters, pieces must appear in order, and a quote that
    is empty after trimming is NOT found."""
    q = (quote or "").strip()
    labelled = re.match(r'^(title|location): "', q)
    if labelled:
        inner = q[labelled.end():]
        inner = inner[:-1] if inner.endswith('"') else inner
        field = (fields or {}).get(labelled.group(1))
        return bool(inner.strip()) and field is not None and _norm(inner) == _norm(field)   # a whole-field quote must BE the field
    pieces = [x.strip(". ") for x in q.split(" | ")]
    pieces = [_norm(x) for x in pieces if x.strip(". ")]
    if not pieces:
        return False
    h, pos = _norm(hay), 0
    for piece in pieces:
        if len(piece) < MIN_PIECE:
            return False
        i = h.find(piece, pos)
        if i < 0:
            return False
        pos = i + len(piece)
    return True


def record_hash(rec):
    return hashlib.sha256(canonical({k: x for k, x in rec.items() if k != "record_sha256"})).hexdigest()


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
    rec["record_sha256"] = record_hash(rec)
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
    """Re-read each item against its raw file. This catches tampering and non-determinism. It is NOT independent of the rule:
    it re-judges with the same rule.judge and claims.label_claims the proposal builder used, so a bug in R1-R5 passes here."""
    refuse, escalate = [], []
    cache = {}
    resume = load_resume(Path(root) / "data" / "resume" / f"{p['scope']['persona']}.example.json")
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
        norm = next((x for x in cache.setdefault(("parsed", src["path"]), boardmod.parse(plat, data)) if str(x["id"]) == str(it["id"])), None)
        if norm is None:
            refuse.append(f"{key} could not be re-read from its source")
            continue
        again = rule.judge(norm, resume)["verdict"]
        if again != it["verdict"]:
            refuse.append(f"verdict of {key} differs from re-judging its source (proposal says {it['verdict']}, source says {again})")
            continue
        if norm.get("url") != it["url"]:
            refuse.append(f"url of {key} differs from its source")
            continue
        labels = [(c["claim"], c["label"]) for c in claimmod.label_claims(norm, resume)]
        if labels != [(c["claim"], c["label"]) for c in it["claims"]]:
            refuse.append(f"claim labels of {key} differ from re-labelling its source")
            continue
        hay = " ".join((v._title(plat, row), v._location(plat, row) or "", v._text(plat, row)))
        for c in it["claims"]:
            if c["quote"] and not quote_ok(c["quote"], hay, {"title": v._title(plat, row), "location": v._location(plat, row)}):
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
    elif (_parse(p["expires_at"]) - now).total_seconds() > lim["expiry_hours"] * 3600:
        refuse.append(f"expiry {p['expires_at']} is further out than the {lim['expiry_hours']}-hour limit")
    day = p["scope"].get("day", "")
    try:
        age = (now.date() - datetime.strptime(day, "%Y-%m-%d").date()).days
    except ValueError:
        age = None
        refuse.append(f"scope.day {day!r} is not a date")
    if age is not None and age > lim["max_snapshot_age_days"]:
        refuse.append(f"stale: the listings are from {day}, {age} days old; the limit is {lim['max_snapshot_age_days']}")
    day_dir = (root / "data" / "raw" / day).resolve()
    for it in p["items"]:
        f = (root / it["source"]["path"]).resolve()      # resolves "..": the file must really sit directly in that day's folder
        if f.parent != day_dir:
            refuse.append(f"scope.day {day} does not match the source path of {item_key(it)}: {it['source']['path']}")

    accepted = set()
    if rec is None:
        defer.append("no approval has been given for this proposal")
    else:
        if rec.get("approver") not in approvers(root):
            refuse.append(f"approver {rec.get('approver')!r} is not allowed to approve")
        if rec.get("schema") != "js5-approval/1":
            refuse.append(f"approval record schema {rec.get('schema')!r} is not one this gate knows")
        if rec.get("decision") != "approve":
            refuse.append(f"approval record decision is {rec.get('decision')!r}, not 'approve'")
        if rec.get("fingerprint") != fp:
            refuse.append("fingerprint mismatch: the proposal is not the one that was approved")
        revoked = root / "approvals" / "revoked.json"
        if revoked.exists() and any(r["fingerprint"] == fp for r in json.loads(revoked.read_text(encoding="utf-8"))):
            refuse.append("this approval was revoked")
        if rec.get("record_sha256") != record_hash(rec):
            refuse.append("the approval record was edited after it was written (its own hash no longer matches)")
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
