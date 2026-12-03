# Interface stubs written by Claude Code (Opus 5.5) on 2026-12-03 from APPROVAL.md (commit 9bbce585)
# and REGISTER.md section 2 (commit 27277f69), before any gate code. Every function raises
# NotImplementedError so the C3b tests fail red.
"""JS5 approval gate: proposal, fingerprint, decision order, approval lifecycle, review budget, pause.

Shapes used throughout (field names are fixed; APPROVAL.md section 3.1):

run record   the JSON in evidence/run-records/ (nov28-run-record.json, or a SEEDED record built the same
             way): run_id, sources[{board, sha256, requested_at, ...}], postings[{board, posting_id (str),
             title, location, verdict, score, rules{R1..R7}, k2, k3}], k1{boards[{board, control,
             lookups[{posting_id (int), http_status, requested_at, result, phrase}]}]}.
proposal     {"run_id", "sources": [{"board", "sha256", "requested_at"}],
              "postings": [{"board", "posting_id", "title", "employer", "location", "score",
                            "rules": {"R1".."R7"}, "k2", "k3", optional "k1": {"result", "requested_at"}}]}
posting key  (board, posting ID as str); numeric and string IDs for the same posting are equal.
event        {"event": "approval" | "refusal" | "deferral" | "escalation" | "revocation",
              "outcome", "fingerprint", "approver", "timestamp", "expiry", "clock_source", "reasons"}
             (APPROVAL.md section 2.4).
"""

HISTORICAL_EVALUATION = "historical-evaluation"  # the only mode in which a simulated clock exists (3.5)
OWNER = "owner"  # the only approver (2.2); the identity value itself is an open question

REFUSE = "REFUSE"
ESCALATE = "ESCALATE"
DEFER = "DEFER"
APPROVABLE = "APPROVABLE"  # no REFUSE, ESCALATE or DEFER condition applies (3.4 "approvable")
APPROVED = "APPROVED"
PENDING_REVIEW = "PENDING REVIEW"
EXPIRED_NEVER_APPROVED = "expired, never approved"
EXPIRED_NEVER_REVIEWED = "expired, never reviewed"


def posting_key(board, posting_id):
    """Return the canonical key (board, str(posting_id)) for a posting."""
    raise NotImplementedError


def same_posting(a_id, b_id):
    """True when two posting IDs (int or str) name the same posting."""
    raise NotImplementedError


class Clock:
    """A clock with .source ("real" or "simulated") and .now() returning an aware UTC datetime."""

    def __init__(self, *args, **kwargs):
        raise NotImplementedError

    def now(self):
        raise NotImplementedError


def real_clock():
    """The actual clock (source "real"); real approval and real use always use it (3.5)."""
    raise NotImplementedError


def simulated_clock(now, *, mode=None):
    """A fixed clock (source "simulated"); raises ValueError unless mode == HISTORICAL_EVALUATION (3.5)."""
    raise NotImplementedError


def build_proposal(run_record, keys):
    """Build the canonical proposal for the given posting keys from the saved run record (1.1, 3.1)."""
    raise NotImplementedError


def canonical_json(proposal):
    """Canonical UTF-8 JSON bytes: sorted keys, fixed field names, postings sorted by board then posting ID (3.1)."""
    raise NotImplementedError


def fingerprint(proposal):
    """SHA-256 hex digest of canonical_json(proposal) (3.1)."""
    raise NotImplementedError


def authorization_phrases(description):
    """Section 5.5 phrases found in a posting description (the provider's content field).

    Returns {"offers": [...], "restrictions": [...]} listing the matched section 5.5 phrases.
    """
    raise NotImplementedError


def decide(proposal, run_record, clock, authorization_evidence=None):
    """Apply the section 4 order REFUSE -> ESCALATE -> DEFER to a proposal.

    authorization_evidence maps posting key -> authorization_phrases() result.
    Returns {"outcome": REFUSE | ESCALATE | DEFER | APPROVABLE, "reasons": [...],
             "postings": {key: {"outcome", "reasons": [...], "evidence": [...]}}}.
    Verdicts are read from the run record, never from the proposal (4).
    """
    raise NotImplementedError


def approve(proposal, run_record, clock, approver, reviewed_fingerprint, authorization_evidence=None):
    """Record an explicit approval of the exact proposal the approver reviewed (2.1, 2.2).

    Runs decide() first. Returns an "approval" event only when the proposal is APPROVABLE, the approver
    is OWNER and reviewed_fingerprint equals fingerprint(proposal); otherwise a "refusal", "deferral" or
    "escalation" event. An approval's expiry is the earlier of 24 hours after approval and 48 hours after
    the oldest relevant source requested_at (1.3).
    """
    raise NotImplementedError


def check_use(approval, proposal, clock, events=(), new_evidence=()):
    """Check at use time whether an approval still counts for this proposal (1.3, 2.3, 3.5).

    events: later events (for example revocations). new_evidence: K1-style records found after approval.
    Returns {"valid": bool, "outcome": ..., "reasons": [...]}.
    """
    raise NotImplementedError


def revoke(approval, clock, approver):
    """Return a "revocation" event for an approval (3.6)."""
    raise NotImplementedError


def proposal_status(proposal, events, clock):
    """PENDING_REVIEW, APPROVED or EXPIRED_NEVER_APPROVED for a proposal given recorded events (3.3, 3.4)."""
    raise NotImplementedError


def render_proposal(proposal, status):
    """Text shown to the owner for review: each posting's details and the status (1.1, 3.3)."""
    raise NotImplementedError


def skip_rate(verdicts):
    """Section 5.2 counts for a list of verdicts (None = not evaluated).

    Returns {"skipped", "cannot_tell", "shortlisted", "not_evaluated", "evaluated", "rate"}; a skip is
    "rejected" or "not shortlisted" and rate = skipped / evaluated.
    """
    raise NotImplementedError


def review_items(run_record, escalated=()):
    """Review-queue items for shortlisted, "I cannot tell" and escalated postings (6.1).

    Item: {"board", "posting_id", "kind": "escalated" | "shortlisted" | "I cannot tell", "score", "requested_at"}.
    """
    raise NotImplementedError


def order_queue(items):
    """Section 6.2 order: escalated; shortlisted by score high to low, then posting ID; "I cannot tell" by posting ID."""
    raise NotImplementedError


def plan_review_session(items, clock, budget=None):
    """Present at most the review budget (5, section 6.1) and defer the rest (6.3).

    Returns {"presented": [...], "deferred": [...], "expired": [...]}. Every deferred item keeps its ID,
    reason, original data timestamp and status; an item whose data is older than 48 hours is not presented
    and gets status EXPIRED_NEVER_REVIEWED.
    """
    raise NotImplementedError


def session_proposal(session, run_record):
    """The approval proposal for a session: only the reviewed (presented) shortlisted postings (6.4)."""
    raise NotImplementedError


def s0_check(project_dir):
    """S0: refuse to start when project_dir/PAUSED exists (REGISTER.md section 2).

    Returns {"started": bool, "status": ..., "postings_processed": int}; status "paused_by_owner" when paused.
    """
    raise NotImplementedError


class AuditLog:
    """Local JSON audit log of gate events inside the JS5 project (2.4)."""

    def __init__(self, path):
        raise NotImplementedError

    def append(self, event):
        raise NotImplementedError

    def events(self):
        raise NotImplementedError
