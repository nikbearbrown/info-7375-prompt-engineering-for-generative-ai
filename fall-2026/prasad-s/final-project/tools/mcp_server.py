"""WorthLoop's MCP server: FILTER v2 and the approval gate's read-only status, offered to Claude as four
tools (JS3 brief, Chapter 8; FINAL_CONTRACT.md §2 and its 2026-12-14 amendments; APPROVAL.md §3, the MCP
boundary). Its server name is "worthloop".

Written from scratch: JSON-RPC 2.0 over stdio, one JSON message per line on
stdin and on stdout, standard library only, no MCP SDK. A client starts it
from the project folder and talks to it until it closes stdin:

    python3.13 tools/mcp_server.py

Protocol versions (decision 2026-11-19, from modelcontextprotocol.io as read
that day). Implemented: 2025-11-25, 2025-06-18 and 2024-11-05. For what this
server does (stdio; initialize, notifications/initialized, ping, tools/list,
and tools/call answered with one text block and isError) the three agree on
the wire: the same initialize exchange, the same tool result, no JSON-RPC
batches. initialize answers the client's requested version when it is one of
the three, and otherwise 2025-11-25, the newest: the lifecycle rule is that
the server answers with another version it supports and the client decides
whether to go on. Not implemented: 2025-03-26, which requires accepting
JSON-RPC batches (2025-06-18 removed them); and 2026-07-28, the current
version, which removes initialize and ping and adds server/discover,
resultType, ttlMs and cacheScope. Bad tool arguments are a tool result with
isError true, as 2025-11-25 clarified; an unknown tool or a malformed request
is a JSON-RPC error (-32602).

The four tools, and nothing else: no approve, refuse, defer or withdraw tool. Approval happens only
through tools/approve.py on the command line, which this module never imports, directly or not.

score_posting judges one posting from the frozen corpus (FILTER.md §3), loaded
once per server start, at the first call, through tools/filter_run.py's
checked loading: the SHA-256 check against vault/corpus_manifest.tsv,
agent/adapters.py, the latest copy per posting. It judges with FILTER v2
(agent/filter.py, V2_OPTIONS) and returns, as JSON in one text block, the
verdict, C1-C4 with their status and reason, the score, the missing fields
and, for a kept posting only, the agent's claims (tools/filter_run.py's
claims: the sentences of justifications.tsv). Never the posting's text: the
only words from a posting that can appear are the seniority word or the years
phrase that failed C4, as in C4_reason. A posting in
vault/final_heldout_ids.tsv or vault/js3_heldout_ids_v2.tsv is refused
before anything is looked up (SEAL.md). No refusal or error message repeats
anything the client sent.

check_approval gives one proposal's status, one of six words, read-only, through tools/gate.py's
read-only functions (fingerprint, parse, read_approvals, find_approval, evaluate):
  not_found  no regular file by that name directly in proposals/;
  approved / refused / deferred / escalated
             when approvals.tsv holds an approved line for the file: the answer tools/approve.py check
             gives (gate.evaluate in mode "check", on the file's bytes), with "counts" as approved, but
             nothing is appended; otherwise the last decision line for the file's name and its current
             bytes written by tools/approve.py approve or refuse (a line with an approver; the lines
             check appends carry none);
  pending    the proposal exists and no decision names it as it is now.
list_proposals gives every proposal's file name and status, and how many were withheld, nothing
more. request_shortlist records that Claude asks for one proposal to be considered: it creates
exactly one new file, requests/request_<proposal stem>_<first 12 hex of the fingerprint>.json,
holding {"proposal", "fingerprint", "reason", "time"} (the fingerprint of the file when Claude
asked, Claude's stated reason, the system clock's UTC time), create-only ("x"), refusing rather
than overwriting. A request is not a decision: it approves, refuses or defers nothing.

A proposal carrying a posting in a sealed set (the same sets score_posting refuses), or one
tools/gate.py cannot parse and so cannot be checked, is withheld: left out of list_proposals
(counted only), and refused by check_approval and request_shortlist, never with its id. A name
that is not a bare .md file name is refused as bad arguments; a request naming no existing
proposal is refused and writes nothing.

A session (one server start) answers at most 100 tools/call requests (CALL_LIMIT), any tool, an
unknown one or bad arguments included; every later call gets the one fixed CALL_LIMIT_REFUSAL as
a tool result with isError true. The transcript holds every call, so the count can be recomputed
from it. initialize, ping and tools/list do not count.

It reads the corpus files, the manifest, the two sealed id files, resume_persona.json, and for
the gate tools proposals/, approvals.tsv, proposals/approved/, the scope files a proposal names and
state/; it writes only its transcript and request files under requests/; it never writes
approvals.tsv, proposals/ or outbox/; it makes no network request. Every line received and every
line sent, unaltered (without its line
break), is appended to transcripts/mcp_server_<UTC of start>.jsonl as
{"utc", "direction", "line"}; each start gets a new file, never an old one.
Nothing but protocol messages ever goes to stdout: while the server runs,
sys.stdout points at stderr, and the messages go to the saved stdout.
"""

