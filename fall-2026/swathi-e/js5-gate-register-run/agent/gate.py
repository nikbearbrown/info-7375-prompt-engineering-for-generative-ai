# Interface stubs written by Claude Code (Opus 5.5) on 2026-12-03 from APPROVAL.md (commit 9bbce585)
# and REGISTER.md section 2 (commit 27277f69), before any gate code (C3b).
# Implemented by Claude Code (Opus 5.5) on 2026-12-03 (C4) against the C3b tests and tests/test_decisions.py,
# using the decisions in README.md "Implementation choices (2026-12-03)".
"""JS5 approval gate: proposal, fingerprint, decision order, approval lifecycle, review budget, pause.

Shapes used throughout (field names are fixed; APPROVAL.md section 3.1):

run record   the JSON in evidence/run-records/ (nov28-run-record.json, or a SEEDED record built the same
             way): run_id, sources[{board, sha256, requested_at, ...}], postings[{board, posting_id (str),
             title, location, verdict, score, rules{R1..R7}, k2, k3, authorization_phrases}],
             k1{boards[{board, control, lookups[{posting_id (int), http_status, requested_at, result, phrase}]}]}.
proposal     {"run_id", "sources": [{"board", "sha256", "requested_at"}],
              "postings": [{"board", "posting_id", "title", "employer", "location", "score",
                            "rules": {"R1".."R7"}, "k2", "k3", optional "k1": {"result", "requested_at"}}]}
posting key  (board, posting ID as str); numeric and string IDs for the same posting are equal.
event        {"event": "approval" | "refusal" | "deferral" | "escalation" | "revocation",
              "outcome", "fingerprint", "approver", "timestamp", "expiry", "clock_source", "reasons"}
             (APPROVAL.md section 2.4); an "escalation_response" event adds reviewer_role, date, summary and
             decision (decision 11).
"""

import datetime
import hashlib
import html
import json
import pathlib
import re

from agent.js3 import descriptions

PROJECT_DIR = pathlib.Path(__file__).resolve().parent.parent  # the JS5 folder root (decision 12)

HISTORICAL_EVALUATION = "historical-evaluation"  # the only mode in which a simulated clock exists (3.5)
OWNER = "Swathi (project owner)"  # the only approver (2.2; decision 1)

REFUSE = "REFUSE"
ESCALATE = "ESCALATE"
DEFER = "DEFER"
APPROVABLE = "APPROVABLE"  # no REFUSE, ESCALATE or DEFER condition applies (3.4 "approvable")
APPROVED = "APPROVED"
EXPIRED = "EXPIRED"  # approval used at or after 24 hours (decisions 3, 4)
REVOKED = "REVOKED"  # approval used after its revocation (decision 4)
PENDING_REVIEW = "PENDING REVIEW"
EXPIRED_NEVER_APPROVED = "expired, never approved"
EXPIRED_NEVER_REVIEWED = "expired, never reviewed"
AWAITING_REVIEW = "awaiting qualified review"  # escalated, no response recorded (4; decision 11)
RESPONSE_RECORDED = "response recorded"  # the owner decides whether to create a revised proposal (4)
RESPONSE_FIELDS = ("reviewer_role", "date", "summary", "decision")  # decision 11

APPROVAL_VALIDITY = datetime.timedelta(hours=24)  # 1.3
MAX_DATA_AGE = datetime.timedelta(hours=48)  # 1.3
REVIEW_BUDGET = 5  # 6.1

OFFER_PHRASES = ("We offer visa sponsorship", "Visa sponsorship is available", "Employer sponsorship is provided")
RESTRICTION_PHRASES = ("Candidates requiring employer sponsorship are not eligible",
                       "Applicants must already have unrestricted permission to work in the United States",
                       "Sponsorship is not available for this position")  # 5.5

EMPLOYERS = {"databricks": "Databricks", "stripe": "Stripe"}  # decision 7
RULES = ("R1", "R2", "R3", "R4", "R5", "R6", "R7")
POSTING_FIELDS = ("board", "posting_id", "title", "employer", "location", "score", "rules", "k2", "k3")
CHECKED_FIELDS = ("title", "location", "score")  # plus posting ID, board and R1-R7 (decision 14)
SEVERITY = {REFUSE: 3, ESCALATE: 2, DEFER: 1, APPROVABLE: 0}
EVENT_FOR = {REFUSE: "refusal", ESCALATE: "escalation", DEFER: "deferral"}

