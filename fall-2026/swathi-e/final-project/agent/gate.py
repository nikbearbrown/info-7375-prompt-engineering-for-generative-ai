# Adapted by Claude Code (Opus 5.5) on 2026-12-16 from JS5 agent/gate.py (branch js5-gate-register-run-swathi-e,
# commit 651b1c2a; see PROVENANCE.md) to packet/GATES.md (commit 465736c7) and tests/test_gates.py (commit ed737834).
# Changed by Claude Code (Opus 5.5) on 2026-12-18 (independent audit finding 2, PLAN.md 8.7, tests/
# test_conflict_release.py, commit 275c5668): authorized_for_use enforces end-of-run conflict blocks.
"""Final project human gate: proposal fingerprint, owner decisions (APPROVE, REFUSE, DEFER) and persistent receipts.

Reused from JS5: canonical JSON + SHA-256 fingerprint, owner-only and fingerprint-match checks, actual-clock UTC
timestamps, append-only JSON writing, and the review text. Removed (GATES.md 8.7): 24-hour expiry, 48-hour data age,
REVOKE, ESCALATE, simulated clock, and the JS5-specific decide() checks, review budget and pause.

Run directory layout (ACTION-SURFACE.md section 2):
    <run_dir>/receipts/<receipt_id>.json   one receipt per decision, created exclusively (never overwritten)
    <run_dir>/state/receipt-index.json     which receipts should exist and their expected hashes (8.2)
    <run_dir>/logs/gate-errors.jsonl       rejected decisions and receipt write failures (8.3)
The run ID is the run directory's name.
"""

import datetime
import hashlib
import json
import os
import pathlib
import re
import uuid

APPROVE = "APPROVE"
REFUSE = "REFUSE"
DEFER = "DEFER"
DECISIONS = (APPROVE, REFUSE, DEFER)
OWNER_ROLE = "owner"  # a role, never a personal name (section 4)
DECISION_SOURCES = ("human", "test")  # 8.6
PENDING, APPROVED, REFUSED = "pending", "approved", "refused"
RESULTING_STATUS = {APPROVE: APPROVED, REFUSE: REFUSED, DEFER: PENDING}
INDEX_SCHEMA = "final-project-receipt-index/1"
RECEIPT_ID = re.compile(r"^[0-9a-f]{32}$")
UTC = datetime.timezone.utc


class GateRejected(Exception):
    """A decision was rejected, or its receipt could not be saved; nothing was authorized."""


# ---- fingerprint and integrity -------------------------------------------------------------------

