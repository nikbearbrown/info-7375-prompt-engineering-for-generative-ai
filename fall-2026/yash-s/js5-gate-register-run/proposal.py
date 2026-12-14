#!/usr/bin/env python3
"""The proposal step (APPROVAL.md sections 1, 4 and 5; packet/plan.md step G6).

    python3 proposal.py --run-id <id>

Reads one supervised run (runs/<id>/, written by run_js5.py) whose S12 check passed, and writes
proposals/prop-<id>.json, create-only. Every listed posting gets exactly ONE outcome:
  propose   JS3 v1.2 decision `confirmed` or `review`, no authorization problem found
  skip      JS3 rejected it, or its text explicitly excludes Priya's assumed status
  escalate  its text MAY exclude her (export-control eligibility, "no sponsorship", "U.S. person", ...)
Proposed items are ordered (confirmed first, then review; score high to low; board; id as text) and
put into batches of 10. Batch 1 is reviewed first; later batches form the deferred queue.

The order of the checks is fixed: JS3 v1.2 first, then the authorization screen. A posting JS3
rejects (not a target role, outside the US, too senior) is skipped before its authorization wording
is read, because qualified human advice is a scarce, personal resource: it is spent only on roles I
would otherwise pursue. A role JS3 keeps, whose wording may exclude the assumed status, MUST be
escalated, never skipped and never proposed (review/IMPLEMENTATION-NOTES.md, note 1).

A proposal approves nothing. This module never writes or reads decision records; a test checks
that its source has no path to them. Posting text is untrusted data: it is quoted, never followed.
"""
import argparse
import datetime
import hashlib
import html
import json
import re
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

import fingerprint as FP
import pause as PAUSE

HERE = Path(__file__).resolve().parent
BATCH_SIZE = 10                      # APPROVAL.md section 5
LIFETIME_HOURS = 24                  # APPROVAL.md section 1
ATS = {"anthropic": "greenhouse", "openai": "ashby"}
BOARD_NAME = {"anthropic": "Anthropic", "openai": "OpenAI"}
ET = ZoneInfo("America/New_York")

# Explicit incompatibility with Priya's ASSUMED status (F-1 OPT; not a U.S. citizen, permanent
# resident or U.S. person): skip. APPROVAL.md section 4. This is a rule about wording, not a legal finding.
AUTH_EXPLICIT = re.compile(
    r"U\.?S\.? citizenship (?:is )?required|must be (?:a )?U\.?S\.? citizens?|U\.?S\.? citizens? only"
    r"|requires? (?:U\.?S\.? )?citizenship|(?:active|current) (?:TS(?:/SCI)?|top secret|secret) (?:security )?clearance"
    r"|security clearance (?:is )?required|must (?:hold|have|possess|obtain|be able to obtain) (?:an? )?(?:active )?"
    r"(?:U\.?S\.? )?(?:government )?security clearance", re.I)
# Wording that MAY exclude her: escalate for qualified human advice.
AUTH_UNCERTAIN = re.compile(
    r"\bU\.?S\.? persons?\b|\bITAR\b|deemed exports?|without (?:the need for )?(?:current or future |future )?(?:visa )?sponsorship"
    r"|(?:will|can|do|does)\s?not (?:provide |offer )?(?:visa )?sponsor|unable to (?:provide |offer )?(?:visa )?sponsor"
    r"|\bno (?:visa )?sponsorship\b|not eligible for (?:visa )?sponsorship|permanent residen(?:t|cy) (?:status )?required"
    r"|\bgreen card\b", re.I)


class ProposalError(Exception):
    pass


def iso(dt):
    return dt.astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_iso(s):
    return datetime.datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=datetime.timezone.utc)


def plain(markup):
    t = html.unescape(html.unescape(markup or ""))
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", t)).strip()


def around(text, m, width=60):
    return text[max(0, m.start() - width):m.end() + width]


