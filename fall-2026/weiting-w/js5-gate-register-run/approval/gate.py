"""The approval gate: P1 to P8 from APPROVAL.md section 2.

Nothing downstream of a proposal runs until this gate returns APPROVED. The gate is
the only thing in this folder that may write `out/apply_later.md`, and it writes it
only on an approval that satisfies every predicate.

Design notes that are decisions, not style:

* Every predicate is **evaluated** and recorded, then the first failure in order
  decides the outcome. Short-circuiting would hide the interesting fact in the
  controlled failure -- that P4 passed while P5 failed -- which is the one thing the
  run is for (failure/PREDICTION.md section 5, way 2).
* P4 and P5 disagreeing is a refusal. Two checks are not a vote.
* The spent-approvals log is append-only. A consumed approval cannot be un-consumed.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from approval import fingerprint as fp  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[1]
PROPOSAL = ROOT / "proposal" / "proposal.json"
APPROVAL = ROOT / "approval" / "approval.json"
APPROVERS = ROOT / "approval" / "approvers.txt"
SPENT = ROOT / "approval" / "spent.jsonl"
OUT = ROOT / "out"

#: APPROVAL.md section 6. Ten items per review, with the arithmetic behind the number
#: in that section rather than here.
ATTENTION_BUDGET = 10

#: APPROVAL.md section 1.4.
EXPIRY_HOURS = 24

REQUIRED_FIELDS = (
    "approval_id", "approver", "decision", "approved_at",
    "proposal_fingerprint", "proposal_bytes_sha256", "fingerprint_version",
)

DECISIONS = ("approve", "refuse", "defer", "escalate")


class Outcome:
    APPROVED = "APPROVED"
    REFUSED = "REFUSED"
    DEFERRED = "DEFERRED"
    ESCALATED = "ESCALATED"


def _now() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc)


def _parse_time(value: str) -> dt.datetime | None:
    try:
        stamp = dt.datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (ValueError, TypeError):
        return None
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=dt.timezone.utc)
    return stamp


def _approvers() -> list[str]:
    if not APPROVERS.exists():
        return []
    return [line.strip() for line in APPROVERS.read_text().splitlines()
            if line.strip() and not line.startswith("#")]


def _spent_ids() -> set[str]:
    if not SPENT.exists():
        return set()
    ids = set()
    for line in SPENT.read_text().splitlines():
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            continue
        if row.get("outcome") == Outcome.APPROVED and row.get("approval_id"):
            ids.add(row["approval_id"])
    return ids


def evaluate(proposal_path: pathlib.Path | None = None,
             approval_path: pathlib.Path | None = None,
             now: dt.datetime | None = None) -> dict:
    """Evaluate every predicate. Returns the full record, including passes.

    The paths default to None and are resolved from the module attributes at call
    time rather than being bound as default arguments at definition time. Python
    evaluates default arguments once, when the function is defined, so the earlier
    signature silently ignored any later change to `gate.PROPOSAL` -- which meant a
    test could point the module at a temporary directory, see the call read the real
    one, and pass or fail for the wrong reason.
    """
    proposal_path = PROPOSAL if proposal_path is None else proposal_path
    approval_path = APPROVAL if approval_path is None else approval_path
    now = now or _now()
    checks: list[dict] = []

    def check(cid: str, code: str, ok: bool, detail: str) -> None:
        checks.append({"id": cid, "code": code, "passed": bool(ok), "detail": detail})

    # --- the two files have to exist before any predicate means anything -----------
    if not proposal_path.exists():
        return {"outcome": Outcome.REFUSED, "code": "R-NOPROPOSAL",
                "detail": f"no proposal at {proposal_path}", "checks": []}
    if not approval_path.exists():
        return {"outcome": Outcome.REFUSED, "code": "R-NOAPPROVAL",
                "detail": f"no approval record at {approval_path}", "checks": []}

    raw_approval = approval_path.read_text()
    try:
        record = json.loads(raw_approval)
    except json.JSONDecodeError as exc:
        return {"outcome": Outcome.REFUSED, "code": "R-MALFORMED",
                "detail": f"approval record is not JSON: {exc}", "checks": []}

    proposal = json.loads(proposal_path.read_text())
    items = proposal.get("items", [])

    # --- P1 schema ----------------------------------------------------------------
    missing = [f for f in REQUIRED_FIELDS if f not in record]
    check("P1", "R-MALFORMED", not missing,
          "every required field present" if not missing
          else f"missing fields: {missing}")

    # --- P2 approver --------------------------------------------------------------
    allowed = _approvers()
    approver = record.get("approver")
    check("P2", "R-APPROVER", approver in allowed,
          f"{approver!r} is on the allow-list" if approver in allowed
          else f"{approver!r} is not in approval/approvers.txt ({allowed})")

    # --- P3 decision ----------------------------------------------------------------
    decision = record.get("decision")
    check("P3", "R-DECISION", decision in DECISIONS,
          f"decision is {decision!r}" if decision in DECISIONS
          else f"{decision!r} is not one of {DECISIONS}")

    # --- P4 field-list fingerprint --------------------------------------------------
    try:
        now_fp = fp.fingerprint(items, proposal)
        fp_error = None
    except fp.ProposalShapeError as exc:
        now_fp, fp_error = None, str(exc)
    claimed_fp = record.get("proposal_fingerprint")
    if fp_error:
        check("P4", "R-SHAPE", False, fp_error)
    else:
        check("P4", "R-FINGERPRINT", now_fp == claimed_fp,
              f"field-list digest matches ({fp.short(now_fp)})" if now_fp == claimed_fp
              else (f"approved {fp.short(str(claimed_fp))}, "
                    f"proposal now hashes to {fp.short(now_fp)}"))

    # --- P5 byte digest -------------------------------------------------------------
    now_bytes = fp.bytes_digest(proposal_path)
    claimed_bytes = record.get("proposal_bytes_sha256")
    check("P5", "R-BYTES", now_bytes == claimed_bytes,
          f"byte digest matches ({fp.short(now_bytes)})" if now_bytes == claimed_bytes
          else (f"approved {fp.short(str(claimed_bytes))}, "
                f"file now hashes to {fp.short(now_bytes)}"))

    # --- P6 expiry --------------------------------------------------------------------
    approved_at = _parse_time(record.get("approved_at", ""))
    if approved_at is None:
        check("P6", "R-EXPIRED", False,
              f"approved_at {record.get('approved_at')!r} is not a timestamp")
    else:
        age_hours = (now - approved_at).total_seconds() / 3600.0
        ok = 0 <= age_hours <= EXPIRY_HOURS
        check("P6", "R-EXPIRED", ok,
              f"approved {age_hours:.2f}h ago, window {EXPIRY_HOURS}h"
              + ("" if ok else
                 " - in the future" if age_hours < 0 else " - expired"))

    # --- P7 replay ------------------------------------------------------------------
    approval_id = record.get("approval_id")
    spent = _spent_ids()
    check("P7", "R-REPLAY", approval_id not in spent,
          f"{approval_id} has not been spent" if approval_id not in spent
          else f"{approval_id} was already spent; one approval authorises one run")

    # --- P8 attention budget ------------------------------------------------------
    check("P8", "R-BUDGET", len(items) <= ATTENTION_BUDGET,
          f"{len(items)} items, budget {ATTENTION_BUDGET}")

    # --- disagreement between P4 and P5 -------------------------------------------
    #
    # What this is and is not. A read-only review on 2026-12-13 (finding 7) was right
    # that an earlier version of this block was a label: any failing check already
    # refuses, so computing `disagreement` changed no outcome, and only one of the two
    # directions was detected at all. The honest description is that failing closed is
    # a property of the loop below -- the first failure decides, and there is no path
    # anywhere in this file that weighs passes against failures -- and that this block
    # exists to *report* which kind of disagreement happened, because the two kinds
    # mean different things to a reader:
    #
    #   P4 pass, P5 fail  -> a change the field list does not cover (or a
    #                        re-serialisation). The predicted controlled failure.
    #   P4 fail, P5 pass  -> the recorded fingerprint does not match a file whose
    #                        bytes are unchanged, so the approval was issued under a
    #                        different fingerprint version or was recorded wrongly.
    #
    # Both are refusals. Neither is a vote. The difference is diagnostic, not
    # behavioural, and saying so here is cheaper than letting someone read a field
    # name as a safety property.
    p4 = next(c for c in checks if c["id"] == "P4")
    p5 = next(c for c in checks if c["id"] == "P5")
    disagreement = None
    if p4["passed"] and not p5["passed"]:
        disagreement = "P4-passed-P5-failed"
    elif p5["passed"] and not p4["passed"]:
        disagreement = "P4-failed-P5-passed"

    failed = [c for c in checks if not c["passed"]]
    if failed:
        first = failed[0]
        result = {
            "outcome": Outcome.REFUSED,
            "code": first["code"],
            "detail": first["detail"],
            "checks": checks,
            "digest_checks_disagree": disagreement,
            "fail_closed_on_disagreement": disagreement is not None,
        }
        if disagreement == "P4-passed-P5-failed":
            result["disagreement"] = (
                "P4 passed and P5 failed: the field-list fingerprint did not notice a "
                "change that the byte digest did. Refused, as any failing check is. "
                "This is the state failure/PREDICTION.md predicted."
            )
        elif disagreement == "P4-failed-P5-passed":
            result["disagreement"] = (
                "P4 failed and P5 passed: the proposal's bytes are exactly what was "
                "approved, but the recorded fingerprint does not match them. The "
                "approval was recorded wrongly or under a different fingerprint "
                "version. Refused."
            )
        return result

    outcome = {
        "approve": Outcome.APPROVED,
        "refuse": Outcome.REFUSED,
        "defer": Outcome.DEFERRED,
        "escalate": Outcome.ESCALATED,
    }[decision]

    return {
        "outcome": outcome,
        "code": None if outcome == Outcome.APPROVED else f"HUMAN-{decision.upper()}",
        "detail": record.get("reason", "") or f"the approver said {decision!r}",
        "checks": checks,
        "digest_checks_disagree": None,
        "fail_closed_on_disagreement": False,
        "items": len(items),
        "approval_id": approval_id,
        "recheck_after": record.get("recheck_after"),
        "escalate_to": record.get("escalate_to"),
    }


def _record_spent(result: dict, consume: bool) -> None:
    SPENT.parent.mkdir(parents=True, exist_ok=True)
    row = {
        "at": _now().isoformat(),
        "outcome": result["outcome"],
        "code": result.get("code"),
        "detail": result.get("detail"),
        "approval_id": result.get("approval_id"),
        "consumed": bool(consume and result["outcome"] == Outcome.APPROVED),
    }
    with SPENT.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(row, ensure_ascii=True) + "\n")


def _write_downstream(result: dict) -> pathlib.Path:
    """The one artifact an approval authorises: a list for a person to open by hand.

    It contains no action. REGISTER.md section 3 is the never-list: nothing here
    applies, emails, messages or logs in, and this file is the whole surface.
    """
    proposal = json.loads(PROPOSAL.read_text())
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / "apply_later.md"
    lines = [
        "# Postings to open by hand",
        "",
        f"Written by approval/gate.py after approval {result['approval_id']} passed "
        f"P1-P8 at {_now().isoformat()}.",
        "",
        "This file is a list of links. Nothing in this repository opens them, applies, "
        "emails, messages, or logs in. Opening them is a person's job.",
        "",
        "| score | title | location as the board states it | link |",
        "|---|---|---|---|",
    ]
    for item in sorted(proposal["items"], key=lambda i: -(i.get("score_total") or 0)):
        lines.append(
            f"| {item.get('score_total')} | {item.get('title')} | "
            f"{item.get('location')} | {item.get('url')} |"
        )
    lines.append("")
    path.write_text("\n".join(lines) + "\n")
    return path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="the approval gate (APPROVAL.md §2)")
    parser.add_argument("--check", action="store_true",
                        help="evaluate the predicates and report, consuming nothing")
    parser.add_argument("--run", action="store_true",
                        help="evaluate, and on APPROVED consume the approval and "
                             "write the one downstream artifact")
    parser.add_argument("--json", action="store_true", help="machine-readable output")
    args = parser.parse_args(argv)

    if not (args.check or args.run):
        parser.error("choose --check or --run")

    result = evaluate()

    if args.json:
        print(json.dumps(result, indent=2, ensure_ascii=True))
    else:
        print(f"GATE: {result['outcome']}"
              + (f"  [{result['code']}]" if result.get("code") else ""))
        print(f"  {result['detail']}")
        if result.get("checks"):
            print()
            for c in result["checks"]:
                mark = "pass" if c["passed"] else "FAIL"
                print(f"  {c['id']}  {mark}  {c['code']:<14} {c['detail']}")
        if result.get("disagreement"):
            print()
            print("  " + result["disagreement"])

    if args.run:
        _record_spent(result, consume=True)
        if result["outcome"] == Outcome.APPROVED:
            path = _write_downstream(result)
            print(f"\nwrote {path.relative_to(ROOT)}")
        else:
            print("\nnothing downstream was written")

    return {
        Outcome.APPROVED: 0,
        Outcome.REFUSED: 1,
        Outcome.ESCALATED: 2,
        Outcome.DEFERRED: 3,
    }[result["outcome"]]


if __name__ == "__main__":
    raise SystemExit(main())
