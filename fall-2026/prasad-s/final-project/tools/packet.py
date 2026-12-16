"""The packet command (FINAL_CONTRACT.md §3; DECISIONS.md D7, D8; tests/expected/packet_cases.md K1, K2).

A tool outside the agent, run by me; the agent never calls it, and it imports nothing from
agent/policy.py. It builds one packet from one posting in an existing proposal plus my claims file:

    python3.13 tools/packet.py proposals/<file>.md --board <board key> --id <posting id> --claims <claims.tsv>

The proposal need not be approved first: the packet's own approval is what counts (K1), and the
packet records the proposal's fingerprint, which approval and handoff check again (tools/gate.py's
source row).

It refuses, writing nothing, in this order:
  1. a missing or unknown argument (argparse, exit status 2);
  2. the proposal is not a regular file directly in proposals/ (never proposals/approved/);
  3. the proposal is not in APPROVAL.md §1's fixed format (tools/gate.py's parse);
  4. the board and id are in a sealed set: the final's or JS3's v2, the same sets score_posting
     refuses, read through tools/filter_run.py's read_sealed with every rank recomputed. The
     refusal never prints the id; a sealed set that cannot be read refuses too;
  5. the proposal holds no posting with that board and id (the id is not repeated);
  6. resume_persona.json cannot be read;
  7. the claims file fails K2: it is unreadable or not UTF-8; it holds fewer than 1 or more than 5
     claims; or a line is not three tab-separated columns (a stray tab gives four), or is empty, or
     its claim fails tools/gate.py's claim_problem (no field, an unknown field, no value, no
     sentence, or a value that is not exactly one entry of the field, or 3 for max_years_required;
     joined lists are refused). Every bad line is named with its number; no line is ever trimmed;
  8. packets/ exists but is not a plain folder, or the packet's name is taken (create-only).

The claims file: one claim per line, three tab-separated columns — the field, the exact value cited,
my sentence — no header line, and only the file's last line break allowed. I write it by hand (D8).

The packet is packets/packet-<k>.md, or packets/packet-constructed-<k>.md when the proposal is
constructed (its name is proposal-constructed-*.md and its header carries the constructed clock);
k is the next free number across both kinds, and the file is created with mode "x", so two packets
never share a name and none is overwritten. Its bytes, in this fixed order:

    Packet: <its name>
    Produced by: the packet command (tools/packet.py), from proposals/<proposal>
    Source proposal: <proposal>
    Source fingerprint: <the proposal's SHA-256>
    Observation time: <the proposal's line, unchanged: its observation time or constructed clock>
    Constructed: yes — built from a constructed proposal        (or: Constructed: no)
    Scope: <the proposal's Scope lines, unchanged>

    ## Posting
    <the posting's field lines, copied byte for byte from the proposal>

    ## Claims
    Claim <n> cites: <field>
    Claim <n> value: <JSON string>
    Claim <n> sentence: <JSON string>

Posting text stays JSON-quoted on one line, as the proposal had it; a claim's value and sentence are
JSON-quoted too (agent/proposal.py's quoted), so no text can start a line of its own.

It reads the proposal, the two sealed id files (only to answer whether the posting is in them), the
persona and the claims file; it writes one file in packets/ and nothing else, never approvals.tsv,
and makes no network request. Standard library only.
"""

import argparse
import hashlib
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from agent import proposal as P  # noqa: E402  (imports only json and re)
from tools import filter_run, gate  # noqa: E402

PACKETS_DIR = gate.PACKETS_DIR
SEALED = "refused: this posting is in a sealed set (SEAL.md: the final's set or JS3's held-out set); nothing written"
COLUMNS = 3


class PacketError(Exception):
    """The command stops before writing anything."""


def proposal_path(root, given):
    path = Path(given)
    path = path if path.is_absolute() else root / path
    proposals = (root / gate.PROPOSALS_DIR).resolve()
    if path.is_symlink() or not path.is_file() or path.resolve().parent != proposals:
        raise PacketError(f"no proposal file directly in {gate.PROPOSALS_DIR}/ at {given} "
                          f"(never {gate.PROPOSALS_DIR}/approved/); nothing written")
    return path


def read_claims(path, persona):
    """[(field, value, sentence)] from my claims file, or PacketError naming every bad line (K2)."""
    try:
        text = Path(path).read_bytes().decode("utf-8")
    except OSError as exc:
        raise PacketError(f"cannot read the claims file {path} ({type(exc).__name__}); nothing written") from exc
    except UnicodeDecodeError as exc:
        raise PacketError(f"the claims file {path} is not UTF-8; nothing written") from exc
    lines = text[:-1].split("\n") if text.endswith("\n") else text.split("\n")
    if lines == [""]:
        lines = []
    claims, problems = [], []
    for number, line in enumerate(lines, start=1):
        cells = line.split("\t")
        if line == "":
            problems.append(f"line {number}: an empty line; every line is one claim")
            continue
        if len(cells) != COLUMNS:
            problems.append(f"line {number}: {len(cells)} tab-separated columns, not {COLUMNS} "
                            "(the field, the exact value cited, the sentence)")
            continue
        problem = gate.claim_problem(cells[0], cells[1], cells[2], persona)
        if problem:
            problems.append(f"line {number}: {problem}")
        claims.append(tuple(cells))
    if not lines:
        problems.insert(0, f"no claims: the file holds 0; a packet holds {gate.CLAIMS_MIN} to {gate.CLAIMS_MAX}")
    elif len(lines) > gate.CLAIMS_MAX:
        problems.insert(0, f"{len(lines)} claims; a packet holds {gate.CLAIMS_MIN} to {gate.CLAIMS_MAX}")
    if problems:
        raise PacketError("\n".join(f"refused: claims file {path} {p}" if p.startswith("line ") else
                                    f"refused: claims file {path}: {p}" for p in problems) + "\nnothing written")
    return claims


