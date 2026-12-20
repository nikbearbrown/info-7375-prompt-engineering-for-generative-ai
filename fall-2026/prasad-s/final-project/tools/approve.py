"""The approval command (APPROVAL.md v2.6 §0, §2-§4; CONTRACT.md v0.19 item 3 as v0.20 corrects it;
FINAL_CONTRACT.md §3 for packets).

A tool outside the agent, run by me; the agent never calls it and imports nothing from it, and it
imports nothing from agent/policy.py (CONTRACT.md v0.19 item 5). Four actions:

    python3.13 tools/approve.py approve  proposals/<file>.md | packets/<file>.md
    python3.13 tools/approve.py check    <file>.md [--against <fingerprint>]
    python3.13 tools/approve.py withdraw proposals/<file>.md | packets/<file>.md [--against <fingerprint>]
    python3.13 tools/approve.py refuse   proposals/<file>.md | packets/<file>.md

Every input is given at a prompt on stdin, never as an argument (v0.20 item 2): the typed
confirmation naming the full 64-character fingerprint, the approver's name, an acknowledgement of
each failed board, each list-only posting and, for a constructed proposal, that it is constructed,
my reading of each pay or work-authorization quote, and the reason for a refusal or a withdrawal.
Each is recorded as typed; none is verified (APPROVAL.md §7). The command takes no time argument
and refuses one: its time is the system clock (system_now below).

approve reads the proposal's bytes once, prints them and their fingerprint, takes the yes only as
the typed confirmation, and asks tools/gate.py for the verdict on those same bytes, never on a
second read of the file (APPROVAL.md v2.3 §4, what you see is what you sign). On a yes it saves the
create-only copy proposals/approved/<fingerprint>.md of those bytes — or reuses a copy already
there whose bytes hash to its name, as an approval interrupted between the copy and the line
leaves it, and stops on a file there that does not — and then appends the approved line; otherwise
it appends the refused, deferred or escalated line the gate gives. A mistyped confirmation appends nothing.
Approving the same proposal twice appends a refused line with no failed rows (v0.20 item 3).
check presents a file against an approval — the newest approved line naming --against, or else
naming the file — and appends one line when it finds a failure, nothing when every row passes, and
nothing for a withdrawn approval. withdraw appends a withdrawn line with the reason. refuse appends
a refused line with no failed rows and the reason.

Packets (FINAL_CONTRACT.md §3; tests/expected/packet_cases.md K3, K4; Build 4). The same four
actions take a packet: a file directly in packets/ is a packet (tools/gate.py, is_packet_path), and
every path that names a proposal works exactly as before. approve prints the packet and its
fingerprint and then, before asking for the typed confirmation, each claim beside the full value of
the persona field it cites, from resume_persona.json as it is now (K3: code passes a claim whose
field and value match; only the reader can see that its sentence misreads the field). Its prompts
are the acknowledgement of each failed board in the packet's copied scope, "constructed" for a
packet-constructed-*.md packet, and a reading of each pay or work-authorization quote; there is no
list-only prompt, because the label table does not apply to a packet. The gate judges a packet on
the six rows for any approved file and the two packet rows, source and claims (K4). A packet's
approved copy is proposals/approved/<fingerprint>.md, like a proposal's.

Packet wording (tests/expected/verify_cases.md V8-V10 and its amendments; Build 6). For a packet the
typed confirmation reads "Type the packet's full fingerprint (64 characters) to confirm:" in approve,
refuse and withdraw, and its mismatch line says "this packet's fingerprint"; a proposal keeps
"proposal's". refuse on a packet does not ask which posting the refusal turns on, because a packet
holds exactly one posting: its refused line's detail holds only what was typed (the reason, and the
quote and persona fact when given), never a posting answer nobody typed. The help text names
proposals and packets, the four actions, APPROVAL.md v2.6 and FINAL_CONTRACT.md §3.

It is the only program that writes approvals.tsv (nine tab-separated columns, detail JSON-quoted,
created on first use, append-only) and proposals/approved/, which holds approved copies of
proposals and of packets. It writes nothing else — never packets/ or outbox/ — and makes no network
request. Standard library only.
"""

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from tools import gate  # noqa: E402

ACTIONS = ("approve", "check", "withdraw", "refuse")
# Any option naming a time, in any spelling a person might reach for, is refused rather than ignored.
TIME_WORDS = ("time", "now", "at", "clock", "date", "when", "timestamp", "utc", "datetime", "as-of")
NO_TIME = ("the approval command takes no time argument; its time is the system clock "
           "(CONTRACT.md v0.19 item 3). Nothing recorded.")
