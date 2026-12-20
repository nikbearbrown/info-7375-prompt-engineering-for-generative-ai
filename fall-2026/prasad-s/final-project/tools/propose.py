"""The proposal tool (APPROVAL.md v2.2 §1, §6; CONTRACT.md v0.19 item 4).

A tool outside the agent that builds the proposals no run writes, in APPROVAL.md §1's fixed format
(agent/proposal.py, the format's writer, which imports nothing but json and re):

    python3.13 tools/propose.py p1 --shortlist <shortlist.tsv> --justifications <justifications.tsv>
    python3.13 tools/propose.py constructed --postings <postings.json> --clock <UTC time>
    python3.13 tools/propose.py split proposals/<file>.md

p1 builds proposals/proposal-js3.md from a shortlist shaped like JS3's (output/filter_v2_*/
shortlist.tsv and justifications.tsv) and the corpus files it was judged on, read where they live
and checked against vault/corpus_manifest.tsv before anything is built, as tools/filter_run.py reads
them. Its entries carry no S5 labels, since S5 postdates JS3, and none are retrofitted: every
label is "no label". Its observation time is the earliest fetch time (utc_time) among the corpus
files in its scope. It names no state version: it was built by this tool, not by a run.

constructed builds proposals/proposal-constructed-<k>.md, k the next free number, from constructed
postings it is given (a JSON file inside the project folder, named in the scope as the seed with its
SHA-256), every label "constructed", its clock the --clock given, labeled constructed.

split writes the parts of an over-budget proposal (more than §6's cap of ten postings):
proposal-v<N>-part<k>.md or proposal-constructed-<k>-part<j>.md, each holding at most ten postings
in the original's F8 order, each keeping the original's header — its state, observation time or
labeled clock, scope and exit — with its own name and a Produced by line naming the original. Each
posting block is copied byte for byte apart from its number. The original is not touched.

It is the only program that takes a clock argument, and it refuses one for anything but a
constructed proposal. It creates files exclusively in proposals/, never in proposals/approved/,
and never overwrites one; it writes nothing else, never approvals.tsv, and makes no network
request. It imports nothing from agent/policy.py (CONTRACT.md v0.19 item 5). Standard library only.
"""

import argparse
import hashlib
import json
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from agent import adapters  # noqa: E402  (imports only agent.errors and agent.state)
from agent import proposal as P  # noqa: E402  (imports only json and re)
from tools import gate  # noqa: E402

MANIFEST = "vault/corpus_manifest.tsv"
P1_NAME = "proposal-js3.md"
NO_LABEL = P.NO_LABEL
P1_STATE = "none — built by the proposal tool, not by a run"
P1_EXIT = "none — no run (built by the proposal tool)"
P1_LIVENESS = "not checked: JS3's shortlist made no liveness claim, and S5 postdates JS3"
CONSTRUCTED_STATE = "none — constructed"
CONSTRUCTED_EXIT = "none — no run (built by the proposal tool, constructed)"
CONSTRUCTED_LIVENESS = "constructed: no board was asked whether this posting is live"
SET_BY = "the proposal tool"
NO_CLOCK = "a clock is accepted only for a constructed proposal (CONTRACT.md v0.19 item 4); nothing written"
APPROVED_ONLY = ("proposals/approved/ holds only the approval command's copies (CONTRACT.md v0.19 item 4); "
                 "nothing written")


class ProposeError(Exception):
    """The tool stops before writing anything."""


# ---------------------------------------------------------------- writing

def target(root, out, default_name):
    """The path a proposal is created at: a new file directly in proposals/, never under proposals/approved/."""
    proposals = (root / P.PROPOSALS_DIR).resolve()
    path = Path(out) if out else proposals / default_name
    path = (path if path.is_absolute() else root / path).resolve()
    approved = proposals / "approved"
    if path == approved or approved in path.parents:
        raise ProposeError(APPROVED_ONLY)
    if path.parent != proposals:
        raise ProposeError("a proposal is created directly in proposals/; nothing written")
    if path.exists():
        raise ProposeError(f"proposals/{path.name} already exists and is never overwritten; nothing written")
    return path


def create(path, text):
    path.parent.mkdir(exist_ok=True)
    with open(path, "x", encoding="utf-8", newline="") as handle:  # create-only (GATE.md v0.7 §5)
        handle.write(text)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _rel(root, path):
    try:
        return Path(path).resolve().relative_to(root).as_posix()
    except ValueError as exc:
        raise ProposeError(f"{path} is outside the project folder, so the scope row could not recompute its "
                           "SHA-256; nothing written") from exc


def _tsv(path):
    try:
        lines = Path(path).read_text(encoding="utf-8").splitlines()
    except OSError as exc:
        raise ProposeError(f"cannot read {path} ({type(exc).__name__}); nothing written") from exc
    if not lines:
        raise ProposeError(f"{path} is empty; nothing written")
    header = lines[0].split("\t")
    rows = []
    for number, line in enumerate(lines[1:], start=2):
        if not line:
            continue
        cells = line.split("\t")
        if len(cells) != len(header):
            raise ProposeError(f"{path} line {number}: expected {len(header)} columns; nothing written")
        rows.append(dict(zip(header, cells)))
    return rows