UTC = datetime.timezone.utc
_QUOTES = str.maketrans({"‘": "'", "’": "'", "“": '"', "”": '"'})


# ---- posting IDs -------------------------------------------------------------------------------

def posting_key(board, posting_id):
    """Return the canonical key (board, str(posting_id)) for a posting."""
    return (str(board), str(posting_id).strip())


def same_posting(a_id, b_id):
    """True when two posting IDs (int or str) name the same posting."""
    if a_id is None or b_id is None:
        return False
    return str(a_id).strip() == str(b_id).strip()


def _order_id(posting_id):
    """Numeric IDs sort numerically, before any non-numeric ID (decision 9)."""
    text = str(posting_id).strip()
    return (0, int(text), "") if text.isdigit() else (1, 0, text)


def _posting_sort_key(p):
    return (str(p.get("board")), _order_id(p.get("posting_id")))


# ---- clocks ------------------------------------------------------------------------------------

class Clock:
    """A clock with .source ("real" or "simulated") and .now() returning an aware UTC datetime."""

    def __init__(self, source, fixed=None):
        if source not in ("real", "simulated"):
            raise ValueError(f"unknown clock source: {source!r}")
        if source == "simulated" and fixed is None:
            raise ValueError("a simulated clock needs a fixed time")
        self.source = source
        self._fixed = fixed

    def now(self):
        if self.source == "real":
            return datetime.datetime.now(UTC)
        return self._fixed


def real_clock():
    """The actual clock (source "real"); real approval and real use always use it (3.5)."""
    return Clock("real")


def simulated_clock(now, *, mode=None):
    """A fixed clock (source "simulated"); raises ValueError unless mode == HISTORICAL_EVALUATION (3.5)."""
    if mode != HISTORICAL_EVALUATION:
        raise ValueError("a simulated clock is available only in an explicitly labelled historical evaluation")
    if not isinstance(now, datetime.datetime) or now.tzinfo is None:
        raise ValueError("a simulated clock needs an aware datetime")
    return Clock("simulated", now.astimezone(UTC))


def _parse_time(text):
    when = datetime.datetime.fromisoformat(str(text))
    if when.tzinfo is None:
        raise ValueError(f"timestamp without a time zone: {text!r}")
    return when.astimezone(UTC)


def _iso(when):
    return when.astimezone(UTC).isoformat()


def _oldest_source(sources):
    """The oldest requested_at among all sources (decision 2: both board listings), or None."""
    try:
        times = [_parse_time(s["requested_at"]) for s in sources or ()]
    except (KeyError, TypeError, ValueError):
        return None
    return min(times) if times else None


def _data_too_old(oldest, now):
    """Data exactly 48 hours old is still valid (decision 3)."""
    return oldest is None or now - oldest > MAX_DATA_AGE


# ---- proposal and fingerprint ------------------------------------------------------------------

def _record_postings(run_record):
    return {posting_key(p["board"], p["posting_id"]): p for p in run_record.get("postings", [])}


def _proposal_sources(run_record):
    return sorted(({"board": s["board"], "sha256": s["sha256"], "requested_at": s["requested_at"]}
                   for s in run_record.get("sources", [])), key=lambda s: s["board"])


def build_proposal(run_record, keys):
    """Build the canonical proposal for the given posting keys from the saved run record (1.1, 3.1)."""
    by_key = _record_postings(run_record)
    postings = []
    for board, posting_id in (posting_key(*k) for k in keys):
        p = by_key[(board, posting_id)]
        postings.append({"board": p["board"], "posting_id": str(p["posting_id"]), "title": p["title"],
                         "employer": EMPLOYERS.get(p["board"], p["board"]), "location": p["location"],
                         "score": p["score"], "rules": {r: p["rules"][r] for r in RULES},
                         "k2": p["k2"], "k3": p["k3"]})
    postings.sort(key=_posting_sort_key)
    return {"run_id": run_record["run_id"], "sources": _proposal_sources(run_record), "postings": postings}