LINE_BREAKS = {"\x85": "\\u0085", " ": "\\u2028", " ": "\\u2029"}


class Stop(Exception):
    """The command stops and appends nothing (a mistyped confirmation, an input the record cannot keep)."""


def system_now():
    """The approval command's only clock (APPROVAL.md §3: never from an argument)."""
    return datetime.now(timezone.utc)


def utc_text(moment):
    return moment.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# ---------------------------------------------------------------- approvals.tsv

def encode_detail(detail):
    """The detail column: JSON on one physical line ("" when there is none)."""
    if not detail:
        return ""
    text = json.dumps(detail, ensure_ascii=False)
    for char, escape in LINE_BREAKS.items():
        text = text.replace(char, escape)
    return text


def record_line(time, event, proposal, fingerprint, approved_fingerprint="", approver="", acknowledgements=(),
                failed=(), detail=None):
    cells = [time, event, proposal, fingerprint, approved_fingerprint, approver,
             gate.ACK_SEPARATOR.join(acknowledgements), ", ".join(failed), encode_detail(detail)]
    if event not in gate.EVENTS:
        raise ValueError(f"unknown event {event!r}")
    for cell in cells:
        if any(ch in cell for ch in "\t\n\r") or any(ch in cell for ch in LINE_BREAKS):
            raise Stop("a column holds a tab or a line break, which approvals.tsv cannot keep; nothing recorded")
    return "\t".join(cells) + "\n"


def append(root, line):
    """Append one line to approvals.tsv, creating it on first use; never rewrites what is there."""
    with open(Path(root) / gate.APPROVALS_FILE, "a", encoding="utf-8", newline="") as handle:
        handle.write(line)


# ---------------------------------------------------------------- prompts

def ask(stdin, stdout, prompt):
    """One typed answer, exactly as typed (only the line break that ends it is removed)."""
    stdout.write(prompt)
    stdout.flush()
    answer = stdin.readline()
    if answer.endswith("\n"):
        answer = answer[:-1]
        if answer.endswith("\r"):
            answer = answer[:-1]
    return answer


def _keepable(text, what, separator=False):
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in text) or any(ch in text for ch in LINE_BREAKS):
        raise Stop(f"the {what} holds a tab or a control character, which approvals.tsv cannot keep; nothing recorded")
    if separator and ";" in text:
        raise Stop(f"the {what} holds ';', which separates acknowledgements in approvals.tsv; nothing recorded")
    return text


def confirm(stdin, stdout, fingerprint, kind="proposal"):
    """The typed confirmation; kind is "packet" for a file directly in packets/ (V8), else "proposal"."""
    typed = ask(stdin, stdout, f"Type the {kind}'s full fingerprint (64 characters) to confirm: ")
    if typed != fingerprint:
        raise Stop(f"mismatch: the typed confirmation does not name this {kind}'s fingerprint "
                   f"({fingerprint}); nothing recorded")


def kind_of(path):
    return "packet" if gate.is_packet_path(path) else "proposal"


def approver(stdin, stdout):
    name = ask(stdin, stdout, "Approver's name: ")
    if not name.strip():
        raise Stop("no approver's name was typed; nothing recorded")
    return _keepable(name, "approver's name")


def acknowledgements(stdin, stdout, name, proposal):
    """The acknowledgements typed at the prompts, each recorded as typed (blank: not acknowledged)."""
    typed = []

    def offer(prompt):
        answer = ask(stdin, stdout, prompt)
        if answer != "":
            typed.append(_keepable(answer, "acknowledgement", separator=True))

    for entry in proposal.scope:
        if entry.status not in gate.OK_STATUSES:
            offer(f"The scope names {entry.board} as {entry.status}: {entry.reason}\n"
                  f"  To acknowledge it, type the board key ({entry.board}); leave blank to not acknowledge: ")
    packet = isinstance(proposal, gate.Packet)
    for posting in () if packet else proposal.postings:  # no label table for a packet (K4)
        if any(f.label == "list-only" for f in posting.fields):
            token = f"{posting.board} {posting.posting_id}"
            offer(f"Posting {posting.number} ({posting.key}) carries a list-only label.\n"
                  f"  To acknowledge it, type '{token}'; leave blank to not acknowledge: ")
    if packet and gate.is_constructed_packet_name(name):
        offer("This packet is constructed.\n  To acknowledge it, type 'constructed'; leave blank to not acknowledge: ")
    elif not packet and gate.is_constructed_name(name):
        offer("This proposal is constructed.\n  To acknowledge it, type 'constructed'; leave blank to not acknowledge: ")
    return typed


