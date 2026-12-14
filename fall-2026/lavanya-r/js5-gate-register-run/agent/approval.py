"""JS5 approval gate: the rules in APPROVAL.md, as code.

A proposal is one ordered shortlist (at most max_items postings) plus its
scope (boards, search date, persona). Postings beyond max_items wait in a
queue and are not part of what is approved (APPROVAL.md section 6).

The fingerprint is SHA-256 over canonical JSON of the search date, the boards
and, for each shortlisted posting in order, the fields APPROVAL.md section 3
names. An approval is bound to that fingerprint, so a changed shortlist cannot
ride on an old yes.

decide() returns one of approve / refuse / defer / escalate, plus a
per-posting outcome for every shortlisted item ("items") and the postings
refused ("refused_items").

Item level (sections 4-5; each item gets its own decision, refuse >
escalate > defer > approve): closed -> refuse; a location that names no
target location (Boston) and is not remote within the US -> refuse
(sections 1 and 5; added after review finding 2); a refuse phrase ->
refuse; else a yes phrase that is not negated ("cannot promise we will
sponsor" is not a yes) -> sponsorship is fine; else an escalate phrase ->
escalate (Priya asks the recruiter); else a defer phrase -> defer; else
no sponsorship wording at all -> escalate. Status not "open", or a missing
location or description -> defer. Phrases are matched case-insensitively as
whole phrases in the authorization text and the description.

Proposal level (section 4, last paragraph): no approval, an expired or
withdrawn approval, a different scope, or a changed posting (fingerprint
mismatch) is "not yet" = defer, naming what changed. An unapproved proposal
past its own 24h expiry is also defer: refresh it (section 1). Approver
other than the owner is refuse (section 2 says only she may approve; the
refuse mapping is Claude's, not hers).

Overall decision (section 4: "no for that posting"; added after review
finding 9): a refused posting is dropped from what can be approved and
listed in refused_items; it does not refuse the others.
  1. refuse   if the approver is not the owner, or every item is refused
  2. escalate if any non-refused item escalates
  3. defer    if any proposal-level not-yet reason exists, or any
              non-refused item defers
  4. approve  otherwise
All reasons, proposal-level and per item, are always listed.

CLI (run from the js5 folder):
    python3 -B -m agent.approval propose  --from items.json --out proposal.json
    python3 -B -m agent.approval approve  --proposal proposal.json --approver "Lavanya R"
    python3 -B -m agent.approval check    --proposal proposal.json [--current cur.json] [--now ISO]
    python3 -B -m agent.approval withdraw --approval approvals/<fp12>.json
check exits 0 approve, 3 refuse, 4 defer, 5 escalate.
`approve` needs a person at a real terminal: it refuses when stdin is not a
TTY, so no script, agent or Claude call can approve.
"""
import argparse
import datetime as dt
import hashlib
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
CONFIG = ROOT / "config/approval.json"
APPROVALS_DIR = ROOT / "approvals"

FP_FIELDS = ["company", "title", "url", "location", "employment_type",
             "status", "authorization_text", "description"]
EXIT = {"approve": 0, "refuse": 3, "defer": 4, "escalate": 5}
ESCALATE_TO = ("Priya asks the recruiter whether the company will sponsor for "
               "this role; the gate stays not yet until she has an answer")


def load_config(path=CONFIG):
    return json.loads(pathlib.Path(path).read_text())


def parse_time(s):
    t = dt.datetime.fromisoformat(s.replace("Z", "+00:00"))
    if t.tzinfo is None:
        t = t.replace(tzinfo=dt.timezone.utc)
    return t.astimezone(dt.timezone.utc)


def fmt_time(t):
    return t.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _scope_key(scope):
    return {"search_date": scope["search_date"], "boards": list(scope["boards"])}


def fingerprint_of(scope, shortlist):
    body = {"search_date": scope["search_date"],
            "boards": list(scope["boards"]),
            "items": [{f: item.get(f) for f in FP_FIELDS} for item in shortlist]}
    canon = json.dumps(body, sort_keys=True, separators=(",", ":"),
                       ensure_ascii=False)
    return hashlib.sha256(canon.encode("utf-8")).hexdigest()


