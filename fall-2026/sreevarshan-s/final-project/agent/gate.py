"""The approval gate: one outcome per posting, and a proposal for human review (APPROVAL.md 2.2, 5.1, 6).

The gate never approves anything. It decides propose / skip / defer / escalate per posting,
then builds at most one proposal (at most 10 postings) for the human reviewer. It makes no
network request and writes no file; js5.offline_run and js5.demo write its output.
"""
from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path

from agent import canonical
from agent.evidence import Snapshot

REPO = Path(__file__).resolve().parents[1]
SPEC = REPO / "APPROVAL.md"
SPEC_VERSION = "0.7"
REAL_APPROVER = "Sreevarshan Sathiyamurthy"
TEST_APPROVER = "TEST-FIXTURE-NOT-A-HUMAN"
CANDIDATE_REF = "priya-nair-fictional"
ACTION = "shortlist_for_manual_review"
BUDGET = 10
EVIDENCE_LIMIT = timedelta(hours=72)
PROPOSAL_LIFE = timedelta(hours=24)
BOARD_ORDER = {"databricks": 0, "stripe": 1, "spotify": 2}
RECOMMENDATION = "agent recommendation, not an approval: review this posting; flags are unverified, not confirmed"

# Title rules (2.2): whole word, case-insensitive.
_SENIOR = re.compile(r"\b(senior|sr|staff|principal|lead|head|director|manager|distinguished)\b", re.I)
_INTERN = re.compile(r"\b(intern|interns|internship)\b", re.I)
_COOP = re.compile(r"\bco[- ]?op\b", re.I)

# Text rules (14 C9): start-of-word boundary, case-insensitive.
SPONSORSHIP_PATTERNS = ("without sponsorship", "not able to sponsor", "unable to sponsor", "will not sponsor",
                        "cannot sponsor", "does not sponsor", "do not sponsor", "no sponsorship",
                        "not provide sponsorship", "u.s. citizen", "us citizen",
                        "citizenship is required", "citizenship required")
CLEARANCE_PATTERNS = ("security clearance", "secret clearance", "top secret", "ts/sci", "clearance required",
                      "active clearance", "obtain a clearance")


def _any(patterns, text: str) -> bool:
    return any(re.search(r"(?<![a-z0-9])" + re.escape(p), text or "", re.I) for p in patterns)


def is_senior(title: str) -> bool:
    return bool(_SENIOR.search(title or ""))


def is_internship(title: str) -> bool:
    return bool(_INTERN.search(title or ""))


def is_coop(title: str) -> bool:
    return bool(_COOP.search(title or ""))


# Negation and ambiguity (APPROVAL.md C23, review finding R9). Text is split into clauses at ; ! ? newlines
# and sentence-ending periods. Explicitly negated requirements are removed from a clause before the requirement patterns are
# checked. Hedged wording ("preferred", "may require", "case by case") is "ambiguous": never a skip, never
# eligibility; it forces the matching *_unverified flag. Patterns are Claude's and not exhaustive.
_CLAUSES = re.compile(r"(?<!\b[A-Za-z])\.(?=\s|$)|[;!?\n]+")   # "U.S." is not a clause end
_W = r"(?:[\w/'-]+\s+){0,3}"
CLEARANCE_NEGATIONS = (
    rf"\bno\s+{_W}clearances?\s+(?:is\s+|are\s+)?(?:required|needed|necessary)\b",
    rf"\b(?:does|do|will)\s+not\s+(?:require|need)\s+{_W}clearances?\b",
    rf"\bclearances?\s+(?:is\s+|are\s+)?not\s+(?:required|needed|necessary)\b",
)
CLEARANCE_HEDGES = (r"\bpreferred\b", r"\ba\s+plus\b", r"\bnice\s+to\s+have\b", r"\bdesir(?:ed|able)\b",
                    r"\bbonus\b", r"\badvantage(?:ous)?\b", r"\bhelpful\b", r"\b(?:may|might|could)\s+(?:be\s+)?requir")