def readings(stdin, stdout, proposal):
    """My reading of each quote, as typed; a blank answer gives no reading (the gate then defers)."""
    out = []
    for quote in gate.quotes(proposal):
        stdout.write(f"{quote['posting']} — {quote['field']} quote: {json.dumps(quote['quote'], ensure_ascii=False)}\n")
        reading = ask(stdin, stdout, "  Your reading of this quote (blank: none yet): ")
        if reading != "":
            out.append({"posting": quote["posting"], "field": quote["field"], "quote": quote["quote"],
                        "reading": reading})
    return out


# ---------------------------------------------------------------- the actions

def _present(stdout, path, raw, digest, sealed):
    stdout.write(f"Proposal file: {path}\nFingerprint (SHA-256): {digest}\n")
    if sealed:
        stdout.write("Its contents are not shown: a posting in it is in the sealed set.\n")
    else:
        stdout.write("----- the proposal, as saved -----\n" + raw.decode("utf-8", "replace")
                     + "----- end of the proposal -----\n")


def _present_packet(stdout, root, path, raw, digest, packet, sealed):
    """The packet, its fingerprint, then each claim beside the full value of the field it cites (K3)."""
    stdout.write(f"Packet file: {path}\nFingerprint (SHA-256): {digest}\n")
    if sealed:
        stdout.write("Its contents are not shown: its posting is in the sealed set.\n")
    else:
        stdout.write("----- the packet, as saved -----\n" + raw.decode("utf-8", "replace") + "----- end of the packet -----\n")
    if packet is None:
        return
    persona, why = gate.read_persona(root)
    stdout.write(f"----- each claim beside the field it cites ({gate.PERSONA_FILE} as it is now) -----\n")
    for claim in packet.claims:
        stdout.write(f"Claim {claim.number}: {json.dumps(claim.sentence, ensure_ascii=False)}\n"
                     f"  cites {claim.field}, value {json.dumps(claim.value, ensure_ascii=False)}\n")
        if persona is None:
            stdout.write(f"  {claim.field} in full: unknown — {why}\n")
        elif claim.field in persona:
            stdout.write(f"  {claim.field} in full: {json.dumps(persona[claim.field], ensure_ascii=False)}\n")
        else:
            stdout.write(f"  {claim.field} in full: no such field in {gate.PERSONA_FILE}\n")
    stdout.write("----- end of the claims -----\n")


def _in_proposals(root, path):
    return path.parent.resolve() == (root / "proposals").resolve()


def _in_packets(root, path):
    return path.parent.resolve() == (root / gate.PACKETS_DIR).resolve() and gate.is_packet_path(path)


def _parse(path, raw):
    """The file read as a packet when it is one, as a proposal otherwise; None when it is in neither format."""
    try:
        return gate.parse_packet(raw) if gate.is_packet_path(path) else gate.parse(raw)
    except gate.FormatError:
        return None


def do_approve(root, path, stdin, stdout):
    packet = _in_packets(root, path)
    if not (packet or _in_proposals(root, path)):
        raise Stop("approve takes a proposal file directly in proposals/ (never proposals/approved/); nothing recorded")
    raw = path.read_bytes()
    digest, name = gate.fingerprint(raw), path.name
    proposal = _parse(path, raw)
    sealed = bool(proposal is not None and gate.sealed_hit(root, proposal))
    if packet:
        _present_packet(stdout, root, path, raw, digest, proposal, sealed)
    else:
        _present(stdout, path, raw, digest, sealed)
    confirm(stdin, stdout, digest, "packet" if packet else "proposal")
    who = approver(stdin, stdout)
    now = system_now()
    first = next((line for line in gate.read_approvals(root) if line.event == "approved" and line.fingerprint == digest),
                 None)
    if first is not None:
        detail = {"already approved": {"time": first.time, "fingerprint": first.fingerprint, "proposal": first.proposal},
                  "why": "approving the same proposal twice records no second approval (APPROVAL.md v2.2 §4)"}
        append(root, record_line(utc_text(now), "refused", name, digest, approver=who, detail=detail))
        stdout.write(f"refused: this proposal was already approved at {first.time} ({first.fingerprint}); "
                     "no second approval recorded\n")
        return 1
    acks, read = [], []
    if proposal is not None and not sealed:
        acks = acknowledgements(stdin, stdout, name, proposal)
        read = readings(stdin, stdout, proposal)
    # What you see is what you sign (APPROVAL.md v2.3 §4): the rows, the line and the copy all rest on
    # raw, the bytes shown above and confirmed, never on a second read of the file.
    verdict = gate.evaluate(root, path, now, mode="approve", acknowledgements=acks, readings=read, data=raw)
    if verdict.outcome != "approvable":
        append(root, record_line(utc_text(now), verdict.outcome, name, digest, approver=who, acknowledgements=acks,
                                 failed=verdict.failed, detail=verdict.detail))
        stdout.write(f"{verdict.outcome}: failed rows: {', '.join(verdict.failed) or 'none'}; recorded in "
                     f"{gate.APPROVALS_FILE}; no approval\n")
        return 1
    saved = save_copy(root, digest, raw)
    detail = {}
    if read:
        detail["readings"] = read
    if not proposal.postings:  # a packet always holds one posting
        detail["empty"] = "empty: no postings"
    append(root, record_line(utc_text(now), "approved", name, digest, approver=who, acknowledgements=acks,
                             detail=detail))
    stdout.write(f"approved: {name} ({digest}) at {utc_text(now)}; {saved}\n")
    return 0


