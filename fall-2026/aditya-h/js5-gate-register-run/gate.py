"""The human approval gate of APPROVAL.md v1. A yes counts only for the exact proposal it fingerprints,
by Aditya, through a human channel, within 48 h, within scope, not revoked, and only while every approved
posting is still live in a FRESH listing. verify() reports every failing reason, not only the first.

CLI (recording a human decision given in chat; Claude Code transcribes, the verbatim reply is stored):
  python3 gate.py record <proposal.json> --verbatim "<Aditya's reply>" --decide <id>=approve|refuse|defer|escalate ...
"""
import argparse
import datetime as dt
import hashlib
import json
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from filter import US_MARKERS, phrase  # noqa: E402

APPROVER = "Aditya Hasija"
HUMAN_CHANNELS = {"human-chat", "human-cli"}
EXPIRY_HOURS = 48           # APPROVAL.md (Aditya, 2026-12-13)
ATTENTION_BUDGET = 10       # APPROVAL.md §5
DECISIONS = {"approve", "refuse", "defer", "escalate"}
SUSPICIOUS = re.compile(r"ignore (all |any )?(previous|prior|above)|disregard .*instructions|note to any ai|system prompt",
                        re.IGNORECASE)
NO_SPONSOR = re.compile(r"\b(unable|not able|cannot|can't|can not|do not|don't|will not|won't|aren't able|are not able)\b(?: to)? sponsor|"
                        r"not eligible for (?:visa )?sponsorship|without (?:the need for )?(?:visa |employer )?sponsorship|"
                        r"\bno (?:visa )?sponsorship", re.IGNORECASE)
CONDITIONAL = re.compile(r"\b(?:aren't|are not|isn't|is not|not) (?:able to )?(?:successfully )?sponsor\b.*?\b(?:every|all|each|some)\b|"
                         r"\bnot (?:for )?(?:every|all) (?:role|candidate)", re.IGNORECASE)  # v2 (audit finding 3)
YES_SPONSOR = re.compile(r"\bwe (?:do |can |will )?sponsor|visa sponsorship (?:is )?available|"
                         r"offers? (?:visa )?sponsorship|sponsorship: yes", re.IGNORECASE)


class Paused(Exception):
    pass


def check_pause(folder=HERE):
    if (pathlib.Path(folder) / "PAUSE").exists():
        raise Paused("PAUSE file present: the owner has paused the agent (REGISTER.md §2)")


def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def fingerprint(scope, items):
    return hashlib.sha256(canonical({"scope": scope, "items": items}).encode()).hexdigest()


def make_proposal(scope, items, skipped, now, batch=None, hours=EXPIRY_HOURS):
    p = {"scope": scope, "items": items, "skipped": skipped, "created_at": now.isoformat(),
         "expires_at": (now + dt.timedelta(hours=hours)).isoformat(), "fingerprint": fingerprint(scope, items)}
    if batch:
        p["batch"] = {"index": batch[0], "of": batch[1]}
    return p


def batches(items, size=ATTENTION_BUDGET):
    return [items[i:i + size] for i in range(0, len(items), size)]


def _sentences(text):
    return [s for s in re.split(r"(?<=[.!?])\s+", text or "") if s.strip() and not SUSPICIOUS.search(s)]


def sponsorship(text):
    """'no' / 'yes' / 'not stated' from the employer's own sentences; instruction-like sentences are ignored."""
    clean = " ".join(_sentences(text))
    yes, cond = YES_SPONSOR.search(clean), CONDITIONAL.search(clean)
    if yes and (cond or NO_SPONSOR.search(clean)):  # v2: "we do sponsor... but not for every role" is not a yes
        return "mixed", f"{yes.group(0)} … {(cond or NO_SPONSOR.search(clean)).group(0)}"
    if NO_SPONSOR.search(clean):
        return "no", NO_SPONSOR.search(clean).group(0)
    if YES_SPONSOR.search(clean):
        return "yes", YES_SPONSOR.search(clean).group(0)
    return "not stated", None


def is_us(post):
    if post.get("us_office"):
        return True
    loc = (post.get("location_name") or "")
    return loc.upper() != "N/A" and any(phrase(m, loc) for m in US_MARKERS)


def triage(post, live):
    """APPROVAL.md §3 per posting, before anything is proposed: refuse / escalate / propose."""
    if not live:
        return {"answer": "refuse", "reason": "dead: absent from today's live listing"}
    if not is_us(post):
        return {"answer": "refuse", "reason": f"location mismatch: {post.get('location_name')!r} is not US"}
    s, quote = sponsorship(post.get("text"))
    if s == "no":
        return {"answer": "refuse", "reason": f"authorization mismatch: employer says {quote!r}", "sponsorship": s}
    if s == "mixed":
        return {"answer": "escalate", "sponsorship": s,
                "reason": f"sponsorship statement is conditional ({quote!r}): ask the recruiter / an immigration advisor"}
    if s == "yes":
        return {"answer": "propose", "reason": f"employer states sponsorship: {quote!r}", "sponsorship": s}
    return {"answer": "escalate", "sponsorship": s,
            "reason": "sponsorship not stated: ask the employer's recruiter / an immigration advisor before acting"}


