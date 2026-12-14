"""The approval predicate (APPROVAL.md v2.2 §3, §4, §6; CONTRACT.md v0.19 item 2).

evaluate() tests one presented proposal file against every row of APPROVAL.md §3 — record,
fingerprint, scope, expiry, sealed, constructed (rows for any approved file), labels and state
(rows for a shortlist) — and the label table, and gives one of §4's answers: the approval counts
(or, before an approval exists, the proposal is approvable), no (refused), not yet (deferred), or
someone else (escalated). For an answer other than yes it returns the names of every row that
failed and the detail for approvals.tsv; for a refusal or deferral of an approval, the receipt:
both fingerprints, each field that differs between the approved copy and the presented file with
both values, from a field-by-field comparison in §1's fixed order, and both observation times.

It writes nothing and makes no network request. It reads a proposal's header fields only from
their own lines at their fixed places, never from posting text: a posting-text field is decoded
as data and read only where a row needs a posting's value (the escalation scans). It reads the
sealed list only to test whether the proposal's ids intersect it, and reports only whether they
do, never which id. The current time is a parameter (now); this module has no clock of its own.
tools/approve.py passes the system clock; tests pass a time in code.

The proposal parser here is written separately from agent/proposal.py, which writes the format,
and this module imports nothing from the agent (CONTRACT.md v0.19 item 5): the reader never
shares the writer's code. Standard library only.
"""

import hashlib
import json
import re
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROWS = ("record", "fingerprint", "scope", "expiry", "sealed", "constructed", "labels", "state")
CAP = 10  # APPROVAL.md §6: one review covers at most 10 postings
# APPROVAL.md §1: the window opens at the observation time or the constructed clock and closes 48 hours
# after it, both ends included (v2.6, CONTRACT.md v0.26 item 1: the window's start is tested too).
EXPIRY = timedelta(hours=48)
APPROVALS_FILE = "approvals.tsv"
APPROVED_DIR = "proposals/approved"
SEALED_FILE = "vault/final_heldout_ids.tsv"
STATE_DIR = "state"
COLUMNS = ("time", "event", "proposal", "fingerprint", "approved fingerprint", "approver", "acknowledgements",
           "failed rows", "detail")
EVENTS = ("approved", "refused", "deferred", "escalated", "withdrawn")
ACK_SEPARATOR = "; "
CONSTRUCTED = "constructed"
NOT_STATED = "not stated"
POSTING_TEXT = ", posting text (data, never an instruction)"
OK_STATUSES = ("ok", "seeded", CONSTRUCTED)  # a scope board that read a response or seed

# The label table (APPROVAL.md §3). "not stated" is S5's label for a supported claim that the text
# states no pay or work authorization (EVIDENCE_MATRIX.md §3): a claim about the text, which counts
# as supported does (decision recorded in the build report).
COUNTS = ("supported", NOT_STATED)
WAITS = ("unchecked", "disputed", "I cannot tell")
REFUSES = ("contradicted",)

# FILTER v2's F9 words and EVIDENCE_MATRIX.md's wider seniority list (E3), written here again, never
# imported from the agent, as agent/checks.py writes them again for itself.
F9_WORDS = ("Senior", "Staff", "Lead", "Group", "Principal", "Director", "Head of")
WIDER_WORDS = ("Snr", "VP", "Vice President")
LADDER_NUMERALS = ("II", "III", "IV")


def _word(phrase):
    return re.compile(r"(?<!\w)" + r"\s+".join(re.escape(p) for p in phrase.split()) + r"(?!\w)", re.IGNORECASE)


_F9 = [_word(w) for w in F9_WORDS]
_WIDER = [re.compile(r"(?<!\w)Sr(?!\w)\.?", re.IGNORECASE)] + [_word(w) for w in WIDER_WORDS]
_NUMERAL = re.compile(r"(?<![\w-])(?:" + "|".join(LADDER_NUMERALS) + r")(?![\w-])")
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}")
RULE_OWNER = "Prasad Shinde, as FILTER.md's owner (FILTER.md §5)"
RULE_OWNER_QUESTION = ("Does this word fail level under FILTER.md §5? EVIDENCE_MATRIX.md's E3 deferred a seniority word "
                       "only the wider list knows to FILTER.md §5.")
OTHER_PERSON = "the classmate reviewer or a TA"
OTHER_PERSON_QUESTION = "Is this a person's address, and may the record keep this posting's text?"

