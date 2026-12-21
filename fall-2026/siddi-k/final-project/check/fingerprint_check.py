"""Independent fingerprint and signature check (JS5 CONTROLLED-FAILURE.md; final project D4 and D6).

It imports nothing from js4/ or js5/ and trusts nothing the agent wrote about itself. It recomputes the SHA-256 of the
proposal's shortlisted evidence from its own copy of the field list, checks each approval's OpenSSH signature itself
with ssh-keygen against the allowed signers file, and only then compares the approval FOR THIS PROPOSAL with the
evidence, naming every posting and field that differs from the approved snapshot.

D6 (Siddi's premortem): "I predict the agent might incorrectly reuse an old approval when a deferred posting becomes
live again with changed requirements. I would catch this by independently comparing the current fingerprint, run ID,
and evidence against the original approval." So when no approval names this proposal, the check also looks for
approvals from EARLIER runs whose approved snapshot shortlisted any posting now shortlisted, and names the run, the
posting and every field that changed since (for example content_sha256: the posting's text).

Which approval is "for this proposal" (Siddi's decision after the JS5 08:54 false alarm): one for the same run whose
approved proposal was created at the same time as this one, and of the same kind (a seeded approval never authorizes a
real proposal, nor a real approval a seeded one).

    python check/fingerprint_check.py runs/<run_id>/js5/proposal.json
        [--approvals evidence/approvals/approvals.jsonl] [--snapshots evidence/approvals]
        [--allowed-signers config/allowed_signers]
Exit 0 = a validly signed approval for this proposal covers exactly this evidence; 1 = it does not (caught).
The 24-hour expiry is enforced by the gate at release; this check reports what was approved, not how long ago.
"""
import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
# Independent copies of the agent's lists (js5/gate.py FINGERPRINT_FIELDS, js5/signing.py SIGNED_FIELDS, NAMESPACE).
# If the agent's copies drift, this check stops agreeing with the gate: tests/test_fingerprint_check.py catches that.
# Review finding 2 (Siddi, D22): the URL and the other decision-relevant displayed fields are signed too.
FIELDS = ("key", "title", "location", "rules_verdict", "claude_verdict", "liveness", "liveness_checked_at",
          "content_sha256", "url", "rules_score", "claude_source", "escalation_text", "liveness_reason", "role",
          "gate_status", "gate_reason", "reconsidered")
# The fields signed before 2026-12-20, this check's own copy (review finding 8, D23): an approval made with them is
# named as such, and a field an approved snapshot lacks is "not recorded", never a change.
LEGACY_FIELDS = FIELDS[:8]
SIGNED_FIELDS = ("decision", "run_id", "fingerprint", "proposal_created_at", "seeded", "signed_at", "expires_at",
                 "approver", "note")
NAMESPACE = "info7375-js5-approval"