def next_name(folder, constructed):
    taken = []
    if folder.is_dir():
        for entry in folder.iterdir():
            stem = entry.name[:-3] if entry.name.endswith(".md") else ""
            number = stem.rsplit("-", 1)[-1]
            if stem.startswith("packet-") and number.isdigit():
                taken.append(int(number))
    k = max(taken, default=0) + 1
    return f"packet-constructed-{k}.md" if constructed else f"packet-{k}.md"


def render(name, source, source_fingerprint, proposal, block_lines, claims):
    constructed = gate.is_constructed_name(source) and proposal.constructed_header
    header = [f"Packet: {name}", f"Produced by: the packet command (tools/packet.py), from {gate.PROPOSALS_DIR}/{source}",
              f"Source proposal: {source}", f"Source fingerprint: {source_fingerprint}",
              f"Observation time: {proposal.observation_text}",
              f"Constructed: {gate.CONSTRUCTED_YES if constructed else gate.CONSTRUCTED_NO}",
              *(s.text for s in proposal.scope)]
    out = header + ["", "## Posting", *block_lines, "", "## Claims"]
    for number, (cites, value, sentence) in enumerate(claims, start=1):
        out += [f"Claim {number} cites: {cites}", f"Claim {number} value: {P.quoted(value)}",
                f"Claim {number} sentence: {P.quoted(sentence)}"]
    return "\n".join(out) + "\n"


def build(root, given, board, posting_id, claims_file):
    """(path, sha256) of the packet created, or PacketError before anything is written."""
    path = proposal_path(root, given)
    raw = path.read_bytes()
    try:
        proposal = gate.parse(raw)
    except gate.FormatError as exc:
        raise PacketError(f"{gate.PROPOSALS_DIR}/{path.name} is not in APPROVAL.md §1's fixed format: {exc}; "
                          "nothing written") from exc
    try:
        sealed = filter_run.read_sealed(root)
    except filter_run.FilterRunError as exc:
        raise PacketError(f"cannot read the sealed sets, so nothing is built: {exc}; nothing written") from exc
    if (board, posting_id) in sealed:
        raise PacketError(SEALED[len("refused: "):])
    found = next((p for p in proposal.postings if (p.board, p.posting_id) == (board, posting_id)), None)
    if found is None:
        raise PacketError(f"{gate.PROPOSALS_DIR}/{path.name} holds no posting with that board key and id; "
                          "nothing written")
    persona, why = gate.read_persona(root)
    if persona is None:
        raise PacketError(f"{why}; nothing written")
    claims = read_claims(claims_file, persona)
    # The posting's field lines, byte for byte as the proposal holds them (its "## Posting n" line is not copied).
    blocks = raw.decode("utf-8")[:-1].split("\n\n")[1:]
    block_lines = blocks[found.number - 1].split("\n")[1:]
    folder = root / PACKETS_DIR
    if folder.is_symlink() or (folder.exists() and not folder.is_dir()):
        raise PacketError(f"{PACKETS_DIR}/ is not a plain folder; nothing written")
    constructed = gate.is_constructed_name(path.name) and proposal.constructed_header
    name = next_name(folder, constructed)
    text = render(name, path.name, gate.fingerprint(raw), proposal, block_lines, claims)
    folder.mkdir(exist_ok=True)
    try:
        with open(folder / name, "x", encoding="utf-8", newline="") as handle:  # create-only (K1)
            handle.write(text)
    except FileExistsError as exc:
        raise PacketError(f"{PACKETS_DIR}/{name} already exists and is never overwritten; nothing written") from exc
    return folder / name, hashlib.sha256(text.encode("utf-8")).hexdigest()


def main(argv=None, stdout=None):
    stdout = stdout or sys.stdout
    parser = argparse.ArgumentParser(prog="tools/packet.py", description="The packet command (FINAL_CONTRACT.md §3).")
    parser.add_argument("proposal", help="the proposal file, directly in proposals/")
    parser.add_argument("--board", required=True, help="the posting's board key, as the proposal writes it")
    parser.add_argument("--id", required=True, dest="posting_id", help="the posting's id")
    parser.add_argument("--claims", required=True, help="my claims file: field, value, sentence, tab-separated")
    parser.add_argument("--root", default=str(_ROOT), help="the project folder (default: this tool's folder's parent)")
    args = parser.parse_args(sys.argv[1:] if argv is None else argv)
    root = Path(args.root).resolve()
    try:
        path, digest = build(root, args.proposal, args.board, args.posting_id, args.claims)
    except PacketError as exc:
        message = str(exc)
        stdout.write((message if message.startswith("refused: ") else f"refused: {message}") + "\n")
        return 2
    stdout.write(f"created {PACKETS_DIR}/{path.name} (sha256 {digest})\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