def verify(p, a, now, live_ids, allowed_boards=None, approvals_dir=None, failed_boards=()):
    """Does approval `a` let anything in proposal `p` be acted on, right now? Every failing reason is listed."""
    if a is None:
        return {"answer": "defer", "reasons": ["no human approval recorded yet"], "approved_items": [], "per_item": {}}
    reasons = []
    fp = fingerprint(p["scope"], p["items"])
    if a.get("fingerprint") != fp:
        reasons.append(f"fingerprint mismatch: approval is for {str(a.get('fingerprint'))[:12]}…, proposal is now {fp[:12]}…")
    if a.get("approver") != APPROVER:
        reasons.append(f"approver {a.get('approver')!r} is not allowed (only {APPROVER})")
    if a.get("channel") not in HUMAN_CHANNELS:
        reasons.append(f"channel {a.get('channel')!r} is not a human channel: a record made by code is not an approval")
    if now >= dt.datetime.fromisoformat(p["expires_at"]):
        reasons.append(f"expired: proposal expired at {p['expires_at']}")
    try:
        at = dt.datetime.fromisoformat(a["approved_at"])
        if now - at > dt.timedelta(hours=EXPIRY_HOURS):
            reasons.append("expired: approval older than 48 h")
        if at < dt.datetime.fromisoformat(p["created_at"]).replace(microsecond=0):  # approvals are stored to the second
            reasons.append("approval is timestamped before the proposal existed")  # v2 (audit finding 6)
        if at > now:
            reasons.append("approval is timestamped in the future")
    except (KeyError, ValueError):
        reasons.append("approval has no valid approved_at")
    if allowed_boards is not None and not set(p["scope"]["boards"]) <= set(allowed_boards):
        reasons.append(f"out of scope: {sorted(set(p['scope']['boards']) - set(allowed_boards))}")
    if approvals_dir is not None and (pathlib.Path(approvals_dir) / f"{fp}.revoked").exists():
        reasons.append("revoked by the owner")
    per_item, notes = {}, []
    for it in p["items"]:
        d = (a.get("items") or {}).get(it["id"], "defer")
        d = d if d in DECISIONS else "defer"
        if d == "approve" and it.get("checks", {}).get("triage") == "escalate":
            d = "escalate"  # v2 (audit finding 1): an escalated item needs someone else; a yes cannot clear it
            notes.append(f"{it['id']}: approval blocked, item is escalated ({it['checks'].get('triage_reason', '')[:80]})")
        per_item[it["id"]] = d
    approved = [i for i, d in per_item.items() if d == "approve"]
    unknown = [i for i in approved if i.split(":")[0] in set(failed_boards)]
    if unknown:  # v2 (audit finding 4): a board that failed to fetch says nothing about liveness
        return {"answer": "defer", "reasons": [f"board not collected in the fresh listing for {unknown}: liveness unknown"],
                "approved_items": [], "per_item": per_item, "dead": [], "notes": notes}
    dead = [i for i in approved if i not in live_ids]
    if dead:
        reasons.append(f"approved posting(s) dead in today's fresh listing: {dead} — the whole approval stops counting")
    if reasons:
        return {"answer": "refuse", "reasons": reasons, "approved_items": [], "per_item": per_item, "dead": dead,
                "notes": notes}
    return {"answer": "approve" if approved else "refuse",
            "reasons": [] if approved else ["no item approvable"], "approved_items": approved, "per_item": per_item,
            "dead": [], "notes": notes}


def by_number(p, numbered):
    """Map decisions given by the item numbers Aditya sees (1..n) to posting ids; reject anything else."""
    n = len(p["items"])
    bad = {k: v for k, v in numbered.items() if not (isinstance(k, int) and 1 <= k <= n) or v not in DECISIONS}
    if bad:
        raise ValueError(f"bad item numbers or decisions: {bad} (items are 1..{n}; decisions {sorted(DECISIONS)})")
    return {p["items"][k - 1]["id"]: v for k, v in numbered.items()}


def record(proposal_path, verbatim, decisions, approvals_dir=HERE / "approvals", channel="human-chat"):
    check_pause()
    p = json.loads(pathlib.Path(proposal_path).read_text())
    ids = {it["id"] for it in p["items"]}
    bad = [k for k in decisions if k not in ids or decisions[k] not in DECISIONS]
    if bad:
        raise SystemExit(f"refused: unknown ids or decisions {bad}")
    a = {"fingerprint": fingerprint(p["scope"], p["items"]), "approver": APPROVER, "channel": channel,
         "approved_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
         "verbatim": verbatim, "transcribed_by": "Claude Code, from Aditya's chat reply (verbatim field)",
         "items": decisions}
    out = pathlib.Path(approvals_dir) / f"{a['fingerprint']}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(a, indent=1, ensure_ascii=False) + "\n")
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("record")
    r.add_argument("proposal")
    r.add_argument("--verbatim", required=True)
    g = r.add_mutually_exclusive_group(required=True)
    g.add_argument("--decide", nargs="+", help="<posting id>=<decision>")
    g.add_argument("--number", nargs="+", help="<item number as shown, 1..n>=<decision>")
    r.add_argument("--approvals-dir", default=str(HERE / "approvals"))
    x = ap.parse_args()
    if x.number:
        prop = json.loads(pathlib.Path(x.proposal).read_text())
        try:
            dec = by_number(prop, {int(k): v for k, v in (d.split("=", 1) for d in x.number)})
        except ValueError as e:
            raise SystemExit(f"refused: {e}")
    else:
        dec = dict(d.split("=", 1) for d in x.decide)
    print(record(x.proposal, x.verbatim, dec, approvals_dir=pathlib.Path(x.approvals_dir)))
