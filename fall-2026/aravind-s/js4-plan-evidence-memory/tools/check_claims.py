"""The independent checker of one JS4 run (PLAN.md v1.0, step S6 and its evidence matrix).

Usage, from the repo root:

    python3 -I tools/check_claims.py runs/<run id> [--state <dir>]

What it reads, and nothing else: the run folder (trace.jsonl, summary.json, verdicts.json and the saved answers
under boards/), the memory version files the trace names (in the --state folder), and persona/jane-doe.json. It
writes nothing. It prints the JSON of evidence.json (js4/FORMATS.md) on standard output. Exit 0: every blocking
claim passed. Exit 1: a blocking claim failed or could not be checked. Exit 2: the run folder cannot be read.

Why it can fail differently from the agent: it imports only the standard library and nothing from this repo. Its
readers of the three systems' answers, its HTML-to-text step, its sentence splitter, its table of US states and its
patterns are its own, written from js4/FORMATS.md, PLAN.md and GATE.md's field mapping, never from the agent's code.
It never reads diff.json: new and gone are recounted from the saved answer and the memory version the trace names.

Built to js4/FORMATS.md as of commit 8823f38. Where FORMATS.md leaves a gap, this file takes the most literal
reading it could find, as follows.

1. The --state folder defaults to the "state" folder beside the run folder's parent (runs/<id> gives state/; a
   sandbox's <dir>/runs/<id> gives <dir>/state). A memory file is looked up there by the name the trace's
   memory_read line gives, which must be FORMATS.md's name for that board and version.
2. The answer that counts is the attempt named by the board's board_status line, at
   boards/<board>/attempt-<n>.json.gz in the run folder. Its uncompressed SHA-256 must equal the trace's answer line,
   and the meta file, when there is one, must agree with the trace on the status and the SHA-256. Otherwise every
   claim that depends on the answer is "not checked". The same holds for the memory file and its memory_read line.
3. A board is readable when the trace says HTTP 200, the body is JSON, its list of postings (Ashby and Greenhouse:
   "jobs"; Lever: the top level) is not empty, and every posting has a non-empty id. A missing title does not make
   the answer unreadable (FILTER.md v1.1 reads the rest of such a board). Ids are compared as strings.
4. counts.postings is the number of entries in that list. counts.new and counts.gone count distinct ids: new ids are
   in the answer and not seen in the memory version; gone ids are listed in that version and not in the answer.
   counts.gone also needs one summary "gone" entry per gone id.
5. A board with more than one memory_read or board_status line is a contradiction: what depends on it is not
   checked. A board the summary does not call "read" passes its board status when the trace agrees, whatever its
   answer holds (that direction writes nothing); its counts must be null, and a new, gone or live claim on it fails.
6. A gone entry's last_seen_run must be the run id of the version's last run with listed ids (version 0:
   last_run.run_id), since that is the run that last listed every gone id.
7. The run's source is summary.json's (or else run_start's). A replay (source starting with "replay") must say
   listed_on, and a live run (source "live") must say live; a seeded or staged run may say either; any other source
   fails the live claims. The listed_on date is compared with the counted answer's received_at for the report only,
   since FORMATS.md does not say which date a replay keeps.
8. Location: each place is read from GATE.md's fields with this file's own tables. A place is "in the US" when its
   structured country says so, or its text has a US state (code or name) or a US marker ("United States", "USA",
   "US", "U.S."). It is "outside the US" when it names another country or world region from this file's list (for
   Lever, also when a single-place posting's country field is not US and the text has no US marker). Anything else
   (a bare "Remote", a bare "London") cannot be read. "Remote in the US": Lever's workplaceType remote with country
   US (GATE.md); Ashby's workplaceType Remote with a US place; on Greenhouse, a place whose text says remote and is a
   US place. The category follows FORMATS.md; a posting with no US place and at least one place outside the US gets
   this file's fifth reading, "outside US", which no claim can match, since such a posting is rejected. Each claimed
   place must name one of the posting's places, cities, states or countries.
9. Sentences are compared after whitespace normalization (any run of whitespace is one space). If that fails, they
   are compared again with all whitespace removed, so a tag one reader turned into a space and the other dropped
   does not make two sentences differ. An empty claimed sentence is not in the text. A work-authorization sentence
   this file's pattern finds counts as on the line only when it is contained in one of the claim's sentences
   (FORMATS.md, 8823f38). So a claimed sentence that holds it passes, even one longer than this file's sentence, and
   a quote cut short (a claimed "To comply with U.S." for the whole export-control sentence) fails.
10. Pay: a sentence is pay when it names salary, base pay, pay range or compensation and holds two amounts with a
    currency (a range joined by "-", an en dash, an em dash or "to", or two amounts each with a currency). An
    amounts line whose previous non-empty line is a pay heading (a pay word, no amount) is pay too, alone or joined
    to its heading, as on Verkada ("Estimated Annual Pay Range", then "$170,000" and "$200,000 USD" on the next
    line). Amounts are compared number for number after units ("$230K" is 230,000, "$1.2M" is 1,200,000, "130.000"
    with three digits after the dot is 130,000). A bare "$" fits any dollar currency; a code such as USD wins.
11. The run folder cannot be read (exit 2) when it is not a folder, when trace.jsonl or summary.json is missing or
    not JSON, when summary.json has no list of boards, or when summary.json or the trace's run_start names another
    run id than the folder's name. The output then has the same shape, with no results and an "error" field.
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import html
import json
import re
import sys
import zlib
from pathlib import Path

CHECKER = "tools/check_claims.py"
BLOCKING = ("board status", "counts.postings", "counts.new", "counts.gone", "counts.kept+rejected+cannot_tell",
            "new", "gone", "live")
COUNT_CLAIMS = ("counts.postings", "counts.new", "counts.gone", "counts.kept+rejected+cannot_tell")
SYSTEMS = ("ashby", "greenhouse", "lever")
FATES = ("kept", "rejected", "cannot_tell")
PERSONA = Path(__file__).resolve().parent.parent / "persona" / "jane-doe.json"


class Unreadable(Exception):
    """The run folder cannot be read at all (exit 2)."""


class NotChecked(Exception):
    """A source a claim depends on is missing, unreadable or does not match the trace."""


# ---------------------------------------------------------------------------------------------------------------
# Small helpers

def shown(path) -> str:
    """A path as the report shows it: relative to the current folder when it is inside it."""
    path = Path(path)
    try:
        return str(path.resolve().relative_to(Path.cwd().resolve()))
    except ValueError:
        return str(path)


def as_int(value):
    """An int from an int or a string of digits, else None (a bool is not a number here)."""
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, str) and value.strip().isdigit():
        return int(value.strip())
    return None


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def short(text, limit: int = 90) -> str:
    text = " ".join(str(text).split())
    return text if len(text) <= limit else text[: limit - 3] + "..."


def norm(text) -> str:
    """Whitespace normalization: every run of whitespace is one space."""
    return " ".join(str(text).split())


def squeeze(text) -> str:
    """All whitespace removed."""
    return "".join(str(text).split())


def result(claim, board, posting_id, claimed, found, passed, why, source) -> dict:
    return {"claim": claim, "board": board, "posting_id": posting_id, "claimed": claimed, "found": found,
            "result": "pass" if passed else "fail", "blocking": claim in BLOCKING, "why": why, "source": source}


def not_checked(claim, board, posting_id, claimed, why, source) -> dict:
    return {"claim": claim, "board": board, "posting_id": posting_id, "claimed": claimed, "found": None,
            "result": "not checked", "blocking": claim in BLOCKING, "why": why, "source": source}


def split_board(board: str):
    """("greenhouse", "verkada") from "greenhouse-verkada"; NotChecked for an unknown system."""
    system, _, name = str(board).partition("-")
    if system not in SYSTEMS or not name:
        raise NotChecked(f"{board!r} is not <system>-<name> for one of {', '.join(SYSTEMS)}")
    return system, name


def posting_id(item):
    """A posting's id as a string, or None when it has none."""
    value = item.get("id") if isinstance(item, dict) else None
    if value is None or isinstance(value, bool):
        return None
    text = str(value).strip()
    return text or None