def fingerprint(proposal):
    return fingerprint_of(proposal["scope"], proposal["shortlist"])


def build_proposal(items, scope, created_at, expires_hours=24, max_items=8):
    created = parse_time(created_at)
    p = {"scope": scope,
         "created_at": fmt_time(created),
         "expires_at": fmt_time(created + dt.timedelta(hours=expires_hours)),
         "shortlist": [dict(i) for i in items[:max_items]],
         "queue": [dict(i) for i in items[max_items:]]}
    p["fingerprint"] = fingerprint(p)
    return p


def make_approval(proposal, approver, approved_at, expiry_hours=24):
    t = parse_time(approved_at)
    return {"fingerprint": fingerprint(proposal),
            "approver": approver,
            "approved_at": fmt_time(t),
            "expires_at": fmt_time(t + dt.timedelta(hours=expiry_hours)),
            "scope": proposal["scope"],
            "withdrawn": False}


def changed_items(old, new):
    """Which positions differ, and in which fields (also added/removed)."""
    out = []
    for i in range(max(len(old), len(new))):
        a = old[i] if i < len(old) else None
        b = new[i] if i < len(new) else None
        if a is None or b is None:
            out.append({"index": i, "url": (a or b).get("url"),
                        "fields": ["added" if a is None else "removed"]})
            continue
        fields = [f for f in FP_FIELDS if a.get(f) != b.get(f)]
        if fields:
            out.append({"index": i, "url": a.get("url"), "fields": fields})
    return out


def _norm(text):
    return re.sub(r"\s+", " ", (text or "").replace("\u2019", "'"))


def _phrase_hit(text, phrases):
    """First phrase that occurs as a whole phrase, ignoring case."""
    text = _norm(text)
    for ph in phrases:
        if re.search(r"(?<!\w)" + re.escape(_norm(ph)) + r"(?!\w)", text,
                     re.IGNORECASE):
            return ph
    return None


NEGATORS = ("not", "cannot", "can't", "cant", "won't", "wont", "no",
            "unable", "never")


def _yes_hit(text, phrases):
    """First yes phrase that occurs and is NOT preceded within 4 words by a
    negation ("We cannot promise we will sponsor" is not a yes)."""
    text = _norm(text)
    for ph in phrases:
        for m in re.finditer(r"(?<!\w)" + re.escape(_norm(ph)) + r"(?!\w)", text,
                             re.IGNORECASE):
            before = re.findall(r"[\w']+", text[:m.start()].lower())[-4:]
            if not any(w in NEGATORS for w in before):
                return ph
    return None


def _location_parts(loc):
    return [x.strip() for x in re.split(r"[;|]", loc or "") if x.strip()]


def _us_marker(part, config):
    return any(re.search(r"(?<!\w)" + re.escape(m) + r"(?!\w)", part)
               for m in config.get("remote_country_markers", []))


def location_finding(item, config):
    """APPROVAL.md sections 1 and 5: Boston, or remote within the US."""
    targets = config.get("target_locations")
    loc = item.get("location") or ""
    parts = _location_parts(loc)
    if not targets or not parts:
        return None
    if any(t.lower() in p.lower() for p in parts for t in targets):
        return None
    if any("remote" in p.lower() and _us_marker(p, config) for p in parts):
        return None
    if (item.get("workplace_type") or "").lower() == "remote":
        from agent import filter as flt
        if flt.us_parts(parts, flt.default_config()):
            return None
    return ("refuse", f"{item.get('url')}: location {loc!r} is outside Boston "
            "and not remote within the US")


