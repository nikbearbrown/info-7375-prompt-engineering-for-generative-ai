"""The JS5 approval predicate and revocation (APPROVAL.md sections 3, 6, 10).

check_approval evaluates all 7 predicates and reports every failure. The
fingerprint is always recomputed from the proposal file; the one recorded in
the approval is only compared against it, never trusted alone.
"""

import json
import re
from datetime import datetime, timezone
from pathlib import Path

from js4.compare import parse_time
from js5.proposal import IN_BUDGET, PASS, TIME_FORMAT, fingerprint

APPROVED, REFUSED = "APPROVED", "REFUSED"
APPROVE = "approve"
NEEDS_REASON = ("refuse", "defer", "escalate")
DECISIONS = (APPROVE,) + NEEDS_REASON
MAX_REVIEWED = 5
DEFAULT_PAUSE_FILE = "config/PAUSE"
REVOCATIONS = Path("out") / "js5" / "revocations"
_HEX64 = re.compile(r"^[0-9a-f]{64}$")


def _as_id(value):
    """Ids are ints in proposals and str keys in JSON decisions."""
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def revocation_path(fp, root):
    if not isinstance(fp, str) or not _HEX64.match(fp):
        return None
    return Path(root) / REVOCATIONS / f"{fp}.json"


def _predicate_6(approval, items):
    """Section 3 item 6 with section 10 items 1, 2, 6, 8 and 9."""
    problems = []
    in_budget = {pid for pid, item in items.items()
                 if item.get("budget_status") == IN_BUDGET}
    raw_reviewed = approval.get("reviewed_ids") or []
    reviewed = [_as_id(pid) for pid in raw_reviewed]
    if len(reviewed) > MAX_REVIEWED:
        problems.append(f"reviewed_ids has {len(reviewed)} entries, "
                        f"more than {MAX_REVIEWED}")
    outside = [raw for raw, pid in zip(raw_reviewed, reviewed)
               if pid not in in_budget]
    if outside:
        problems.append(f"reviewed_ids outside the in-budget items: "
                        f"{outside}")
    decisions = approval.get("decisions") or {}
    for key, decision in sorted(decisions.items()):
        pid = _as_id(key)
        kind = decision.get("decision") if isinstance(decision, dict) \
            else None
        if kind not in DECISIONS:  # section 10 item 9
            problems.append(f"{key} has decision {kind!r}, not one of "
                            f"{', '.join(DECISIONS)}")
        if pid not in items:  # section 10 item 9
            problems.append(f"{key} has a decision but is not in the "
                            "proposal")
        if kind == APPROVE and pid not in reviewed:
            problems.append(f"{key} approved but not in reviewed_ids")
        if pid in items and pid not in in_budget and kind != "defer":
            problems.append(f"{key} is over the attention budget; only "
                            f"defer is allowed, got {kind!r}")
        if kind in NEEDS_REASON:  # section 10 items 6 and 8
            reason = decision.get("reason")
            if not isinstance(reason, str) or not reason.strip():
                problems.append(f"{key} {kind} has no reason")
    return problems


def _predicate_7(approval, items):
    problems = []
    for key, decision in sorted((approval.get("decisions") or {}).items()):
        if not isinstance(decision, dict) or \
                decision.get("decision") != APPROVE:
            continue
        item = items.get(_as_id(key))
        if item is None:
            problems.append(f"{key} approved but not in the proposal")
            continue
        result = item.get("prescreen", {}).get("result")
        if result != PASS:
            problems.append(f"{key} approved but pre-screen was {result}")
    return problems


def check_approval(approval, proposal_path, owners_cfg, root, now):
    root = Path(root)
    proposal = json.loads(Path(proposal_path).read_text("utf-8"))
    recomputed = fingerprint(proposal)
    recorded = approval.get("fingerprint")
    items = {item["id"]: item for item in proposal.get("items", [])}
    failed = []

    def fail(number, reason):
        failed.append({"predicate": number, "reason": reason})

    approver = approval.get("approver")
    if approver not in owners_cfg.get("approvers", []):
        fail(1, f"approver {approver!r} is not in config/owners.json "
                "approvers")
    if recorded != recomputed:
        fail(2, f"STALE_FINGERPRINT: approval has {recorded!r}, proposal "
                f"file now gives {recomputed}")
    try:
        expires = parse_time(proposal.get("expires_at"))
        if not now < expires:
            fail(3, f"expired: now {now.strftime(TIME_FORMAT)} is not "
                    f"before {proposal['expires_at']}")
    except ValueError as exc:
        fail(3, f"proposal expires_at unreadable: {exc}")
    for fp in (recorded, recomputed):
        path = revocation_path(fp, root)
        if path is not None and path.exists():
            fail(4, f"revoked: {path.relative_to(root)} exists")
            break
    pause = root / owners_cfg.get("pause_file", DEFAULT_PAUSE_FILE)
    if pause.exists():
        fail(5, f"paused: {owners_cfg.get('pause_file', DEFAULT_PAUSE_FILE)}"
                " exists")
    # One entry per failing predicate; several problems share one reason.
    for number, problems in ((6, _predicate_6(approval, items)),
                             (7, _predicate_7(approval, items))):
        if problems:
            fail(number, "; ".join(problems))
    return {"counts": not failed,
            "outcome": REFUSED if failed else APPROVED,
            "failed": failed}


def revoke(fp, root, by, reason, now=None):
    path = revocation_path(fp, root)
    if path is None:
        raise ValueError(f"not a fingerprint: {fp!r}")
    moment = now or datetime.now(timezone.utc)
    path.parent.mkdir(parents=True, exist_ok=True)
    record = {"fingerprint": fp, "revoked_by": by, "reason": reason,
              "revoked_at": moment.astimezone(timezone.utc)
              .strftime(TIME_FORMAT)}
    path.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    return path