def canonical_json(data):
    """Canonical UTF-8 JSON bytes: sorted keys, no extra whitespace, non-ASCII kept."""
    return json.dumps(data, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def fingerprint(proposal):
    """SHA-256 hex digest of canonical_json(proposal) (section 2)."""
    return hashlib.sha256(canonical_json(proposal)).hexdigest()


def integrity_of(receipt):
    """SHA-256 of the receipt's fields other than integrity_sha256 (8.2)."""
    return hashlib.sha256(canonical_json({k: v for k, v in receipt.items() if k != "integrity_sha256"})).hexdigest()


def _now():
    """The actual system clock, as an aware UTC timestamp (section 5)."""
    return datetime.datetime.now(UTC).isoformat()


# ---- review text -----------------------------------------------------------------------------------

def render_review(proposal):
    """Text shown to the owner before a decision (section 2), ending with the full fingerprint to type."""
    lines = [f"Run: {proposal.get('run_id')}    Proposal: {proposal.get('proposal_id')}",
             f"Employer: {proposal.get('employer')}",
             f"Posting title: {proposal.get('posting_title')}",
             f"Proposed classification: {proposal.get('classification')}",
             f"Explanation: {proposal.get('explanation')}",
             f"Candidate legal employers: {', '.join(proposal.get('candidate_entities') or [])}",
             f"Filing counts: {json.dumps(proposal.get('filing_counts'), sort_keys=True)}",
             f"Cited case numbers: {', '.join(proposal.get('case_numbers') or [])}"]
    for f in proposal.get("filings") or []:
        lines.append(f"  {f.get('case_number')} | {f.get('status')} | {f.get('job_title')} | "
                     f"SOC {f.get('soc_code')} {f.get('soc_title')}")
    validation = proposal.get("validation") or {}
    lines += [f"Independent validation: {'passed' if validation.get('passed') is True else 'FAILED'}; "
              f"{'; '.join(validation.get('results') or [])}",
              f"Uncertainty: {proposal.get('uncertainty')}",
              f"Referral reasons: {'; '.join(proposal.get('referral_reasons') or [])}",
              f"Source dataset SHA-256: {proposal.get('dataset_sha256')}",
              f"Intended action: {proposal.get('intended_action')}",
              "Approval does not establish current sponsorship, visa eligibility or permission to apply.",
              f"Proposal fingerprint (SHA-256): {fingerprint(proposal)}",
              "Type this full fingerprint to confirm APPROVE, REFUSE or DEFER."]
    return "\n".join(lines)


# ---- receipt store ---------------------------------------------------------------------------------

class ReceiptStore:
    """Persistent receipts for one run; there is deliberately no way to delete or overwrite a receipt."""

    def __init__(self, run_dir):
        self.run_dir = pathlib.Path(run_dir)
        self.run_id = self.run_dir.name
        self.receipts_dir = self.run_dir / "receipts"
        self.index_path = self.run_dir / "state" / "receipt-index.json"
        self.error_log = self.run_dir / "logs" / "gate-errors.jsonl"
        for folder in (self.receipts_dir, self.index_path.parent, self.error_log.parent):
            folder.mkdir(parents=True, exist_ok=True)

    def _index(self):
        """The index entries; raises ValueError if the index file is unreadable."""
        if not self.index_path.exists():
            return []
        data = json.loads(self.index_path.read_text(encoding="utf-8"))
        if not isinstance(data, dict) or data.get("schema") != INDEX_SCHEMA or not isinstance(data.get("receipts"), list):
            raise ValueError("receipt index has an unexpected shape")
        return data["receipts"]

    def _check_location(self, folder):
        """OSError unless the run directory and folder are real folders (a link could redirect writes)."""
        for path in (self.run_dir, folder):
            if path.is_symlink() or not path.is_dir():
                raise OSError(f"unsafe receipt location (symbolic link or not a folder): {path}")

    def _path(self, receipt_id):
        if not isinstance(receipt_id, str) or not RECEIPT_ID.match(receipt_id):
            raise GateRejected(f"invalid receipt_id: {receipt_id!r}")
        return self.receipts_dir / f"{receipt_id}.json"

    def save(self, receipt):
        """Write a new receipt file (exclusive create), then add it to the index. OSError propagates."""
        path = self._path(receipt.get("receipt_id"))
        self._check_location(self.receipts_dir)
        self._check_location(self.index_path.parent)
        if path.is_symlink() or self.index_path.is_symlink():
            raise OSError("unsafe receipt location: a receipt or the receipt index is a symbolic link")
        entries = self._index()
        if path.exists() or any(e.get("receipt_id") == receipt["receipt_id"] for e in entries):
            raise GateRejected(f"receipt {receipt['receipt_id']} already exists; receipts are never overwritten")
        with open(path, "x", encoding="utf-8") as f:
            f.write(json.dumps(receipt, sort_keys=True, ensure_ascii=False, indent=2) + "\n")
        entries = entries + [{"receipt_id": receipt["receipt_id"], "proposal_id": receipt.get("proposal_id"),
                              "integrity_sha256": receipt.get("integrity_sha256")}]
        partial = self.index_path.with_suffix(".json.partial")
        partial.write_text(json.dumps({"schema": INDEX_SCHEMA, "receipts": entries}, indent=2) + "\n",
                           encoding="utf-8")
        os.replace(partial, self.index_path)

    def receipts(self, proposal_id=None):
        """Readable receipts in index order (oldest first); missing or unreadable ones are left to check_integrity."""
        try:
            entries = self._index()
        except ValueError:
            return []
        found = []
        for e in entries:
            if proposal_id is not None and e.get("proposal_id") != proposal_id:
                continue
            try:
                found.append(json.loads(self._path(e.get("receipt_id")).read_text(encoding="utf-8")))
            except (OSError, ValueError, GateRejected):
                continue
        return found

    def log_error(self, entry):
        """Best effort: append one JSON line to the run's gate error log; False if that also fails (8.3)."""
        try:
            self._check_location(self.error_log.parent)
            if self.error_log.is_symlink():
                raise OSError("the gate error log is a symbolic link")
            with open(self.error_log, "a", encoding="utf-8") as f:
                f.write(json.dumps(dict(entry, timestamp=_now()), sort_keys=True, ensure_ascii=False) + "\n")
            return True
        except OSError:
            return False


# ---- decisions -------------------------------------------------------------------------------------

def record_decision(store, proposal, decision, role, entered_fingerprint, reason, decision_source):
    """Record the owner's APPROVE, REFUSE or DEFER for the exact proposal reviewed; return the saved receipt.

    Raises GateRejected, with nothing authorized, when the decision is unknown, the role is not the owner, the
    decision_source is not "human" or "test", the reason is empty, the proposal belongs to another run, the
    entered fingerprint is not the proposal's full fingerprint, an APPROVE targets a proposal whose independent
    validation failed, or the receipt cannot be saved.
    """
    proposal_id = proposal.get("proposal_id") if isinstance(proposal, dict) else None

    def reject(message):
        store.log_error({"event": "decision rejected", "run_id": store.run_id, "proposal_id": proposal_id,
                         "decision": decision if isinstance(decision, str) else repr(decision), "reason": message})
        raise GateRejected(message)

    if decision not in DECISIONS:
        reject(f"unknown decision {decision!r}")
    if role != OWNER_ROLE:
        reject("not_owner: only the owner can make a gate decision")
    if decision_source not in DECISION_SOURCES:
        reject(f"decision_source must be 'human' or 'test', not {decision_source!r}")
    if not (isinstance(reason, str) and reason.strip()):
        reject("missing reason: the owner must give a reason")
    if not isinstance(proposal, dict) or not proposal_id or proposal.get("run_id") != store.run_id:
        reject("run_mismatch: the proposal does not belong to this run")
    if entered_fingerprint != fingerprint(proposal):
        reject("fingerprint_mismatch: the entered fingerprint is not this proposal's fingerprint")
    if decision == APPROVE and (proposal.get("validation") or {}).get("passed") is not True:
        reject("validation_failed: a failed independent check cannot be approved")

    receipt = {"receipt_id": uuid.uuid4().hex, "run_id": proposal["run_id"], "proposal_id": proposal_id,
               "fingerprint": entered_fingerprint, "decision": decision, "reason": reason,
               "approver_role": OWNER_ROLE, "timestamp": _now(),
               "previous_status": review_status(store, proposal),
               "resulting_status": RESULTING_STATUS[decision], "decision_source": decision_source}
    receipt["integrity_sha256"] = integrity_of(receipt)
    try:
        store.save(receipt)
    except OSError as error:
        logged = store.log_error({"event": "receipt write failed", "run_id": store.run_id,
                                  "proposal_id": proposal_id, "decision": decision, "error": str(error)})
        note = "" if logged else "; the error log could not be written either"
        raise GateRejected(f"receipt write failed for {proposal_id}: {error}{note}") from error
    return receipt


def _intact_receipts(store, proposal):
    """Intact receipts for this run, proposal ID and fingerprint, oldest first."""
    fp = fingerprint(proposal)
    return [r for r in store.receipts(proposal.get("proposal_id"))
            if r.get("run_id") == proposal.get("run_id") and r.get("fingerprint") == fp
            and r.get("integrity_sha256") == integrity_of(r) and r.get("resulting_status") in RESULTING_STATUS.values()]


def review_status(store, proposal, sources=DECISION_SOURCES):
    """The status from the latest intact receipt (from the given decision sources) for this run, proposal ID and
    fingerprint; else "pending"."""
    status = PENDING
    for r in _intact_receipts(store, proposal):
        if r.get("decision_source") in sources:
            status = r["resulting_status"]
    return status


def check_integrity(store):
    """Compare receipt files with the index: missing, unreadable, edited or unindexed receipts are problems (8.2)."""
    problems = []
    try:
        entries = store._index()
    except (OSError, ValueError) as error:
        return {"ok": False, "problems": [f"receipt index unreadable: {error}"]}
    indexed = set()
    for e in entries:
        receipt_id = e.get("receipt_id")
        indexed.add(f"{receipt_id}.json")
        try:
            path = store._path(receipt_id)
        except GateRejected as error:
            problems.append(str(error))
            continue
        if not path.exists():
            problems.append(f"missing receipt {receipt_id}")
            continue
        try:
            receipt = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            problems.append(f"unreadable receipt {receipt_id}")
            continue
        if not isinstance(receipt, dict) or receipt.get("receipt_id") != receipt_id:
            problems.append(f"receipt {receipt_id} does not match its index entry")
        elif not (integrity_of(receipt) == receipt.get("integrity_sha256") == e.get("integrity_sha256")):
            problems.append(f"edited receipt {receipt_id}: integrity hash does not match")
    for path in sorted(store.receipts_dir.glob("*.json")):
        if path.name not in indexed:
            problems.append(f"unindexed receipt file {path.name}")
    return {"ok": not problems, "problems": problems}


def _conflict_reasons(store, proposal):
    """PLAN.md 8.7: reasons that block release because of the run's end-of-run duplicate conflicts.

    A managed run (state/run-state.json, written by agent/loop.py) releases nothing until it has stopped and
    written logs/conflicts.json; an input listed in a conflict is never released. A standalone receipt store
    has no run state and no conflict check, so nothing is added (see evaluation/POST-FREEZE-CHANGES.md).
    """
    run_state = store.run_dir / "state" / "run-state.json"
    conflicts_log = store.run_dir / "logs" / "conflicts.json"
    if not run_state.exists():
        return []
    try:
        status = json.loads(run_state.read_text(encoding="utf-8")).get("status")
    except (OSError, ValueError, AttributeError):
        return ["conflict_check_pending: the run state cannot be read"]
    if status != "stopped" or not conflicts_log.exists():
        return ["conflict_check_pending: the run has not completed its end-of-run conflict check"]
    try:
        conflicts = json.loads(conflicts_log.read_text(encoding="utf-8"))
        cases = [c["case_number"] for c in conflicts if proposal.get("input_id") in c["input_ids"]]
    except (OSError, ValueError, TypeError, KeyError, AttributeError):
        return ["conflict_log_unreadable: logs/conflicts.json cannot be read"]
    return [f"duplicate_conflict: case {case} is cited by more than one input in this run" for case in cases]


def authorized_for_use(store, proposal, real_run=False):
    """True only with intact receipts, a passed independent check and an APPROVE for this exact proposal.

    In a real run (packet/PLAN.md section 8, Implementation and testing) only "human" receipts count: a "test"
    receipt can never authorize real-run use.
    """
    reasons = list(check_integrity(store)["problems"])
    if (proposal.get("validation") or {}).get("passed") is not True:
        reasons.append("validation_failed: a failed independent check cannot be released")
    reasons += _conflict_reasons(store, proposal)
    if real_run:
        ignored = [r for r in _intact_receipts(store, proposal) if r.get("decision_source") != "human"]
        if ignored:
            reasons.append(f"test_receipt_ignored: {len(ignored)} test receipt(s) cannot authorize a real run")
    status = review_status(store, proposal, ("human",) if real_run else DECISION_SOURCES)
    if status != APPROVED:
        reasons.append(f"not approved: review status is {status}")
    return {"authorized": not reasons, "reasons": reasons}