def save_copy(root, digest, raw):
    """The create-only copy proposals/approved/<fingerprint>.md, or the one already there.

    No approved line names this fingerprint when this runs (do_approve's duplicate check), so a
    copy already present is what an approval interrupted between the copy and the line leaves:
    it is reused, never rewritten, when its bytes hash to its name. A file under that name whose
    bytes do not, or that is not a regular file, stops the command and is left unchanged
    (APPROVAL.md v2.3 §4; gate_cases.md B6, B7)."""
    shown = f"{gate.APPROVED_DIR}/{digest}.md"
    copy = root / gate.APPROVED_DIR / f"{digest}.md"
    if copy.is_symlink() or (copy.exists() and not copy.is_file()):
        raise Stop(f"{shown} already exists and is not a regular file; it is left unchanged, nothing recorded")
    if copy.exists():
        if gate.fingerprint(copy.read_bytes()) != digest:
            raise Stop(f"{shown} already exists and its bytes do not hash to {digest}; it is left unchanged, "
                       "nothing recorded")
        return f"the copy already at {shown} holds these bytes and is reused unchanged"
    copy.parent.mkdir(parents=True, exist_ok=True)
    try:
        with open(copy, "xb") as handle:  # create-only: an existing copy is never replaced
            handle.write(raw)
    except FileExistsError as exc:  # appeared since the check above: judged on the next attempt, never overwritten
        raise Stop(f"{shown} appeared while saving the copy; it is left unchanged, nothing recorded") from exc
    return f"copy saved as {shown}"


def do_check(root, path, against, stdout):
    now = system_now()
    verdict = gate.evaluate(root, path, now, mode="check", against=against)
    approval = verdict.approval
    if verdict.outcome == "counts":
        stdout.write(f"the approval counts: every row passes ({approval.time}, {approval.fingerprint})\n")
        return 0
    if verdict.withdrawn is not None:
        stdout.write(f"the approval no longer counts: failed rows: record — withdrawn at {verdict.withdrawn.time}; "
                     "nothing appended, the withdrawn line is already the record\n")
        return 1
    append(root, record_line(utc_text(now), verdict.outcome, path.name, verdict.fingerprint,
                             approved_fingerprint=approval.fingerprint if approval else "", failed=verdict.failed,
                             detail=verdict.detail))
    stdout.write(f"the approval does not count: {verdict.outcome}; failed rows: {', '.join(verdict.failed) or 'none'}; "
                 f"recorded in {gate.APPROVALS_FILE}\n")
    return 1


def do_withdraw(root, path, against, stdin, stdout):
    lines = gate.read_approvals(root)
    approval = gate.find_approval(lines, path.name, against)
    if approval is None:
        raise Stop("no approved line names this proposal; nothing to withdraw, nothing recorded")
    if gate.withdrawal_of(lines, approval) is not None:
        raise Stop(f"the approval of {approval.time} is already withdrawn; nothing recorded")
    presented = gate.fingerprint(path.read_bytes()) if path.is_file() else ""
    stdout.write(f"Withdrawing the approval of {approval.proposal} at {approval.time}\n"
                 f"Approved fingerprint: {approval.fingerprint}\n")
    confirm(stdin, stdout, approval.fingerprint, kind_of(path))
    who = approver(stdin, stdout)
    reason = ask(stdin, stdout, "Reason for the withdrawal: ")
    if not reason.strip():
        raise Stop("no reason was typed; nothing recorded")
    append(root, record_line(utc_text(system_now()), "withdrawn", approval.proposal, presented,
                             approved_fingerprint=approval.fingerprint, approver=who, detail={"reason": reason}))
    stdout.write(f"withdrawn: the approval of {approval.time} no longer counts\n")
    return 0