def item_findings(item, config):
    """Item-level reasons as (kind, reason) pairs."""
    url = item.get("url")
    found = []
    status = item.get("status")
    if status == "closed":
        found.append(("refuse", f"{url}: posting is closed"))
    elif status != "open":
        found.append(("defer", f"{url}: status is {status!r}, not confirmed open"))
    for f in ("location", "description"):
        if not (item.get(f) or "").strip():
            found.append(("defer", f"{url}: {f} is missing"))
    loc = location_finding(item, config)
    if loc:
        found.append(loc)
    text = f"{item.get('authorization_text') or ''}\n{item.get('description') or ''}"
    hit = _phrase_hit(text, config.get("refuse_phrases", []))
    if hit:
        found.append(("refuse", f"{url}: posting says {hit!r} (no for Priya)"))
    elif _yes_hit(text, config.get("yes_phrases", [])):
        pass                                           # a clear yes to sponsorship
    elif (hit := _phrase_hit(text, config.get("escalate_phrases", []))):
        found.append(("escalate", f"{url}: posting says {hit!r}; {ESCALATE_TO}"))
    elif (hit := _phrase_hit(text, config.get("defer_phrases", []))):
        found.append(("defer", f"{url}: posting says {hit!r} without saying "
                      "whether sponsorship is available; not yet"))
    else:
        found.append(("escalate", f"{url}: posting does not mention sponsorship; "
                      f"{ESCALATE_TO}"))
    return found


def decide(proposal, approval, now, current_items=None, config=None):
    config = config or load_config()
    now = parse_time(now) if isinstance(now, str) else now
    found, changed = [], []

    if approval is None:
        found.append(("defer", "not yet: no approval on record"))
        if proposal.get("expires_at") and now >= parse_time(proposal["expires_at"]):
            found.append(("defer", f"not yet: proposal expired at "
                          f"{proposal['expires_at']}; refresh the proposal"))
    else:
        if approval.get("approver") != config["owner"]:
            found.append(("refuse", f"approver {approval.get('approver')!r} "
                          f"is not the owner {config['owner']!r}"))
        if approval.get("withdrawn"):
            found.append(("defer", "not yet: approval was withdrawn; fresh review needed"))
        if now >= parse_time(approval["expires_at"]):
            found.append(("defer", f"not yet: approval expired at "
                          f"{approval['expires_at']}; fresh review needed"))
        if _scope_key(approval["scope"]) != _scope_key(proposal["scope"]):
            found.append(("defer", "not yet: approval scope differs from the "
                          "proposal scope"))
        if approval.get("fingerprint") != fingerprint(proposal):
            found.append(("defer", "not yet: approval fingerprint does not match "
                          "this proposal"))

    items = proposal["shortlist"]
    if current_items is not None:
        if fingerprint_of(proposal["scope"], current_items) != fingerprint(proposal):
            changed = changed_items(proposal["shortlist"], current_items)
            found.append(("defer", "not yet: shortlist changed since approval: " +
                          "; ".join(f"#{c['index']} {c['url']} "
                                    f"({', '.join(c['fields'])})" for c in changed)))
        items = current_items

    per_item = []
    for item in items:
        f = item_findings(item, config)
        kinds = {k for k, _ in f}
        d = next((k for k in ("refuse", "escalate", "defer") if k in kinds),
                 "approve")
        per_item.append({"url": item.get("url"), "decision": d,
                         "reasons": [r for _, r in f]})

    refused = [it["url"] for it in per_item if it["decision"] == "refuse"]
    rest = [it["decision"] for it in per_item if it["decision"] != "refuse"]
    proposal_kinds = {k for k, _ in found}
    if "refuse" in proposal_kinds or (per_item and not rest):
        decision = "refuse"
    elif "escalate" in rest:
        decision = "escalate"
    elif "defer" in proposal_kinds or "defer" in rest:
        decision = "defer"
    else:
        decision = "approve"
    reasons = [r for _, r in found] + [r for it in per_item for r in it["reasons"]]
    return {"decision": decision, "reasons": reasons, "changed": changed,
            "items": per_item, "refused_items": refused}


# ------------------------------------------------------------------ CLI
def _load(p):
    return json.loads(pathlib.Path(p).read_text())


def _dump(obj, p):
    path = pathlib.Path(p)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n")


def _now():
    return dt.datetime.now(dt.timezone.utc)


