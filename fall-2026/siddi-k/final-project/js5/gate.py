"""The approval gate (APPROVAL.md). Section numbers below point at Siddi's answers there.

A proposal is the shortlist WITH its evidence (§1, option B). Its fingerprint covers the run id, date, boards and, for
every shortlisted posting, id, title, location, both verdicts, liveness and when liveness was checked (§3). An approval
counts only if it names that fingerprint and run, comes from an allowed approver, is under 24 hours old, and was not
revoked (§2). Postings the gate will not put in front of Siddi are refused, deferred or escalated, each with a reason (§4).
At most `attention_budget` postings go into one review; the rest wait for the next one (§6).
"""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timedelta, timezone

STATUSES = ("propose", "refuse", "defer", "escalate")
# content_sha256 (the posting text's hash) added for the final project, reading 3: requirements can change while the
# title and verdicts stay the same (Siddi, D7: "job requirements can change even when the posting ID stays the same").
# Review finding 2 (Siddi, D22): "Include the posting URL and other decision-relevant displayed fields in the
# fingerprint." The first eight are the fields signed before 2026-12-20; the rest were displayed but unsigned.
FINGERPRINT_FIELDS = ("key", "title", "location", "rules_verdict", "claude_verdict", "liveness", "liveness_checked_at",
                      "content_sha256", "url", "rules_score", "claude_source",
                      "escalation_text", "liveness_reason", "role", "gate_status", "gate_reason", "reconsidered")
# The fields signed before 2026-12-20. An approval or a stored fingerprint made with them is named as such (review
# finding 8, D23: "Distinguish missing historical evidence from actual changes"): its evidence can be unchanged.
LEGACY_FIELDS = FINGERPRINT_FIELDS[:8]
EXPIRY = timedelta(hours=24)                                     # §1 expiry
AGENT_IDENTITIES = frozenset({"agent", "claude", "js4", "js5"})  # §2: the agent never approves itself

# §4c: questions of legal eligibility or work authorization go to someone else. Jordan is a US citizen (§5), so a plain
# "no sponsorship" is no mismatch; a clearance or a non-US work right is a question for a person with that authority.
ESCALATE_RE = re.compile(r"security clearance|clearance required|active (?:secret|top secret|ts/sci)|"
                         r"must be (?:a )?(?:canadian|uk|irish|australian|eu) (?:citizen|resident)|"
                         r"(?:right|authori[sz]ed|eligible) to work in (?:canada|the uk|ireland|australia|singapore|"
                         r"germany|japan|india|the eu)", re.I)


class GateConfigError(Exception):
    pass


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _iso(t: datetime) -> str:
    return t.isoformat(timespec="seconds")


def classify(item: dict, cfg: dict) -> tuple[str, str]:
    """One candidate -> (status, reason). Order: dead, missing fields, both judges no, authorization, unknown
    liveness, a missing verdict, then agreement or Siddi's rule for a split verdict.

    Siddi, D26: "Missing title or location: I prefer deferral because incomplete information doesn't necessarily make
    a posting unsuitable. It should be reconsidered when the missing information becomes available." (JS5 refused it,
    APPROVAL.md §4a.) A posting confirmed gone is still refused first."""
    if item.get("liveness") == "gone":
        return "refuse", "confirmed dead: no longer an available opportunity"                 # §4a, §5 dead
    missing = [f for f in ("title", "location") if not item.get(f)]
    if missing:                                                                                # D26 item 1
        return "defer", (f"missing required field ({' and '.join(missing)}): deferred until it is available, then "
                         "reconsidered (D26)")
    rules, claude = item.get("rules_verdict"), item.get("claude_verdict")
    if rules is not None and claude is not None and rules != "keep" and claude != "relevant":
        return "refuse", "both judges say it does not fit Jordan"                             # §4a
    if item.get("escalation_text"):
        return "escalate", f"work-authorization/legal wording: {item['escalation_text']!r}"   # §4c
    if item.get("liveness") != "live":
        return "defer", f"liveness is {item.get('liveness') or 'missing'}, not independently confirmed"  # §4b, Notion
    if rules is None or claude is None:
        return "defer", "a verdict is missing"                                                # §4b
    if rules == "keep" and claude == "relevant":
        return "propose", "both judges agree, live, fields present"
    policy = cfg.get("disagreement")
    if policy not in STATUSES:
        raise GateConfigError("config/gate.json 'disagreement' is not set: Siddi has not decided what a split "
                              "verdict does (REGISTER answer 6)")
    return policy, f"judges disagree (rules: {rules}, Claude: {claude}); handled as {policy} by Siddi's rule"