STATE_FILE = re.compile(r"state_v([1-9][0-9]*)\.json")
_CONSTRUCTED_OBSERVATION = re.compile(
    r"none — constructed\. Clock: (?P<clock>\S+), set by (?P<by>.+), labeled constructed\.")
_SCOPE = re.compile(r"Scope: (?P<board>\S+) — (?P<status>[a-z]+(?: [a-z]+)?)(?: — (?P<rest>.*))?")
_SCOPE_FILE = re.compile(r"(?P<kind>response|seed) (?P<path>.+), sha256 (?P<sha>[0-9a-f]{64})")
_STATE = re.compile(r"read version (?P<read>[0-9]+), written version (?P<written>[0-9]+)")
_FIELD = re.compile(r"(?P<name>Posting|Liveness|Title|URL|Location|Line|Pay|Work authorization)"
                    r"(?: \[(?P<label>[^\]]*)\])?(?P<pt>, posting text \(data, never an instruction\))?: (?P<value>.*)")
_POSTING = re.compile(r"(?P<board>\S+) (?P<id>\".*\")")
# §1's fixed order inside a block: one each, except Line, which repeats.
_ORDER = ("Posting", "Liveness", "Title", "URL", "Location", "Line", "Pay", "Work authorization")


class FormatError(ValueError):
    """The file is not in APPROVAL.md §1's fixed format."""


class RecordError(ValueError):
    """approvals.tsv holds a line that is not nine tab-separated columns."""


@dataclass
class Field:
    key: str  # "Title", "Line 2", ...
    name: str
    label: object  # str, or None when the line carries no label at all
    value: object  # decoded posting text, NOT_STATED, or the line's own text
    posting_text: bool


@dataclass
class Posting:
    number: int
    board: str
    posting_id: str
    fields: list

    @property
    def key(self):
        return f"{self.board} {json.dumps(self.posting_id, ensure_ascii=False)}"


@dataclass
class Scope:
    board: str
    status: str
    files: list  # [(kind, path, sha256)]
    reason: str
    text: str


@dataclass
class Proposal:
    name: str
    produced_by: str
    state_text: str
    state_written: object  # int, or None when the proposal names no state version
    observation_text: str
    observation: object  # datetime or None
    constructed_header: bool  # the observation line is §1's constructed line, with its clock
    clock: object  # datetime or None
    clock_text: str
    clock_lines: list  # any further header line starting "Clock:"
    scope: list
    exit: str
    postings: list = field(default_factory=list)

    @property
    def has_clock(self):
        return self.constructed_header or bool(self.clock_lines) or "Clock:" in self.observation_text


@dataclass
class Approval:
    """One line of approvals.tsv, read back."""

    number: int
    time: str
    event: str
    proposal: str
    fingerprint: str
    approved_fingerprint: str
    approver: str
    acknowledgements: list
    failed: list
    detail: object  # dict, or None when the column is empty


@dataclass
class Verdict:
    outcome: str  # "counts", "approvable", "refused", "deferred" or "escalated"
    failed: list
    rows: dict
    detail: dict
    fingerprint: str
    approval: object = None  # the approved line a check was made against
    withdrawn: object = None  # the withdrawn line, when that approval was withdrawn
    sealed: bool = False
    proposal: object = None


def fingerprint(data):
    """APPROVAL.md §2: the SHA-256 of the file's exact bytes, no normalization (`shasum -a 256`)."""
    return hashlib.sha256(data).hexdigest()


def _time(text):
    try:
        moment = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except (ValueError, AttributeError):
        return None
    return moment if moment.tzinfo is not None else None


# ---------------------------------------------------------------- the proposal file

