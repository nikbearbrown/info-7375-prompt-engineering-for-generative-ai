"""The interactive approval prompt (APPROVAL.md §2 "How I give approval").

Live only. Refuses unless stdin and stdout are terminals, and refuses any auto-approval flag
or environment variable. Refuses to ask about a packet that already fails the machine checks
(it shows the blockers instead), or one over the attention budget. Shows the proposal ID,
revision, destination, observation dates, status and sponsorship evidence, location checks,
the exact output bytes and the 30-minute lifetime, blockers first. Reads one line:
  exactly "APPROVE <full 64-hex fingerprint>"  -> approve (record written, input mode interactive-terminal)
  exactly "NO"                                 -> my no (recorded separately, never executable)
  anything else, empty, end of input, timeout  -> later / no decision (recorded, never executable)
It never re-prompts.
"""

import os
import select
import time

from . import (APPROVAL_LIFETIME_SECONDS, INTERACTIVE_TERMINAL, LIVE, SILENCE_LABEL)
from .approval import confirmation_for, create_record, record_non_approval
from .attention import Session
from .clock import format_utc
from .decision import reason

AUTO_FLAGS = ("--yes", "-y", "--auto-approve", "--approve", "--assume-yes", "--non-interactive", "--batch",
              "--force")
AUTO_ENV = ("JS5_AUTO_APPROVE", "JS5_APPROVE", "CI")


class PromptRefused(Exception):
    """The prompt will not run: not a terminal, an auto flag, a non-live packet, etc."""


def refusal_reasons(packet: dict, stdin, stdout, argv, environ) -> list[str]:
    out = []
    if packet["body"]["mode"] != LIVE:
        out.append("the interactive prompt is for live packets; seeded tests use synthetic_decide")
    try:
        tty_in = stdin.isatty()
    except (AttributeError, ValueError):
        tty_in = False
    try:
        tty_out = stdout.isatty()
    except (AttributeError, ValueError):
        tty_out = False
    if not tty_in:
        out.append("stdin is not a terminal (piped or redirected input cannot approve)")
    if not tty_out:
        out.append("stdout is not a terminal")
    flags = [a for a in argv if a in AUTO_FLAGS or a.split("=")[0] in AUTO_FLAGS]
    if flags:
        out.append(f"auto-approval flag(s) {flags} are refused")
    env = [k for k in AUTO_ENV if environ.get(k)]
    if env:
        out.append(f"auto-approval environment variable(s) {env} are refused")
    return out


def render(packet: dict, now) -> str:
    body = packet["body"]
    machine = packet["machine_decision"]
    lines = []
    blockers = [r for r in machine["reasons"]]
    lines.append("=" * 78)
    if blockers:
        lines.append(f"BLOCKERS FIRST - machine decision: {machine['decision'].upper()}")
        for r in blockers:
            lines.append(f"  [{r['decision']}] {r['code']}: {r.get('posting', '(proposal)')}: {r['detail']}")
    else:
        lines.append("Blockers: none. Every machine check passed.")
    lines.append("=" * 78)
    lines.append(f"Proposal ID : {body['proposal_id']}")
    lines.append(f"Revision    : {body['revision']}")
    lines.append(f"Run ID      : {body['run_id']}")
    lines.append(f"Mode        : {body['mode']}  (live = real saved evidence; this is a DATED SNAPSHOT, not current)")
    lines.append(f"Action      : {body['action']} (create the file once; never overwrite)")
    lines.append(f"Destination : {body['destination']}")
    lines.append(f"Persona     : {body['persona']['path']} sha256 {body['persona']['sha256']}")
    lines.append(f"Hashes      : build {body['hashes']['build']}")
    lines.append(f"              filter {body['hashes']['filter']}  normalizer {body['hashes']['normalizer']}")
    lines.append(f"              gate {body['hashes']['gate']}")
    lines.append(f"Git         : {packet.get('git')}")
    lines.append(f"Postings    : {len(body['postings'])}")
    for p in body["postings"]:
        sp, st, loc = p.get("sponsorship") or {}, p.get("status") or {}, p.get("location_check") or {}
        lines.append("-" * 78)
        lines.append(f"  {p['provider']}/{p['board']} {p['id']}  {p.get('title')!r}")
        lines.append(f"  URL       : {p.get('url')}")
        lines.append(f"  Text      : observed {p['text_source'].get('observed_at')} UTC from {p['text_source'].get('path')}")
        lines.append(f"              sha256 {p['text_source'].get('sha256')}")
        lines.append(f"  Status    : {st.get('value')} observed {st.get('observed_at')} ({st.get('source')}){'; ' + st['note'] if st.get('note') else ''}")
        lines.append(f"  Location  : {p.get('locations')} | {loc.get('field')} = {loc.get('value')} -> {loc.get('outcome')}")
        lines.append(f"  Filter    : {p['filter']['mode']} gates "
                     + " ".join(f"{g}={v['result']}" for g, v in p["filter"]["gates"].items())
                     + f" score={p['filter']['score']}")
        lines.append(f"  Sponsor   : {sp.get('assessment')} (G5 {sp.get('g5', {}).get('result')}; "
                     f"{sp.get('g5_comparison', {}).get('note')})")
        if sp.get("quote"):
            lines.append(f"              @{sp.get('offset')}: “{sp.get('quote')}”")
        if sp.get("assessment") == "unknown/silent":
            lines.append(f"              {SILENCE_LABEL}")
    lines.append("-" * 78)
    lines.append("Exact output bytes (sha256 " + body["output_sha256"] + "):")
    lines.append(packet["output_text"] or "")
    lines.append("=" * 78)
    lines.append(f"Fingerprint : {packet['fingerprint']}")
    lines.append(f"Approval lifetime: {APPROVAL_LIFETIME_SECONDS // 60} minutes after your recorded yes "
                 f"(shown at {format_utc(now)}).")
    lines.append("Type exactly:  APPROVE <full 64-character fingerprint>   to approve")
    lines.append("Type exactly:  NO   to refuse.  Anything else, or no answer, is recorded as later.")
    return "\n".join(lines) + "\n"