import argparse
import itertools
import json
import sys
import traceback
from datetime import datetime, timezone
from pathlib import Path

_JS3 = Path(__file__).resolve().parent.parent
if str(_JS3) not in sys.path:
    sys.path.insert(0, str(_JS3))

from agent import filter as filter_v1  # noqa: E402
from tools import filter_run, seal_draw  # noqa: E402
from tools import gate  # noqa: E402  read-only functions only (FINAL_CONTRACT.md §2, F4); never tools.approve

SUPPORTED_VERSIONS = ("2025-11-25", "2025-06-18", "2024-11-05")  # newest first; why: the module docstring
SERVER_INFO = {"name": "worthloop", "version": "2.0.0"}
TOOL_NAME = "score_posting"
GATE_TOOL_NAMES = ("check_approval", "list_proposals", "request_shortlist")
TOOL_NAMES = (TOOL_NAME,) + GATE_TOOL_NAMES
UNKNOWN_TOOL = "Unknown tool: this server's tools are " + ", ".join(TOOL_NAMES)
STATUSES = ("approved", "refused", "deferred", "escalated", "pending", "not_found")  # FINAL_CONTRACT.md §2
CALL_LIMIT = 100  # tools/call requests per session (FINAL_CONTRACT.md §2)
CALL_LIMIT_REFUSAL = (f"refused: this session's limit of {CALL_LIMIT} tool calls is used up (FINAL_CONTRACT.md §2); "
                      f"start a new session")
PROPOSALS_DIR = "proposals"
REQUESTS_DIR = "requests"
REASON_MAX = 1000
WITHHELD = ("withheld: this proposal carries a posting in a sealed set (SEAL.md), or cannot be read to check; "
            "the MCP server never returns it")
REQUEST_NOTE = ("A request is not a decision: nothing is approved, refused or deferred until Prasad runs "
                "tools/approve.py on this proposal.")
OPTIONS = filter_v1.V2_OPTIONS  # FILTER.md v2: F6 (v2), F9, F10
TRANSCRIPT_DIR = "transcripts"
CONDITIONS = ("C1", "C2", "C3", "C4")

# JSON-RPC 2.0 error codes
PARSE_ERROR = -32700
INVALID_REQUEST = -32600
METHOD_NOT_FOUND = -32601
INVALID_PARAMS = -32602
INTERNAL_ERROR = -32603


class ToolRefusal(Exception):
    """Answered as a tool result with isError true. Its message never repeats an id or anything the client sent."""


class ProtocolError(Exception):
    """Answered as a JSON-RPC error. Its message never repeats anything the client sent."""

    def __init__(self, code, message):
        super().__init__(message)
        self.code = code
        self.message = message


