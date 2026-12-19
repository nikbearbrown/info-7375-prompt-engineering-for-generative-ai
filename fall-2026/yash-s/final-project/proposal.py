"""The proposal: what the agent puts forward for my review (CONTRACT.md C4.4, C7.1, section 11).

ADAPTED from JS5 js5-gate-register-run/proposal.py (commit af2c3230, sha256 ac5b82785fb0...) by Claude Code:
assemble() on 2026-12-16, classify() and load_resolutions() on 2026-12-17 (for the agent loop, agent.py).

classify(): every listed posting gets exactly ONE outcome, in JS5's fixed order:
  skip      JS3 v1.2 rejected it (rules/, copied from JS3 unchanged), or its text explicitly excludes Priya's
            assumed status (AUTH_EXPLICIT)
  escalate  JS3 keeps it, but its wording MAY exclude her (AUTH_UNCERTAIN, JS4 export-control or unclear
            sponsorship claims), and no advice is recorded for it in escalations/ (P4)
  propose   JS3 v1.2 says `confirmed` or `review`, and no authorization problem was found

What changed from JS5, and why:
  * The text conversion is review_card.to_plain_text (CONTRACT C2.2 requires ONE fixed conversion), not JS5's
    regex-based plain(). The authorization screen reads that text with its line breaks collapsed to spaces, as
    JS5's plain() did. authorization_matches() gives the sentences the card shows as authorization notes.
  * JS5 loaded JS3 and JS4 from their folders (reuse.js4()); this copy imports this folder's byte copies of
    JS3 postings.py and job_filter.py and JS4 claims.py (REUSE-MAP.md).
  * Each proposed item also records `authorization_matches`.
  * Skipped and escalated postings (pre_review) also record their score and JS3 decision, so a card can be
    built for them and the gate can refuse an approval of one with item_skipped or item_escalated (A7, N7).
  * The proposal records its data label (SYNTHETIC, HISTORICAL or LIVE; CONTRACT section 14) and the persona.
  * Deferred items use the CONTRACT reason code `attention_budget`.
  * classify() takes an optional `auth` pattern pair (2026-12-18), so that evaluation/rewording.py can compute the
    same posting's outcome with JS5's patterns and with the current ones. The default is this module's patterns.
The authorization patterns are JS5's, widened on 2026-12-18 on the development variants only (EVALUATION-DESIGN.md
section 5; README step 9). Each added alternative names the development variant behind it in a comment below; the
held-out variants were sealed (1f582733) before this change and were not read.

A proposal approves nothing. This module never writes or reads decision records.
"""
import datetime
import json
import re
from pathlib import Path

import claims as CLAIMS
import fingerprint as FP
import job_filter as JF
import postings as JS3_POSTINGS
import review_card as CARD

HERE = Path(__file__).resolve().parent
BATCH_SIZE = 10                      # CONTRACT C4.4
ATS = {"anthropic": "greenhouse", "openai": "ashby"}
BOARD_NAME = {"anthropic": "Anthropic", "openai": "OpenAI"}
NO_SPONSORSHIP_WORDING = "unknown: no visa or work-authorization wording (not eligible, not ineligible)"
LIFETIME_HOURS = 24                  # CONTRACT C7.1: the proposal expires 24 hours after observation
PERSONA = "Priya Nair"               # CONTRACT C1.2

# Explicit incompatibility with Priya's ASSUMED status (F-1 OPT; not a U.S. citizen, permanent
# resident or U.S. person): skip. CONTRACT C1.4. This is a rule about wording, not a legal finding.
AUTH_EXPLICIT = re.compile(
    r"U\.?S\.? citizenship (?:is )?required|must be (?:a )?U\.?S\.? citizens?|U\.?S\.? citizens? only"
    r"|requires? (?:U\.?S\.? )?citizenship|(?:active|current) (?:TS(?:/SCI)?|top secret|secret) (?:security )?clearance"
    r"|security clearance (?:is )?required|must (?:hold|have|possess|obtain|be able to obtain) (?:an? )?(?:active )?"
    r"(?:U\.?S\.? )?(?:government )?security clearance"
    r"|must (?:hold|have|possess) (?:U\.?S\.? )?citizenship"           # 2026-12-18, RD05 (expected skip)
    r"|(?:limited|restricted) to U\.?S\.? persons\b", re.I)             # 2026-12-18, RD08 (expected skip)