# ---------------------------------------------------------------- P1

def read_corpus(root):
    """[(board, rel path, utc text, utc datetime, bytes, sha256)] once every file matches the manifest."""
    rows = _tsv(root / MANIFEST)
    if rows and not {"path", "board_key", "utc_time", "sha256"} <= set(rows[0]):
        raise ProposeError(f"{MANIFEST}: the header lacks path, board_key, utc_time and sha256; nothing written")
    files, problems = [], []
    for row in rows:
        try:
            raw = (root / row["path"]).read_bytes()
        except OSError:
            problems.append(f"{row['path']}: missing or unreadable")
            continue
        digest = hashlib.sha256(raw).hexdigest()
        if digest != row["sha256"].lower():
            problems.append(f"{row['path']}: SHA-256 does not match {MANIFEST}")
        moment = gate._time(row["utc_time"])
        if moment is None:
            problems.append(f"{row['path']}: its utc_time is not a UTC time")
        files.append((row["board_key"], row["path"], row["utc_time"], moment, raw, digest))
    if problems:
        raise ProposeError("corpus check failed, nothing built: " + "; ".join(problems))
    return files


def build_p1(root, shortlist, justifications, out=None):
    path = target(root, out, P1_NAME)
    files = read_corpus(root)
    latest = {}
    for board, rel, _text, moment, raw, _sha in sorted(files, key=lambda f: f[3]):  # the latest copy wins
        ats = board.split(":", 1)[0]
        if ats not in adapters.ADAPTERS:
            raise ProposeError(f"unknown ATS in a board key: {rel}; nothing written")
        try:
            for posting in adapters.ADAPTERS[ats](raw):
                latest[(board, posting["posting_id"])] = posting
        except adapters.UnexpectedShape as exc:
            raise ProposeError(f"corpus file is not the board's job list: {rel}; nothing written") from exc
    claims = {}
    for row in _tsv(justifications):
        claims.setdefault((row["board_key"], row["id"]), []).append((int(row["claim_no"]), row["claim"]))
    blocks = []
    for row in sorted(_tsv(shortlist), key=lambda r: int(r["position"])):  # JS3 wrote them in F8 order
        key = (row["board_key"], row["id"])
        if key not in latest:
            raise ProposeError(f"a shortlisted posting is in no corpus file (position {row['position']}); nothing written")
        posting = latest[key]
        location = posting.get("location") or {}
        lines = [(NO_LABEL, text) for _, text in sorted(claims.get(key, []))]
        block = P.posting_block(row["board_key"], row["id"], (NO_LABEL, P1_LIVENESS),
                                (NO_LABEL, posting.get("title")), (NO_LABEL, posting.get("absolute_url")),
                                (NO_LABEL, location.get("name") if isinstance(location, dict) else None), lines,
                                (NO_LABEL, None), (NO_LABEL, None))
        # JS3 made no pay or work-authorization claim: "not stated" would be a claim it never made.
        block[-2] = f"Pay [{NO_LABEL}]: not produced — JS3's shortlist made no pay claim"
        block[-1] = f"Work authorization [{NO_LABEL}]: not produced — JS3's shortlist made no work-authorization claim"
        blocks.append(block)
    boards = list(dict.fromkeys(board for board, *_ in files))
    scope = [P.scope_line(board, "ok", [("response", rel, sha) for b, rel, _t, _m, _r, sha in files if b == board])
             for board in boards]
    earliest = min(files, key=lambda f: f[3])[2]
    text = P.render(path.name, f"the proposal tool (tools/propose.py p1), from JS3's shortlist {_rel(root, shortlist)} "
                    f"and its justifications {_rel(root, justifications)}", P1_STATE, P.observation_line(time=earliest),
                    scope, P1_EXIT, blocks)
    return path, create(path, text)


# ---------------------------------------------------------------- constructed