# ---------------------------------------------------------------------------------------------------------------
# The run folder: trace, summary, verdicts

def read_json_file(path: Path, what: str):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise NotChecked(f"{what} {shown(path)} is missing")
    except (OSError, UnicodeDecodeError, ValueError):
        raise NotChecked(f"{what} {shown(path)} is not readable JSON")


class Trace:
    """The trace lines this checker reads, indexed by kind and board."""

    def __init__(self, path: Path):
        try:
            text = path.read_text(encoding="utf-8")
        except FileNotFoundError:
            raise Unreadable(f"{shown(path)} is missing")
        except (OSError, UnicodeDecodeError):
            raise Unreadable(f"{shown(path)} cannot be read as UTF-8 text")
        self.path = path
        self.source, self.run_id = None, None
        self.memory, self.status, self.answers = {}, {}, {}
        for number, line in enumerate(text.splitlines(), 1):
            if not line.strip():
                continue
            try:
                item = json.loads(line)
            except ValueError:
                raise Unreadable(f"line {number} of {shown(path)} is not JSON")
            if not isinstance(item, dict):
                raise Unreadable(f"line {number} of {shown(path)} is not a JSON object")
            kind, board = item.get("kind"), str(item.get("board"))
            if kind == "run_start" and self.source is None:
                self.source, self.run_id = item.get("source"), item.get("run_id")
            elif kind == "memory_read":
                self.memory.setdefault(board, []).append(item)
            elif kind == "board_status":
                self.status.setdefault(board, []).append(item)
            elif kind == "answer":
                self.answers[(board, as_int(item.get("attempt")))] = item

    def board_status(self, board):
        """(status, attempt, None) from the board's one board_status line, or (None, None, why)."""
        lines = self.status.get(board, [])
        if not lines:
            return None, None, "the trace has no board_status line for this board"
        if len(lines) > 1:
            return None, None, f"the trace has {len(lines)} board_status lines for this board"
        return lines[0].get("status"), as_int(lines[0].get("attempt")), None


class Answer:
    """One saved answer, read by this file's own reader."""

    def __init__(self, board, system, attempt, path, digest, status, received_at, body):
        self.board, self.system, self.attempt, self.path = board, system, attempt, path
        self.sha256, self.status, self.received_at = digest, status, received_at
        self.postings, self.readable, self.why = read_postings(system, status, body)
        self.ids = [posting_id(p) for p in self.postings] if self.readable else []
        self.id_set = set(self.ids)
        self.by_id = {}
        if self.readable:
            for item, pid in zip(self.postings, self.ids):
                self.by_id.setdefault(pid, item)
        self.untitled = 0
        if self.readable:
            key = "text" if system == "lever" else "title"
            self.untitled = sum(1 for p in self.postings if not (isinstance(p.get(key), str) and p[key].strip()))


def read_postings(system, status, body: bytes):
    """(postings, readable, why): this file's own reading of one answer's bytes."""
    if as_int(status) != 200:
        return [], False, f"the saved answer is HTTP {status}"
    try:
        data = json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, ValueError):
        return [], False, "the saved answer is not JSON"
    if system == "lever":
        items = data if isinstance(data, list) else None
    else:
        items = data.get("jobs") if isinstance(data, dict) else None
    if not isinstance(items, list):
        return [], False, "the saved answer has no list of postings"
    if not items:
        return [], False, "the saved answer's list of postings is empty"
    for number, item in enumerate(items):
        if posting_id(item) is None:
            return [], False, f"posting {number} of the saved answer has no id"
    return items, True, f"HTTP 200, JSON, {len(items)} postings, each with an id"


class Memory:
    """The memory version the trace names: its seen ids, its listed ids and the run that listed them."""

    def __init__(self, version, path, digest, seen, listed, last_listed_run):
        self.version, self.path, self.sha256, self.seen, self.listed = version, path, digest, seen, listed
        self.last_listed_run = last_listed_run