# Wording that MAY exclude her: escalate for qualified human advice.
AUTH_UNCERTAIN = re.compile(
    r"\bU\.?S\.? persons?\b|\bITAR\b|deemed exports?|without (?:the need for )?(?:current or future |future )?(?:visa )?sponsorship"
    r"|(?:will|can|do|does)\s?not (?:provide |offer )?(?:visa )?sponsor"
    r"|(?:unable|not able) to (?:provide |offer )?(?:visa )?sponsor"   # 'not able': 2026-12-18, RD01 (expected escalate)
    r"|\bno (?:visa )?sponsorship\b|not eligible for (?:visa )?sponsorship|permanent residen(?:t|cy) (?:status )?required"
    r"|\bgreen card\b"
    r"|sponsorship (?:is )?not (?:available|offered|provided)"         # 2026-12-18, RD02 (expected escalate)
    r"|(?:eligible for|ability to obtain) (?:an? )?(?:U\.?S\.? )?(?:government )?security clearance"  # RD03, RD04
    r"|\bexport (?:control )?regulations?\b", re.I)                    # 2026-12-18, RD09 (expected escalate)


def iso(dt):
    return dt.astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_iso(s):
    return datetime.datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=datetime.timezone.utc)


def authorization_matches(text):
    """The sentences of the full text that match either authorization pattern, in order, without repeats."""
    out = []
    for line in text.split("\n"):
        for sentence in re.split(r"(?<=[.!?])\s+", line):
            if (AUTH_EXPLICIT.search(sentence) or AUTH_UNCERTAIN.search(sentence)) and sentence not in out:
                out.append(sentence)
    return out



def load_rules(root=HERE):
    """JS3 v1.2's rules and Priya's resume, from this folder's copies."""
    persona = json.loads((Path(root) / "persona" / "priya-nair.resume.example.json").read_text(encoding="utf-8"))
    return JF.load_rules(rules_dir=Path(root) / "rules", persona=persona)


def load_resolutions(root=HERE):
    """Recorded advice for escalated postings (escalations/<board>_<id>.<n>.json, P4); the newest per key counts.
    Written only by Yash; the agent only reads them."""
    out = {}
    files = Path(root, "escalations").glob("*.json")
    for f in sorted(files, key=lambda p: (p.name.rsplit(".", 2)[0], int(p.name.rsplit(".", 2)[1]))):
        rec = json.loads(f.read_text(encoding="utf-8"))
        out[rec["key"]] = rec
    return out


def around(text, m, width=60):
    return text[max(0, m.start() - width):m.end() + width]


def classify(job, board, i, doc, raw_file, raw_sha, run_id, rules, resolutions=None, auth=None):
    """One listed posting -> one outcome record (JS5 classify, adapted). Pure: reads nothing from disk.
    auth: an (explicit, uncertain) pair of compiled patterns to use instead of AUTH_EXPLICIT and AUTH_UNCERTAIN.
    Only evaluation/rewording.py passes it, for its "before" outcome with JS5's patterns; the agent never does."""
    resolutions = resolutions or {}
    explicit_rx, uncertain_rx = auth or (AUTH_EXPLICIT, AUTH_UNCERTAIN)
    ats = ATS[board]
    key = f"{board}:{job['id']}"
    r = JF.evaluate(JS3_POSTINGS.to_posting(BOARD_NAME[board], ats, job, run_id, raw_file), rules)
    claims = {c["type"]: {"status": c["status"], "value": c["value"]}
              for c in CLAIMS.field_claims(board, ats, doc, i, raw_file, raw_sha)
              if c["type"] in ("pay", "remote", "sponsorship", "export_control")}
    claims.setdefault("export_control", {"status": "none found", "value": "no export-control eligibility wording"})
    evidence = {"raw_file": raw_file, "raw_sha256": raw_sha, "json_path": f"jobs[{i}]"}
    base = {"key": key, "js3_decision": r["decision"], "score": r["score"], "evidence": evidence}
    if r["decision"] == "rejected":
        why = "; ".join(r["hard_exclusions"]) or "score below 65"
        return dict(base, outcome="skip", reason=f"JS3 v1.2 rejected: {why}")
    full = CARD.to_plain_text(job, board)
    text = (job.get("title") or "") + " . " + " ".join(full.split())
    m = explicit_rx.search(text)
    if m:
        return dict(base, outcome="skip", reason=f"explicit authorization incompatibility with the assumed status: {around(text, m)!r}")
    uncertain = []
    if claims["export_control"]["status"] == "stated":
        uncertain.append("export-control eligibility wording")
    if claims.get("sponsorship", {}).get("status") == "unclear":
        uncertain.append("sponsorship unclear")
    m = uncertain_rx.search(text)
    if m:
        uncertain.append(f"wording that may exclude the assumed status: {around(text, m)!r}")
    if uncertain:
        res = resolutions.get(key)
        if res and res["outcome"] == "do-not-proceed":
            return dict(base, outcome="skip", reason=f"recorded advice ({res['date']}): do not proceed")
        if not res:
            return dict(base, outcome="escalate", reason="needs qualified human advice: " + "; ".join(uncertain))
    sponsorship = claims.get("sponsorship", {})
    if sponsorship.get("status") == "not stated":
        authorization = NO_SPONSORSHIP_WORDING
    elif sponsorship.get("status") == "company text":
        authorization = "company text only: " + sponsorship["value"] + " (says nothing about this role or this candidate)"
    else:
        authorization = f"{sponsorship.get('status')}: {sponsorship.get('value')}"
    if resolutions.get(key):
        authorization += f"; escalation resolved by recorded advice ({resolutions[key]['date']})"
    fields = CARD.posting_fields(job, board)
    return dict(base, outcome="propose", category=r["decision"], reasons=r["review_reasons"], claims=claims,
                authorization=authorization, authorization_matches=authorization_matches(full),
                quoted_untrusted={"title": fields["title"], "location": " · ".join(fields["locations"]),
                                  "url": fields["url"]})