SPONSORSHIP_NEGATIONS = (
    r"\bnon[- ]?(?:u\.s\.|us)[- ]?citizens?\b",
    r"\b(?:u\.s\.\s+|us\s+)?citizenship\s+(?:is\s+)?not\s+(?:required|necessary|needed)\b",
    r"\b(?:does|do|will)\s+not\s+require\s+(?:u\.s\.\s+|us\s+)?citizenship\b",
    r"\bno\s+sponsorship\s+restrictions?\b",
    r"\bno\s+restrictions?\s+on\s+sponsorship\b",
)
SPONSORSHIP_HEDGES = (r"\bsponsorship\s+(?:may|might)\s+(?:not\s+)?be\b", r"\bcase[- ]by[- ]case\b",
                      r"\bsponsorship\s+is\s+not\s+guaranteed\b",
                      # Generic work-authorization wording (the author's decision D5, APPROVAL.md C25): an F-1 OPT
                      # holder may be authorized now; such wording alone is unverified, never a skip.
                      r"\b(?:must|should)\s+(?:be\s+)?(?:legally\s+)?(?:authorized|eligible)\s+to\s+work\b",
                      r"\bmust\s+have\s+(?:\w+\s+){0,2}authorization\s+to\s+work\b",
                      r"\bwork\s+authorization\s+(?:is\s+)?required\b")


def _strip(clause: str, patterns) -> str:
    for pat in patterns:
        clause = re.sub(pat, " ", clause, flags=re.I)
    return clause


def _hedged(clause: str, patterns) -> bool:
    return any(re.search(p, clause, re.I) for p in patterns)


def clearance_text(text: str) -> str:
    """'required', 'ambiguous' or 'none'. A required clause anywhere wins over ambiguity elsewhere."""
    result = "none"
    for clause in _CLAUSES.split(text or ""):
        rest = _strip(clause, CLEARANCE_NEGATIONS)
        hit = _any(CLEARANCE_PATTERNS, rest)
        mention = hit or re.search(r"\bclearances?\b", rest, re.I)
        if hit and not _hedged(rest, CLEARANCE_HEDGES):
            return "required"
        if mention and (hit or _hedged(rest, CLEARANCE_HEDGES)):
            result = "ambiguous"
    return result


def sponsorship_text(text: str) -> str:
    """'conflict', 'ambiguous' or 'none'. A refusal clause anywhere wins over ambiguity elsewhere."""
    result = "none"
    for clause in _CLAUSES.split(text or ""):
        rest = _strip(clause, SPONSORSHIP_NEGATIONS)
        if _any(SPONSORSHIP_PATTERNS, rest):
            return "conflict"
        if _hedged(rest, SPONSORSHIP_HEDGES):
            result = "ambiguous"
    return result


def sponsorship_conflict(text: str) -> bool:
    return sponsorship_text(text) == "conflict"


def clearance_required(text: str) -> bool:
    return clearance_text(text) == "required"


TEXT_UNAVAILABLE = "no posting text (Greenhouse description not saved): not screened, eligibility unverified"


class GateError(Exception):
    pass


@dataclass
class GateResult:
    records: list[dict]
    proposal: dict | None
    summary: dict


def _t(s: str) -> datetime:
    return canonical.parse_time(s)


def _z(dt: datetime) -> str:
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


def is_fresh(started_at: str, now: str) -> bool:
    age = _t(now) - _t(started_at)
    return timedelta(0) <= age <= EVIDENCE_LIMIT


