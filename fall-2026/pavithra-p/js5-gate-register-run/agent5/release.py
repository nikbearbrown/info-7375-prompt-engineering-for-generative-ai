"""P7: release, the only effect (APPROVAL.md section 9). In order, stopping at the first failure:

  1. pause file          config/PAUSE exists: PAUSED
  2. fingerprint         recompute from the file's bytes; no decision for it: STALE (naming the changed fields) or NO DECISION
  3. predicate           gate.check: approver, canonical bytes, scope, both expiries, revoked, used, exact "approve"
  4. independent check   independent/recheck_live.py in its own process; anything but "open": BLOCKED, nothing written
  5. use                 approvals/used/<decision id> by exclusive create; already there: REFUSED
  6. write               out/<file> from the approved JSON only, then read back and checked
Every attempt, whatever its outcome, is appended to approvals/releases.jsonl. Release is all or nothing for a batch.
"""
import json
import subprocess
import sys
from pathlib import Path

from . import canon, gate, paths, proposal as prop


def run_independent_check(proposal_path, keys, root):
    """The independent check in a separate process (-I: it cannot import anything from this folder by accident)."""
    script = Path(root) / "independent" / "recheck_live.py"
    try:
        out = subprocess.run([sys.executable, "-I", str(script), str(proposal_path), "--keys", ",".join(keys)],
                             capture_output=True, text=True, timeout=180)
        return json.loads(out.stdout)
    except Exception as e:
        return {"checked_at": None, "results": {k: {"key": k, "outcome": "uncertain", "why": f"the check did not run: {e}"} for k in keys},
                "all_open": False}


def render(obj, fp, decision, approved, check):
    L = [f"# Shortlist for {obj['target']['candidate']}", "",
         f"Released from proposal {fp} (batch {obj['scope'].get('batch')} of {obj['scope'].get('batches')}, run {obj['scope']['run']}).",
         f"Approved by {decision['approver']} at {decision['at']} (decision {decision['decision_id']}).",
         f"Independent live check at {check.get('checked_at')}: every posting below was open.", "",
         "The agent applies, emails and messages nobody. Read each posting at its link before acting.", ""]
    for item in obj["items"]:
        if item["key"] not in approved:
            continue
        pay = item["pay"]["source"] or item["pay"]["claude"] or "not stated"
        L += [f"## {item['title']}", "", f"- Location: {item['location']}", f"- Pay (source): {pay}",
              f"- Link: {item['url']}", f"- Live check: {check['results'][item['key']]['why']}"]
        for field, c in item["claims"].items():
            if c.get("quote"):
                L.append(f"- {field}: \"{c['quote']}\" ({c.get('result')})")
        L.append("")
    return "\n".join(L)


def release(proposal_path, now, root=None, run_check=run_independent_check, approvers=None, clock=None):
    """clock (added after L2, PLAN.md A8) gives the time after the live check; without it, now is used again."""
    root = Path(root or paths.ROOT)
    proposal_path = Path(proposal_path)
    data = proposal_path.read_bytes()
    obj, fp = json.loads(data), canon.sha256_bytes(data)    # one snapshot: parsed from the bytes fingerprinted (A8)
    rec = {"at": paths.iso(now), "proposal": fp, "file": str(proposal_path.name)}

    def done(outcome, **extra):
        rec.update(outcome=outcome, **extra)
        paths.append_jsonl(root / "approvals" / "releases.jsonl", rec, root)
        return rec

    if paths.paused(root):
        return done(gate.PAUSED, reasons=["config/PAUSE exists"])
    mine = [d for d in gate.decisions(root) if d.get("fingerprint") == fp]
    if not mine:
        old, changed = gate.stale_paths(obj, root)
        if old:
            return done(gate.STALE, reasons=[f"no decision for this fingerprint; decision {old['decision_id']} was for "
                                             f"{old['fingerprint'][:12]}"], changed_paths=changed)
        return done(gate.NO_DECISION, reasons=["not yet: nobody has reviewed this proposal"])
    decision = mine[-1]
    rec["decision_id"] = decision["decision_id"]
    approvers = approvers or gate.load_approvers(root / "config" / "approvers.json")
    outcome, reasons, approved = gate.check(data, decision, now, approvers, gate.revoked_ids(root),
                                            gate.used(decision["decision_id"], root))
    if outcome != gate.APPROVED:
        return done(outcome, reasons=reasons)
    drift = prop.scope_drift(obj, root)          # added after the audit (finding 3)
    if drift:
        return done(gate.REFUSED, reasons=[f"the scope changed since my yes: {', '.join(drift)} no longer match"])
    check = run_check(proposal_path, approved, root)
    check_path = root / "approvals" / "checks" / f"{decision['decision_id']}-{now.strftime('%Y%m%dT%H%M%SZ')}.json"
    paths.write_bytes(check_path, json.dumps(check, indent=1, sort_keys=True).encode("utf-8"), root)
    rec["check"] = str(check_path.relative_to(root))
    results = check.get("results") or {}
    not_open = {k: (results.get(k) or {}).get("outcome", "missing") for k in approved
                if (results.get(k) or {}).get("outcome") != "open"}
    if not_open:
        return done(gate.BLOCKED, reasons=reasons + [f"independent check: {k} is {o}" for k, o in sorted(not_open.items())],
                    approved=approved)
    # added after L2 (PLAN.md A8): the live check takes time, so look again just before writing
    after = clock() if clock else now
    if paths.paused(root):
        return done(gate.PAUSED, reasons=["config/PAUSE appeared during the independent check"], approved=approved)
    if decision["decision_id"] in gate.revoked_ids(root):
        return done(gate.REFUSED, reasons=[f"decision {decision['decision_id']} was revoked during the independent check"])
    if after >= paths.parse_iso(decision["expires_at"]) or prop.is_expired(obj, after):
        return done(gate.EXPIRED, reasons=[f"expired during the independent check (now {paths.iso(after)})"])
    if canon.sha256_bytes(proposal_path.read_bytes()) != fp:
        return done(gate.REFUSED, reasons=["the proposal file changed during the independent check"])
    if not gate.mark_used(decision["decision_id"], f"{paths.iso(now)} release of {fp}", root):
        return done(gate.REFUSED, reasons=[f"decision {decision['decision_id']} was already used once"])
    out = root / obj["target"]["file"]
    text = render(obj, fp, decision, approved, check)
    paths.write_bytes(out, text.encode("utf-8"), root)
    back = out.read_text(encoding="utf-8")
    ok = fp in back and all(i["url"] in back for i in obj["items"] if i["key"] in approved)
    return done("RELEASED" if ok else "WRITTEN BUT NOT VERIFIED", reasons=reasons, approved=approved,
                out=str(out.relative_to(root)), out_sha256=canon.sha256_bytes(out.read_bytes()))