def cmd_propose(a, config):
    src = _load(a.from_)
    created = src.get("created_at") or fmt_time(_now())
    p = build_proposal(src["items"], src["scope"], created,
                       config["expiry_hours"], config["max_items"])
    _dump(p, a.out)
    print(f"proposal {a.out}: {len(p['shortlist'])} shortlisted, "
          f"{len(p['queue'])} queued, fingerprint {p['fingerprint']}")
    return 0


def cmd_approve(a, config, stdin=None, out=None):
    stdin = stdin or sys.stdin
    out = out or sys.stdout
    p = _load(a.proposal)
    if not stdin.isatty():
        print("REFUSED: approval needs a person at a terminal "
              "(stdin is not a TTY).", file=out)
        return EXIT["refuse"]
    if a.approver != config["owner"]:
        print(f"REFUSED: only {config['owner']} may approve.", file=out)
        return EXIT["refuse"]
    now = _now()
    if now >= parse_time(p["expires_at"]):
        print(f"REFUSED: proposal expired at {p['expires_at']}.", file=out)
        return EXIT["refuse"]
    fp = fingerprint(p)
    if fp != p.get("fingerprint"):
        print("REFUSED: proposal file was edited after it was built "
              "(stored fingerprint does not match its contents).", file=out)
        return EXIT["refuse"]
    print(f"Scope: {json.dumps(p['scope'])}", file=out)
    for n, it in enumerate(p["shortlist"], 1):
        print(f"{n}. {it.get('company')} | {it.get('title')} | {it.get('location')}"
              f" | {it.get('status')}\n   {it.get('url')}\n"
              f"   reason: {it.get('reason')}", file=out)
    print(f"Queued, NOT part of this approval: {len(p['queue'])}", file=out)
    print(f"Fingerprint: {fp}", file=out)
    typed = input("Type the first 8 characters of the fingerprint to approve: ")
    if typed.strip() != fp[:8]:
        print("REFUSED: confirmation did not match; nothing approved.", file=out)
        return EXIT["refuse"]
    rec = make_approval(p, a.approver, fmt_time(now), config["expiry_hours"])
    dest = pathlib.Path(a.dir) / f"{fp[:12]}.json"
    _dump(rec, dest)
    print(f"APPROVED until {rec['expires_at']}: {dest}", file=out)
    return EXIT["approve"]


def cmd_check(a, config):
    p = _load(a.proposal)
    ap_path = pathlib.Path(a.approval) if a.approval else \
        pathlib.Path(a.dir) / f"{p['fingerprint'][:12]}.json"
    approval = _load(ap_path) if ap_path.exists() else None
    current = _load(a.current) if a.current else None
    if isinstance(current, dict):
        current = current.get("shortlist", current.get("items"))
    now = parse_time(a.now) if a.now else _now()
    res = decide(p, approval, now, current, config)
    print(json.dumps(res, indent=2, ensure_ascii=False))
    return EXIT[res["decision"]]


def cmd_withdraw(a, config):
    rec = _load(a.approval)
    rec["withdrawn"] = True
    rec["withdrawn_at"] = fmt_time(_now())
    _dump(rec, a.approval)
    print(f"withdrawn: {a.approval}")
    return 0


def main(argv=None, config=None):
    ap = argparse.ArgumentParser(prog="agent.approval")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("propose")
    s.add_argument("--from", dest="from_", required=True)
    s.add_argument("--out", required=True)
    s = sub.add_parser("approve")
    s.add_argument("--proposal", required=True)
    s.add_argument("--approver", required=True)
    s.add_argument("--dir", default=str(APPROVALS_DIR))
    s = sub.add_parser("check")
    s.add_argument("--proposal", required=True)
    s.add_argument("--approval")
    s.add_argument("--current")
    s.add_argument("--now")
    s.add_argument("--dir", default=str(APPROVALS_DIR))
    s = sub.add_parser("withdraw")
    s.add_argument("--approval", required=True)
    a = ap.parse_args(argv)
    config = config or load_config()
    return {"propose": cmd_propose, "approve": cmd_approve,
            "check": cmd_check, "withdraw": cmd_withdraw}[a.cmd](a, config)


if __name__ == "__main__":
    sys.exit(main())