def _run_record_mismatches(proposal, run_record):
    """Reasons where the proposal's sources (missing board, requested_at, sha256) or posting K2/K3 differ from
    the run record (review finding 1)."""
    reasons = []
    recorded = {s["board"]: s for s in _proposal_sources(run_record)}
    proposed = {s.get("board") for s in proposal.get("sources") or []}
    for board in sorted(set(recorded) - proposed):
        reasons.append(f"run_record_mismatch: sources missing board {board} from the saved run record")
    for s in proposal.get("sources") or []:
        board = s.get("board")
        for field in ("requested_at", "sha256"):
            if field in s and s[field] != recorded.get(board, {}).get(field):
                reasons.append(f"run_record_mismatch: sources.{field} for {board} differs from the saved run record")
    by_key = _record_postings(run_record)
    for p in proposal.get("postings") or []:
        key = posting_key(p.get("board"), p.get("posting_id"))
        for field in ("k2", "k3"):
            if key in by_key and field in p and p[field] != by_key[key].get(field):
                reasons.append(f"run_record_mismatch: {key[0]} {key[1]} {field} differs from the saved run record")
    return reasons


def _canonical(proposal):
    data = json.loads(json.dumps(proposal))
    for p in data.get("postings", []):
        if "posting_id" in p:
            p["posting_id"] = str(p["posting_id"])
    data["postings"] = sorted(data.get("postings", []), key=_posting_sort_key)
    data["sources"] = sorted(data.get("sources", []), key=lambda s: str(s.get("board")))
    return data


def canonical_json(proposal):
    """Canonical UTF-8 JSON bytes: sorted keys, fixed field names, postings sorted by board then posting ID (3.1)."""
    return json.dumps(_canonical(proposal), sort_keys=True, ensure_ascii=False,
                      separators=(",", ":")).encode("utf-8")


def fingerprint(proposal):
    """SHA-256 hex digest of canonical_json(proposal) (3.1)."""
    return hashlib.sha256(canonical_json(proposal)).hexdigest()


# ---- section 5.5 phrases -----------------------------------------------------------------------

def _normalise(text):
    return re.sub(r"\s+", " ", (text or "").translate(_QUOTES)).strip().lower()


def authorization_phrases(description):
    """Section 5.5 phrases found in a posting description (the provider's content field).

    Returns {"offers": [...], "restrictions": [...]} listing the matched section 5.5 phrases. Matching is
    case-insensitive on the description's plain text, whitespace collapsed, curly quotes normalised (decision 6).
    """
    text = _normalise(descriptions.html_to_text(html.unescape(description or "")))
    return {"offers": [p for p in OFFER_PHRASES if _normalise(p) in text],
            "restrictions": [p for p in RESTRICTION_PHRASES if _normalise(p) in text]}


# ---- decision ----------------------------------------------------------------------------------

def _k1_lookups(run_record, board, posting_id):
    found = []
    for b in run_record.get("k1", {}).get("boards", []):
        if b.get("board") != board:
            continue
        for lookup in b.get("lookups", []):
            if same_posting(lookup.get("posting_id"), posting_id):
                found.append(dict(lookup, kind="K1 lookup", board=board,
                                  control_result=b.get("control", {}).get("result")))
    return found


def _phrase_evidence(key, recorded, authorization_evidence):
    if authorization_evidence is not None and key in authorization_evidence:
        return authorization_evidence[key]
    if recorded is not None:
        return recorded.get("authorization_phrases")
    return None


