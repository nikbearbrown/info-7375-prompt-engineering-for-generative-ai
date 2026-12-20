"""Human gate (CONTRACT.md section 6)."""
import hashlib
from datetime import datetime, timezone
from .contract import ABSTAIN

DECISIONS = ("approve", "refuse", "defer")


class GateError(RuntimeError):
    """A decision the gate refuses to record."""


def review_reasons(runs: list) -> list:
    """Why an incident needs a person; [] means it does not."""
    reasons = []
    if any(r["contract_broken"] for r in runs):
        reasons.append("an answer broke the contract after its retry")
    if any(r.get("check") and not r["check"]["passed"] for r in runs):
        reasons.append("the checker failed a run")
    answers = [r["answer"] for r in runs if r.get("answer")]
    if any(a["cause"] == ABSTAIN for a in answers):
        reasons.append("a run said not enough evidence")
    if len({a["cause"] for a in answers}) > 1:
        reasons.append("the runs disagree on the cause")
    return reasons


def _verdict(r):
    if r["contract_broken"]:
        return "CONTRACT BROKEN"
    if not r.get("check"):
        return "not checked"
    return "PASS" if r["check"]["passed"] else "FAIL"


def render_card(incident_id: str, runs: list, log_lines: list) -> str:
    """The exact text the reviewer sees."""
    out = [f"EVIDENCE CARD  {incident_id}", ""]
    cited = set()
    for i, r in enumerate(runs, 1):
        a = r.get("answer")
        if a:
            cited.update(a["cited_lines"])
            out.append(f"run {i}: cause={a['cause']}  cited={a['cited_lines']}  checker={_verdict(r)}")
            out.append(f"        reason: {a['reason']}")
        else:
            out.append(f"run {i}: {_verdict(r)}")
    out += ["", "cited lines, printed from the log:"]
    for n in sorted(cited):
        text = log_lines[n - 1] if 1 <= n <= len(log_lines) else "<NOT IN LOG>"
        out.append(f"  {n:>4}: {text}")
    if not cited:
        out.append("  (none)")
    reasons = review_reasons(runs)
    out += ["", "why this is here: " + ("; ".join(reasons) if reasons else "no review needed")]
    return "\n".join(out) + "\n"


def card_hash(card: str) -> str:
    return hashlib.sha256(card.encode("utf-8")).hexdigest()


def decide(incident_id: str, decision: str, reviewer: str, shown_hash: str, current_card: str) -> dict:
    """Record a decision bound to the card the reviewer saw; raise GateError if it no longer matches."""
    if decision not in DECISIONS:
        raise GateError(f"decision must be one of {DECISIONS}")
    if card_hash(current_card) != shown_hash:
        raise GateError("the evidence card changed after it was shown; decision not recorded")
    return {"incident": incident_id, "decision": decision, "reviewer": reviewer, "card_sha256": shown_hash,
            "decided_at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