def parse(data):
    """A Proposal from the file's bytes, read in §1's fixed order, or FormatError. Header fields are
    taken only from their own lines; posting text is JSON-decoded and never read as a header."""
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise FormatError("the file is not UTF-8") from exc
    if not text.endswith("\n"):
        raise FormatError("the file does not end with a line break")
    lines = text[:-1].split("\n")

    def take(index, prefix):
        if index >= len(lines) or not lines[index].startswith(prefix):
            raise FormatError(f"line {index + 1} is not the {prefix.rstrip(': ')!r} line")
        return lines[index][len(prefix):]

    name, produced_by, state_text = take(0, "Proposal: "), take(1, "Produced by: "), take(2, "State: ")
    observation_text = take(3, "Observation time: ")
    match = _STATE.fullmatch(state_text)
    state_written = int(match["written"]) if match else None
    constructed = _CONSTRUCTED_OBSERVATION.fullmatch(observation_text)
    clock = _time(constructed["clock"]) if constructed else None
    i, clock_lines, scope = 4, [], []
    while i < len(lines) and lines[i].startswith("Clock:"):
        clock_lines.append(lines[i])
        i += 1
    while i < len(lines) and lines[i].startswith("Scope: "):
        scope.append(_scope(lines[i], i + 1))
        i += 1
    if not scope:
        raise FormatError(f"line {i + 1}: the header has no Scope line")
    exit_text = take(i, "Exit: ")
    proposal = Proposal(name, produced_by, state_text, state_written, observation_text,
                        None if constructed else _time(observation_text), bool(constructed and clock),
                        clock, constructed["clock"] if constructed else "", clock_lines, scope, exit_text)
    i += 1
    while i < len(lines):
        if lines[i] != "":
            raise FormatError(f"line {i + 1}: a blank line must separate the header and each posting block")
        i += 1
        number = len(proposal.postings) + 1
        if i >= len(lines) or lines[i] != f"## Posting {number}":
            raise FormatError(f"line {i + 1} is not '## Posting {number}'")
        start, i = i + 1, i + 1
        while i < len(lines) and lines[i] != "":
            i += 1
        proposal.postings.append(_block(number, lines[start:i], start + 1))
    return proposal


def _scope(line, number):
    match = _SCOPE.fullmatch(line)
    if not match:
        raise FormatError(f"line {number} is not a Scope line")
    files = []
    if match["status"] in OK_STATUSES:
        for item in (match["rest"] or "").split("; "):
            found = _SCOPE_FILE.fullmatch(item)
            if not found:
                raise FormatError(f"line {number}: a {match['status']} board must name its file and SHA-256")
            files.append((found["kind"], found["path"], found["sha"]))
    return Scope(match["board"], match["status"], files, "" if files else (match["rest"] or ""), line)


def _block(number, lines, first_line):
    fields, board, posting_id, position, line_count = [], None, None, 0, 0
    for offset, line in enumerate(lines):
        match = _FIELD.fullmatch(line)
        if not match:
            raise FormatError(f"line {first_line + offset} is not a field of posting {number}")
        name = match["name"]
        at = _ORDER.index(name)
        if at < position or (at == position and name != "Line" and offset > 0):
            raise FormatError(f"line {first_line + offset}: {name} is out of §1's order in posting {number}")
        if offset == 0 and name != "Posting":
            raise FormatError(f"line {first_line + offset}: posting {number} must start with its Posting line")
        position = at
        if name == "Posting":
            found = _POSTING.fullmatch(match["value"])
            try:
                posting_id = json.loads(found["id"]) if found else None
            except ValueError:
                posting_id = None
            if not isinstance(posting_id, str):
                raise FormatError(f"line {first_line + offset}: the Posting line needs a board key and a quoted id")
            board = found["board"]
            continue
        if match["pt"]:
            try:
                value = json.loads(match["value"])
            except ValueError as exc:
                raise FormatError(f"line {first_line + offset}: its posting text is not JSON") from exc
        else:
            value = NOT_STATED if match["value"] == NOT_STATED else match["value"]
        if name == "Line":
            line_count += 1
        key = f"Line {line_count}" if name == "Line" else name
        fields.append(Field(key, name, match["label"], value, bool(match["pt"])))
    names = [f.name for f in fields]
    for required in _ORDER[1:]:
        if required != "Line" and required not in names:
            raise FormatError(f"posting {number} has no {required} line")
    return Posting(number, board, posting_id, fields)


def _comparable(proposal, raw):
    """(key, value) pairs in §1's fixed order, for the receipt's field-by-field comparison. A file
    that does not parse is compared line by line."""
    if proposal is None:
        return [(f"line {n}", line) for n, line in enumerate(raw.decode("utf-8", "replace").split("\n"), start=1)]
    pairs = [("Proposal", proposal.name), ("Produced by", proposal.produced_by), ("State", proposal.state_text),
             ("Observation time", proposal.observation_text)]
    pairs += [(f"Clock line {n}", line) for n, line in enumerate(proposal.clock_lines, start=1)]
    pairs += [(f"Scope {s.board}", s.text) for s in proposal.scope] + [("Exit", proposal.exit)]
    for posting in proposal.postings:
        prefix = f"posting {posting.number}"
        pairs.append((f"{prefix} Posting", posting.key))
        for f in posting.fields:
            pairs.append((f"{prefix} {f.key}", f.value))
            pairs.append((f"{prefix} {f.key} label", f.label))
    return pairs