def _decide_posting(p, key, by_key, run_record, authorization_evidence):
    reasons, evidence, outcomes = [], [], []

    def add(outcome, reason):
        outcomes.append(outcome)
        reasons.append(reason)

    missing = [f for f in POSTING_FIELDS if f not in p]
    missing += [f"rules.{r}" for r in RULES if "rules" in p and r not in (p["rules"] or {})]
    for field in missing:
        add(REFUSE, f"missing_information: {field}")

    recorded = by_key.get(key)
    lookups = _k1_lookups(run_record, key[0], key[1])
    evidence.extend(lookups)
    if recorded is None:
        add(REFUSE, "absent_from_run_record: not in the saved run records")
        for lookup in lookups:
            if lookup.get("http_status") == 404 and lookup.get("control_result") == "passed":
                add(REFUSE, "evidence_against_availability: direct lookup returned HTTP 404 after a passing "
                            "positive control")
    else:
        for field in CHECKED_FIELDS:
            if field in p and p[field] != recorded.get(field):
                add(REFUSE, f"field_mismatch: {field} differs from the saved run record")
        for rule in RULES:
            if rule in (p.get("rules") or {}) and p["rules"][rule] != recorded["rules"].get(rule):
                add(REFUSE, f"field_mismatch: {rule} differs from the saved run record")
        verdict = recorded.get("verdict")
        evidence.append({"kind": "recorded verdict", "verdict": verdict})
        if verdict in ("rejected", "not shortlisted"):
            add(REFUSE, f"recorded_verdict: {verdict}")
        elif verdict == "I cannot tell":
            add(DEFER, "recorded_verdict: I cannot tell")
        elif verdict != "shortlisted":
            add(REFUSE, f"recorded_verdict: unknown verdict {verdict!r}")

    phrases = _phrase_evidence(key, recorded, authorization_evidence)
    if phrases is None:
        add(DEFER, "no_phrase_evidence: no section 5.5 phrase evidence for this posting")
    else:
        offers, restrictions = list(phrases.get("offers", [])), list(phrases.get("restrictions", []))
        evidence.append({"kind": "section 5.5 phrases", "offers": offers, "restrictions": restrictions})
        if restrictions and not offers:
            add(REFUSE, "authorization_restriction: restriction phrase with no sponsorship offer phrase")
        elif restrictions and offers:
            add(ESCALATE, "authorization_conflict: sponsorship offer and restriction phrases; needs qualified "
                          "human review")

    outcome = max(outcomes, key=SEVERITY.get) if outcomes else APPROVABLE
    return {"outcome": outcome, "reasons": reasons, "evidence": evidence}


def decide(proposal, run_record, clock, authorization_evidence=None):
    """Apply the section 4 order REFUSE -> ESCALATE -> DEFER to a proposal.

    authorization_evidence maps posting key -> authorization_phrases() result; a posting not in it uses the
    phrase evidence saved in the run record, and a posting with neither is deferred (decision 5).
    Returns {"outcome": REFUSE | ESCALATE | DEFER | APPROVABLE, "reasons": [...],
             "postings": {key: {"outcome", "reasons": [...], "evidence": [...]}}}.
    Verdicts and checked fields are read from the run record, never trusted from the proposal (4; decision 14).
    """
    reasons, outcomes, results = [], [], {}
    by_key = _record_postings(run_record)
    if authorization_evidence is not None:
        authorization_evidence = {posting_key(*k): v for k, v in authorization_evidence.items()}

    if proposal.get("run_id") != run_record.get("run_id"):
        outcomes.append(REFUSE)
        reasons.append("run_mismatch: the proposal names a different run than the saved run record")
    mismatches = _run_record_mismatches(proposal, run_record)
    outcomes.extend(REFUSE for _ in mismatches)
    reasons.extend(mismatches)
    postings = proposal.get("postings") or []
    if not postings:
        outcomes.append(REFUSE)
        reasons.append("empty_shortlist")
    for p in postings:
        key = posting_key(p.get("board"), p.get("posting_id"))
        result = _decide_posting(p, key, by_key, run_record, authorization_evidence)
        results[key] = result
        outcomes.append(result["outcome"])
        reasons.extend(f"{key[0]} {key[1]}: {r}" for r in result["reasons"])

    oldest = _oldest_source(proposal.get("sources"))
    if oldest is None:
        outcomes.append(DEFER)
        reasons.append("no_freshness_evidence: source timestamps are missing")
    elif _data_too_old(oldest, clock.now()):
        outcomes.append(DEFER)
        reasons.append("data_too_old: the oldest source response is more than 48 hours old")

    outcome = max(outcomes, key=SEVERITY.get) if outcomes else APPROVABLE
    return {"outcome": outcome, "reasons": reasons, "postings": results}


# ---- approval lifecycle ------------------------------------------------------------------------

def _event(kind, outcome, fp, approver, clock, expiry=None, reasons=()):
    return {"event": kind, "outcome": outcome, "fingerprint": fp, "approver": approver,
            "timestamp": _iso(clock.now()), "expiry": expiry, "clock_source": clock.source,
            "reasons": list(reasons)}