def recompute(p: dict, fields=FIELDS) -> str:
    shortlisted = [x for x in p["items"] if x["key"] in p["shortlist"]]
    body = {"run_id": p["run_id"], "date": p["date"], "boards": sorted(p["boards"]),
            "postings": sorted(({f: x.get(f) for f in fields} for x in shortlisted), key=lambda x: x["key"])}
    return hashlib.sha256(json.dumps(body, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()


def kind_of_proposal(p: dict) -> str:
    return "seeded" if "_seeded_change" in p else "real"


def facts_of_approval(r: dict, snap: dict | None) -> tuple[str | None, str | None]:
    """(created_at of the proposal it approved, its kind), from the record first, else from the approved snapshot."""
    created = r.get("proposal_created_at") or (snap or {}).get("created_at")
    if "seeded" in r and r["seeded"] is not None:
        kind = "seeded" if r["seeded"] else "real"
    else:
        kind = kind_of_proposal(snap) if snap is not None else None
    return created, kind


def payload(r: dict) -> bytes:
    return json.dumps({k: r.get(k) for k in SIGNED_FIELDS}, sort_keys=True, ensure_ascii=False,
                      separators=(",", ":")).encode("utf-8")


def signature_checker(allowed_signers):
    """A function record -> (ok, why) that verifies the record's own signed fields with ssh-keygen -Y verify."""
    keygen = shutil.which("ssh-keygen")

    def ok(r: dict) -> tuple[bool, str]:
        if not r.get("signature"):
            return False, "no signature (an unsigned or typed-name record never counts)"
        if not keygen:
            return False, "ssh-keygen not found: the signature cannot be checked"
        if not allowed_signers or not Path(allowed_signers).is_file():
            return False, f"allowed signers file {allowed_signers} not found"
        who = str(r.get("approver") or "")
        if not who or any(c.isspace() for c in who):
            return False, f"approver {who!r} cannot be a signing principal"
        with tempfile.TemporaryDirectory() as d:
            sig = Path(d) / "approval.sig"
            sig.write_text(r["signature"], encoding="utf-8")
            res = subprocess.run([keygen, "-Y", "verify", "-f", str(allowed_signers), "-I", who, "-n", NAMESPACE,
                                  "-s", str(sig)], input=payload(r), capture_output=True)
        if res.returncode == 0:
            return True, f"good signature by {who}"
        return False, "signature does not verify for this record's contents"
    return ok


def _when(r: dict) -> str:
    return r.get("signed_at") or r.get("at") or ""


def _time(s: str):
    """A record's time as a timezone-aware datetime, or None if it has none or no timezone."""
    from datetime import datetime
    try:
        t = datetime.fromisoformat(s)
    except (TypeError, ValueError):
        return None
    return t if t.tzinfo is not None else None


def revocations(prop: dict, actual: str, records: list[dict], signature_ok) -> tuple[str | None, object, str | None]:
    """Review finding 6 (Siddi, D22), this check's own rule: (why a SIGNED revoke ended this proposal or None, the
    time of the latest UNSIGNED hold or None, why it holds or None). A revoke names this proposal by the recomputed
    fingerprint or by its creation time. A signed revoke is permanent; a hold blocks until a validly signed approval
    made after it. A hold whose time cannot be read holds with no end."""
    mine = [r for r in records if r.get("run_id") == prop["run_id"] and r.get("decision") == "revoke"
            and (r.get("fingerprint") == actual or r.get("proposal_created_at") == prop.get("created_at"))]
    signed = [r for r in mine if signature_ok(r)[0]]
    if signed:
        first = min(signed, key=_when)
        return (f"permanently revoked: a signed revoke by {first.get('approver')} at {_when(first)} ended this "
                "proposal; no approval of it counts again"), None, None
    holds = [r for r in mine if r not in signed]
    if not holds:
        return None, None, None
    times = [_time(_when(r)) for r in holds]
    latest = None if any(x is None for x in times) else max(times)
    when = latest.isoformat() if latest else "a time that cannot be read"
    return None, latest, (f"held: an unsigned revoke at {when} holds this proposal; only a validly signed approval "
                          "made after it releases it")


def _changes(old_prop: dict, new_prop: dict, keys) -> list[str]:
    old = {x["key"]: x for x in old_prop["items"]}
    new = {x["key"]: x for x in new_prop["items"]}
    out = []
    for k in sorted(keys):
        if k in old and k in new:
            for f in FIELDS[1:]:
                if f not in old[k]:
                    out.append(f"  not recorded: {k} {f} (the approved snapshot predates this field; not a change)")
                elif old[k].get(f) != new[k].get(f):
                    out.append(f"  changed: {k} {f}: {old[k].get(f)!r} -> {new[k].get(f)!r}")
    return out


def earlier_approvals(prop: dict, records: list[dict], snapshot_of, signature_ok) -> list[str]:
    """Approvals from OTHER runs that covered a posting this proposal shortlists (D6: the reuse to catch)."""
    out = []
    for r in sorted(records, key=_when):
        if r.get("decision") != "approve" or r.get("run_id") == prop["run_id"]:
            continue
        snap = snapshot_of(r.get("fingerprint"))
        if not snap:
            continue
        overlap = set(snap["shortlist"]) & set(prop["shortlist"])
        if overlap:
            sig = "valid signature" if signature_ok(r)[0] else "signature not valid"
            for k in sorted(overlap):
                out.append(f"{k} was approved in run {r['run_id']} at {_when(r)} (fingerprint {r['fingerprint'][:16]}, "
                           f"{sig}); that approval never carries over to run {prop['run_id']}")
            out += _changes(snap, prop, overlap)
    return out


def verify(prop: dict, records: list[dict], snapshot_of, signature_ok) -> tuple[bool, list[str]]:
    """snapshot_of(fingerprint) -> the approved proposal, or None; signature_ok(record) -> (ok, why)."""
    actual, mine = recompute(prop), kind_of_proposal(prop)
    out = [f"proposal:                 run {prop['run_id']}, created {prop.get('created_at')}, {mine}",
           f"fingerprint stored in it: {prop['fingerprint']}",
           f"fingerprint recomputed:   {actual}"]
    for_this = []
    for r in records:
        if r.get("run_id") == prop["run_id"] and r.get("decision") == "approve":
            snap = snapshot_of(r.get("fingerprint"))
            created, kind = facts_of_approval(r, snap)
            if created == prop.get("created_at"):
                for_this.append((r, kind, snap))
    history = earlier_approvals(prop, records, snapshot_of, signature_ok)
    revoked, hold_at, hold_why = revocations(prop, actual, records, signature_ok)
    if revoked:
        out.append(f"CAUGHT: {revoked}")
        return False, out
    if not for_this:
        out.append(f"NO APPROVAL names this proposal (run {prop['run_id']}, created {prop.get('created_at')}): "
                   "nothing authorizes it")
        if history:
            out.append("CAUGHT: reuse risk: an earlier run's approval covers postings in this proposal")
            out += ["  " + h if not h.startswith("  ") else h for h in history]
        return False, out
    same_kind = [t for t in for_this if t[1] == mine]
    checked = []
    for r, kind, snap in sorted(same_kind or for_this, key=lambda t: _when(t[0]), reverse=True):
        problems = []
        if kind != mine:
            problems.append(f"only a {kind} approval names this {mine} proposal; a seeded approval cannot authorize a "
                            "real proposal, nor a real approval a seeded one")
        sig_ok, sig_why = signature_ok(r)
        if not sig_ok:
            problems.append(f"the approval at {_when(r)} has no valid signature by an allowed signer: {sig_why}")
        if actual != r.get("fingerprint") and r.get("fingerprint") == recompute(prop, LEGACY_FIELDS):
            problems.append("the approval was signed under the 8-field fingerprint used before 2026-12-20: the evidence "
                            "it covered is unchanged, but it did not cover the URL or the other displayed fields, so "
                            "it cannot authorize this proposal; a fresh approval is needed")
        elif actual != r.get("fingerprint"):
            problems.append("the approved fingerprint does not match the evidence in this file; the approval cannot "
                            "authorize it")
        if hold_why:
            signed_at = _time(_when(r))
            if hold_at is None or signed_at is None or signed_at <= hold_at:
                problems.append(hold_why)
        checked.append((r, kind, snap, problems))
        if not problems:
            out.append(f"approved fingerprint:     {r['fingerprint']}  ({r['approver']}, {_when(r)}, {kind} approval, "
                       f"{sig_why})")
            out.append("CHECK PASSED: a validly signed approval for this proposal covers exactly this shortlist and "
                       "evidence")
            out += [f"  history: {h.strip()}" for h in history]
            return True, out
    r, kind, snap, problems = checked[0]
    out.append(f"approved fingerprint:     {r.get('fingerprint')}  ({r.get('approver')}, {_when(r)}, {kind} approval)")
    out += [f"CAUGHT: {p}" for p in problems]
    if prop["fingerprint"] != actual and prop["fingerprint"] == recompute(prop, LEGACY_FIELDS):
        out.append("  note: the file's own 'fingerprint' field is the 8-field fingerprint used before 2026-12-20; "
                   "the evidence it covered is unchanged")
    elif prop["fingerprint"] != actual:
        out.append("  note: the file's own 'fingerprint' field is stale; it does not match the file's contents")
    if actual != r.get("fingerprint") and snap:
        out += _changes(snap, prop, set(prop["shortlist"]) | set(snap["shortlist"]))
    out += [f"  history: {h.strip()}" for h in history]
    return False, out


def load_snapshots(folder) -> dict:
    """Every approved proposal saved in `folder`, indexed by the fingerprint RECOMPUTED from its contents (a file's
    name or stored field is not trusted)."""
    out = {}
    for f in sorted(Path(folder).glob("*.json")) if folder and Path(folder).is_dir() else []:
        try:
            snap = json.loads(f.read_text(encoding="utf-8"))
            out.setdefault(recompute(snap), snap)
        except (ValueError, KeyError, TypeError):
            continue                                   # not a proposal snapshot
    return out


def _shown(p) -> str:
    """A path for the screen and saved evidence: relative to the project folder when inside it, otherwise its file
    name only, so no home-folder path (with the account name) is printed."""
    real = Path(p).resolve()
    try:
        return real.relative_to(ROOT.resolve()).as_posix()
    except ValueError:
        return f".../{real.name}"


def main(argv=None) -> int:
    for s in (sys.stdout, sys.stderr):
        s.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("proposal")
    ap.add_argument("--approvals", default=str(ROOT / "evidence" / "approvals" / "approvals.jsonl"))
    ap.add_argument("--snapshots", default=str(ROOT / "evidence" / "approvals"))
    ap.add_argument("--allowed-signers", default=str(ROOT / "config" / "allowed_signers"))
    a = ap.parse_args(argv)
    path = Path(a.proposal) if Path(a.proposal).is_absolute() else ROOT / a.proposal
    prop = json.loads(path.read_text(encoding="utf-8"))
    log = Path(a.approvals)
    recs = [json.loads(x) for x in log.read_text(encoding="utf-8").splitlines() if x.strip()] if log.exists() else []
    snaps = load_snapshots(a.snapshots)
    ok, lines = verify(prop, recs, snaps.get, signature_checker(a.allowed_signers))
    print(f"proposal file:            {_shown(path)}")
    print(f"approvals:                {_shown(log)} ({len(recs)} records); snapshots: {len(snaps)}; "
          f"allowed signers: {_shown(a.allowed_signers)}")
    print("\n".join(lines))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