def tool_definition(boards):
    """score_posting. boards: the corpus's board keys (the four of FILTER.md §3 in the real corpus)."""
    return {
        "name": TOOL_NAME,
        "description": ("Judge one job posting from the frozen JS3 corpus (FILTER.md §3) with FILTER v2: C1 title, "
                        "C2 location, C3 text present, C4 level. Returns the verdict (relevant, not_relevant or "
                        "cannot_tell), each condition's status and reason, the skills score, the missing fields, "
                        "and, for a posting the filter keeps, the claims the agent makes about it. Never returns "
                        "the posting's text. Postings in the sealed sets (SEAL.md) are refused."),
        "inputSchema": {
            "type": "object",
            "properties": {
                "board_key": {"type": "string", "enum": list(boards),
                              "description": "The posting's board, as ATS:name."},
                "posting_id": {"type": "string",
                               "description": "The posting's id on that board, as a string."},
            },
            "required": ["board_key", "posting_id"],
            "additionalProperties": False,
        },
    }


_PROPOSAL_ARG = {"type": "string", "description": "A proposal's file name, as list_proposals shows it."}


def gate_tool_definitions():
    """The three gate tools: status read-only, and a request that decides nothing."""
    return [
        {
            "name": "check_approval",
            "description": ("The status of one proposal in proposals/: approved, refused, deferred, escalated, pending "
                            "(no decision yet) or not_found. The same answer tools/approve.py check gives where an "
                            "approval exists, otherwise the last decision recorded. Writes nothing. A proposal with "
                            "a sealed posting is withheld."),
            "inputSchema": {"type": "object", "properties": {"proposal": _PROPOSAL_ARG},
                            "required": ["proposal"], "additionalProperties": False},
        },
        {
            "name": "list_proposals",
            "description": ("Every proposal's file name and status, and how many proposals were withheld because "
                            "they carry a sealed posting. No proposal text. Writes nothing."),
            "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
        },
        {
            "name": "request_shortlist",
            "description": ("Ask Prasad to consider one existing proposal: writes one new request file under requests/ "
                            "with the proposal's name, its fingerprint now, your reason and the time. A request is "
                            "not a decision: only Prasad's approval on the command line makes anything count."),
            "inputSchema": {"type": "object",
                            "properties": {"proposal": _PROPOSAL_ARG,
                                           "reason": {"type": "string", "minLength": 1, "maxLength": REASON_MAX,
                                                      "description": "Why you ask, in your words."}},
                            "required": ["proposal", "reason"], "additionalProperties": False},
        },
    ]


def reasons(record):
    """C1-C4's reason for one FILTER v2 record, from the terms rule.py matched and C4_reason."""
    def terms(key):
        return ", ".join(record[key])

    skills = f"skills found: {terms('skills_found')}" if record["skills_found"] else "no persona skill found"
    by_status = {
        "C1": {filter_v1.PASS: f"the title contains a target title: {terms('title_match')}",
               filter_v1.FAIL: "the title contains no target title",
               filter_v1.MISSING: "the title is missing (F7)"},
        "C2": {filter_v1.PASS: f"the location is workable: {terms('location_match')}",
               filter_v1.FAIL: "the location matches none of the workable locations",
               filter_v1.MISSING: "the location is missing (F7)"},
        "C3": {filter_v1.PASS: f"the text is present (FILTER v2's C3 asks only that); {skills}",
               filter_v1.FAIL: f"the score is under {OPTIONS['skills_needed']}; {skills}",
               filter_v1.MISSING: "the text is missing (F7)"},
        "C4": {filter_v1.PASS: f"no seniority word in the title, and no stated minimum above {OPTIONS['max_years']} "
                               f"years in the text",
               filter_v1.FAIL: record.get("C4_reason", ""),
               filter_v1.MISSING: "the title or the text is missing (F7), so the level could not be read in full"},
    }
    return {condition: by_status[condition][record[condition]] for condition in CONDITIONS}


def result_of(record):
    """score_posting's answer for one judged posting. No posting text, no id."""
    why = reasons(record)
    kept = record["verdict"] == filter_v1.RELEVANT
    return {
        "filter": "FILTER.md v2",
        "verdict": record["verdict"],
        "conditions": {condition: {"status": record[condition], "reason": why[condition]} for condition in CONDITIONS},
        "score": record["score"],
        "missing": record["missing"],
        # Claims only for a posting the filter keeps (decision 2026-11-19), as in justifications.tsv.
        "claims": [{"claim": claim, "field": field} for claim, field in filter_run.claims(record, OPTIONS["max_years"])]
                  if kept else [],
    }