class Run:
    """The run folder and the files it names, each read once."""

    def __init__(self, run_dir: Path, state_dir: Path):
        if not run_dir.is_dir():
            raise Unreadable(f"{shown(run_dir)} is not a folder")
        self.run_dir, self.state_dir = run_dir, state_dir
        self.trace = Trace(run_dir / "trace.jsonl")
        try:
            self.summary = read_json_file(run_dir / "summary.json", "the summary")
        except NotChecked as problem:
            raise Unreadable(str(problem))
        if not isinstance(self.summary, dict) or not isinstance(self.summary.get("boards"), list):
            raise Unreadable(f"{shown(run_dir / 'summary.json')} has no list of boards")
        for key in ("claims", "gone"):
            if not isinstance(self.summary.get(key, []), list):
                raise Unreadable(f"{shown(run_dir / 'summary.json')}: {key!r} is not a list")
        if not self.summary["boards"] and not self.trace.status:
            raise Unreadable("neither summary.json nor the trace names a board")
        for what, named in (("summary.json", self.summary.get("run_id")), ("the trace's run_start", self.trace.run_id)):
            if named is not None and str(named) != run_dir.name:
                raise Unreadable(f"{what} names run {named}, but the run folder is {run_dir.name}")
        self.source = self.summary.get("source") or self.trace.source or ""
        self.trace_file = shown(run_dir / "trace.jsonl")
        self._answers, self._memories, self._verdicts = {}, {}, None

    # The counted answer of a board, read once
    def answer(self, board) -> Answer:
        if board not in self._answers:
            try:
                self._answers[board] = self._read_answer(board)
            except NotChecked as problem:
                self._answers[board] = problem
        found = self._answers[board]
        if isinstance(found, NotChecked):
            raise found
        return found

    def _read_answer(self, board) -> Answer:
        system, _ = split_board(board)
        status, attempt, why = self.trace.board_status(board)
        if why:
            raise NotChecked(why)
        if status != "read":
            raise NotChecked(f"the trace says the board is {status}, so no answer counts")
        if attempt is None:
            raise NotChecked("the board_status line names no attempt")
        line = self.trace.answers.get((board, attempt))
        if line is None:
            raise NotChecked(f"the trace has no answer line for attempt {attempt}")
        folder = self.run_dir / "boards" / board
        path = folder / f"attempt-{attempt}.json.gz"
        named = str(line.get("file") or "").replace("\\", "/")
        if named and not named.endswith(f"boards/{board}/attempt-{attempt}.json.gz"):
            raise NotChecked(f"the trace's answer line names {named}, not this board's attempt-{attempt}.json.gz")
        try:
            packed = path.read_bytes()
        except OSError:
            raise NotChecked(f"the saved answer {shown(path)} is missing")
        try:
            body = gzip.decompress(packed)
        except (OSError, EOFError, zlib.error):
            raise NotChecked(f"the saved answer {shown(path)} cannot be decompressed")
        digest = sha256(body)
        if digest != line.get("sha256"):
            raise NotChecked(f"the saved answer's SHA-256 is {digest[:12]}..., the trace says "
                             f"{short(line.get('sha256'), 15)}")
        received_at = None
        meta_path = folder / f"attempt-{attempt}.meta.json"
        if meta_path.exists():
            meta = read_json_file(meta_path, "the meta file")
            if not isinstance(meta, dict) or meta.get("sha256") != digest:
                raise NotChecked(f"the meta file {shown(meta_path)} names another SHA-256 than the trace")
            if as_int(meta.get("status")) != as_int(line.get("status")):
                raise NotChecked(f"the meta file says HTTP {meta.get('status')}, the trace says "
                                 f"HTTP {line.get('status')}")
            received_at = meta.get("received_at")
        return Answer(board, system, attempt, path, digest, line.get("status"), received_at, body)

    # The memory version the trace names, read once
    def memory(self, board) -> Memory:
        if board not in self._memories:
            try:
                self._memories[board] = self._read_memory(board)
            except NotChecked as problem:
                self._memories[board] = problem
        found = self._memories[board]
        if isinstance(found, NotChecked):
            raise found
        return found

    def _read_memory(self, board) -> Memory:
        system, name = split_board(board)
        lines = self.trace.memory.get(board, [])
        if not lines:
            raise NotChecked("the trace names no memory version for this board")
        if len(lines) > 1:
            raise NotChecked(f"the trace names {len(lines)} memory versions for this board")
        line = lines[0]
        version = as_int(line.get("version"))
        if version is None:
            raise NotChecked("the trace's memory_read line has no version number")
        expected = f"{board}.json" if version == 0 else f"{board}.v{version}.json"
        named = str(line.get("file") or "").replace("\\", "/").rsplit("/", 1)[-1]
        if named != expected:
            raise NotChecked(f"the trace names {line.get('file')!r} for version {version}; FORMATS.md names {expected}")
        path = self.state_dir / expected
        try:
            raw = path.read_bytes()
        except OSError:
            raise NotChecked(f"the memory file {shown(path)} is missing")
        digest = sha256(raw)
        if digest != line.get("sha256"):
            raise NotChecked(f"the memory file's SHA-256 is {digest[:12]}..., the trace says "
                             f"{short(line.get('sha256'), 15)}")
        try:
            data = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, ValueError):
            raise NotChecked(f"the memory file {shown(path)} is not JSON")
        if not isinstance(data, dict) or data.get("system") != system or data.get("name") != name:
            raise NotChecked(f"the memory file {shown(path)} is not this board's")
        if version == 0:
            if data.get("schema") != 2:
                raise NotChecked(f"version 0 must be the schema-2 file, and {shown(path)} says schema "
                                 f"{data.get('schema')}")
            last = data.get("last_run") if isinstance(data.get("last_run"), dict) else {}
            if not isinstance(data.get("seen_ids"), list) or not isinstance(last.get("posting_ids", []), list):
                raise NotChecked(f"{shown(path)} has no list of seen_ids or last_run.posting_ids")
            seen = {str(x) for x in data["seen_ids"]}
            listed = {str(x) for x in last.get("posting_ids", [])}
            return Memory(0, path, digest, seen, listed, last.get("run_id"))
        if data.get("schema") != 3 or as_int(data.get("version")) != version:
            raise NotChecked(f"{shown(path)} is not schema 3 version {version}")
        if not isinstance(data.get("seen"), dict) or not isinstance(data.get("runs", []), list):
            raise NotChecked(f"{shown(path)} has no 'seen' object or no list of runs")
        listed, last_run = set(), None
        for run in data.get("runs", []):
            if isinstance(run, dict) and isinstance(run.get("listed_ids"), list):
                listed, last_run = {str(x) for x in run["listed_ids"]}, run.get("run_id")
        return Memory(version, path, digest, {str(x) for x in data["seen"]}, listed, last_run)

    # verdicts.json, counted per board
    def verdict_counts(self):
        if self._verdicts is None:
            try:
                data = read_json_file(self.run_dir / "verdicts.json", "verdicts.json")
                records = data.get("records") if isinstance(data, dict) else None
                if not isinstance(records, list):
                    raise NotChecked("verdicts.json has no list of records")
                counts = {}
                for record in records:
                    record = record if isinstance(record, dict) else {}
                    board = counts.setdefault(str(record.get("board")), {"kept": 0, "rejected": 0, "cannot_tell": 0,
                                                                         "other": 0})
                    fate = record.get("fate")
                    board[fate if fate in FATES else "other"] += 1
                self._verdicts = counts
            except NotChecked as problem:
                self._verdicts = problem
        if isinstance(self._verdicts, NotChecked):
            raise self._verdicts
        return self._verdicts

    def claim_board_problem(self, board):
        """None when the trace calls the board read; else (result, why) for any new, gone or live claim on it."""
        status, _, why = self.trace.board_status(board)
        if why:
            return "not checked", why
        if status != "read":
            return "fail", f"the trace says the board is {status}, so none of its postings counts as new, gone or live"
        return None


# ---------------------------------------------------------------------------------------------------------------
# The checks of one board: its status and its counts line

def check_board(run: Run, entry) -> list:
    entry = entry if isinstance(entry, dict) else {}
    board = str(entry.get("board"))
    claimed = entry.get("status")
    status, attempt, why = run.trace.board_status(board)
    out = []
    answer, answer_problem = None, why
    if not why and status != "read":
        answer_problem = f"the trace says the board is {status}, so no answer counts"
    if status == "read":
        try:
            answer = run.answer(board)
        except NotChecked as problem:
            answer_problem = str(problem)
    source = shown(answer.path) if answer else run.trace_file

    # board status
    found = {"trace_status": status, "attempt": attempt}
    if answer:
        found.update({"http_status": answer.status, "readable": answer.readable, "postings": len(answer.postings),
                      "untitled": answer.untitled})
    if why:
        out.append(not_checked("board status", board, None, claimed, why, run.trace_file))
    elif claimed != status:
        out.append(result("board status", board, None, claimed, found, False,
                          f"the summary says {claimed}, the trace says {status}", run.trace_file))
    elif claimed == "read":
        if answer_problem:
            out.append(not_checked("board status", board, None, claimed, answer_problem, source))
        elif not answer.readable:
            out.append(result("board status", board, None, claimed, found, False,
                              f"the summary says read, but {answer.why}, so it could not have been read", source))
        elif entry.get("answer_sha256") != answer.sha256:
            out.append(result("board status", board, None, claimed, found, False,
                              f"the summary names answer {short(entry.get('answer_sha256'), 15)}, the trace and the "
                              f"saved attempt {attempt} are {answer.sha256[:12]}...", source))
        else:
            out.append(result("board status", board, None, claimed, found, True,
                              f"read: {answer.why} (attempt {attempt})", source))
    elif claimed in ("unverified", "not visited"):
        reason = (run.trace.status.get(board) or [{}])[0].get("reason")
        out.append(result("board status", board, None, claimed, found, True,
                          f"the trace agrees ({short(reason or 'no reason given', 80)}); a board not read writes "
                          "nothing, so its answer is not needed here", run.trace_file))
    else:
        out.append(result("board status", board, None, claimed, found, False,
                          f"{claimed!r} is not read, unverified or not visited", run.trace_file))

    counts = entry.get("counts")
    if claimed != "read":
        if counts is not None:
            for name in COUNT_CLAIMS:
                out.append(result(name, board, None, counts, None, False,
                                  f"the summary gives counts for a board it calls {claimed}; FORMATS.md says null",
                                  run.trace_file))
        return out
    if not isinstance(counts, dict):
        for name in COUNT_CLAIMS:
            out.append(result(name, board, None, counts, None, False,
                              "the summary calls the board read but gives no counts line", run.trace_file))
        return out
    out.append(check_postings(answer, answer_problem, board, counts, source))
    out += check_new_gone(run, answer, answer_problem, board, entry, counts)
    out.append(check_fates(run, answer, board, counts))
    return out