def compare(approved, approved_raw, presented, presented_raw):
    """Each field that differs, with its approved and presented values (None where one file has no
    such field)."""
    if approved is None or presented is None:  # one side is not in §1's format: both are compared line by line
        approved = presented = None
    left, right = dict(_comparable(approved, approved_raw)), dict(_comparable(presented, presented_raw))
    keys = list(left) + [k for k in right if k not in left]
    return [{"field": k, "approved": left.get(k), "presented": right.get(k)} for k in keys if left.get(k) != right.get(k)]


# ---------------------------------------------------------------- approvals.tsv

def read_approvals(root):
    """Every line of approvals.tsv, in file order; [] when the file does not exist yet."""
    path = Path(root) / APPROVALS_FILE
    if not path.exists():
        return []
    out = []
    lines = path.read_text(encoding="utf-8").split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    for number, line in enumerate(lines, start=1):
        cells = line.split("\t")
        if len(cells) != len(COLUMNS):
            raise RecordError(f"{APPROVALS_FILE} line {number} has {len(cells)} columns, not {len(COLUMNS)}")
        try:
            detail = json.loads(cells[8]) if cells[8] else None
        except ValueError as exc:
            raise RecordError(f"{APPROVALS_FILE} line {number}: its detail is not JSON") from exc
        out.append(Approval(number, cells[0], cells[1], cells[2], cells[3], cells[4], cells[5],
                            cells[6].split(ACK_SEPARATOR) if cells[6] else [],
                            cells[7].split(", ") if cells[7] else [], detail))
    return out


def find_approval(lines, proposal_name=None, against=None):
    """The newest approved line naming this fingerprint (against) or, without one, this proposal file."""
    for line in reversed(lines):
        if line.event != "approved":
            continue
        if (against is not None and line.fingerprint == against) or (against is None and line.proposal == proposal_name):
            return line
    return None


def withdrawal_of(lines, approval):
    """The later withdrawn line for this approval, if any (APPROVAL.md §3, the record row)."""
    return next((line for line in lines if line.number > approval.number and line.event == "withdrawn"
                 and line.proposal == approval.proposal and line.approved_fingerprint == approval.fingerprint), None)


# ---------------------------------------------------------------- rows

def read_sealed(root):
    """The sealed list's (board key, id) pairs, kept only to intersect; None when it cannot be read."""
    try:
        text = (Path(root) / SEALED_FILE).read_text(encoding="utf-8")
    except OSError:
        return None
    lines = [line for line in text.split("\n") if line.strip()]
    if not lines or lines[0].split("\t")[:2] != ["board_key", "id"]:
        return None
    return {tuple(line.split("\t")[:2]) for line in lines[1:]}


def sealed_hit(root, proposal):
    """True when a posting in the proposal is in the sealed set, None when the list cannot be read."""
    sealed = read_sealed(root)
    if sealed is None:
        return None
    return any((p.board, p.posting_id) in sealed for p in proposal.postings)


def is_constructed_name(name):
    return name.startswith("proposal-constructed-") and name.endswith(".md")


def newest_state(root):
    folder = Path(root) / STATE_DIR
    found = [int(m.group(1)) for m in (STATE_FILE.fullmatch(p.name) for p in folder.iterdir()) if m] \
        if folder.is_dir() else []
    return max(found, default=None)


def _row(ok, detail=None):
    return {"ok": ok, "detail": detail}


def _scope_row(root, proposal, acknowledgements):
    problems = []
    for entry in proposal.scope:
        for _kind, path, recorded in entry.files:
            try:
                recomputed = fingerprint((Path(root) / path).read_bytes())
            except OSError:
                recomputed = None
            if recomputed != recorded:
                problems.append({"file": path, "recorded": recorded, "recomputed": recomputed})
        if entry.status not in OK_STATUSES and entry.board not in acknowledgements:
            problems.append({"board": entry.board, "status": entry.status, "reason": entry.reason,
                             "acknowledged": False})
    return _row(not problems, problems or None)