def build_constructed(root, postings_file, clock, out=None):
    moment = gate._time(clock)
    if moment is None:
        raise ProposeError("--clock must be a UTC time with its offset, such as 2026-12-05T10:00:00Z; nothing written")
    names = [p.name for p in (root / P.PROPOSALS_DIR).iterdir()] if (root / P.PROPOSALS_DIR).is_dir() else []
    path = target(root, out, P.next_constructed_name(names))
    if not gate.is_constructed_name(path.name):
        raise ProposeError("a constructed proposal is named proposal-constructed-<k>.md; nothing written")
    rel = _rel(root, postings_file)
    raw = Path(postings_file).read_bytes()
    try:
        given = json.loads(raw)["postings"]
    except (ValueError, KeyError, TypeError) as exc:
        raise ProposeError(f"{rel} is not a constructed postings file ({{\"postings\": [...]}}); nothing written") from exc
    label = P.CONSTRUCTED
    ordered = sorted(given, key=lambda p: (-p.get("score", 0), p["board"], str(p["id"])))  # F8 order
    blocks = [P.posting_block(p["board"], str(p["id"]), (label, p.get("liveness", CONSTRUCTED_LIVENESS)),
                              (label, p.get("title")), (label, p.get("url")), (label, p.get("location")),
                              [(label, line) for line in p.get("lines", [])],
                              (label, p.get("pay", P.NOT_STATED)), (label, p.get("work_authorization", P.NOT_STATED)))
              for p in ordered]
    digest = hashlib.sha256(raw).hexdigest()
    boards = list(dict.fromkeys(p["board"] for p in ordered)) or ["constructed"]
    scope = [P.scope_line(board, "constructed", [("seed", rel, digest)]) for board in boards]
    text = P.render(path.name, "the proposal tool (tools/propose.py constructed), from constructed postings",
                    CONSTRUCTED_STATE, P.observation_line(clock=clock, set_by=SET_BY), scope, CONSTRUCTED_EXIT, blocks)
    return path, create(path, text)


# ---------------------------------------------------------------- split

def part_name(name, number):
    stem = name[:-3] if name.endswith(".md") else name
    return f"{stem}-part{number}.md"


def split(root, proposal_path):
    raw = Path(proposal_path).read_bytes()
    try:
        proposal = gate.parse(raw)
    except gate.FormatError as exc:
        raise ProposeError(f"not in APPROVAL.md §1's fixed format: {exc}; nothing written") from exc
    if len(proposal.postings) <= gate.CAP:
        raise ProposeError(f"{len(proposal.postings)} postings is within the cap of {gate.CAP}; nothing to split")
    text = raw.decode("utf-8")
    header, *blocks = text.split("\n\n")
    header_lines = header.split("\n")
    blocks = [block.rstrip("\n").split("\n")[1:] for block in blocks]  # the field lines, without "## Posting n"
    chunks = [blocks[i:i + gate.CAP] for i in range(0, len(blocks), gate.CAP)]
    original = Path(proposal_path).name
    targets = [target(root, None, part_name(original, number)) for number in range(1, len(chunks) + 1)]
    out = []
    for number, (path, chunk) in enumerate(zip(targets, chunks), start=1):
        lines = [f"Proposal: {path.name}",
                 f"Produced by: the proposal tool (tools/propose.py split), part {number} of {len(chunks)} of {original} "
                 f"(fingerprint {gate.fingerprint(raw)}), which was produced by {proposal.produced_by}"]
        lines += header_lines[2:]
        part = "\n".join(lines) + "\n"
        for index, block in enumerate(chunk, start=1):
            part += "\n" + "\n".join([f"## Posting {index}", *block]) + "\n"
        out.append((path, part))
    return [(path, create(path, part)) for path, part in out]


# ---------------------------------------------------------------- the command line

def main(argv=None, stdout=None):
    stdout = stdout or sys.stdout
    parser = argparse.ArgumentParser(prog="tools/propose.py", description="The proposal tool (APPROVAL.md v2.2 §1, §6).")
    parser.add_argument("build", choices=("p1", "constructed", "split"))
    parser.add_argument("proposal", nargs="?", help="split: the proposal to split")
    parser.add_argument("--shortlist")
    parser.add_argument("--justifications")
    parser.add_argument("--postings")
    parser.add_argument("--clock", help="constructed only: the proposal's clock, labeled constructed")
    parser.add_argument("--out", help="the file to create, directly in proposals/")
    parser.add_argument("--root", default=str(_ROOT), help="the project folder (default: this tool's folder's parent)")
    args = parser.parse_args(sys.argv[1:] if argv is None else argv)
    root = Path(args.root).resolve()
    try:
        if args.clock is not None and args.build != "constructed":
            raise ProposeError(NO_CLOCK)
        if args.out is not None:
            target(root, args.out, "")  # an approved/ target is refused before anything is read
        if args.build == "p1":
            if not (args.shortlist and args.justifications):
                raise ProposeError("p1 needs --shortlist and --justifications; nothing written")
            written = [build_p1(root, Path(args.shortlist), Path(args.justifications), args.out)]
        elif args.build == "constructed":
            if args.clock is None or not args.postings:
                raise ProposeError("constructed needs --postings and --clock; nothing written")
            written = [build_constructed(root, Path(args.postings), args.clock, args.out)]
        else:
            if not args.proposal or args.out is not None:
                raise ProposeError("split takes one proposal and names its own parts; nothing written")
            path = Path(args.proposal)
            written = split(root, path if path.is_absolute() else root / path)
    except ProposeError as exc:
        stdout.write(f"refused: {exc}\n")
        return 2
    for path, digest in written:
        stdout.write(f"created {P.PROPOSALS_DIR}/{path.name} (sha256 {digest})\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