def order_key(o):
    return (0 if o["category"] == "confirmed" else 1, -o["score"], o["key"].split(":")[0], o["key"].split(":", 1)[1])


def assemble(scope, run_id, observed_at, sources, outcomes, created_at, data_label):
    """Pure: classified outcomes -> the proposal object. The fingerprint covers the whole object (fingerprint.py)."""
    proposed = sorted((o for o in outcomes if o["outcome"] == "propose"), key=order_key)
    items = []
    for n, o in enumerate(proposed):
        item = {k: o[k] for k in ("key", "category", "score", "reasons", "claims", "authorization",
                                  "authorization_matches", "quoted_untrusted", "evidence")}
        item["batch"] = n // BATCH_SIZE + 1
        items.append(item)
    deferred = [{"key": it["key"], "category": it["category"], "reason_code": "attention_budget", "batch": it["batch"],
                 "review_status": "pending"} for it in items if it["batch"] > 1]
    pre_review = [{"key": o["key"], "outcome": o["outcome"], "reason": o["reason"], "evidence": o["evidence"],
                   "score": o.get("score"), "js3_decision": o.get("js3_decision")}
                  for o in sorted(outcomes, key=lambda o: o["key"]) if o["outcome"] in ("skip", "escalate")]
    expires = parse_iso(observed_at) + datetime.timedelta(hours=LIFETIME_HOURS)
    return {
        "proposal_id": f"prop-{run_id}",
        "data_label": data_label,
        "scope": scope,
        "run_id": run_id,
        "observed_at": observed_at,
        "sources": sources,
        "created_at": created_at,
        "expires_at": iso(expires),
        "items": items,
        "deferred": {"count": len(deferred), "items": deferred},
        "pre_review": pre_review,
        "counts": {"evaluated": len(outcomes), "proposed": len(items),
                   "proposed_confirmed": sum(1 for i in items if i["category"] == "confirmed"),
                   "proposed_review": sum(1 for i in items if i["category"] == "review"),
                   "in_batch_1": sum(1 for i in items if i["batch"] == 1), "deferred": len(deferred),
                   "skipped": sum(1 for o in outcomes if o["outcome"] == "skip"),
                   "escalated": sum(1 for o in outcomes if o["outcome"] == "escalate")},
    }


def write_proposal(store, prop):
    """Create-only: a proposal is never edited. Returns its path and fingerprint."""
    out = Path(store) / "proposals" / f"{prop['proposal_id']}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "x", encoding="utf-8") as f:
        f.write(json.dumps(prop, indent=1, ensure_ascii=False, sort_keys=True) + "\n")
    return out, FP.proposal_fingerprint(prop)