def _read_line(stdin, timeout_s: float) -> str | None:
    try:
        ready, _, _ = select.select([stdin], [], [], timeout_s)
    except (ValueError, OSError, TypeError):
        ready = [stdin]
    if not ready:
        return None
    line = stdin.readline()
    if line == "":
        return None
    return line.rstrip("\r\n")


def interactive_review(root, packet: dict, session_id: str, *, stdin, stdout, argv, environ=None, clock,
                       timeout_s: float | None = None) -> dict:
    """Show the packet and record exactly one decision. Raises PromptRefused if it may not run."""
    environ = os.environ if environ is None else environ
    problems = refusal_reasons(packet, stdin, stdout, argv, environ)
    if clock.synthetic:
        problems.append("the live prompt uses the system clock")
    if problems:
        raise PromptRefused("; ".join(problems))
    machine = packet["machine_decision"]
    session = Session(root, LIVE, session_id)
    keys = [p["key"] for p in packet["body"]["postings"]]
    if machine["decision"] != "allow":
        # Not asked to approve a packet that fails the machine checks. Escalations are shown
        # once per posting per session; anything still unresolved defers.
        shown = []
        for r in machine["reasons"]:
            key = r.get("posting")
            if r["decision"] == "escalate" and key and session.escalation_allowed(key):
                session.record_escalation(key)
                shown.append(r)
        session.save()
        stdout.write(render(packet, clock.now()).split("Type exactly")[0])
        stdout.write(f"\nNot asking for approval: machine decision is {machine['decision']}.\n")
        return {"decision": "not-asked", "machine_decision": machine["decision"], "escalations_shown": shown}
    budget = session.check_can_show(packet["fingerprint"], keys)
    if budget:
        stdout.write("Not asking for approval: attention budget reached; this proposal defers.\n")
        for r in budget:
            stdout.write(f"  {r['detail']}\n")
        return {"decision": "deferred-by-budget", "reasons": budget}
    shown_at = clock.now()
    session.record_shown(packet["fingerprint"], keys, shown_at)
    session.save()
    displayed = render(packet, shown_at)
    stdout.write(displayed)
    stdout.write("> ")
    stdout.flush()
    started = time.monotonic()
    wait = min(timeout_s if timeout_s is not None else session.remaining_review_seconds(),
               session.remaining_review_seconds())
    entered = _read_line(stdin, wait)
    elapsed = time.monotonic() - started
    at = clock.now()
    transcript = displayed + "> " + ("<no answer>" if entered is None else entered) + "\n"
    if entered is not None and entered == confirmation_for(packet["fingerprint"]):
        # Re-check the fingerprint we are about to bind before writing the yes.
        from . import canonical
        if canonical.fingerprint(packet["body"]) != packet["fingerprint"]:
            raise PromptRefused("packet changed while displayed")
        rel = create_record(root, packet, input_mode=INTERACTIVE_TERMINAL, confirmation=entered, decided_at=at,
                            displayed=displayed, transcript=transcript, session_id=session_id)
        session.record_decision(packet["fingerprint"], "approve", at, elapsed)
        session.save()
        stdout.write(f"Recorded APPROVE at {format_utc(at)}; expires 30 minutes later. Record: {rel}\n")
        return {"decision": "approve", "record": rel}
    decision = "no" if entered == "NO" else "later"
    rel = record_non_approval(root, packet, decision, input_mode=INTERACTIVE_TERMINAL, entered=entered, at=at,
                              session_id=session_id, displayed=displayed, transcript=transcript)
    session.record_decision(packet["fingerprint"], decision, at, elapsed)
    session.save()
    stdout.write(f"Recorded {decision.upper()} (not an approval). Record: {rel}\n")
    return {"decision": decision, "record": rel}


__all__ = ["interactive_review", "PromptRefused", "refusal_reasons", "render", "reason"]