def classify(job, board, i, doc, raw_file, raw_sha, run_id, mods, rules, resolutions):
    """One listed posting -> one outcome record. `mods` are JS4's/JS3's modules (reuse.js4())."""
    ats = ATS[board]
    key = f"{board}:{job['id']}"
    p = mods["js3_postings"].to_posting(BOARD_NAME[board], ats, job, run_id, raw_file)
    r = mods["job_filter"].evaluate(p, rules)
    claims = {c["type"]: {"status": c["status"], "value": c["value"]}
              for c in mods["claims"].field_claims(board, ats, doc, i, raw_file, raw_sha)
              if c["type"] in ("pay", "remote", "sponsorship", "export_control")}
    claims.setdefault("export_control", {"status": "none found", "value": "no export-control eligibility wording"})
    evidence = {"raw_file": raw_file, "raw_sha256": raw_sha, "json_path": f"jobs[{i}]"}
    base = {"key": key, "js3_decision": r["decision"], "score": r["score"], "evidence": evidence}
    if r["decision"] == "rejected":
        why = "; ".join(r["hard_exclusions"]) or "score below 65"
        return dict(base, outcome="skip", reason=f"JS3 v1.2 rejected: {why}")
    text = (job.get("title") or "") + " . " + plain(job.get("content") or job.get("descriptionHtml") or job.get("descriptionPlain"))
    m = AUTH_EXPLICIT.search(text)
    if m:
        return dict(base, outcome="skip", reason=f"explicit authorization incompatibility with the assumed status: {around(text, m)!r}")
    uncertain = []
    if claims["export_control"]["status"] == "stated":
        uncertain.append("export-control eligibility wording")
    if claims.get("sponsorship", {}).get("status") == "unclear":
        uncertain.append("sponsorship unclear")
    m = AUTH_UNCERTAIN.search(text)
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
        authorization = "unknown: no visa or work-authorization wording (not eligible, not ineligible)"
    elif sponsorship.get("status") == "company text":
        authorization = "company text only: " + sponsorship["value"] + " (says nothing about this role or this candidate)"
    else:
        authorization = f"{sponsorship.get('status')}: {sponsorship.get('value')}"
    if resolutions.get(key):
        authorization += f"; escalation resolved by recorded advice ({resolutions[key]['date']})"
    location = (job.get("location") or {}).get("name") if ats == "greenhouse" else \
        " · ".join(x for x in [job.get("location") or ""] + [(s or {}).get("location") or "" for s in job.get("secondaryLocations") or []] if x)
    return dict(base, outcome="propose", category=r["decision"], reasons=r["review_reasons"], claims=claims,
                authorization=authorization,
                quoted_untrusted={"title": job.get("title") or "", "location": location or "",
                                  "url": job.get("absolute_url") or job.get("jobUrl") or ""})


def order_key(o):
    return (0 if o["category"] == "confirmed" else 1, -o["score"], o["key"].split(":")[0], o["key"].split(":", 1)[1])


