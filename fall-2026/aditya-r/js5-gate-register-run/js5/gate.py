"""The approval predicate (APPROVAL.md section 8). `now` is a parameter: the gate never reads a clock itself.

gate(...) returns {"status", "failed": [every failed condition], "effect", ...}. Only APPROVED has an effect
(apply() creates out/approved/<fingerprint>.json, create-only). No decision means NO_DECISION. Silence,
a timeout, a score or a passing check never approve.
"""
import json
import re
from datetime import datetime, timezone
from pathlib import Path

from .canon import diff_paths, dump, fingerprint
from .inputs import ROOT, ScopeError, read_capture

OUTCOMES = ("approve", "refuse", "defer", "escalate", "revoke")
STATUS_FOR = {"approve": "APPROVED", "refuse": "REFUSED", "defer": "DEFERRED", "escalate": "ESCALATED", "revoke": "REVOKE_RECORDED"}
UTC_RE = re.compile(r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$")
HEX64 = re.compile(r"^[0-9a-f]{64}$")


def parse_utc(s):
    if not isinstance(s, str) or not UTC_RE.match(s):
        raise ValueError(f"not an ISO-8601 UTC time with Z: {s!r}")
    return datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


def is_paused(root=ROOT):
    return (Path(root) / "PAUSED").exists()


def _schema_problems(d):
    if not isinstance(d, dict):
        return ["the decision is not a JSON object"]
    errs = []
    if d.get("schema") != "js5-decision/1":
        errs.append("schema is not js5-decision/1")
    for f in ("decision_id", "reviewer", "reviewer_kind", "recorded_by", "reason"):
        if not isinstance(d.get(f), str) or not d[f].strip():
            errs.append(f"{f} must be a nonblank string")
    if d.get("outcome") not in OUTCOMES:
        errs.append(f"outcome {d.get('outcome')!r} is not one of {list(OUTCOMES)}")
    if not isinstance(d.get("proposal_fingerprint"), str) or not HEX64.match(d["proposal_fingerprint"]):
        errs.append("proposal_fingerprint must be 64 lowercase hex characters")
    try:
        parse_utc(d.get("decided_utc"))
    except ValueError as e:
        errs.append(f"decided_utc: {e}")
    if not isinstance(d.get("covers"), list) or not all(isinstance(k, str) for k in d.get("covers") or []):
        errs.append("covers must be a list of keys")
    if d.get("outcome") == "escalate" and not all(isinstance(d.get(f), str) and d[f].strip() for f in ("escalate_to", "question")):
        errs.append("an escalation needs escalate_to and question")
    if d.get("outcome") == "revoke" and not (isinstance(d.get("revokes"), str) and d["revokes"].strip()):
        errs.append("a revocation needs revokes")
    return errs


def gate(proposal, decision, now, *, check_report=None, registry, allow_list, root=ROOT, revocations=(), production=True,
         prior_decisions=(), provenance_check=True):
    """Evaluate one decision against the proposal as it is now. Pure apart from reading capture bytes (G3)."""
    failed = []

    def fail(code, detail):
        failed.append({"condition": code, "detail": detail})

    out = {"proposal_fingerprint_now": fingerprint(proposal), "now": now, "production": bool(production)}
    if is_paused(root):
        fail("G0", "PAUSED exists in the JS5 folder: the agent is paused")
    if decision is None:
        out.update(status="PAUSED" if failed else "NO_DECISION", failed=failed, effect="none: no decision, so nothing is approved")
        return out
    probs = _schema_problems(decision)
    if probs:
        fail("G1", "; ".join(probs))
    reviewer = decision.get("reviewer") if isinstance(decision, dict) else None
    entry = (registry.get("reviewers") or {}).get(reviewer) if isinstance(reviewer, str) else None
    if reviewer in registry.get("never_reviewers", []):
        fail("G2", f"{reviewer!r} may never decide (APPROVAL.md §6)")
    elif entry is None:
        fail("G2", f"reviewer {reviewer!r} is not in the registry")
    else:
        if isinstance(decision, dict) and decision.get("outcome") not in entry.get("may", []):
            fail("G2", f"{reviewer!r} may not {decision.get('outcome')!r}")
        kind = decision.get("reviewer_kind") if isinstance(decision, dict) else None
        if production and kind != "human":
            fail("G2", f"reviewer_kind {kind!r}: the production gate accepts only human decisions")
        if kind != entry.get("kind"):
            fail("G2", f"reviewer_kind {kind!r} does not match the registry ({entry.get('kind')!r})")
    for b in proposal.get("scope", {}).get("boards", []):
        if (b.get("provider"), b.get("board")) not in allow_list:
            fail("G3", f"board {b.get('provider')}:{b.get('board')} is not on the allow-list config/boards.json")
            continue
        try:
            meta, _ = read_capture(root, b["file"], provenance_check=provenance_check)
            if meta["body_sha256"] != b.get("body_sha256"):
                fail("G3", f"{b['file']}: the proposal records a different body sha256")
        except ScopeError as e:
            fail("G3", str(e))
    for pj in proposal.get("scope", {}).get("per_job", []):          # T8 (PM-2 technical review)
        try:
            meta, _ = read_capture(root, pj["file"], provenance_check=provenance_check)
            if meta["body_sha256"] != pj.get("body_sha256"):
                fail("G3", f"{pj['file']}: the proposal records a different body sha256")
        except ScopeError as e:
            fail("G3", str(e))
    fp_now = out["proposal_fingerprint_now"]
    if isinstance(decision, dict) and decision.get("proposal_fingerprint") != fp_now:
        fail("G4", f"the decision was made for {str(decision.get('proposal_fingerprint'))[:16]}…, the proposal is now {fp_now[:16]}…")
    try:
        t_now = parse_utc(now)
        t_exp = parse_utc(proposal["expires_utc"])
        t_dec = parse_utc(decision.get("decided_utc"))
        if t_now >= t_exp:
            fail("G5", f"now {now} is at or after expires_utc {proposal['expires_utc']}")
        if t_dec >= t_exp:
            fail("G5", f"decided_utc {decision.get('decided_utc')} is at or after expires_utc")
        if t_dec > t_now:
            fail("G1", f"decided_utc {decision.get('decided_utc')} is in the future relative to now {now}")
    except (ValueError, KeyError, AttributeError) as e:
        if not any(f["condition"] == "G1" for f in failed):
            fail("G1", f"time: {e}")
    for r in revocations:
        if r.get("revokes") == (decision.get("decision_id") if isinstance(decision, dict) else None) and \
                r.get("outcome") == "revoke" and (registry.get("reviewers") or {}).get(r.get("reviewer")):
            fail("G6", f"revoked by {r.get('decision_id')} ({r.get('reviewer')}, {r.get('decided_utc')})")
    outcome = decision.get("outcome") if isinstance(decision, dict) else None
    # RF2 (review 2026-12-10): APPROVAL.md section 10 says a refused fingerprint can never be approved later.
    if outcome == "approve":
        for r in prior_decisions:
            if r.get("outcome") == "refuse" and r.get("proposal_fingerprint") == out["proposal_fingerprint_now"] and \
                    (registry.get("reviewers") or {}).get(r.get("reviewer")) and r.get("decision_id") != decision.get("decision_id"):
                fail("G6", f"this fingerprint was refused by {r.get('decision_id')} ({r.get('reviewer')}, {r.get('decided_utc')})")
    if outcome == "approve":
        if check_report is None:
            fail("G7", "no independent check report for this fingerprint (run python3 -m js5 check)")
        elif check_report.get("proposal_fingerprint") != fp_now:
            fail("G7", "the check report is for a different fingerprint")
        elif check_report.get("status") not in ("PASS", "PASS_WITH_FLAGS"):
            fail("G7", f"the independent check status is {check_report.get('status')}")
        if decision.get("covers") != proposal.get("decision_covers"):
            fail("G8", f"covers {decision.get('covers')} != decision_covers {proposal.get('decision_covers')}")
    order = ["G0", "G1", "G2", "G3", "G4", "G5", "G6", "G7", "G8"]
    names = {"G0": "PAUSED", "G1": "INVALID_DECISION", "G2": "UNAUTHORIZED", "G3": "SCOPE_INVALID", "G4": "STALE",
             "G5": "EXPIRED", "G6": "REVOKED", "G7": "CHECK_FAILED", "G8": "COVERAGE_MISMATCH"}
    codes = [f["condition"] for f in failed]
    first = next((c for c in order if c in codes), None)
    if first == "G7" and check_report is None:
        status = "CHECK_MISSING"
    elif first == "G6" and not any(f["condition"] == "G6" and f["detail"].startswith("revoked") for f in failed):
        status = "REFUSED_EARLIER"
    else:
        status = names[first] if first else STATUS_FOR[outcome]
    out.update(status=status, failed=failed, outcome=outcome, reviewer=reviewer,
               reviewer_kind=decision.get("reviewer_kind") if isinstance(decision, dict) else None,
               effect=("creates out/approved/<fingerprint>.json when applied" if status == "APPROVED"
                       else "none: recorded only, nothing is approved"))
    return out


def stale_diff(old_proposal, new_proposal):
    """What changed since the decision's proposal (shown with a STALE result)."""
    return diff_paths(old_proposal, new_proposal)


def apply(proposal, decision, result, root=ROOT):
    """The only effect in JS5: create out/approved/<fp>.json. Refuses unless the gate said APPROVED."""
    if result.get("status") != "APPROVED":
        raise PermissionError(f"refused: gate status {result.get('status')}, not APPROVED")
    # RF1 (review 2026-12-10): only a production-gate approval by a human reviewer may create the file.
    if result.get("production") is not True or result.get("reviewer_kind") != "human":
        raise PermissionError("refused: only a production-gate approval by a human reviewer may be applied")
    fp = result["proposal_fingerprint_now"]
    target = Path(root) / "out" / "approved" / f"{fp}.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        return {"applied": False, "path": str(target.relative_to(root)), "note": "already applied (create-only, no change)"}
    with open(target, "x", encoding="utf-8") as f:
        f.write(dump({"proposal": proposal, "decision": decision, "gate": result}))
    return {"applied": True, "path": str(target.relative_to(root))}


def load_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))
