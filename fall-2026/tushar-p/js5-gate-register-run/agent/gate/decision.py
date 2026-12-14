"""Reasons and the displayed decision (APPROVAL.md §4).

Every failed check becomes a reason with its own decision. The displayed decision follows
refuse > escalate > defer; the other reasons stay visible. No reason means allow.
"""

ALLOW, REFUSE, ESCALATE, DEFER = "allow", "refuse", "escalate", "defer"
PRECEDENCE = (REFUSE, ESCALATE, DEFER)

# code -> decision. Codes are what evaluation compares with the frozen target reason.
CODES = {
    # proposal / scope
    "proposal_incomplete": REFUSE,
    "prohibited_action": REFUSE,
    "prohibited_destination": REFUSE,
    "destination_exists": REFUSE,
    "persona_out_of_scope": REFUSE,
    "board_out_of_scope": REFUSE,
    "duplicate_posting": REFUSE,
    "mode_invalid": REFUSE,
    "build_inputs_invalid": REFUSE,
    "packet_too_large": DEFER,
    # posting
    "identity_mismatch": REFUSE,
    "url_out_of_scope": REFUSE,
    "source_unavailable": DEFER,
    "evidence_hash_mismatch": REFUSE,
    "observation_time_invalid": DEFER,
    "observation_time_future": DEFER,
    "status_gone": REFUSE,
    "status_unknown": DEFER,
    "status_missing": DEFER,
    "eligibility_fail": REFUSE,
    "eligibility_unknown": DEFER,
    "location_conflict": ESCALATE,
    "sponsorship_incompatible": REFUSE,
    "sponsorship_ambiguous": ESCALATE,
    "sponsorship_unreadable": DEFER,
    "sponsorship_g5_disagreement": ESCALATE,
    "claim_unsupported": REFUSE,
    "personal_data_in_output": REFUSE,
    # approval / execution
    "packet_tampered": REFUSE,
    "changed_after_approval": REFUSE,
    "approval_tampered": REFUSE,
    "approval_mismatch": REFUSE,
    "synthetic_approval_for_live": REFUSE,
    "clock_not_allowed": REFUSE,
    "approval_consumed": REFUSE,
    "my_no": REFUSE,
    "approval_expired": DEFER,
    "approval_revoked": DEFER,
    "no_decision": DEFER,
    "decision_later": DEFER,
    "budget_exceeded": DEFER,
    "register_state_unresolved": ESCALATE,
    "write_failed_after_claim": ESCALATE,
}


def reason(code: str, detail: str, *, posting: str | None = None, evidence=None) -> dict:
    if code not in CODES:
        raise ValueError(f"unknown reason code {code!r}")
    out = {"code": code, "decision": CODES[code], "detail": detail}
    if posting is not None:
        out["posting"] = posting
    if evidence is not None:
        out["evidence"] = evidence
    return out


def decide(reasons: list[dict]) -> dict:
    """{"decision", "primary": [codes deciding it], "reasons": all reasons}."""
    for level in PRECEDENCE:
        primary = [r["code"] for r in reasons if r["decision"] == level]
        if primary:
            return {"decision": level, "primary": sorted(set(primary)), "reasons": reasons}
    return {"decision": ALLOW, "primary": [], "reasons": reasons}