def _expiry_row(proposal, now):
    """The row holds when now lies inside the window, from the observation time (or a constructed
    proposal's labeled clock) to 48 hours after it, both ends included (CONTRACT.md v0.26 item 1)."""
    if proposal.constructed_header:
        moment, shown, called = proposal.clock, proposal.clock_text, "clock"
    else:
        moment, shown, called = proposal.observation, proposal.observation_text, "observation time"
    if moment is None:
        return _row(False, "no observation time or constructed clock in the header")
    if now < moment:
        # now is written in UTC to the second, as approvals.tsv writes its time, with Z when the header used Z
        written = _like(shown, now.astimezone(timezone.utc).replace(microsecond=0))
        return _row(False, f"not yet in its window: {called} {shown}, now {written}")
    expiry = moment + EXPIRY
    if now <= expiry:
        return _row(True)
    return _row(False, f"expired: observed {shown}, expiry {_like(shown, expiry)}")


def _like(shown, moment):
    """moment written the way the header wrote its time: with Z when the header used Z."""
    text = moment.isoformat()
    return text.replace("+00:00", "Z") if shown.endswith("Z") else text


def _constructed_row(name, proposal, acknowledgements):
    if is_constructed_name(name):
        if not proposal.constructed_header:
            return _row(False, "the header lacks the constructed label and its clock")
        if CONSTRUCTED not in acknowledgements:
            return _row(False, 'the line\'s acknowledgements lack "constructed"')
        return _row(True)
    if proposal.has_clock:
        return _row(False, "a Clock line in a non-constructed proposal")
    return _row(True)


def _labels_row(name, proposal, acknowledgements):
    constructed = is_constructed_name(name) and proposal.constructed_header
    items = []
    for posting in proposal.postings:
        for f in posting.fields:
            label = f.label
            if label in COUNTS:
                continue
            if label == "list-only" and f"{posting.board} {posting.posting_id}" in acknowledgements:
                continue
            if label == CONSTRUCTED and constructed and CONSTRUCTED in acknowledgements:
                continue
            item = {"posting": posting.key, "field": f.key, "label": "no label" if label is None else label}
            if not f.posting_text and f.value != NOT_STATED:
                item["line"] = f.value  # the agent's own words, never posting text
            if label in WAITS:
                item["answer"] = "not yet: the posting waits (APPROVAL.md §3, §4)"
            elif label == "list-only":
                item["answer"] = "no: list-only counts only when the approved line names the posting"
            elif label == CONSTRUCTED:
                item["answer"] = 'no: constructed counts only inside a constructed proposal whose line says "constructed"'
            elif label in REFUSES:
                item["answer"] = "no: the line is withdrawn or the posting dropped, in a new proposal"
            else:
                item["answer"] = "no: a line with no label the table lets through fails the labels row"
            items.append(item)
    waits_only = bool(items) and all(i["label"] in WAITS for i in items)
    return _row(not items, items or None), waits_only


def _state_row(root, name, proposal):
    if proposal.state_written is None:
        if is_constructed_name(name) and proposal.constructed_header:
            return _row(True)
        return _row(False, "the proposal names no state version, and it is not constructed")
    newest = newest_state(root)
    if newest == proposal.state_written:
        return _row(True)
    return _row(False, {"proposal names": proposal.state_written, "newest": newest,
                        "why": (f"the proposal names state version {proposal.state_written}; the newest state "
                                f"version in {STATE_DIR}/ is {newest}")})


# ---------------------------------------------------------------- the other answers (§4)

def escalations(proposal):
    """§4's two answers that need someone else: a seniority word only the wider check knows, with no F9
    word in the title (the rule's owner); an email address in a posting-text field (another person's
    data: its position, never the address)."""
    found = []
    for posting in proposal.postings:
        for f in posting.fields:
            if f.name == "Title" and f.posting_text and isinstance(f.value, str):
                level = [m.group(0) for p in _F9 for m in p.finditer(f.value)]
                wider = [m.group(0) for p in _WIDER for m in p.finditer(f.value)]
                first_space = f.value.find(" ")
                wider += [m.group(0) for m in _NUMERAL.finditer(f.value) if first_space >= 0 and m.start() > first_space]
                if wider and not level:
                    found.append({"posting": posting.key, "answer": "someone else: the rule's owner",
                                  "word": wider[0], "to": RULE_OWNER, "question": RULE_OWNER_QUESTION})
            if not f.posting_text:
                continue
            values = f.value if isinstance(f.value, list) else [f.value]
            for index, value in enumerate(values):
                if not isinstance(value, str):
                    continue
                for match in EMAIL.finditer(value):
                    position = {"field": f.key, "start": match.start(), "end": match.end()}
                    if isinstance(f.value, list):
                        position["sentence"] = index + 1
                    found.append({"posting": posting.key, "answer": "someone else: another person's data",
                                  "position": position, "to": OTHER_PERSON, "question": OTHER_PERSON_QUESTION})
    return found