class Scorer:
    """FILTER v2 over the frozen corpus. The sealed sets and the corpus are each read once, when first needed."""

    def __init__(self, root, corpus):
        self.root = Path(root)
        self.corpus = corpus
        self.boards = sorted({board for board, _, _ in corpus})
        self._sealed = None
        self._loaded = None

    def sealed(self):
        if self._sealed is None:
            self._sealed = filter_run.read_sealed(self.root)  # every rank recomputed (label_view)
        return self._sealed

    def loaded(self):
        """(persona, {(board, id): posting}). A failed check is not kept: the next call checks again."""
        if self._loaded is None:
            persona = filter_run.load_checked_persona(self.root)
            latest = filter_run.latest_postings(filter_run.read_checked_corpus(self.root, self.corpus))
            if not self.sealed() <= set(latest):
                raise filter_run.FilterRunError("a sealed posting is not in the corpus; nothing judged")
            self._loaded = (persona, latest)
        return self._loaded

    def validated(self, arguments):
        """(board_key, posting_id) from arguments that match the inputSchema; otherwise a refusal."""
        if set(arguments) - {"board_key", "posting_id"}:
            raise ToolRefusal("bad arguments: only board_key and posting_id are accepted")
        if "board_key" not in arguments or "posting_id" not in arguments:
            raise ToolRefusal("bad arguments: board_key and posting_id are both required")
        board, posting_id = arguments["board_key"], arguments["posting_id"]
        if not isinstance(board, str) or not isinstance(posting_id, str):
            raise ToolRefusal("bad arguments: board_key and posting_id must both be strings")
        if board not in self.boards:
            raise ToolRefusal("unknown board key: it must be one of " + ", ".join(self.boards))
        return board, posting_id

    def score(self, arguments):
        board, posting_id = self.validated(arguments)
        try:
            if (board, posting_id) in self.sealed():  # before the corpus is even loaded
                raise ToolRefusal("refused: this posting is in a sealed set (SEAL.md: the final's set or JS3's "
                                  "held-out set), which this server never judges or returns")
            persona, latest = self.loaded()
        except filter_run.FilterRunError as exc:
            raise ToolRefusal(f"cannot use the frozen corpus: {exc}") from exc
        posting = latest.get((board, posting_id))
        if posting is None:
            raise ToolRefusal("no posting with this board key and id in the frozen corpus (FILTER.md §3)")
        return result_of(filter_v1.judge(posting, persona, OPTIONS))


def _bare_md_name(name):
    """A file name list_proposals could show: one path segment, ending .md, not hidden."""
    return (isinstance(name, str) and name.endswith(".md") and len(name) > 3 and len(name) <= 255
            and not name.startswith(".") and not any(ch in name for ch in "/\\\x00"))