def evaluate(p: dict, *, now: str, started_at: str, gone_titles: set) -> dict:
    """Apply the checks in APPROVAL.md 2.2 order to one posting. Returns its record (no budget yet)."""
    lab, title, text = p["labels"], p["title"], p.get("text", "")
    first = None          # (outcome, reason) of the first failing check
    failing = []          # every failing check's reason, in check order
    checks = {}

    def fail(check, outcome, reason):
        nonlocal first
        checks[check] = reason
        failing.append(reason)
        if first is None:
            first = (outcome, reason)

    def ok(check):
        checks[check] = "pass"

    (fail("E3", "skip", "keyword_only_role") if lab["role_type"] != "supported" else ok("E3"))
    (fail("E4", "skip", "location_mismatch") if lab["us_location"] == "contradicted" else ok("E4"))
    conflict = (is_senior(title) and lab["early_career_level"] == "supported") or \
               ((is_internship(title) or is_coop(title)) and lab["regular_role"] == "supported")
    (fail("E9", "escalate", "evidence_conflict") if conflict else ok("E9"))
    (fail("E5", "skip", "senior_role") if is_senior(title) or lab["early_career_level"] == "contradicted" else ok("E5"))
    (fail("E6", "skip", "internship") if is_internship(title) or lab["regular_role"] == "contradicted" else ok("E6"))
    (fail("E6b", "skip", "coop_role") if is_coop(title) else ok("E6b"))
    has_text = bool((text or "").strip())
    spons = sponsorship_text(text) if has_text else "unavailable"
    clear = clearance_text(text) if has_text else "unavailable"
    if lab["offers_sponsorship"] == "contradicted" or spons == "conflict":
        fail("E7", "skip", "sponsorship_conflict")
    else:
        checks["E7"] = {"none": "pass", "ambiguous": "pass with warning: ambiguous sponsorship wording",
                        "unavailable": "pass with warning: " + TEXT_UNAVAILABLE}[spons]
    if lab["no_clearance"] == "contradicted" or clear == "required":
        fail("E8", "skip", "clearance_required")
    else:
        checks["E8"] = {"none": "pass", "ambiguous": "pass with warning: ambiguous clearance wording",
                        "unavailable": "pass with warning: " + TEXT_UNAVAILABLE}[clear]
    (fail("E4b", "escalate", "location_unknown") if lab["us_location"] == "insufficient" else ok("E4b"))
    fresh = is_fresh(started_at, now)
    if not fresh:
        fail("E2", "defer", "stale_evidence")
        checks["E1"] = "not evaluated: evidence is stale"
    else:
        ok("E2")
        status = (p.get("liveness") or {}).get("status")
        if status == "live":
            ok("E1")
        elif status == "gone":
            fail("E1", "skip", "gone")
        else:
            fail("E1", "escalate", "liveness_error")

    # Flags: an insufficient label, missing text (C24) or ambiguous wording (C23) leaves the claim unverified.
    flags = []
    if lab["offers_sponsorship"] == "insufficient" or spons in ("ambiguous", "unavailable"):
        flags.append("sponsorship_unverified")
    if lab["no_clearance"] == "insufficient" or clear in ("ambiguous", "unavailable"):
        flags.append("clearance_unverified")
    if (p["board"], title) in gone_titles and (p.get("liveness") or {}).get("status") != "gone":
        flags.append("gone_twin")
        checks["E10"] = "warning: gone_twin"
    else:
        checks["E10"] = "pass"

    outcome, reason = first if first else ("propose", None)
    return {"board": p["board"], "ats": p["ats"], "id": p["id"], "title": title, "url": p["url"],
            "outcome": outcome, "reason": reason, "failing": failing, "checks": checks,
            "text_screen": ("unavailable: no description text in the saved record; sponsorship and clearance "
                            "not screened" if not has_text else f"sponsorship {spons}, clearance {clear}"),
            "flags": sorted(flags) if outcome == "propose" else [],
            "warnings_if_proposed": sorted(flags),
            "labels": dict(lab), "liveness": p.get("liveness"), "location": p.get("location", ""),
            "score": p.get("score", 0), "synthetic": bool(p.get("synthetic")), "queue_position": None,
            "recommendation": RECOMMENDATION if outcome == "propose" else None}


def _queue_key(r):
    return (-r["score"], BOARD_ORDER[r["board"]], r["id"])


