"""The approval gate's commands (JS5, APPROVAL.md v1.0, "Commands").

propose      build a proposal from the newest saved answers: at most 3 postings (rule 5, 1.3), in rank order
review ID    write REVIEW.md, record when it was shown, print the confirmation code
decide ID    ask for each posting's outcome and reason, then my name and the code; write decision.json once
use ID       the check at the moment of use (Section 4): write the queue, or record why not
revoke ID    close an unused decision, with a reason (Section 5)
gate-status  the waiting list, the held escalations and the counts in Section 6

Exit codes: 0 done; 1 not yet (a board could not be verified now, nothing was written); 2 broken input;
3 refused. The clock is the real UTC time; tests pass their own.
"""

from __future__ import annotations

import re
from datetime import datetime, timezone

from . import approval as gate
from .errors import BrokenInput

COMMANDS = ("propose", "review", "decide", "use", "revoke", "gate-status")
_PROPOSAL_ID = re.compile(r"p-[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{6}Z")  # ASCII digits only, as the gate's times
_DECISION_ID = re.compile(r"d-(p-[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{6}Z)")
PAUSED_LINE = ("Intake is PAUSED: more than 15 postings are waiting, so no new posting joins the waiting list "
               "(APPROVAL.md, rule 5).")
STATUS_LABELS = (("pending", "approved, waiting to be used"), ("queued", "in the queue"),
                 ("deferred", "deferred"), ("held", "escalated and held"), ("refused", "refused"),
                 ("expired", "approved but expired unused"), ("revoked", "in a revoked decision"),
                 ("returned", "in a decision a change cancelled (rule 3)"),
                 ("unwritten", "approved and closed, but the queue write failed (a new decision is needed)"))


def add_parsers(commands) -> None:
    commands.add_parser("propose", help="JS5 gate: a proposal of at most 3 postings (rule 5, 1.3) from the newest saved answers")
    review = commands.add_parser("review", help="JS5 gate: write REVIEW.md and print the confirmation code")
    review.add_argument("proposal_id")
    decide = commands.add_parser("decide", help="JS5 gate: record my outcome for each posting, once")
    decide.add_argument("proposal_id")
    use = commands.add_parser("use", help="JS5 gate: check a decision against a fresh fetch, then write the queue")
    use.add_argument("decision_id")
    revoke = commands.add_parser("revoke", help="JS5 gate: close an unused decision, with a reason")
    revoke.add_argument("decision_id")
    revoke.add_argument("--reason", required=True)
    commands.add_parser("gate-status", help="JS5 gate: the waiting list, the held escalations and the counts")


def main(args, *, ask=input, clock=None, out=print) -> int:
    clock = clock or (lambda: datetime.now(timezone.utc))
    handler = {"propose": _propose, "review": _review, "decide": _decide, "use": _use, "revoke": _revoke,
               "gate-status": _status}[args.command]
    try:
        return handler(args, ask, clock, out)
    except (EOFError, KeyboardInterrupt):
        out("stopped: the input ended before the step was complete; nothing was recorded")
        return 2


def _proposal_folder(proposal_id: str):
    if not isinstance(proposal_id, str) or not _PROPOSAL_ID.fullmatch(proposal_id):
        raise BrokenInput(f"{proposal_id!r} is not a proposal id (p-YYYY-MM-DDTHHMMSSZ)")
    folder = gate.gate_files().check_write(gate.APPROVALS / proposal_id)
    if not (folder / "proposal.json").exists():
        raise BrokenInput(f"there is no proposal {proposal_id} in js5/approvals/")
    return folder


def _decision_folder(decision_id: str):
    found = _DECISION_ID.fullmatch(decision_id) if isinstance(decision_id, str) else None
    if not found:
        raise BrokenInput(f"{decision_id!r} is not a decision id (d-p-YYYY-MM-DDTHHMMSSZ)")
    return _proposal_folder(found.group(1))


def _ask_exact(ask, out, prompt: str, allowed: tuple) -> str:
    """Ask until the answer is exactly one of the allowed words. Nothing is lowercased or guessed (G7)."""
    while True:
        answer = ask(prompt)
        if answer in allowed:
            return answer
        out(f"{answer!r} is not one of {', '.join(allowed)}, written exactly in lower case. Nothing was recorded; "
            "type it again.")


def _ask_text(ask, out, prompt: str) -> str:
    while True:
        answer = ask(prompt).strip()
        if gate.filled(answer):
            return answer
        out("This needs at least one letter or digit.")


def _propose(args, ask, clock, out) -> int:
    gate.gate_files().check_write(gate.APPROVALS)
    made = gate.propose(clock(), approvals_root=gate.APPROVALS)
    if made["intake_paused"]:
        out(PAUSED_LINE)
    proposal = made["proposal"]
    if proposal is None:
        out("Nothing to propose: no qualifying posting is waiting for a decision.")
        return 0
    shown = gate.gate_files().shown
    out(f"proposal {proposal['proposal_id']}: {len(proposal['bound']['target']['postings'])} postings "
        f"(at most {proposal['display'].get('budget', gate.BUDGET)} per sitting, rule 5)")
    out(f"fingerprint {proposal['fingerprint']}")
    titles = {gate.posting_key(p): p["title"] for p in proposal["bound"]["target"]["postings"]}
    for item in proposal["display"]["postings"]:
        out(f"  {item['rank']}. {titles[item['key']]} ({item['key']}), score {item['score']}")
    out(f"waiting after this proposal: {made['waiting']}")
    out(f"saved in {shown(made['folder'])}/")
    out(f"next: python3 -m job_agent review {proposal['proposal_id']}")
    return 0