def assemble(scope, run_id, observed_at, sources, outcomes, created_at):
    """Pure: classified outcomes -> the proposal object. Nothing outside this object is fingerprinted."""
    proposed = sorted((o for o in outcomes if o["outcome"] == "propose"), key=order_key)
    items = []
    for n, o in enumerate(proposed):
        item = {k: o[k] for k in ("key", "category", "score", "reasons", "claims", "authorization", "quoted_untrusted", "evidence")}
        item["batch"] = n // BATCH_SIZE + 1
        items.append(item)
    deferred = [{"key": it["key"], "category": it["category"], "reason": "attention budget", "batch": it["batch"],
                 "review_status": "pending"} for it in items if it["batch"] > 1]
    pre_review = [{"key": o["key"], "outcome": o["outcome"], "reason": o["reason"], "evidence": o["evidence"]}
                  for o in sorted(outcomes, key=lambda o: o["key"]) if o["outcome"] in ("skip", "escalate")]
    expires = parse_iso(observed_at) + datetime.timedelta(hours=LIFETIME_HOURS)
    return {
        "proposal_id": f"prop-{run_id}",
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


def load_resolutions(root):
    """Recorded advice for escalated postings (escalations/<board>_<id>.<n>.json); the newest per key counts."""
    out = {}
    for f in sorted(Path(root, "escalations").glob("*.json"), key=lambda p: (p.name.rsplit(".", 2)[0], int(p.name.rsplit(".", 2)[1]))):
        rec = json.loads(f.read_text(encoding="utf-8"))
        out[rec["key"]] = rec
    return out


def build(run_id, root=HERE, now=None, mods=None):
    """Read the run, classify every listed posting, write proposals/prop-<run_id>.json (create-only)."""
    PAUSE.require_not_paused(root)
    root = Path(root)
    run_dir = root / "runs" / run_id
    start = json.loads((run_dir / "run-start.json").read_text(encoding="utf-8"))
    checks = root / "checks" / run_id / "checks.json"
    if not checks.is_file() or json.loads(checks.read_text(encoding="utf-8")).get("result") != "passed":
        raise ProposalError(f"S12 has not passed for {run_id}: no proposal is made (packet/plan.md, stop conditions)")
    if mods is None:
        import reuse
        mods = reuse.js4()
    persona = json.loads((mods["pins"].JS2 / "persona" / "priya-nair.resume.example.json").read_text(encoding="utf-8"))
    rules = mods["job_filter"].load_rules(rules_dir=mods["pins"].JS3 / "rules", persona=persona)
    resolutions = load_resolutions(root)
    outcomes, sources = [], {}
    for board in start["boards"]:
        wdir = run_dir / board
        trace = [json.loads(x) for x in (wdir / "trace.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
        obs = [e for e in trace if e.get("step") == "S2" and e.get("event") == "observation" and e.get("http_status") == 200]
        if not obs:
            raise ProposalError(f"{board}: no successful listing in {run_id}")
        raw_file = obs[-1]["raw_file"]
        raw = (wdir / raw_file).read_bytes()
        raw_sha = hashlib.sha256(raw).hexdigest()
        if raw_sha != obs[-1]["sha256"]:
            raise ProposalError(f"{board}: the raw listing does not match its trace")
        doc = json.loads(raw)
        rel = f"runs/{run_id}/{board}/{raw_file}"
        sources[board] = {"listing_url": mods["pins"].LISTING_URLS[board], "http_status": 200, "raw_file": rel,
                          "raw_sha256": raw_sha, "listed": len(doc["jobs"])}
        for i, job in enumerate(doc["jobs"]):
            outcomes.append(classify(job, board, i, doc, rel, raw_sha, run_id, mods, rules, resolutions))
    scope = {"boards": list(start["boards"]), "observation_date": start["observation_date"]}
    prop = assemble(scope, run_id, start["observed_at"], sources, outcomes, iso(now or datetime.datetime.now(datetime.timezone.utc)))
    out = root / "proposals" / f"{prop['proposal_id']}.json"
    out.parent.mkdir(exist_ok=True)
    with open(out, "x", encoding="utf-8") as f:                       # create-only: a proposal is never edited
        f.write(json.dumps(prop, indent=1, ensure_ascii=False, sort_keys=True) + "\n")
    return out, FP.proposal_fingerprint(prop), prop["counts"]


def main(argv=None):
    ap = argparse.ArgumentParser(description="Write the proposal for one supervised run.")
    ap.add_argument("--run-id", required=True)
    a = ap.parse_args(argv)
    try:
        out, fp, counts = build(a.run_id)
    except (PAUSE.Paused, ProposalError, FileExistsError) as e:
        print(f"REFUSED: {e}", file=sys.stderr)
        return 2
    print(f"proposal: {out.relative_to(HERE)}\nfingerprint: {fp}\nconfirm prefix: {fp[:12]}\ncounts: {json.dumps(counts)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