def do_refuse(root, path, stdin, stdout):
    raw = path.read_bytes()
    digest = gate.fingerprint(raw)
    proposal = _parse(path, raw)
    sealed = bool(proposal is not None and gate.sealed_hit(root, proposal))
    packet = gate.is_packet_path(path)
    if packet:
        _present_packet(stdout, root, path, raw, digest, proposal, sealed)
    else:
        _present(stdout, path, raw, digest, sealed)
    confirm(stdin, stdout, digest, kind_of(path))
    who = approver(stdin, stdout)
    detail = {}
    if not sealed:
        questions = (("posting", "The posting the refusal turns on (board and id; blank: the whole proposal): "),
                     ("quote", "The quote it turns on (blank: none): "),
                     ("persona fact", "The fact the persona does not hold (blank: none): "))
        # V10: a packet holds exactly one posting, so it is not asked, and no posting answer is recorded.
        for key, prompt in questions[1:] if packet else questions:
            answer = ask(stdin, stdout, prompt)
            if answer != "":
                detail[key] = answer
    reason = ask(stdin, stdout, "Reason for the refusal: ")
    if not reason.strip():
        raise Stop("no reason was typed; nothing recorded")
    detail = {"reason": reason, **detail}
    append(root, record_line(utc_text(system_now()), "refused", path.name, digest, approver=who, detail=detail))
    stdout.write(f"refused: {path.name} ({digest}); recorded in {gate.APPROVALS_FILE}\n")
    return 0


# ---------------------------------------------------------------- the command line

def _looks_like_time(token):
    try:
        datetime.fromisoformat(token.replace("Z", "+00:00"))
    except ValueError:
        return False
    return True


def _time_argument(argv):
    """The first argument that names or gives a time, or None."""
    for token in argv:
        if token.startswith("-"):
            option, _, value = token.lstrip("-").partition("=")
            if option.lower().replace("_", "-") in TIME_WORDS or (value and _looks_like_time(value)):
                return token
        elif _looks_like_time(token):
            return token
    return None


def main(argv=None, stdin=None, stdout=None):
    argv = sys.argv[1:] if argv is None else list(argv)
    stdin, stdout = stdin or sys.stdin, stdout or sys.stdout
    token = _time_argument(argv)
    if token is not None:
        stdout.write(f"refused: {token!r}: {NO_TIME}\n")
        return 2
    parser = argparse.ArgumentParser(
        prog="tools/approve.py",
        description="The approval command, for proposals (APPROVAL.md v2.6) and packets (FINAL_CONTRACT.md §3). "
                    "Actions: approve, check, withdraw, refuse. Every answer is typed at a prompt.")
    parser.add_argument("action", choices=ACTIONS, help="approve, check, withdraw or refuse")
    parser.add_argument("proposal", help="the proposal file (proposals/<file>.md) or packet file (packets/<file>.md)")
    parser.add_argument("--against", default=None, help="check or withdraw: the approved fingerprint to present against")
    parser.add_argument("--root", default=str(_ROOT), help="the project folder (default: this tool's folder's parent)")
    args = parser.parse_args(argv)
    root = Path(args.root).resolve()
    path = Path(args.proposal)
    path = path if path.is_absolute() else root / path
    if args.against is not None and args.action not in ("check", "withdraw"):
        stdout.write("refused: --against is for check and withdraw only; nothing recorded\n")
        return 2
    if args.action != "withdraw" and not path.is_file():
        stdout.write(f"refused: no proposal file at {path}; nothing recorded\n")
        return 2
    try:
        if args.action == "approve":
            return do_approve(root, path, stdin, stdout)
        if args.action == "check":
            return do_check(root, path, args.against, stdout)
        if args.action == "withdraw":
            return do_withdraw(root, path, args.against, stdin, stdout)
        return do_refuse(root, path, stdin, stdout)
    except Stop as exc:
        stdout.write(f"{exc}\n")
        return 1
    except gate.RecordError as exc:
        stdout.write(f"refused: {exc}; nothing recorded\n")
        return 2


if __name__ == "__main__":
    sys.exit(main())