def approve(proposal, run_record, clock, approver, reviewed_fingerprint, authorization_evidence=None, events=()):
    """Record an explicit approval of the exact proposal the approver reviewed (2.1, 2.2).

    Runs decide() first. Returns an "approval" event only when the proposal is APPROVABLE, the approver
    is OWNER and reviewed_fingerprint equals fingerprint(proposal); otherwise a "refusal", "deferral" or
    "escalation" event. An approval's expiry is the earlier of 24 hours after approval and 48 hours after
    the oldest relevant source requested_at (1.3). An escalated proposal stays an "escalation" event whether
    or not a response is recorded in events: recording one never approves it (4; decision 11).
    """
    fp = fingerprint(proposal)
    decision = decide(proposal, run_record, clock, authorization_evidence)
    reasons, outcome = list(decision["reasons"]), decision["outcome"]
    if approver != OWNER:
        reasons.insert(0, "not_owner: only the owner can approve")
        outcome = REFUSE
    if reviewed_fingerprint != fp:
        reasons.insert(0, "fingerprint_mismatch: the approval is for a different proposal")
        outcome = REFUSE
    if outcome == ESCALATE:
        reasons.append(f"escalation_status: {escalation_status(proposal, events)}")
    if outcome != APPROVABLE:
        return _event(EVENT_FOR[outcome], outcome, fp, approver, clock, None, reasons)
    now = clock.now()
    expiry = min(now + APPROVAL_VALIDITY, _oldest_source(proposal["sources"]) + MAX_DATA_AGE)
    return _event("approval", APPROVED, fp, approver, clock, _iso(expiry), reasons)


def _revocation_of(approval, events, now):
    for e in events or ():
        if (e.get("event") == "revocation" and e.get("fingerprint") == approval.get("fingerprint")
                and e.get("approver") == OWNER):
            try:
                if _parse_time(e["timestamp"]) <= now:
                    return e
            except (KeyError, ValueError):
                continue
    return None


def _result(valid, outcome, reasons):
    return {"valid": valid, "outcome": outcome, "reasons": reasons}


def check_use(approval, proposal, clock, events=(), new_evidence=(), *, run_record):
    """Check at use time whether an approval still counts for this proposal (1.3, 2.3, 3.5).

    events: later events (for example revocations). new_evidence: K1-style records found after approval.
    run_record: required; the proposal's sources and K2/K3 must match it (REFUSE, after the clock check).
    Returns {"valid": bool, "outcome": ..., "reasons": [...]}. Order: REFUSE (unverifiable approval,
    fingerprint mismatch, clock-source mismatch), REVOKED, REFUSE (new 404 evidence), DEFER (data over
    48 hours), EXPIRED (24 hours reached).
    """
    required = ("event", "fingerprint", "approver", "timestamp", "expiry", "clock_source")
    if not isinstance(approval, dict) or any(f not in approval for f in required) \
            or approval["event"] != "approval" or approval["approver"] != OWNER \
            or approval["clock_source"] not in ("real", "simulated"):
        return _result(False, REFUSE, ["unverifiable_approval: the approval record cannot be verified"])
    try:
        approved_at = _parse_time(approval["timestamp"])
    except ValueError:
        return _result(False, REFUSE, ["unverifiable_approval: the approval timestamp cannot be read"])
    if approval["fingerprint"] != fingerprint(proposal):
        return _result(False, REFUSE, ["fingerprint_mismatch: the approval is for a different proposal"])
    if approval["clock_source"] != clock.source:
        return _result(False, REFUSE, [f"clock_mismatch: a {approval['clock_source']}-clock approval cannot "
                                       f"authorize use under the {clock.source} clock"])
    mismatches = _run_record_mismatches(proposal, run_record)
    if mismatches:
        return _result(False, REFUSE, mismatches)
    now = clock.now()
    if _revocation_of(approval, events, now):
        return _result(False, REVOKED, ["revoked: the owner revoked this approval"])
    keys = {posting_key(p.get("board"), p.get("posting_id")) for p in proposal.get("postings", [])}
    for e in new_evidence or ():
        if posting_key(e.get("board"), e.get("posting_id")) in keys and e.get("http_status") == 404:
            return _result(False, REFUSE, [f"evidence_against_availability: {e.get('board')} {e.get('posting_id')} "
                                           "returned HTTP 404 after approval; review the proposal again"])
    if _data_too_old(_oldest_source(proposal.get("sources")), now):
        return _result(False, DEFER, ["data_too_old: the oldest source response is more than 48 hours old"])
    if now >= approved_at + APPROVAL_VALIDITY:
        return _result(False, EXPIRED, ["expired: 24 hours have passed since the approval"])
    return _result(True, APPROVED, [])