def _review(args, ask, clock, out) -> int:
    folder = _proposal_folder(args.proposal_id)
    shown = gate.review(folder, clock())
    out(f"review page: {gate.gate_files().shown(shown['page'])}")
    out(f"confirmation code: {shown['code']}")
    out(f"review started at {shown['record']['review_started_at']}; your review time runs until you decide")
    out(f"next: read every posting in full, then python3 -m job_agent decide {args.proposal_id}")
    return 0


def _decide(args, ask, clock, out) -> int:
    folder = _proposal_folder(args.proposal_id)
    proposal = gate.load_proposal(folder)
    if not (folder / "review.json").exists():
        out(f"refused: review the proposal first: python3 -m job_agent review {args.proposal_id}")
        return 3
    ranks = {d["key"]: d.get("rank", 99) for d in proposal["display"].get("postings", [])}
    postings = sorted(proposal["bound"]["target"]["postings"], key=lambda p: ranks.get(gate.posting_key(p), 99))
    out("For each posting type exactly one of: approve, refuse, defer, escalate. Nothing is chosen for you, and "
        "a posting is approved only if you type approve.")
    outcomes = []
    for number, posting in enumerate(postings, 1):
        out(f"\n{number}. {posting['title'] or '(no title)'} ({gate.posting_key(posting)})")
        entry = {"system": posting["system"], "board": posting["board"], "id": posting["id"],
                 "outcome": _ask_exact(ask, out, "outcome: ", gate.OUTCOMES)}
        entry["reason"] = _ask_text(ask, out, "reason: ")
        if entry["outcome"] == "escalate":
            entry["escalated_to"] = _ask_text(ask, out, "escalated to (who owns the answer: the employer's "
                                                        "recruiting team, or an advisor at the Office of Global "
                                                        "Services): ")
        outcomes.append(entry)
    out("\nYour outcomes:")
    for entry in outcomes:
        out(f"  {entry['outcome']}: {entry['system']}:{entry['board']}:{entry['id']}")
    approver = ask("your name (the approver): ")
    code = ask("confirmation code (the 8 characters on the review page): ")
    made = gate.decide(folder, outcomes, confirmation=code, approver=approver, now=clock())
    decision = made["decision"]
    minutes, seconds = divmod(made["review_seconds"], 60)
    out(f"decision {decision['decision_id']} recorded. It can be used once, before {decision['expires_at']} (rule 4).")
    out(f"measured review time: {minutes} min {seconds} s (the clock measures time, not reading)")
    if any(entry["outcome"] == "approve" for entry in outcomes):
        out(f"next: python3 -m job_agent use {decision['decision_id']}")
    else:
        out("No posting was approved, so there is nothing to use.")
    return 0


def _use(args, ask, clock, out) -> int:
    folder = _decision_folder(args.decision_id)
    result = gate.use(folder, clock(), queue_root=gate.QUEUE)
    if result["status"] == "used":
        if result["queue_file"] is None:
            out("used: no posting was approved, so nothing was written")
        else:
            out(f"used: {result['approved']} approved postings written to "
                f"{gate.gate_files().shown(result['queue_file'])}; the decision is now closed")
        return 0
    out(f"{result['status'].replace('_', ' ')}: {result['why']}")
    for reason in result["reasons"]:
        out(f"  - {reason}")
    for change in result["changes"]:
        fields = f" ({', '.join(change['fields'])})" if change.get("fields") else ""
        out(f"  - {change['posting'] or 'the proposal'}: {change['change']}{fields}")
    if result.get("cancels"):
        out("This yes no longer counts (rule 3). The whole decision comes back in the next proposal.")
    if result["status"] == "not_yet":
        out("Nothing was written. The decision stays open until it expires; run use again later.")
        return 1
    return 3


def _revoke(args, ask, clock, out) -> int:
    folder = _decision_folder(args.decision_id)
    approver = ask("your name (only aravind may revoke): ")
    record = gate.revoke(folder, reason=args.reason, approver=approver, now=clock())
    out(f"revoked {record['decision_id']} at {record['revoked_at']}: {record['reason']}")
    out("Every posting in it comes back in the next proposal.")
    return 0


def _status(args, ask, clock, out) -> int:
    now = clock()
    entries = gate.history(gate.APPROVALS)
    waiting, paused = gate.waiting_pool(gate.current_shortlist(), entries, now)
    report = gate.status_report(entries, now)
    if paused:
        out(PAUSED_LINE)
    out(f"proposals made: {report['proposals']}")
    out(f"attention budget: {report['budget']} postings per sitting ({report['budget_note']})")
    out("measured review minutes: " + (", ".join(str(m) for m in report["review_minutes"]) or "none yet"))
    out(f"waiting for a decision now: {len(waiting)}")
    for number, record in enumerate(waiting, 1):
        out(f"  {number}. {record['title']} ({record['_key']}), score {record['score']}")
    for status, label in STATUS_LABELS:
        out(f"postings {label}: {len(report['postings_by_status'].get(status, []))}")
    counts = report["outcomes"]
    out("outcomes recorded: " + ", ".join(f"{kind} {counts[kind]}" for kind in gate.OUTCOMES))
    for held in report["held_escalations"]:
        out(f"held: {held['posting']} waits for {held['waits_for']} (nobody is contacted in the course run)")
    for decision in gate.open_decisions(entries, now):
        out(f"open decision: {decision['decision_id']}, usable once before {decision['expires_at']}")
    for proposal_id in report["invalid_decisions"]:
        out(f"invalid decision record in {proposal_id}: it counts as no decision")
    return 0