def evaluate_all(snapshot: Snapshot, now: str) -> list[dict]:
    canonical.parse_time(now)
    canonical.parse_time(snapshot.started_at)
    keys = [(p["board"], p["id"]) for p in snapshot.postings]
    dup = [k for k, n in Counter(keys).items() if n > 1]
    if dup:
        raise GateError(f"duplicate posting identity {dup}")
    gone = {(p["board"], p["title"]) for p in snapshot.postings
            if (p.get("liveness") or {}).get("status") == "gone"}
    records = [evaluate(p, now=now, started_at=snapshot.started_at, gone_titles=gone) for p in snapshot.postings]

    proposed = sorted((r for r in records if r["outcome"] == "propose"), key=_queue_key)
    for i, r in enumerate(proposed, 1):
        if i <= BUDGET:
            r["queue_position"] = i
        else:
            r.update(outcome="defer", reason="deferred_attention_budget", flags=[], recommendation=None)
            r["failing"].append("deferred_attention_budget")
    # 14 C14: evidence exactly at the 72 h limit is fresh, but a proposal built from it would
    # expire at the moment it is created. Such postings are deferred: nobody could review them.
    if proposed and _t(snapshot.started_at) + EVIDENCE_LIMIT <= _t(now):
        for r in proposed:
            if r["outcome"] == "propose":
                r.update(outcome="defer", reason="no_time_to_review", flags=[], recommendation=None,
                         queue_position=None)
                r["failing"].append("no_time_to_review")
    escalated = sorted((r for r in records if r["outcome"] == "escalate"), key=_queue_key)
    for i, r in enumerate(escalated, 1):
        if i > BUDGET:
            r.update(outcome="defer", reason="deferred_escalation_budget")
            r["failing"].append("deferred_escalation_budget")
    return records


def summarize(records: list[dict], now: str, started_at: str) -> dict:
    counts = Counter(r["outcome"] for r in records)
    counts = {k: counts.get(k, 0) for k in ("propose", "skip", "defer", "escalate")}
    n = len(records)
    rate = round(counts["skip"] / n * 100, 1) if n else 0.0
    warnings = ["nothing proposed"] if counts["propose"] == 0 else []
    return {"evaluated_count": n, "counts": counts, "skip_count": counts["skip"],
            "skip_rate_percent": rate, "skip_rate_check": "PASS" if n and rate >= 50.0 else "FAIL",
            "reasons": dict(sorted(Counter(r["reason"] for r in records if r["reason"]).items())),
            "all_failing_checks": dict(sorted(Counter(f for r in records for f in r["failing"]).items())),
            "clock": now, "evidence_started_at": started_at,
            "evidence_fresh": is_fresh(started_at, now), "warnings": warnings}


def build_proposal(records: list[dict], snapshot: Snapshot, now: str, *, test_mode: bool,
                   spec_path: Path = SPEC) -> dict | None:
    chosen = sorted((r for r in records if r["outcome"] == "propose"), key=lambda r: r["queue_position"])
    if not chosen:
        return None
    expires = min(_t(now) + PROPOSAL_LIFE, _t(snapshot.started_at) + EVIDENCE_LIMIT)
    proposal = {
        "_comment": ("TEST proposal: approvers is the test fixture; never valid in production"
                     if test_mode else "Proposal for human review. Not an approval. Not an eligibility claim."),
        "schema_version": 1, "spec_version": SPEC_VERSION,
        "spec_sha256": canonical.sha256_file(spec_path),
        "candidate_ref": CANDIDATE_REF,
        "approvers": [TEST_APPROVER if test_mode else REAL_APPROVER],
        "created_at": now, "expires_at": _z(expires),
        "source_snapshot": {"files": dict(snapshot.files), "liveness_started_at": snapshot.started_at},
        "attention_budget": BUDGET,
        "postings": [{
            "board": r["board"], "ats": r["ats"], "id": r["id"], "title": r["title"], "url": r["url"],
            "action": ACTION, "flags": r["flags"], "queue_position": r["queue_position"],
            "evidence": {"labels": r["labels"], "checks": r["checks"],
                         "text_screen": r["text_screen"],
                         "liveness_status": r["liveness"]["status"],
                         "liveness_checked_at": r["liveness"]["checked_at"],
                         "location": r["location"], "synthetic": r["synthetic"]},
            "recommendation": r["recommendation"],
        } for r in chosen],
    }
    proposal["fingerprint"] = canonical.fingerprint(proposal)
    return proposal


def run(snapshot: Snapshot, now: str, *, test_mode: bool = False, spec_path: Path = SPEC) -> GateResult:
    records = evaluate_all(snapshot, now)
    return GateResult(records=records,
                      proposal=build_proposal(records, snapshot, now, test_mode=test_mode, spec_path=spec_path),
                      summary=summarize(records, now, snapshot.started_at))