def revoke(approval, clock, approver):
    """Return a "revocation" event for an approval (3.6); a non-owner gets a "refusal" (decision 10)."""
    fp = approval.get("fingerprint")
    if approver != OWNER:
        return _event("refusal", REFUSE, fp, approver, clock, None, ["not_owner: only the owner can revoke"])
    return _event("revocation", REVOKED, fp, approver, clock, None, [])


def record_escalation_response(escalation, clock, reviewer_role, date, summary, decision):
    """Record a qualified reviewer's response to an escalation (4; decision 11).

    Returns an "escalation_response" event with the escalation's fingerprint, or a "refusal" event when any
    field is missing or the escalation event is not one (decision 4: missing information -> REFUSE).
    """
    fields = {"reviewer_role": reviewer_role, "date": date, "summary": summary, "decision": decision}
    fp = escalation.get("fingerprint") if isinstance(escalation, dict) else None
    reasons = [f"missing_information: {f}" for f, v in fields.items() if not (isinstance(v, str) and v.strip())]
    if not isinstance(escalation, dict) or escalation.get("event") != "escalation" or not fp:
        reasons.insert(0, "not_an_escalation: a response needs a recorded escalation event")
    if reasons:
        return _event("refusal", REFUSE, fp, None, clock, None, reasons)
    return dict(_event("escalation_response", RESPONSE_RECORDED, fp, None, clock), **fields)


def escalation_status(proposal, events):
    """AWAITING_REVIEW until a valid escalation_response with this proposal's fingerprint is recorded (decision 11)."""
    fp = fingerprint(proposal)
    for e in events or ():
        if (e.get("event") == "escalation_response" and e.get("fingerprint") == fp
                and all(isinstance(e.get(f), str) and e[f].strip() for f in RESPONSE_FIELDS)):
            return RESPONSE_RECORDED
    return AWAITING_REVIEW


def proposal_status(proposal, events, clock, *, run_record):
    """PENDING_REVIEW, APPROVED, REVOKED, EXPIRED or EXPIRED_NEVER_APPROVED for a proposal (3.3, 3.4)."""
    fp = fingerprint(proposal)
    approvals = [e for e in events or () if e.get("event") == "approval" and e.get("fingerprint") == fp]
    for approval in approvals:
        result = check_use(approval, proposal, clock, events, run_record=run_record)
        if result["valid"]:
            return APPROVED
    if approvals:
        outcomes = {check_use(a, proposal, clock, events, run_record=run_record)["outcome"] for a in approvals}
        return REVOKED if REVOKED in outcomes else EXPIRED
    if _data_too_old(_oldest_source(proposal.get("sources")), clock.now()):
        return EXPIRED_NEVER_APPROVED
    return PENDING_REVIEW


def render_proposal(proposal, status):
    """Text shown to the owner for review: each posting's details and the status (1.1, 3.3)."""
    dates = {s.get("board"): str(s.get("requested_at", ""))[:10] for s in proposal.get("sources", [])}
    lines = [f"Status: {status}", f"Run: {proposal.get('run_id')}"]
    for p in sorted(proposal.get("postings", []), key=_posting_sort_key):
        rules = ", ".join(f"{r} {p.get('rules', {}).get(r)}" for r in RULES)
        lines += [f"- {p.get('employer')}: {p.get('title')}",
                  f"  posting ID {p.get('posting_id')} | location {p.get('location')} | score {p.get('score')}",
                  f"  source date {dates.get(p.get('board'), 'unknown')} | {rules} | K2 {p.get('k2')} | K3 {p.get('k3')}"]
    return "\n".join(lines)


# ---- evaluation-set reporting ------------------------------------------------------------------

def skip_rate(verdicts):
    """Section 5.2 counts for a list of verdicts (None = not evaluated).

    Returns {"skipped", "cannot_tell", "shortlisted", "not_evaluated", "evaluated", "rate"}; a skip is
    "rejected" or "not shortlisted" and rate = skipped / evaluated.
    """
    verdicts = list(verdicts)
    skipped = sum(v in ("rejected", "not shortlisted") for v in verdicts)
    not_evaluated = sum(v is None for v in verdicts)
    evaluated = len(verdicts) - not_evaluated
    return {"skipped": skipped, "cannot_tell": sum(v == "I cannot tell" for v in verdicts),
            "shortlisted": sum(v == "shortlisted" for v in verdicts), "not_evaluated": not_evaluated,
            "evaluated": evaluated, "rate": skipped / evaluated if evaluated else None}