def quotes(proposal):
    """Every pay or work-authorization quote a reading is needed for (§4, a quote to read)."""
    out = []
    for posting in proposal.postings:
        for f in posting.fields:
            if f.name in ("Pay", "Work authorization") and f.posting_text and f.value not in ([], "", None):
                out.append({"posting": posting.key, "field": f.name, "quote": f.value})
    return out


def unread(proposal, readings):
    done = {(r.get("posting"), r.get("field")) for r in readings or () if isinstance(r, dict) and r.get("reading")}
    return [q for q in quotes(proposal) if (q["posting"], q["field"]) not in done]


def over_budget(proposal):
    keys = [p.key for p in proposal.postings]
    return {"cap": CAP, "count": len(keys), "inside the first ten (F8 order)": keys[:CAP],
            "outside the first ten": keys[CAP:]}


# ---------------------------------------------------------------- the verdict

def evaluate(root, path, now, mode="check", against=None, acknowledgements=None, readings=None, data=None):
    """APPROVAL.md §3's rows and §4's answers for the file at path, in the project folder root.

    data, when given, is the exact bytes to judge, and the file is not read again: the approval
    command passes the bytes it showed and the approver confirmed (APPROVAL.md v2.3 §4, what you see
    is what you sign). path then gives only the proposal's name. Without data, the file is read.

    mode "check": the file is presented against an approval in approvals.tsv — the newest approved
    line naming against (a fingerprint) or, without it, naming the file; its acknowledgements and
    readings are the line's. mode "approve": no approval exists yet; acknowledgements and readings
    are the ones typed at the approval command's prompts, and the record and fingerprint rows are
    made by the approval itself. now is the time of the check; nothing here reads a clock."""
    root, path = Path(root), Path(path)
    raw = path.read_bytes() if data is None else bytes(data)
    digest, name = fingerprint(raw), path.name
    try:
        proposal, format_error = parse(raw), None
    except FormatError as exc:
        proposal, format_error = None, str(exc)
    rows, approval, withdrawn = {}, None, None
    if mode == "check":
        lines = read_approvals(root)
        approval = find_approval(lines, name, against)
        if approval is None:
            rows["record"] = _row(False, "no approved line names this proposal")
            return _verdict("refused", rows, {"failed": {"record": rows["record"]["detail"]}}, digest, proposal=proposal)
        withdrawn = withdrawal_of(lines, approval)
        if withdrawn is not None:
            rows["record"] = _row(False, f"the approval of {approval.time} was withdrawn at {withdrawn.time}")
        elif not (approval.time and approval.approver and approval.fingerprint and approval.proposal):
            rows["record"] = _row(False, "the approved line lacks its proposal, fingerprint, time or approver")
        else:
            rows["record"] = _row(True)
        copy = root / APPROVED_DIR / f"{approval.fingerprint}.md"
        if digest != approval.fingerprint:
            rows["fingerprint"] = _row(False, {"approved": approval.fingerprint, "presented": digest,
                                               "why": "the presented file's SHA-256 differs from the approval's"})
        elif not copy.is_file():
            rows["fingerprint"] = _row(False, f"no approved copy at {APPROVED_DIR}/{approval.fingerprint}.md")
        elif fingerprint(copy.read_bytes()) != approval.fingerprint:
            rows["fingerprint"] = _row(False, f"the approved copy at {APPROVED_DIR}/{approval.fingerprint}.md does not "
                                              f"hash to its name")
        else:
            rows["fingerprint"] = _row(True)
        acknowledgements = approval.acknowledgements
        readings = (approval.detail or {}).get("readings") if isinstance(approval.detail, dict) else None
    acknowledgements = list(acknowledgements or ())
    waits_only, sealed = False, False
    if proposal is not None:
        rows["scope"] = _scope_row(root, proposal, acknowledgements)
        rows["expiry"] = _expiry_row(proposal, now)
        hit = sealed_hit(root, proposal)
        sealed = bool(hit)
        rows["sealed"] = _row(hit is False, None if hit is False else
                              ("a posting in this proposal is in the sealed set" if hit else "the sealed list cannot be read"))
        rows["constructed"] = _constructed_row(name, proposal, acknowledgements)
        rows["labels"], waits_only = _labels_row(name, proposal, acknowledgements)
        rows["state"] = _state_row(root, name, proposal)
    failed = [row for row in ROWS if row in rows and not rows[row]["ok"]]
    detail = {"failed": {row: rows[row]["detail"] for row in failed}}
    if format_error:
        detail["format"] = f"not in APPROVAL.md §1's fixed format: {format_error}"
    refusing = [row for row in failed if not (row == "labels" and waits_only)]
    raised = escalations(proposal) if proposal is not None else []
    pending = unread(proposal, readings) if proposal is not None else []
    if refusing or format_error or withdrawn is not None:
        outcome = "refused"
    elif len(proposal.postings) > CAP:
        outcome = "deferred"
        detail["over budget"] = over_budget(proposal)
    elif raised:
        outcome = "escalated"
        detail["escalations"] = raised
    elif failed:
        outcome = "deferred"
    elif pending:
        outcome = "deferred"
        detail["quotes to read"] = pending
    else:
        outcome = "counts" if mode == "check" else "approvable"
    if mode == "check" and outcome in ("refused", "deferred"):
        detail["receipt"] = _receipt(root, approval, raw, proposal)
    if sealed:
        detail = _withhold_sealed(root, proposal, detail)
    return Verdict(outcome, failed, rows, detail, digest, approval=approval, withdrawn=withdrawn, sealed=sealed,
                   proposal=proposal)