class Gate:
    """check_approval, list_proposals and request_shortlist. Reads through tools/gate.py's read-only functions;
    its one write is a new request file under requests/."""

    def __init__(self, root, sealed, clock):
        self.root = Path(root)
        self.sealed = sealed  # Scorer.sealed: the final's set and JS3's held-out set, ranks recomputed
        self.clock = clock

    # ------------------------------------------------ reading

    def _proposals(self):
        folder = self.root / PROPOSALS_DIR
        return folder if folder.is_dir() and not folder.is_symlink() else None

    def _file(self, name):
        """The proposal's path when name is a regular file directly in proposals/, else None."""
        folder = self._proposals()
        if folder is None:
            return None
        path = folder / name
        return path if path.is_file() and not path.is_symlink() else None

    def _withheld(self, raw):
        """True when the proposal carries a sealed posting, or cannot be parsed and so cannot be checked."""
        try:
            sealed = self.sealed()
        except filter_run.FilterRunError as exc:
            raise ToolRefusal("cannot read the sealed sets, so no proposal is shown: " + str(exc)) from exc
        try:
            proposal = gate.parse(raw)
        except gate.FormatError:
            return True
        return any((p.board, p.posting_id) in sealed for p in proposal.postings)

    def _lines(self):
        try:
            return gate.read_approvals(self.root)
        except gate.RecordError as exc:
            raise ToolRefusal(f"cannot read {gate.APPROVALS_FILE}: {exc}") from exc

    def status(self, name, raw):
        """approved, refused, deferred, escalated or pending, for these exact bytes of proposals/<name>."""
        lines = self._lines()
        if gate.find_approval(lines, name) is not None:
            try:  # what tools/approve.py check computes, on the same bytes; nothing is appended here
                verdict = gate.evaluate(self.root, self.root / PROPOSALS_DIR / name, self.clock(), mode="check",
                                        data=raw)
            except gate.RecordError as exc:
                raise ToolRefusal(f"cannot read {gate.APPROVALS_FILE}: {exc}") from exc
            return "approved" if verdict.outcome == "counts" else verdict.outcome
        digest = gate.fingerprint(raw)
        for line in reversed(lines):  # the last decision by approve or refuse; check's own lines have no approver
            if (line.proposal == name and line.approver and line.fingerprint == digest
                    and line.event in ("refused", "deferred", "escalated")):
                return line.event
        return "pending"

    # ------------------------------------------------ the tools

    @staticmethod
    def _arguments(arguments, names):
        if set(arguments) != set(names):
            raise ToolRefusal("bad arguments: exactly " + (", ".join(names) or "no arguments") + " expected")
        if any(not isinstance(arguments[n], str) for n in names):
            raise ToolRefusal("bad arguments: every argument must be a string")
        if "proposal" in names and not _bare_md_name(arguments["proposal"]):
            raise ToolRefusal("bad arguments: proposal must be a file name from list_proposals, ending .md")

    def check_approval(self, arguments):
        self._arguments(arguments, ("proposal",))
        name = arguments["proposal"]
        path = self._file(name)
        if path is None:
            return {"status": "not_found"}  # the name is not repeated
        raw = path.read_bytes()
        if self._withheld(raw):
            raise ToolRefusal(WITHHELD)
        return {"proposal": name, "status": self.status(name, raw)}

    def list_proposals(self, arguments):
        self._arguments(arguments, ())
        folder = self._proposals()
        shown, withheld = [], 0
        for path in sorted(folder.iterdir(), key=lambda p: p.name) if folder is not None else ():
            if not (_bare_md_name(path.name) and path.is_file() and not path.is_symlink()):
                continue
            raw = path.read_bytes()
            if self._withheld(raw):
                withheld += 1
                continue
            shown.append({"name": path.name, "status": self.status(path.name, raw)})
        return {"proposals": shown, "withheld": withheld}

    def request_shortlist(self, arguments):
        self._arguments(arguments, ("proposal", "reason"))
        name, reason = arguments["proposal"], arguments["reason"]
        if not reason.strip() or len(reason) > REASON_MAX:
            raise ToolRefusal(f"bad arguments: reason must be 1 to {REASON_MAX} characters, not only spaces")
        path = self._file(name)
        if path is None:
            raise ToolRefusal("refused: no proposal by that name in proposals/; no request written")
        raw = path.read_bytes()
        if self._withheld(raw):
            raise ToolRefusal("refused: this proposal carries a posting in a sealed set (SEAL.md), or cannot be read "
                              "to check; no request written")
        digest = gate.fingerprint(raw)
        status = self.status(name, raw)
        folder = self.root / REQUESTS_DIR
        if folder.is_symlink() or (folder.exists() and not folder.is_dir()):
            raise ToolRefusal(f"refused: {REQUESTS_DIR}/ is not a plain folder; no request written")
        folder.mkdir(exist_ok=True)
        file_name = f"request_{name[:-3]}_{digest[:12]}.json"
        record = {"proposal": name, "fingerprint": digest, "reason": reason,
                  "time": self.clock().astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
        try:
            with open(folder / file_name, "x", encoding="utf-8") as handle:  # "x": create-only, never overwrite
                handle.write(json.dumps(record, ensure_ascii=False) + "\n")
        except FileExistsError as exc:
            raise ToolRefusal(f"refused: {REQUESTS_DIR}/{file_name} already exists, a request for this proposal as it "
                              f"is now; nothing overwritten") from exc
        return {"request": f"{REQUESTS_DIR}/{file_name}", "proposal": name, "fingerprint": digest, "status": status,
                "note": REQUEST_NOTE}


def _error(request_id, code, message):
    return {"jsonrpc": "2.0", "id": request_id, "error": {"code": code, "message": message}}


def _valid_id(value):
    """MCP request ids: a string or a number, never null (and never a bool)."""
    return isinstance(value, str) or (isinstance(value, (int, float)) and not isinstance(value, bool))


class Server:
    """The JSON-RPC side: one received line in, the responses to send out (none, or one)."""

    def __init__(self, root, corpus, clock=None):
        self.scorer = Scorer(root, corpus)
        self.gate = Gate(root, self.scorer.sealed, clock or (lambda: datetime.now(timezone.utc)))
        self.calls = 0  # tools/call requests this session (CALL_LIMIT)
        self.initialized = False  # notifications/initialized seen; informational, requests are not held back

    def handle(self, line):
        if not line.strip():
            return []  # a blank line is not a message
        try:
            message = json.loads(line.decode("utf-8"))
        except (UnicodeDecodeError, ValueError):
            return [_error(None, PARSE_ERROR, "Parse error: the line is not a UTF-8 JSON text")]
        if isinstance(message, list):
            return [_error(None, INVALID_REQUEST, "Invalid Request: JSON-RPC batches are not supported "
                                                  "(the implemented MCP versions have none)")]
        if not isinstance(message, dict):
            return [_error(None, INVALID_REQUEST, "Invalid Request: not a JSON-RPC message object")]
        if "method" not in message:
            if "id" in message and ("result" in message or "error" in message):
                return []  # a response; this server sends no requests, so there is nothing to match it to
            return [_error(message["id"] if _valid_id(message.get("id")) else None, INVALID_REQUEST,
                           "Invalid Request: no method")]
        is_request = "id" in message
        if is_request and not _valid_id(message["id"]):
            return [_error(None, INVALID_REQUEST, "Invalid Request: the id must be a string or a number")]
        request_id = message.get("id")
        if message.get("jsonrpc") != "2.0" or not isinstance(message["method"], str):
            return [_error(request_id, INVALID_REQUEST, "Invalid Request: jsonrpc must be \"2.0\" and method a string")]
        params = message.get("params", {})
        if not is_request:
            self.notification(message["method"])
            return []  # a notification never gets a reply, not even an error
        if not isinstance(params, dict):
            return [_error(request_id, INVALID_PARAMS, "Invalid params: params must be an object")]
        try:
            result = self.request(message["method"], params)
        except ProtocolError as exc:
            return [_error(request_id, exc.code, exc.message)]
        except Exception:  # keep running; the details go to stderr, never into the reply
            traceback.print_exc(file=sys.stderr)
            return [_error(request_id, INTERNAL_ERROR, "Internal error")]
        return [{"jsonrpc": "2.0", "id": request_id, "result": result}]

    def notification(self, method):
        if method == "notifications/initialized":
            self.initialized = True
        # Any other notification (notifications/cancelled, unknown ones) is ignored.

    def request(self, method, params):
        if method == "initialize":
            requested = params.get("protocolVersion")
            if not isinstance(requested, str):
                raise ProtocolError(INVALID_PARAMS, "Invalid params: initialize needs a protocolVersion string")
            version = requested if requested in SUPPORTED_VERSIONS else SUPPORTED_VERSIONS[0]
            return {"protocolVersion": version, "capabilities": {"tools": {}}, "serverInfo": dict(SERVER_INFO)}
        if method == "ping":
            return {}
        if method == "tools/list":
            return {"tools": [tool_definition(self.scorer.boards)] + gate_tool_definitions()}
        if method == "tools/call":
            self.calls += 1  # every tools/call counts, whatever it names (FINAL_CONTRACT.md §2)
            if self.calls > CALL_LIMIT:
                return {"content": [{"type": "text", "text": CALL_LIMIT_REFUSAL}], "isError": True}
            name = params.get("name")
            if not isinstance(name, str):
                raise ProtocolError(INVALID_PARAMS, "Invalid params: tools/call needs a tool name")
            if name not in TOOL_NAMES:
                raise ProtocolError(INVALID_PARAMS, UNKNOWN_TOOL)
            arguments = params.get("arguments", {})
            if not isinstance(arguments, dict):
                raise ProtocolError(INVALID_PARAMS, "Invalid params: tools/call arguments must be an object")
            try:
                answer = self.scorer.score(arguments) if name == TOOL_NAME else getattr(self.gate, name)(arguments)
            except ToolRefusal as refusal:
                return {"content": [{"type": "text", "text": str(refusal)}], "isError": True}
            return {"content": [{"type": "text", "text": json.dumps(answer, ensure_ascii=False)}], "isError": False}
        raise ProtocolError(METHOD_NOT_FOUND, "Method not found")


def utc_now():
    return datetime.now(timezone.utc).isoformat(timespec="microseconds").replace("+00:00", "Z")


class Transcript:
    """transcripts/mcp_server_<UTC of start>.jsonl, opened new ("x"); a second start in the same second adds _2, _3."""

    def __init__(self, root, started):
        folder = Path(root) / TRANSCRIPT_DIR
        folder.mkdir(exist_ok=True)
        stamp = started.astimezone(timezone.utc).strftime("%Y-%m-%dT%H%M%SZ")
        for n in itertools.count(1):
            self.path = folder / (f"mcp_server_{stamp}.jsonl" if n == 1 else f"mcp_server_{stamp}_{n}.jsonl")
            try:
                self.handle = open(self.path, "x", encoding="utf-8")
                break
            except FileExistsError:
                continue

    def record(self, direction, line):
        # json.dumps escapes everything outside ASCII, so even invalid UTF-8 (kept as surrogate escapes) is lossless.
        self.handle.write(json.dumps({"utc": utc_now(), "direction": direction, "line": line}) + "\n")
        self.handle.flush()

    def close(self):
        self.handle.close()


def serve(server, transcript, stdin, stdout):
    """Read lines until EOF; record each, answer it, record and send each answer."""
    while True:
        raw = stdin.readline()
        if not raw:
            return
        line = raw[:-1] if raw.endswith(b"\n") else raw
        transcript.record("client->server", line.decode("utf-8", "surrogateescape"))
        for response in server.handle(line):
            text = json.dumps(response, separators=(",", ":"))  # ASCII only: one line, always encodable
            transcript.record("server->client", text)
            try:
                stdout.write(text.encode("ascii") + b"\n")
                stdout.flush()
            except BrokenPipeError:
                return  # the client has gone


def main(argv=None, root=_JS3, corpus=seal_draw.CORPUS, stdin=None, stdout=None, stderr=None, now=None, clock=None):
    """now: the session's start, which names the transcript; clock: the gate tools' current time (tests pass one)."""
    stderr = stderr or sys.stderr
    protocol_out = stdout or sys.stdout.buffer
    saved = sys.stdout
    sys.stdout = stderr  # nothing but protocol ever reaches the real stdout, not even a stray print or --help
    try:
        argparse.ArgumentParser(prog="mcp_server.py",
                                description="WorthLoop's MCP server over stdio: FILTER v2 and the approval gate's "
                                            "read-only status; no approval.").parse_args(argv)
        transcript = Transcript(root, now or datetime.now(timezone.utc))
        stderr.write(f"worthloop MCP server: tools {', '.join(TOOL_NAMES)}; transcript {transcript.path}\n")
        try:
            serve(Server(root, corpus, clock), transcript, stdin or sys.stdin.buffer, protocol_out)
        finally:
            transcript.close()
    finally:
        sys.stdout = saved
    return 0


if __name__ == "__main__":
    sys.exit(main())