# ---- attention budget --------------------------------------------------------------------------

def review_items(run_record, escalated=()):
    """Review-queue items for shortlisted, "I cannot tell" and escalated postings (6.1).

    Item: {"board", "posting_id", "kind": "escalated" | "shortlisted" | "I cannot tell", "score", "requested_at"}.
    requested_at is the oldest source of the run (decision 2).
    """
    oldest = _oldest_source(run_record.get("sources"))
    requested_at = _iso(oldest) if oldest else None
    escalated = {posting_key(*k) for k in escalated}
    items = []
    for p in run_record.get("postings", []):
        key = posting_key(p["board"], p["posting_id"])
        kind = ("escalated" if key in escalated else p["verdict"]
                if p["verdict"] in ("shortlisted", "I cannot tell") else None)
        if kind:
            items.append({"board": p["board"], "posting_id": str(p["posting_id"]), "kind": kind,
                          "score": p.get("score"), "requested_at": requested_at})
    return items


def order_queue(items):
    """Section 6.2 order: escalated; shortlisted by score high to low, then posting ID; "I cannot tell" by posting ID.

    Ties are ordered by board name, then numeric posting ID, ascending (decision 9).
    """
    rank = {"escalated": 0, "shortlisted": 1, "I cannot tell": 2}

    def key(i):
        score = i.get("score") if i.get("kind") == "shortlisted" and i.get("score") is not None else 0
        return (rank.get(i.get("kind"), 3), -score, str(i.get("board")), _order_id(i.get("posting_id")))

    return sorted(items, key=key)


def plan_review_session(items, clock, budget=None):
    """Present at most the review budget (5, section 6.1) and defer the rest (6.3).

    Returns {"presented": [...], "deferred": [...], "expired": [...]}. Every deferred item keeps its ID,
    reason, original data timestamp and status; an item whose data is older than 48 hours is not presented
    and gets status EXPIRED_NEVER_REVIEWED.
    """
    budget = REVIEW_BUDGET if budget is None else budget
    now = clock.now()
    session = {"presented": [], "deferred": [], "expired": [], "budget": budget,
               "timestamp": _iso(now), "clock_source": clock.source}
    for item in order_queue(items):
        entry = {k: v for k, v in item.items() if k not in ("status", "reason")}
        try:
            oldest = _parse_time(item.get("requested_at"))
        except (TypeError, ValueError):
            oldest = None
        if _data_too_old(oldest, now):
            entry.update(status=EXPIRED_NEVER_REVIEWED,
                         reason="data older than 48 hours before review; a new run is required")
            session["expired"].append(entry)
        elif len(session["presented"]) < budget:
            entry.update(status="presented", reason="within the review budget")
            session["presented"].append(entry)
        else:
            entry.update(status="deferred", reason=f"review budget of {budget} reached")
            session["deferred"].append(entry)
    return session


def session_proposal(session, run_record):
    """The approval proposal for a session: only the reviewed (presented) shortlisted postings (6.4)."""
    keys = [posting_key(i["board"], i["posting_id"]) for i in session["presented"] if i.get("kind") == "shortlisted"]
    return build_proposal(run_record, keys)


# ---- pause -------------------------------------------------------------------------------------

def s0_check(project_dir=None):
    """S0: refuse to start when project_dir/PAUSED exists (REGISTER.md section 2; decision 12).

    Returns {"started": bool, "status": "paused_by_owner" | "started", "postings_processed": 0}.
    """
    folder = pathlib.Path(project_dir) if project_dir is not None else PROJECT_DIR
    if (folder / "PAUSED").exists():
        return {"started": False, "status": "paused_by_owner", "postings_processed": 0}
    return {"started": True, "status": "started", "postings_processed": 0}


# ---- audit log ---------------------------------------------------------------------------------

class AuditLog:
    """Local JSON-lines audit log of gate events inside the JS5 project (2.4; decision 13)."""

    def __init__(self, path):
        self.path = pathlib.Path(path)

    def append(self, event):
        with open(self.path, "a", encoding="utf-8") as f:
            f.write(json.dumps(event, sort_keys=True, ensure_ascii=False) + "\n")

    def events(self):
        if not self.path.exists():
            return []
        with open(self.path, encoding="utf-8") as f:
            return [json.loads(line) for line in f if line.strip()]