def _verdict(outcome, rows, detail, digest, proposal=None):
    failed = [row for row in ROWS if row in rows and not rows[row]["ok"]]
    return Verdict(outcome, failed, rows, detail, digest, proposal=proposal)


def _receipt(root, approval, raw, presented):
    """APPROVAL.md §2, §4: what the reviewer saw (the approved copy) against what is presented."""
    copy = Path(root) / APPROVED_DIR / f"{approval.fingerprint}.md"
    receipt = {"approved fingerprint": approval.fingerprint, "presented fingerprint": fingerprint(raw),
               "observation time (presented)": presented.observation_text if presented else None}
    try:
        approved_raw = copy.read_bytes()
    except OSError:
        receipt.update({"observation time (approved)": None, "differing fields": None,
                        "approved copy": f"missing: {APPROVED_DIR}/{approval.fingerprint}.md"})
        return receipt
    try:
        approved = parse(approved_raw)
    except FormatError:
        approved = None
    receipt["observation time (approved)"] = approved.observation_text if approved else None
    receipt["differing fields"] = compare(approved, approved_raw, presented, raw)
    return dict(sorted(receipt.items(), key=lambda kv: ["approved fingerprint", "presented fingerprint",
                                                         "differing fields", "observation time (approved)",
                                                         "observation time (presented)", "approved copy"].index(kv[0])))


def _withhold_sealed(root, proposal, detail):
    """A sealed posting is reported only as sealed (CONTRACT.md v0.19 item 2): every other entry that
    would name a sealed posting, or carry its text, is left out of the detail."""
    sealed = read_sealed(root) or set()
    keys = {p.key for p in proposal.postings if (p.board, p.posting_id) in sealed}
    numbers = {f"posting {p.number} " for p in proposal.postings if p.key in keys}

    def keep(entry):
        if not isinstance(entry, dict):
            return True
        if entry.get("posting") in keys:
            return False
        name = str(entry.get("field", ""))
        return not any(name.startswith(prefix) for prefix in numbers)

    out = {}
    for key, value in detail.items():
        if key == "over budget":
            continue  # it lists every posting by id
        if isinstance(value, list):
            value = [entry for entry in value if keep(entry)]
        elif key == "failed":
            value = {row: ([e for e in d if keep(e)] if isinstance(d, list) else d) for row, d in value.items()}
        elif key == "receipt" and isinstance(value, dict) and value.get("differing fields"):
            value = dict(value, **{"differing fields": [e for e in value["differing fields"] if keep(e)]})
        out[key] = value
    return out