def is_count(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def same_number(claimed, found) -> bool:
    return is_count(claimed) and claimed == found


def check_postings(answer, problem, board, counts, source) -> dict:
    claimed = counts.get("postings")
    if answer is None:
        return not_checked("counts.postings", board, None, claimed, problem, source)
    if not answer.readable:
        return result("counts.postings", board, None, claimed, None, False,
                      f"{answer.why}, so no count follows from it", source)
    found = len(answer.postings)
    repeated = found - len(answer.id_set)
    why = f"the saved answer lists {found} postings"
    if repeated:
        why += f" ({repeated} of them repeat an id)"
    if not same_number(claimed, found):
        why = f"the summary says {claimed}, but {why}"
    return result("counts.postings", board, None, claimed, found, same_number(claimed, found), why, source)


def check_new_gone(run: Run, answer, problem, board, entry, counts) -> list:
    claimed_new, claimed_gone = counts.get("new"), counts.get("gone")
    if answer is None:
        return [not_checked("counts.new", board, None, claimed_new, problem, run.trace_file),
                not_checked("counts.gone", board, None, claimed_gone, problem, run.trace_file)]
    if not answer.readable:
        why = f"{answer.why}, so no count follows from it"
        return [result("counts.new", board, None, claimed_new, None, False, why, shown(answer.path)),
                result("counts.gone", board, None, claimed_gone, None, False, why, shown(answer.path))]
    try:
        memory = run.memory(board)
    except NotChecked as missing:
        return [not_checked("counts.new", board, None, claimed_new, str(missing), shown(answer.path)),
                not_checked("counts.gone", board, None, claimed_gone, str(missing), shown(answer.path))]
    source = f"{shown(answer.path)} and {shown(memory.path)}"
    mixup = ""
    if as_int(entry.get("memory_version_read")) != memory.version or entry.get("memory_sha256_read") != memory.sha256:
        mixup = (f"; the summary names memory version {entry.get('memory_version_read')} "
                 f"({short(entry.get('memory_sha256_read'), 15)}), the trace names version {memory.version} "
                 f"({memory.sha256[:12]}...)")
    new = len(answer.id_set - memory.seen)
    gone_ids = memory.listed - answer.id_set
    gone_entries = sum(1 for g in run.summary.get("gone") or [] if isinstance(g, dict) and str(g.get("board")) == board)
    out = []
    why = f"{new} ids in the answer are not seen in memory version {memory.version}"
    if not same_number(claimed_new, new):
        why = f"the summary says {claimed_new}, but {why}"
    out.append(result("counts.new", board, None, claimed_new, new, same_number(claimed_new, new) and not mixup,
                      why + mixup, source))
    why = f"{len(gone_ids)} ids listed in memory version {memory.version} are not in the answer"
    passed = same_number(claimed_gone, len(gone_ids)) and not mixup
    if not same_number(claimed_gone, len(gone_ids)):
        why = f"the summary says {claimed_gone}, but {why}"
    if gone_entries != len(gone_ids):
        passed = False
        why += f"; the summary's gone list has {gone_entries} entries for this board"
    out.append(result("counts.gone", board, None, claimed_gone, len(gone_ids), passed, why + mixup, source))
    return out


def check_fates(run: Run, answer, board, counts) -> dict:
    claimed = {fate: counts.get(fate) for fate in FATES}
    label = "a copying check only (the checker cannot re-run FILTER.md, so a wrong verdict passes): "
    source = shown(run.run_dir / "verdicts.json")
    try:
        per_board = run.verdict_counts()
    except NotChecked as problem:
        return not_checked("counts.kept+rejected+cannot_tell", board, None, claimed, label + str(problem), source)
    fates = per_board.get(board, {"kept": 0, "rejected": 0, "cannot_tell": 0, "other": 0})
    found = {fate: fates[fate] for fate in FATES}
    found["sum"] = sum(found.values())
    found["other_fates"] = fates["other"]
    postings = counts.get("postings")
    problems = []
    for fate in FATES:
        if not same_number(claimed[fate], fates[fate]):
            problems.append(f"{fate} {claimed[fate]} in the summary, {fates[fate]} in verdicts.json")
    if fates["other"]:
        problems.append(f"{fates['other']} records in verdicts.json have another fate")
    total = sum(claimed[f] for f in FATES) if all(is_count(claimed[f]) for f in FATES) else None
    if total is None or not same_number(postings, total):
        problems.append(f"kept+rejected+cannot_tell is {total}, counts.postings is {postings}")
    if answer is not None and answer.readable:
        found["postings_in_answer"] = len(answer.postings)
    why = label + ("; ".join(problems) if problems else
                   f"the summary's {claimed['kept']} kept, {claimed['rejected']} rejected and "
                   f"{claimed['cannot_tell']} cannot tell match verdicts.json and add up to {postings}")
    return result("counts.kept+rejected+cannot_tell", board, None, claimed, found, not problems, why, source)


# ---------------------------------------------------------------------------------------------------------------
# The claims of one new kept posting, and the gone entries

def check_claim(run: Run, claim, persona, persona_problem, seen_claims) -> list:
    claim = claim if isinstance(claim, dict) else {}
    board = str(claim.get("board"))
    pid = None if claim.get("posting_id") is None else str(claim.get("posting_id"))
    twice = (board, pid) in seen_claims
    seen_claims.add((board, pid))
    problem = run.claim_board_problem(board)
    out = [check_new(run, claim, board, pid, problem, twice), check_live(run, claim, board, pid, problem)]

    posting, missing = None, None
    if pid is None:
        missing = "the claim has no posting_id"
    elif problem:
        missing = problem[1]
    else:
        try:
            answer = run.answer(board)
            posting = answer.by_id.get(pid) if answer.readable else None
            if posting is None:
                missing = "the posting is not in the counted answer"
        except NotChecked as unread:
            missing = str(unread)
    if posting is not None:
        system, source = answer.system, shown(answer.path)
        text = posting_text(system, posting)
        out.append(check_location(claim, board, pid, system, posting, persona, persona_problem, source))
        out.append(check_work_authorization(claim, board, pid, text, source))
        out.append(check_pay(claim, board, pid, text, source))
    else:
        for name, field in (("location", "location"), ("work authorization", "work_authorization"), ("pay", "pay")):
            out.append(not_checked(name, board, pid, claim.get(field), missing, run.trace_file))
    return out


def check_new(run: Run, claim, board, pid, problem, twice) -> dict:
    claimed = claim.get("new")
    if pid is None:
        return not_checked("new", board, pid, claimed, "the claim has no posting_id", run.trace_file)
    if "new" not in claim:
        return result("new", board, pid, None, None, False, "the claim has no 'new' field", run.trace_file)
    if problem:
        if problem[0] == "not checked":
            return not_checked("new", board, pid, claimed, problem[1], run.trace_file)
        return result("new", board, pid, claimed, None, False, problem[1], run.trace_file)
    if twice:
        return result("new", board, pid, claimed, None, False, "the summary claims this posting more than once",
                      run.trace_file)
    try:
        answer = run.answer(board)
        if not answer.readable:
            return result("new", board, pid, claimed, None, False, f"{answer.why}, so nothing in it is new",
                          shown(answer.path))
        memory = run.memory(board)
    except NotChecked as unread:
        return not_checked("new", board, pid, claimed, str(unread), run.trace_file)
    in_answer, seen = pid in answer.id_set, pid in memory.seen
    found = {"in_answer": in_answer, "seen_in_memory": seen}
    is_new = in_answer and not seen
    if not in_answer:
        fact = "the id is not in the counted answer"
    elif seen:
        fact = f"memory version {memory.version} has already seen this id"
    else:
        fact = f"the id is in the answer and not seen in memory version {memory.version}"
    passed = claimed is is_new
    why = fact if passed else f"the claim says new is {json.dumps(claimed)}, but {fact}"
    return result("new", board, pid, claimed, found, passed, why, f"{shown(answer.path)} and {shown(memory.path)}")


def check_live(run: Run, claim, board, pid, problem) -> dict:
    source_label = str(run.source)
    if "listed_on" in claim:
        claimed = {"listed_on": claim.get("listed_on")}
    elif "live" in claim:
        claimed = claim.get("live")
    else:
        return result("live", board, pid, None, None, False, "the claim has neither live nor listed_on",
                      run.trace_file)
    if pid is None:
        return not_checked("live", board, pid, claimed, "the claim has no posting_id", run.trace_file)
    if problem:
        if problem[0] == "not checked":
            return not_checked("live", board, pid, claimed, problem[1], run.trace_file)
        return result("live", board, pid, claimed, None, False, problem[1], run.trace_file)
    try:
        answer = run.answer(board)
    except NotChecked as unread:
        return not_checked("live", board, pid, claimed, str(unread), run.trace_file)
    posting = answer.by_id.get(pid) if answer.readable else None
    listed_flag = None
    if posting is not None and answer.system == "ashby":
        listed_flag = posting.get("isListed")
    is_live = posting is not None and (answer.system != "ashby" or listed_flag is True)
    found = {"in_answer": posting is not None}
    if answer.system == "ashby":
        found["isListed"] = listed_flag
    if posting is None:
        fact = "the id is not in the counted answer" if answer.readable else answer.why
    elif not is_live:
        fact = f"the posting is in the answer, but its isListed is {json.dumps(listed_flag)}"
    else:
        fact = "the id is in the counted answer" + (" with isListed true" if answer.system == "ashby" else "")
    if isinstance(claimed, dict):
        found["answer_received_at"] = answer.received_at
        passed = is_live
        why = fact if passed else f"the claim says listed on {claim.get('listed_on')}, but {fact}"
        day = str(answer.received_at or "")[:10]
        if source_label == "live":
            passed = False
            why += "; this is a live run, and only a replay says listed_on instead of live (FORMATS.md)"
        elif day and str(claim.get("listed_on"))[:10] != day:
            why += f"; note: the saved answer's received_at is {day}"
    else:
        passed = claimed is is_live
        why = fact if passed else f"the claim says live is {json.dumps(claimed)}, but {fact}"
        if source_label.startswith("replay"):
            passed = False
            why += "; in a replay the claim must say listed_on, not live (FORMATS.md)"
    if source_label != "live" and not source_label.startswith(("replay", "seeded", "staged")):
        passed = False
        why += f"; the run's source {source_label!r} is not live, a replay, seeded or staged (FORMATS.md)"
    return result("live", board, pid, claimed, found, passed, why, shown(answer.path))


def check_gone(run: Run, entry, seen_gone) -> dict:
    entry = entry if isinstance(entry, dict) else {}
    board = str(entry.get("board"))
    pid = None if entry.get("posting_id") is None else str(entry.get("posting_id"))
    claimed = {"posting_id": pid, "last_seen_run": entry.get("last_seen_run")}
    twice = (board, pid) in seen_gone
    seen_gone.add((board, pid))
    if pid is None:
        return not_checked("gone", board, pid, claimed, "the gone entry has no posting_id", run.trace_file)
    problem = run.claim_board_problem(board)
    if problem:
        if problem[0] == "not checked":
            return not_checked("gone", board, pid, claimed, problem[1], run.trace_file)
        return result("gone", board, pid, claimed, None, False, problem[1], run.trace_file)
    try:
        answer = run.answer(board)
        if not answer.readable:
            return result("gone", board, pid, claimed, None, False, f"{answer.why}, so nothing counts as gone",
                          shown(answer.path))
        memory = run.memory(board)
    except NotChecked as unread:
        return not_checked("gone", board, pid, claimed, str(unread), run.trace_file)
    listed, in_answer = pid in memory.listed, pid in answer.id_set
    found = {"listed_in_memory": listed, "in_answer": in_answer, "last_listed_run": memory.last_listed_run}
    passed = listed and not in_answer and not twice
    if twice:
        why = "the summary lists this gone posting more than once"
    elif not listed:
        why = f"memory version {memory.version} does not list this id"
    elif in_answer:
        why = "the id is still in the counted answer"
    else:
        why = f"listed in memory version {memory.version} and not in the answer"
    if "last_seen_run" in entry and entry.get("last_seen_run") != memory.last_listed_run:
        passed = False
        why += f"; the last run that listed it is {memory.last_listed_run}, not {entry.get('last_seen_run')}"
    return result("gone", board, pid, claimed, found, passed, why, f"{shown(answer.path)} and {shown(memory.path)}")


# ---------------------------------------------------------------------------------------------------------------
# A posting's text (GATE.md, "Postings from three systems"), its lines and its sentences

DROPPED = re.compile(r"(?is)<(script|style)\b.*?</\1\s*>")
BREAKS = re.compile(r"(?i)<br\s*/?>|</?(?:p|div|li|ul|ol|h[1-6]|tr|td|th|table|thead|tbody|section|article|header|"
                    r"footer|blockquote|hr|dl|dt|dd|pre)\b[^>]*>")
TAGS = re.compile(r"<[^>]*>")
BULLET = re.compile(r"^(?:[-*\u2022\u00b7\u25aa\u25e6\u2023\u2013\u2014]\s+)+")


def html_text(markup: str) -> str:
    """Tags removed (block tags become line breaks), then HTML entities decoded."""
    markup = DROPPED.sub(" ", markup)
    markup = BREAKS.sub("\n", markup)
    return html.unescape(TAGS.sub("", markup))


def posting_text(system: str, posting: dict) -> str:
    """The description text GATE.md maps for each system."""
    if system == "ashby":
        return str(posting.get("descriptionPlain") or "")
    if system == "greenhouse":
        return html_text(html.unescape(str(posting.get("content") or "")))
    parts = [str(posting.get("descriptionPlain") or "")]
    for item in posting.get("lists") or []:
        if isinstance(item, dict):
            parts.append(str(item.get("text") or ""))
            parts.append(html_text(str(item.get("content") or "")))
    parts.append(str(posting.get("additionalPlain") or ""))
    return "\n".join(parts)


def text_lines(text: str) -> list:
    """The text's lines, whitespace normalized, with leading bullet marks removed; empty lines dropped."""
    out = []
    for raw in text.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        line = BULLET.sub("", norm(raw))
        if line:
            out.append(line)
    return out


NEVER_SPLIT = {"e.g", "i.e", "eg", "ie", "cf", "viz"}
ABBREVIATIONS = {"u.s", "u.s.a", "u.k", "u.n", "etc", "vs", "inc", "ltd", "co", "corp", "llc", "jr", "sr", "dr", "mr",
                 "mrs", "ms", "prof", "st", "approx", "incl", "dept", "est", "no", "ph.d", "a.m", "p.m", "fig"}
MONTHS = {"jan", "feb", "mar", "apr", "jun", "jul", "aug", "sep", "sept", "oct", "nov", "dec"}
STARTERS = {"we", "you", "this", "that", "these", "those", "the", "our", "your", "it", "its", "if", "all", "please",
            "applicants", "candidates", "they", "their", "there", "as", "in", "for", "at"}
END = re.compile(r"([.!?]+)([\"'\u201d\u2019)\]]*)\s+(?=(\S+))")


def split_here(line: str, match) -> bool:
    """Whether a sentence ends at this mark: this file's own rule."""
    punct, following = match.group(1), match.group(3)
    first = following[0]
    if "!" in punct or "?" in punct:
        return not first.islower()
    word = line[: match.start()].rsplit(None, 1)[-1] if line[: match.start()].strip() else ""
    word = word.lower().lstrip("(\"'\u201c\u2018[")
    if word in NEVER_SPLIT or first.islower():
        return False
    if word in MONTHS and first.isdigit():
        return False
    if word in ABBREVIATIONS or re.fullmatch(r"[a-z]", word) or re.fullmatch(r"(?:[a-z]{1,2}\.)+[a-z]{1,2}", word):
        return re.sub(r"[^a-z]", "", following.lower()) in STARTERS
    return True


def line_sentences(line: str) -> list:
    out, start = [], 0
    for match in END.finditer(line):
        if split_here(line, match):
            cut = match.start() + len(match.group(1)) + len(match.group(2))
            piece = line[start:cut].strip()
            if piece:
                out.append(piece)
            start = cut
    rest = line[start:].strip()
    if rest:
        out.append(rest)
    return out


def text_sentences(text: str) -> list:
    return [s for line in text_lines(text) for s in line_sentences(line)]


def in_text(sentence, text_norm: str, text_squeezed: str) -> bool:
    """Whether a claimed sentence appears in the text (assumption 9)."""
    if not norm(sentence):
        return False
    return norm(sentence) in text_norm or squeeze(sentence) in text_squeezed


def holds(outer, inner) -> bool:
    """Whether one sentence holds the other, after whitespace normalization (or with no whitespace at all)."""
    a, b = norm(outer), norm(inner)
    if a and b and b in a:
        return True
    a, b = squeeze(outer), squeeze(inner)
    return bool(a and b and b in a)


# ---------------------------------------------------------------------------------------------------------------
# Work authorization

WORK_AUTHORIZATION = re.compile(r"(?i)sponsor|\bvisas?\b|citizen|clearance|authori[sz]ed to work|export[\s-]+control|"
                                r"legal status|permanent residen|green card")


def check_work_authorization(claim, board, pid, text, source) -> dict:
    wa = claim.get("work_authorization")
    if not isinstance(wa, dict) or not isinstance(wa.get("sentences"), list):
        return result("work authorization", board, pid, wa, None, False,
                      "the claim has no work_authorization.sentences list", source)
    claimed = [str(s) for s in wa["sentences"]]
    mine = [s for s in text_sentences(text) if WORK_AUTHORIZATION.search(s)]
    text_norm, text_squeezed = norm(text), squeeze(text)
    made_up = [c for c in claimed if not in_text(c, text_norm, text_squeezed)]
    usable = [c for c in claimed if norm(c)]
    off_line = [s for s in mine if not any(holds(c, s) for c in usable)]
    found = {"sentences": mine, "not_on_the_line": off_line, "claimed_not_in_text": made_up}
    problems = []
    if off_line:
        problems.append(f"{len(off_line)} sentence(s) the checker's pattern finds are not on the line, "
                        f"first: {short(off_line[0])!r}")
    if made_up:
        problems.append(f"{len(made_up)} claimed sentence(s) are not in the posting's text, "
                        f"first: {short(made_up[0])!r}")
    why = "; ".join(problems) if problems else (
        f"every one of the {len(mine)} sentence(s) the checker's pattern finds is on the line, and every claimed "
        "sentence is in the text")
    return result("work authorization", board, pid, wa, found, not problems, why, source)


# ---------------------------------------------------------------------------------------------------------------
# Pay

CODES = ("USD|CAD|EUR|GBP|AUD|NZD|SGD|HKD|JPY|CNY|INR|PLN|TWD|KRW|BRL|MXN|CHF|SEK|NOK|DKK|AED|ILS|ZAR")
MONEY = re.compile(
    r"(?:(?P<pcode>" + CODES + r")\s?)?"
    r"(?P<sym>(?:US|CA|C|A|AU|NZ|S|SG|HK|R|MX|NT)?\$|\u20ac|\u00a3|\u00a5|\u20b9|\u20a9)?"
    r"\s?(?P<num>\d+(?:[.,]\d+)*)"
    r"(?:\s?(?P<suf>[kK]|MM|[mM]|[bB]n?|million|billion|thousand)(?![A-Za-z]))?"
    r"(?:\s?(?P<code>" + CODES + r"|z\u0142)(?![A-Za-z]))?")
JOINER = re.compile(r"\s*(?:(?:/|per\s+)\s*(?:year|yr|annum|annually|hour|hr|month|mo|week|wk)\.?\s*)?"
                    r"(?:(?:" + CODES + r"|z\u0142)\s*)?(?:-|\u2010|\u2011|\u2012|\u2013|\u2014|\u2212|to)\s*", re.I)
PAY_WORDS = re.compile(r"(?i)\bsalar(?:y|ies)\b|\bbase pay\b|\bpay ranges?\b|\bcompensation\b")
MULTIPLIERS = {"k": 1e3, "thousand": 1e3, "m": 1e6, "mm": 1e6, "million": 1e6, "b": 1e9, "bn": 1e9, "billion": 1e9}
DOLLARS = {"USD", "CAD", "AUD", "NZD", "SGD", "HKD", "MXN", "TWD"}
SYMBOLS = {"$": DOLLARS, "US$": {"USD"}, "CA$": {"CAD"}, "C$": {"CAD"}, "A$": {"AUD"}, "AU$": {"AUD"},
           "NZ$": {"NZD"}, "S$": {"SGD"}, "SG$": {"SGD"}, "HK$": {"HKD"}, "R$": {"BRL"}, "MX$": {"MXN"},
           "NT$": {"TWD"}, "\u20ac": {"EUR"}, "\u00a3": {"GBP"}, "\u00a5": {"JPY", "CNY"}, "\u20b9": {"INR"},
           "\u20a9": {"KRW"}}


def has_currency(token) -> bool:
    return bool(token.group("sym") or token.group("code") or token.group("pcode"))


def amount(token, borrowed_suffix=None):
    """A money token's value with units, or None: "$230K" is 230,000, "$1.2M" is 1,200,000, "190,000" is 190,000,
    and "130.000" (one dot, three digits after it, no unit) is 130,000."""
    num, suffix = token.group("num"), token.group("suf") or borrowed_suffix
    if "," in num and "." in num:
        num = num.replace(",", "") if num.rfind(".") > num.rfind(",") else num.replace(".", "").replace(",", ".")
    elif num.count(",") == 1 and len(num.split(",")[1]) != 3:
        num = num.replace(",", ".")
    elif "," in num:
        num = num.replace(",", "")
    elif num.count(".") > 1:
        num = num.replace(".", "")
    elif "." in num and len(num.split(".")[1]) == 3 and not suffix:
        num = num.replace(".", "")
    try:
        value = float(num)
    except ValueError:
        return None
    return value * MULTIPLIERS.get((suffix or "").lower(), 1.0)


def currencies(*tokens) -> set:
    """The currencies the tokens name: an explicit code wins over a symbol."""
    codes = {(t.group("code") or t.group("pcode") or "").upper().replace("Z\u0141", "PLN") for t in tokens}
    codes.discard("")
    if codes:
        return codes
    found = set()
    for token in tokens:
        found |= SYMBOLS.get(token.group("sym") or "", set())
    return found


def money(sentence: str):
    """(pairs, tokens with a currency). A pair is (first, second, currencies): two amounts joined as a range with
    "-", a dash or "to", with a currency on either; or, when the sentence has no such range, two amounts in a row
    that each carry a currency."""
    tokens = [t for t in MONEY.finditer(sentence) if amount(t) is not None]
    pairs = []
    for a, b in zip(tokens, tokens[1:]):
        if JOINER.fullmatch(sentence[a.end():b.start()]) and (has_currency(a) or has_currency(b)):
            borrow = b.group("suf") if not a.group("suf") and re.fullmatch(r"\d+", a.group("num")) else None
            pairs.append((amount(a, borrow), amount(b), currencies(a, b)))
    with_currency = [t for t in tokens if has_currency(t)]
    if not pairs:
        pairs = [(amount(a), amount(b), currencies(a, b)) for a, b in zip(with_currency, with_currency[1:])]
    return pairs, with_currency


def two_amounts(sentence: str) -> bool:
    pairs, _ = money(sentence)
    return bool(pairs)


def pay_units(text: str):
    """(units, heading units): this file's pay sentences in the text, and its heading-plus-amounts lines."""
    units, heading_units = [], []
    previous = None
    for line in text_lines(text):
        for sentence in line_sentences(line):
            if PAY_WORDS.search(sentence) and two_amounts(sentence):
                units.append(sentence)
        if (previous is not None and not PAY_WORDS.search(line) and two_amounts(line)
                and PAY_WORDS.search(previous) and not any(has_currency(t) for t in MONEY.finditer(previous))):
            heading_units.append(previous + " " + line)
        previous = line
    return units + heading_units, heading_units


def same_amounts(claimed, pair) -> bool:
    try:
        wanted = sorted(float(x) for x in claimed)
    except (TypeError, ValueError):
        return False
    return len(wanted) == 2 and all(abs(w - g) < 0.005 for w, g in zip(wanted, sorted(pair[:2])))


def check_pay(claim, board, pid, text, source) -> dict:
    if "pay" not in claim:
        return result("pay", board, pid, None, None, False,
                      "the claim has no pay field (FORMATS.md: null when no pay sentence was found)", source)
    pay = claim.get("pay")
    units, heading_units = pay_units(text)
    if pay is None:
        if units:
            return result("pay", board, pid, None, {"pay_sentences": units}, False,
                          f"the claim says no pay, but the text has {short(units[0])!r}", source)
        return result("pay", board, pid, None, {"pay_sentences": []}, True,
                      "no pay in the claim and none in the text by the checker's pattern", source)
    if not isinstance(pay, dict) or not isinstance(pay.get("sentence"), str):
        return result("pay", board, pid, pay, None, False, "the pay claim has no sentence", source)
    sentence, amounts, currency = pay["sentence"], pay.get("amounts"), pay.get("currency")
    pairs, _ = money(sentence)
    found = {"pay_sentences": units, "amounts": [[p[0], p[1]] for p in pairs]}
    if not in_text(sentence, norm(text), squeeze(text)):
        return result("pay", board, pid, pay, found, False, "the claimed sentence is not in the posting's text", source)
    if not pairs:
        return result("pay", board, pid, pay, found, False,
                      "the claimed sentence does not hold two amounts with a currency, so it is not pay", source)
    if not PAY_WORDS.search(sentence) and not any(holds(u, sentence) for u in heading_units):
        return result("pay", board, pid, pay, found, False,
                      "the claimed sentence names no salary, base pay, pay range or compensation, and no pay heading "
                      "stands on the line before it, so it is not pay", source)
    matching = [p for p in pairs if isinstance(amounts, list) and same_amounts(amounts, p)]
    if not matching:
        shown_pairs = ", ".join(f"{p[0]:,.2f} to {p[1]:,.2f}" for p in pairs)
        return result("pay", board, pid, pay, found, False,
                      f"the claim says {amounts}, the sentence holds {shown_pairs}", source)
    if currency is not None and not any(str(currency).upper() in p[2] for p in matching):
        named = ", ".join(sorted(matching[0][2])) or "none"
        return result("pay", board, pid, pay, found, False,
                      f"the claim says {currency}, the sentence's currency is one of: {named}", source)
    return result("pay", board, pid, pay, found, True,
                  "the sentence is in the text, is pay by the checker's pattern, and its amounts equal the claim's",
                  source)


# ---------------------------------------------------------------------------------------------------------------
# Location

STATES = {
    "AL": "Alabama", "AK": "Alaska", "AZ": "Arizona", "AR": "Arkansas", "CA": "California", "CO": "Colorado",
    "CT": "Connecticut", "DE": "Delaware", "FL": "Florida", "GA": "Georgia", "HI": "Hawaii", "ID": "Idaho",
    "IL": "Illinois", "IN": "Indiana", "IA": "Iowa", "KS": "Kansas", "KY": "Kentucky", "LA": "Louisiana",
    "ME": "Maine", "MD": "Maryland", "MA": "Massachusetts", "MI": "Michigan", "MN": "Minnesota",
    "MS": "Mississippi", "MO": "Missouri", "MT": "Montana", "NE": "Nebraska", "NV": "Nevada",
    "NH": "New Hampshire", "NJ": "New Jersey", "NM": "New Mexico", "NY": "New York", "NC": "North Carolina",
    "ND": "North Dakota", "OH": "Ohio", "OK": "Oklahoma", "OR": "Oregon", "PA": "Pennsylvania",
    "RI": "Rhode Island", "SC": "South Carolina", "SD": "South Dakota", "TN": "Tennessee", "TX": "Texas",
    "UT": "Utah", "VT": "Vermont", "VA": "Virginia", "WA": "Washington", "WV": "West Virginia",
    "WI": "Wisconsin", "WY": "Wyoming", "DC": "District of Columbia", "PR": "Puerto Rico", "GU": "Guam",
    "VI": "U.S. Virgin Islands", "AS": "American Samoa", "MP": "Northern Mariana Islands"}
STATE_NAMES = {name.lower(): code for code, name in STATES.items()}
STATE_NAMES.update({"washington dc": "DC", "washington d.c.": "DC", "virgin islands": "VI"})
US_COUNTRY = {"united states", "united states of america", "usa", "us", "u.s.", "u.s.a.", "u.s", "u.s.a"}
US_MARK = re.compile(r"(?i:\bunited states(?: of america)?\b)|(?<![A-Za-z])(?:U\.S\.A\.?|U\.S\.?|USA|US)(?![A-Za-z])")
ELSEWHERE = {
    "afghanistan", "albania", "algeria", "argentina", "armenia", "australia", "austria", "azerbaijan", "bahrain",
    "bangladesh", "belarus", "belgium", "bolivia", "bosnia and herzegovina", "brazil", "bulgaria", "cambodia",
    "cameroon", "canada", "chile", "china", "colombia", "costa rica", "croatia", "cyprus", "czech republic",
    "czechia", "denmark", "dominican republic", "ecuador", "egypt", "el salvador", "england", "estonia",
    "ethiopia", "finland", "france", "germany", "ghana", "greece", "guatemala", "honduras", "hong kong",
    "hungary", "iceland", "india", "indonesia", "iran", "iraq", "ireland", "israel", "italy", "jamaica", "japan",
    "jordan", "kazakhstan", "kenya", "korea", "south korea", "republic of korea", "kuwait", "latvia", "lebanon",
    "lithuania", "luxembourg", "malaysia", "malta", "mexico", "morocco", "netherlands", "the netherlands",
    "new zealand", "nigeria", "northern ireland", "norway", "oman", "pakistan", "panama", "paraguay", "peru",
    "philippines", "poland", "portugal", "qatar", "romania", "russia", "saudi arabia", "scotland", "serbia",
    "singapore", "slovakia", "slovenia", "south africa", "spain", "sri lanka", "sweden", "switzerland", "taiwan",
    "thailand", "tunisia", "turkey", "t\u00fcrkiye", "uganda", "ukraine", "united arab emirates", "uae",
    "united kingdom", "uk", "u.k.", "uruguay", "uzbekistan", "venezuela", "vietnam", "viet nam", "wales",
    "europe", "emea", "apac", "asia", "asia pacific", "latam", "latin america", "middle east", "africa", "oceania"}
CITY_ALIASES = {"new york city": "new york", "nyc": "new york"}


def wording(text) -> str:
    """A location wording for exact comparison: case, spacing and dash forms ignored."""
    return re.sub(r"\s*[-\u2013\u2014]\s*", "-", norm(text).lower())


def state_code(token):
    token = token.strip()
    if re.fullmatch(r"(?:[A-Z]\.?){2}", token):
        code = token.replace(".", "")
        return code if code in STATES else None
    return STATE_NAMES.get(norm(token).lower().rstrip("."))


def city_key(city) -> str:
    key = norm(city or "").lower().strip(" .")
    return CITY_ALIASES.get(key, key)


class Persona:
    """Jane's places from persona/jane-doe.json (preferences.regions, cities and remote_locations)."""

    def __init__(self, path: Path):
        data = read_json_file(path, "the persona")
        prefs = data.get("preferences") if isinstance(data, dict) else None
        if not isinstance(prefs, dict):
            raise NotChecked(f"{shown(path)} has no preferences")
        self.regions = {state_code(str(r)) for r in prefs.get("regions") or []} - {None}
        self.cities = {city_key(c) for c in prefs.get("cities") or []}
        self.remote = {wording(w) for w in prefs.get("remote_locations") or []}


def text_place(text, country=None, single=True) -> dict:
    """This file's reading of one place written as text."""
    shown_text = norm(text)
    marked = bool(US_MARK.search(shown_text))
    rest = US_MARK.sub(",", shown_text)
    parts = [p.strip(" -\u2013\u2014()[]") for p in re.split(r"[,;/|()]|\s[-\u2013\u2014]\s", rest)]
    parts = [p for p in parts if p]
    state = None
    for part in reversed(parts):
        state = state_code(part)
        if state:
            break
    other = next((p for p in parts if p.lower() in ELSEWHERE), None)
    country = (country or "").upper()
    if other and not marked:
        us = False
    elif marked:
        us = True
    elif state:
        us = not (country and country != "US" and single)
    elif country:
        us = country == "US"
    else:
        us = None
    return {"place": shown_text, "us": us, "state": state if us else None, "city": parts[0] if us and parts else None,
            "country": other if us is False else ("United States" if us else None),
            "remote_text": bool(re.search(r"(?i)\bremote\b", shown_text))}


def ashby_place(text, address) -> dict:
    postal = address.get("postalAddress") if isinstance(address, dict) else None
    postal = postal if isinstance(postal, dict) else {}
    country = norm(postal.get("addressCountry") or "")
    if not country:
        return text_place(text or "")
    region, locality = norm(postal.get("addressRegion") or ""), norm(postal.get("addressLocality") or "")
    shown_text = norm(text or "") or ", ".join(x for x in (locality, region, country) if x)
    if country.lower() not in US_COUNTRY:
        return {"place": shown_text, "us": False, "state": None, "city": None, "country": country,
                "remote_text": bool(re.search(r"(?i)\bremote\b", shown_text))}
    from_text = text_place(text) if norm(text or "") else {}
    return {"place": shown_text, "us": True, "state": state_code(region) or from_text.get("state"),
            "city": locality or from_text.get("city"), "country": country,
            "remote_text": bool(re.search(r"(?i)\bremote\b", shown_text)), "region": region}


def posting_places(system, posting):
    """(places, remote in the US) by GATE.md's location fields."""
    places, workplace = [], str(posting.get("workplaceType") or "").lower()
    if system == "ashby":
        places.append(ashby_place(posting.get("location"), posting.get("address")))
        for item in posting.get("secondaryLocations") or []:
            if isinstance(item, dict):
                places.append(ashby_place(item.get("location"), item.get("address")))
        remote_us = workplace == "remote" and any(p["us"] for p in places)
    elif system == "greenhouse":
        location = posting.get("location") if isinstance(posting.get("location"), dict) else {}
        for part in str(location.get("name") or "").split(";"):
            if norm(part):
                places.append(text_place(part))
        remote_us = any(p["us"] and p["remote_text"] for p in places)
    else:
        categories = posting.get("categories") if isinstance(posting.get("categories"), dict) else {}
        listed = categories.get("allLocations")
        listed = listed if isinstance(listed, list) else [listed]
        names = [n for n in listed if n and norm(n)] or (
            [categories.get("location")] if norm(categories.get("location") or "") else [])
        country = str(posting.get("country") or "")
        for name in names:
            places.append(text_place(name, country=country, single=len(names) == 1))
        remote_us = workplace == "remote" and country.upper() == "US"
    places = [p for p in places if p["place"] or p["us"] is not None]
    return places, remote_us


def place_reading(place, persona: Persona) -> str:
    if wording(place["place"]) in persona.remote:
        return "US remote"
    if place["us"] is True:
        if place.get("state") in persona.regions or city_key(place.get("city")) in persona.cities:
            return "preferred"
        return "other US"
    if place["us"] is False:
        return "outside US"
    return "cannot read"


def location_reading(system, posting, persona: Persona) -> dict:
    places, remote_us = posting_places(system, posting)
    readings = [place_reading(p, persona) for p in places]
    if "preferred" in readings:
        category = "preferred"
    elif "US remote" in readings or remote_us:
        category = "US remote"
    elif "other US" in readings:
        category = "other US"
    elif all(r == "cannot read" for r in readings):
        category = "cannot tell"
    else:
        category = "outside US"
    return {"category": category, "remote_in_us": remote_us,
            "places": [{"place": p["place"], "reading": r} for p, r in zip(places, readings)],
            "_names": names_of(places)}


def names_of(places) -> list:
    names = []
    for place in places:
        names += [place.get("place"), place.get("city"), place.get("state"), STATES.get(place.get("state") or ""),
                  place.get("country"), place.get("region")]
    return [norm(n).lower() for n in names if n and norm(n)]


def place_named(claimed, names) -> bool:
    key = norm(claimed).lower()
    if not key:
        return False
    pattern = re.compile(r"(?<!\w)" + re.escape(key) + r"(?!\w)")
    return any(pattern.search(name) or CITY_ALIASES.get(key) == city_key(name) for name in names)


def check_location(claim, board, pid, system, posting, persona, persona_problem, source) -> dict:
    location = claim.get("location")
    if not isinstance(location, dict) or "category" not in location:
        return result("location", board, pid, location, None, False, "the claim has no location category", source)
    if persona is None:
        return not_checked("location", board, pid, location, persona_problem, source)
    reading = location_reading(system, posting, persona)
    names = reading.pop("_names")
    claimed_places = location.get("places") if isinstance(location.get("places"), list) else []
    unnamed = [p for p in claimed_places if not place_named(p, names)]
    problems = []
    if location.get("category") != reading["category"]:
        problems.append(f"the claim says {location.get('category')!r}, the checker reads {reading['category']!r}")
    if unnamed:
        problems.append(f"no listed place names {', '.join(repr(str(p)) for p in unnamed)}")
    listing = "; ".join(f"{p['place']}: {p['reading']}" for p in reading["places"]) or "no listed place"
    why = "; ".join(problems) + f" ({listing})" if problems else f"{reading['category']} ({listing})"
    return result("location", board, pid, location, reading, not problems, why, source)


# ---------------------------------------------------------------------------------------------------------------
# The whole run

def check(run_dir: Path, state_dir: Path, persona_path: Path):
    """(run id, results) for one run folder; Unreadable when the folder cannot be read at all."""
    run = Run(run_dir, state_dir)
    results = []
    in_summary = []
    for entry in run.summary["boards"]:
        if isinstance(entry, dict):
            in_summary.append(str(entry.get("board")))
        results += check_board(run, entry)
    for board in run.trace.status:
        if board not in in_summary:
            status, _, _ = run.trace.board_status(board)
            results.append(result("board status", board, None, None, {"trace_status": status}, False,
                                  "the trace has a board_status line for this board, but summary.json does not list it",
                                  run.trace_file))
    persona, persona_problem = None, None
    try:
        persona = Persona(persona_path)
    except NotChecked as problem:
        persona_problem = str(problem)
    seen_claims, seen_gone = set(), set()
    for claim in run.summary.get("claims") or []:
        results += check_claim(run, claim, persona, persona_problem, seen_claims)
    for entry in run.summary.get("gone") or []:
        results.append(check_gone(run, entry, seen_gone))
    return str(run.summary.get("run_id") or run_dir.name), results


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="The independent checker of one JS4 run (PLAN.md, step S6).")
    parser.add_argument("run_dir", help="the run folder, runs/<run id>")
    parser.add_argument("--state", help="the folder that holds the memory versions (default: the state folder "
                                        "beside the run folder's parent)")
    args = parser.parse_args(argv)
    run_dir = Path(args.run_dir)
    state_dir = Path(args.state) if args.state else run_dir.resolve().parent.parent / "state"
    try:
        run_id, results = check(run_dir, state_dir, PERSONA)
    except Unreadable as problem:
        print(f"check_claims: the run folder cannot be read: {problem}", file=sys.stderr)
        print(json.dumps({"checker": CHECKER, "run_id": run_dir.name, "results": [], "blocking_failed": 0,
                          "blocking_not_checked": 0, "error": str(problem)}, indent=2))
        return 2
    failed = sum(1 for r in results if r["blocking"] and r["result"] == "fail")
    unchecked = sum(1 for r in results if r["blocking"] and r["result"] == "not checked")
    print(json.dumps({"checker": CHECKER, "run_id": run_id, "results": results, "blocking_failed": failed,
                      "blocking_not_checked": unchecked}, indent=2))
    return 0 if not failed and not unchecked else 1


if __name__ == "__main__":
    sys.exit(main())