def escalation_text(text: str) -> str | None:
    m = ESCALATE_RE.search(text or "")
    return m.group(0) if m else None


def fingerprint(run_id: str, date: str, boards: list[str], shortlisted: list[dict], fields=FINGERPRINT_FIELDS) -> str:
    """sha256 of the canonical JSON of exactly what Siddi is asked to approve (§3)."""
    body = {"run_id": run_id, "date": date, "boards": sorted(boards),
            "postings": sorted(({k: p.get(k) for k in fields} for p in shortlisted), key=lambda p: p["key"])}
    return hashlib.sha256(json.dumps(body, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()


def current_fingerprint(proposal: dict) -> str:
    """The fingerprint of the evidence AS IT STANDS in this proposal, recomputed every time. The stored "fingerprint"
    field is only what it was when the proposal was built; trusting it let an edited file ride on an old approval
    (CONTROLLED-FAILURE.md, run 2026-12-13T11-29-30Z)."""
    short = [x for x in proposal["items"] if x["key"] in proposal["shortlist"]]
    return fingerprint(proposal["run_id"], proposal["date"], proposal["boards"], short)


def legacy_fingerprint(proposal: dict) -> str:
    """The same evidence fingerprinted with the 8 fields signed before 2026-12-20 (review finding 8)."""
    short = [x for x in proposal["items"] if x["key"] in proposal["shortlist"]]
    return fingerprint(proposal["run_id"], proposal["date"], proposal["boards"], short, fields=LEGACY_FIELDS)


LEGACY_NOTE = ("the 8-field fingerprint used before 2026-12-20 (review finding 2, D22); the evidence it covered is "
               "unchanged, but it did not cover the URL or the other displayed fields")


def build_proposal(run_id: str, date: str, boards: list[str], candidates: list[dict], cfg: dict,
                   now: datetime | None = None) -> dict:
    now = now or _now()
    budget = int(cfg["attention_budget"])
    items = []
    for c in candidates:
        status, reason = classify(c, cfg)
        if c.get("reconsidered"):                  # D3: a posting deferred in an earlier run, carried forward
            from . import reconsider
            status, reason = reconsider.decide(status, reason, c["reconsidered"])
        items.append({**c, "gate_status": status, "gate_reason": reason})
    proposed = [x for x in items if x["gate_status"] == "propose"]
    # §6: strongest first (both judges agree before a split verdict), then by the rules score; the rest wait.
    proposed.sort(key=lambda x: (x["rules_verdict"] != "keep" or x["claude_verdict"] != "relevant",
                                 -(x.get("rules_score") or 0), x["key"]))
    in_review, waiting = proposed[:budget], proposed[budget:]
    for x in waiting:
        x["gate_status"], x["gate_reason"] = "defer", f"over the attention budget of {budget}: next review"
    fp = fingerprint(run_id, date, boards, in_review)
    return {"run_id": run_id, "date": date, "boards": sorted(boards), "created_at": _iso(now),
            "expires_at": _iso(now + EXPIRY), "attention_budget": budget, "fingerprint": fp,
            "shortlist": [x["key"] for x in in_review], "items": items,
            "counts": {s: sum(1 for x in items if x["gate_status"] == s) for s in STATUSES},
            "evaluated": len(items)}


def rebuild(proposal: dict, cfg: dict, now: datetime | None = None) -> dict:
    """A fresh proposal from the evidence as it stands now: every item classified again (a posting now gone is
    refused, §4a), a new fingerprint and a new 24-hour window. Any earlier approval does not carry over."""
    cands = [{k: v for k, v in x.items() if k not in ("gate_status", "gate_reason")} for x in proposal["items"]]
    return build_proposal(proposal["run_id"], proposal["date"], proposal["boards"], cands, cfg, now=now)


def record(decision: str, proposal: dict, approver: str, note: str = "", now: datetime | None = None) -> dict:
    """JS5's typed-name record (decision: approve | refuse | defer | escalate | revoke). Kept so older records can still
    be read; under D4 it never counts as an approval, because it carries no signature (js5/signing.py)."""
    if decision not in ("approve", "refuse", "defer", "escalate", "revoke"):
        raise ValueError(decision)
    now = now or _now()
    # `seeded` and `proposal_created_at`: Siddi's decision after the 08:54 false alarm (CONTROLLED-FAILURE.md) to name
    # the proposal an approval is for, and to mark seeded approvals explicitly instead of by file name.
    return {"decision": decision, "fingerprint": current_fingerprint(proposal), "run_id": proposal["run_id"],
            "approver": approver, "at": _iso(now), "expires_at": _iso(now + EXPIRY), "note": note,
            "seeded": is_seeded(proposal), "proposal_created_at": proposal.get("created_at")}


def is_seeded(proposal: dict) -> bool:
    """A seeded (simulated) proposal carries an explicit `_seeded_change` label; a real one does not."""
    return "_seeded_change" in proposal


def _when(r: dict) -> datetime | None:
    """A record's time, timezone-aware; None if it has none, cannot be read, or has no timezone (review finding 11:
    a naive time cannot be compared with the others, so it never counts)."""
    try:
        t = datetime.fromisoformat(r.get("signed_at") or r.get("at"))
    except (TypeError, ValueError):
        return None
    return t if t.tzinfo is not None else None


def _time_problem(r: dict) -> str:
    """Why a record's time does not count (review finding 11, D22: "provide a clear reason")."""
    raw = r.get("signed_at") or r.get("at")
    if not raw:
        return "no signing time"
    try:
        naive = datetime.fromisoformat(raw).tzinfo is None
    except (TypeError, ValueError):
        return f"its signing time {raw!r} cannot be read"
    return f"its signing time {raw!r} has no timezone, so it cannot be compared" if naive else ""


def proposal_expiry(proposal: dict) -> datetime | None:
    """Review finding 4 (Siddi, D22): when the proposal's 24-hour review window ends. Computed from `created_at`, which
    every approval signs; the stored `expires_at` can only shorten it, never extend it. None if it cannot be read."""
    try:
        created = datetime.fromisoformat(proposal["created_at"])
    except (KeyError, TypeError, ValueError):
        return None
    if created.tzinfo is None:                      # review finding 11: expired_reason names this
        return None
    end = created + EXPIRY
    try:
        stored = datetime.fromisoformat(proposal.get("expires_at") or "")
        if stored.tzinfo is not None and stored < end:
            end = stored
    except ValueError:
        pass
    return end


def expired_reason(proposal: dict, now: datetime) -> str | None:
    """Why this proposal can no longer be signed, checked or released; None while its window is open."""
    end = proposal_expiry(proposal)
    if end is None:
        raw = proposal.get("created_at")
        try:
            naive = raw is not None and datetime.fromisoformat(raw).tzinfo is None
        except (TypeError, ValueError):
            naive = False
        if naive:                                   # review finding 11 (D22): a clear reason, not a crash
            return (f"the proposal's creation time {raw!r} has no timezone, so its 24-hour review window cannot be "
                    "checked; a fresh proposal is needed")
        return "the proposal has no valid creation time, so its 24-hour review window cannot be checked"
    if now >= end:
        return (f"the proposal expired at {_iso(end)} (24 hours after it was built): a fresh proposal and a fresh review "
                "are needed")
    return None


def approval_counts(records: list[dict], proposal: dict, cfg: dict, now: datetime | None = None,
                    boards_in_scope: list[str] | None = None) -> tuple[bool, list[str]]:
    """Does any approval count for THIS proposal right now? Returns (counts, reasons it does or does not).

    An approval counts only if its signature verifies against `cfg["allowed_signers"]` for an approver in
    `cfg["approvers"]` (D4), it names this run, this proposal (recomputed fingerprint and creation time) and its kind,
    it was signed within the last 24 hours and not in the future, and no revoke stops it (reading 8, D8):
      - a SIGNED revoke is permanent: no approval of this proposal counts afterwards, even a newer signed one;
      - an UNSIGNED revoke is a hold: it blocks release as a precaution until Siddi signs an approval made after it.
    """
    from . import signing
    now = now or _now()
    expired = expired_reason(proposal, now)          # review finding 4 (D22): checked first, for check and release
    if expired:
        return False, [expired]
    allowed = list(cfg.get("approvers") or [])
    signers = cfg.get("allowed_signers")
    reasons: list[str] = []
    fp_now = current_fingerprint(proposal)          # recomputed from the evidence; the stored field is not trusted
    fp_legacy = legacy_fingerprint(proposal)
    stale = fp_now != proposal.get("fingerprint")
    stale_why = (f" (the file's stored fingerprint is {LEGACY_NOTE})" if proposal.get("fingerprint") == fp_legacy
                 else " (the file's stored fingerprint is stale: its evidence changed after it was built)")
    mine = [r for r in records if r.get("run_id") == proposal["run_id"]]
    if not mine:
        return False, ["no approval record names this run"]
    verified: dict[int, tuple[bool, str]] = {}

    def sig_ok(r: dict) -> tuple[bool, str]:
        if id(r) not in verified:
            verified[id(r)] = signing.verify(r, signers) if r.get("signature") else (False, "no signature")
        return verified[id(r)]

    def approver_ok(r: dict) -> bool:
        a = r.get("approver")
        return a in allowed and str(a).lower() not in AGENT_IDENTITIES

    # A revoke names this proposal by its fingerprint now, or by the 8-field fingerprint it had before 2026-12-20, so
    # widening the fingerprint (review finding 2) cannot make an earlier permanent revoke stop counting.
    revokes = [r for r in mine if r.get("decision") == "revoke" and r.get("fingerprint") in (fp_now, fp_legacy)]
    signed_revokes = [r for r in revokes if approver_ok(r) and sig_ok(r)[0]]
    if signed_revokes:
        first = min(signed_revokes, key=lambda r: _when(r) or now)
        return False, [f"permanently revoked: a signed revoke by {first['approver']} at {first.get('signed_at')} ended "
                       "this proposal; no approval of it counts again, and a new proposal needs its own approval"]
    holds = [r for r in revokes if r not in signed_revokes]
    hold_at = max((_when(r) or datetime.max.replace(tzinfo=timezone.utc)) for r in holds) if holds else None
    unreadable = [_time_problem(r) for r in holds if _when(r) is None]
    hold_why = None
    if holds and hold_at.year < 9999:
        hold_why = (f"held: an unsigned revoke at {_iso(hold_at)} holds release as a precaution, awaiting a signed "
                    "confirmation; only a signed approval made after it releases it")
    elif holds:                                     # review finding 11: the safe side, with the reason
        hold_why = (f"held: an unsigned revoke whose time does not count ({unreadable[0]}) holds release with no end, "
                    "since no approval can be shown to come after it; a fresh proposal and approval are needed")

    approvals = [r for r in mine if r.get("decision") == "approve"]
    for r in sorted(approvals, key=lambda r: _when(r) or datetime.min.replace(tzinfo=timezone.utc), reverse=True):
        why = []
        if not approver_ok(r):
            why.append(f"approver {r.get('approver')!r} is not allowed")
        if not r.get("signature"):
            why.append("no signature: an unsigned or typed-name approval never counts (D4)")
        else:
            ok, msg = sig_ok(r)
            if not ok:
                why.append(f"signature does not verify for this record's contents: {msg}")
        if r.get("fingerprint") == fp_legacy != fp_now:
            why.append(f"signed under {LEGACY_NOTE}, so it no longer counts; a fresh approval is needed")
        elif r.get("fingerprint") != fp_now:
            why.append("fingerprint does not match the current shortlist and evidence" + (stale_why if stale else ""))
        if r.get("proposal_created_at") != proposal.get("created_at"):
            why.append(f"names a different proposal (created {r.get('proposal_created_at')}; this one "
                       f"{proposal.get('created_at')})")
        if r.get("seeded") is None:
            why.append("the approval does not say whether it was for a seeded or a real proposal")
        elif bool(r["seeded"]) != is_seeded(proposal):
            why.append("a seeded approval cannot authorize a real proposal" if r["seeded"]
                       else "a real approval cannot authorize a seeded proposal")
        when = _when(r)
        if when is None:
            why.append(_time_problem(r) or "no signing time")
        else:
            if when > now:
                why.append("signed at a time in the future")
            if now >= when + EXPIRY:
                why.append("approval is older than 24 hours")
            if hold_at is not None and when <= hold_at:
                why.append(hold_why)
        if boards_in_scope is not None and sorted(boards_in_scope) != proposal["boards"]:
            why.append("boards in scope changed")
        if not why:
            msg = f"approved by {r['approver']} at {r.get('signed_at')} for fingerprint {r['fingerprint'][:12]} (signed)"
            if hold_at is not None:
                msg += "; signed after the unsigned hold, which it releases"
            return True, [msg]
        reasons.append(f"approval at {r.get('signed_at') or r.get('at')}: " + "; ".join(why))
    if not approvals:
        reasons.append("no approve decision for this run" + (f"; {hold_why}" if hold_why else ""))
    return False, reasons


def release_blockers(recheck: list[dict]) -> list[str]:
    """Reviewer finding 1 (Siddi, ~21:35 ET): anything but 'live' when re-checked just before release blocks it."""
    return [f"{r['key']}: liveness re-checked at {r.get('at')} is {r.get('verdict')!r}"
            + (f" ({r['reason']})" if r.get("reason") else "") for r in recheck if r.get("verdict") != "live"]


def text_blockers(recheck: list[dict]) -> list[str]:
    """Review finding 1 (Siddi, D22): "compare the current posting's text hash against the approved hash before release.
    If they differ or the comparison cannot be completed, block the release and require a fresh proposal and approval."
    """
    out = []
    for r in recheck:
        now, approved = r.get("content_sha256_now"), r.get("content_sha256_approved")
        if now is None or approved is None:
            out.append(f"{r['key']}: its text could not be compared with the approved text (none on the board list now"
                       f" or none approved), so the release is blocked")
        elif now != approved:
            out.append(f"{r['key']}: its text changed since approval (approved {approved[:12]}…, on the board now "
                       f"{now[:12]}…)")
    return out


def changes(old: dict, new: dict) -> list[dict]:
    """What differs between two proposals' shortlisted evidence, posting by posting (§3b: show me what changed)."""
    def idx(p):
        return {x["key"]: x for x in p["items"] if x["key"] in p["shortlist"] or x["key"] in old["shortlist"]}
    a, b = idx(old), idx(new)
    out = []
    for k in sorted(set(a) | set(b)):
        for f in FINGERPRINT_FIELDS[1:]:
            if k in a and f not in a[k]:              # review finding 8: not recorded then, not a change
                continue
            if (a.get(k) or {}).get(f) != (b.get(k) or {}).get(f):
                out.append({"key": k, "field": f, "before": (a.get(k) or {}).get(f), "after": (b.get(k) or {}).get(f)})
    return out
