"""JS5's evaluation harness (CONTRACT.md v0.22 items 1-8; GATE.md v0.8 §2; APPROVAL.md v2.4 §5).

A tool outside the agent, run by me from this folder:

    python3.13 tools/eval_harness.py [--root ROOT]

It evaluates the entries in the §1 table of tests/expected/eval_set.md and nothing else.

Before any lookup, in this order, each of these stops it with nothing looked up and nothing written:
1. a §1 row it cannot read: eleven columns, an entry name, a board, an id, a body file, a SHA-256,
   a constructed cell; the stop names the row by its line and entry (item 1);
2. the set's (board, id) pairs intersecting vault/final_heldout_ids.tsv, or that file unreadable:
   it says only that the set intersects the sealed list, never an id or a count (item 2);
3. an entry whose body file does not hash to the SHA-256 the set lists, named (item 2);
4. a report name already taken in eval/results/ (item 7);
5. resume_persona.json failing the agent's own check, an entry's id missing from its body, or the
   set lacking the known-live control (7737124 on a Greenhouse row marked "yes").

Then, for every entry, FILTER v2 as the agent applies it (agent/filter.py's V2_OPTIONS, built on
agent/rule.py, with agent/adapters.py and agent/persona.py, as tools/filter_run.py and the agent's
S3 do) and S5's quote production (agent/quotes.py). Liveness comes from the Live lookup column:
a cell starting "yes" is looked up; a cell naming Run 3's Notion list is read from
state/state_v4.json's record; any other cell is not looked up (item 4).

Lookups (item 4; GATE.md v0.8 §2). Greenhouse single-posting lookups in agent/lookup.py's URL form,
through agent/tool_layer.py, so each passes agent/policy.py's check (https, boards-api.greenhouse.io,
the lookup form, a board in the set) before it is sent, with the tool layer's User-Agent and its
10-second timeout, and no redirect followed. A lookup is never retried; an error or a timeout leaves
the entry unchecked. An Ashby row marked "yes" gets no request. The controls come first: the fake
id 999999999 must come back not found, then 7737124 found; if either does not, no further lookup
starts and the report gives no numbers. Then every other "yes" entry, in table order. Both controls
count against the harness's 12 lookups; a lookup starts only with at least 10 of the 60 seconds
left, counted from the harness's start on the module's clock (time.monotonic; tests replace it,
and no argument sets it). When either budget runs out, no further lookup starts.

Verdict (item 6): skip if FILTER v2 rejects the entry (any verdict but relevant), with the failing
conditions named; else skip if its lookup came back not found (dead); else keep, or unchecked when
a liveness it needed was not obtained. A "dead posting" entry whose lookup comes back found keeps
its measured verdict, and its line says so and that it is to be replaced.

It writes eval/results/eval_<UTC>.json and eval/results/eval_<UTC>.md, both created exclusively,
and nothing else: no state, notes.md, proposals/, approvals.tsv, output/ or evidence/ file (each
lookup's answer is kept in the report; its body is not saved). It prints the Markdown report.
It never imports agent/run.py, tools/approve.py or tools/propose.py, and the agent never imports it.

Standard library only.
"""

import argparse
import hashlib
import json
import os
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from agent import adapters, quotes  # noqa: E402
from agent import filter as filter_v2  # noqa: E402  FILTER v2 = agent/filter.py's V2_OPTIONS, on agent/rule.py
from agent.errors import Refusal, RunError  # noqa: E402
from agent.fetch import utc_stamp  # noqa: E402
# GATE.md v0.8 §2 through agent/limits.py (CONTRACT.md v0.22 item 5). Module names, read at call time.
from agent.limits import HARNESS_MAX_LOOKUPS, HARNESS_MAX_SECONDS, LOOKUP_MIN_REMAINING  # noqa: E402
from agent.lookup import FAKE_ID, FOUND, NO_ANSWER, NOT_FOUND, classify_lookup, lookup_url, parse_sealed  # noqa: E402
from agent.persona import check_persona, load_persona  # noqa: E402
from agent.policy import Policy, PolicyRefusal  # noqa: E402
from agent.tool_layer import FetchError, ToolLayer  # noqa: E402

SET_FILE = "tests/expected/eval_set.md"
SECTION = "## 1."  # "## 1. The entries"; the table ends at the next "## " heading
COLUMNS = ("entry", "kind", "board", "id", "body_file", "body_sha256", "constructed", "live_lookup",
           "hand", "check", "predicted")
PERSONA_FILE = "resume_persona.json"
SEALED_FILE = "vault/final_heldout_ids.tsv"
STATE_FILE = "state/state_v4.json"
STATE_VERSION = 4
RESULTS_DIR = "eval/results"
REPORT_FORMAT = "CONTRACT.md v0.22 item 7"
GREENHOUSE_HOST = "boards-api.greenhouse.io"
KNOWN_LIVE = "7737124"  # CONTRACT.md v0.22 item 4: E02's id, the known-live control
NOTION_LIST = "Run 3's Notion list"
DEAD_KIND = "dead posting"
MUST_KEEP_KIND = "must-keep control"
KEEP, SKIP, UNCHECKED = "keep", "skip", "unchecked"
LIVE, DEAD, NOT_NEEDED = "live", "dead", "not needed"  # liveness states; UNCHECKED is the fourth
SOURCE_LOOKUP, SOURCE_STATE, SOURCE_NONE = "lookup", "state version 4", "not looked up"
LOOKUP_BUDGET, SECONDS_BUDGET = "lookup budget", "seconds budget"
CONDITION_NAMES = {"C1": "title", "C2": "location", "C3": "text", "C4": "level"}
WRONG_WAY = "came back the wrong way: the lookup found it; to be replaced (tests/expected/eval_set.md §3)"
NOT_CONFIRMED = "a must-keep control not confirmed live: to be replaced, not excused (APPROVAL.md §5)"

_ENTRY = re.compile(r"E\d+")
_BOARD = re.compile(r"(greenhouse|ashby):[A-Za-z0-9][A-Za-z0-9_-]*")
_SHA = re.compile(r"[0-9a-f]{64}")
_WORD = re.compile(r"\s*([A-Za-z]+)")

clock = time.monotonic  # the seconds budget's clock; tests replace it


def system_now():
    """The run's UTC time, for the report's names; tests replace it."""
    return datetime.now(timezone.utc)


class HarnessStop(Exception):
    """Stops the harness. Before the lookups, nothing has been looked up or written."""


def first_word(text):
    """The first word, lowercased: "skip" for 'skip ("not yet, then no")'."""
    match = _WORD.match(text or "")
    return match.group(1).lower() if match else ""


def _before_lookups(reason):
    return HarnessStop(f"stopped before any lookup: {reason}; nothing was looked up or written")


# ---------------------------------------------------------------- the set (item 1)

def read_set(root):
    """(the set file's bytes, [entry]) from §1's table. Any row it cannot read stops it, named."""
    path = Path(root) / SET_FILE
    try:
        raw = path.read_bytes()
        lines = raw.decode("utf-8").split("\n")
    except (OSError, UnicodeDecodeError) as exc:
        raise _before_lookups(f"cannot read {SET_FILE} ({type(exc).__name__})") from exc
    start = next((n for n, line in enumerate(lines) if line.startswith(SECTION)), None)
    if start is None:
        raise _before_lookups(f"{SET_FILE} has no §1 table")
    entries, seen = [], set()
    for number in range(start + 1, len(lines)):
        line = lines[number].rstrip("\r")
        if line.startswith("## "):
            break
        if not line.startswith("| E"):
            continue
        cells = [cell.strip() for cell in line.strip()[1:].split("|")]
        if cells and cells[-1] == "" and line.strip().endswith("|"):
            cells = cells[:-1]
        if cells and cells[0] == "Entry":  # the header row also starts with "| E"
            continue
        label = f"{SET_FILE} line {number + 1}" + (f", row {cells[0]}" if cells and _ENTRY.fullmatch(cells[0]) else "")
        if not line.strip().endswith("|"):
            raise _before_lookups(f"{label}: the row does not end with '|'")
        if len(cells) != len(COLUMNS):
            raise _before_lookups(f"{label}: {len(cells)} columns, expected {len(COLUMNS)}")
        entry = dict(zip(COLUMNS, cells))
        problems = []
        if not _ENTRY.fullmatch(entry["entry"]):
            problems.append("the entry is not E and a number")
        if not _BOARD.fullmatch(entry["board"]):
            problems.append("the board is not greenhouse:<name> or ashby:<name>")
        if not entry["id"] or any(ch.isspace() for ch in entry["id"]):
            problems.append("the id is empty or holds a space")
        if not entry["body_file"]:
            problems.append("the body file is empty")
        if not _SHA.fullmatch(entry["body_sha256"]):
            problems.append("the SHA-256 is not 64 lowercase hex digits")
        if first_word(entry["constructed"]) not in ("yes", "no"):
            problems.append("the constructed cell does not start with yes or no")
        for column in ("kind", "live_lookup", "hand", "predicted"):
            if not entry[column]:
                problems.append(f"the {column.replace('_', ' ')} cell is empty")
        if entry["entry"] in seen:
            problems.append("the entry is listed twice")
        if problems:
            raise _before_lookups(f"{label}: " + "; ".join(problems))
        seen.add(entry["entry"])
        entry["constructed_flag"] = first_word(entry["constructed"]) == "yes"
        entry["ats"], entry["board_name"] = entry["board"].split(":", 1)
        entry["line"] = number + 1
        entries.append(entry)
    if not entries:
        raise _before_lookups(f"{SET_FILE}: the §1 table holds no entry")
    return raw, entries


def check_sealed(root, entries):
    """CONTRACT.md v0.22 item 2. Says only that the set intersects; never an id or a count."""
    try:
        sealed = parse_sealed((Path(root) / SEALED_FILE).read_bytes())
    except (OSError, ValueError, UnicodeDecodeError) as exc:
        raise _before_lookups(f"{SEALED_FILE} cannot be read, so no intersection can be ruled out "
                              f"({type(exc).__name__})") from exc
    if any((entry["board"], entry["id"]) in sealed for entry in entries):
        raise _before_lookups("the set intersects the sealed list")


def check_bodies(root, entries):
    """{body file: bytes}, read only, once every entry's body hashes to its listed SHA-256 (item 2)."""
    bodies, failed = {}, []
    for entry in entries:
        rel = entry["body_file"]
        if rel not in bodies:
            try:
                bodies[rel] = (Path(root) / rel).read_bytes()
            except OSError as exc:
                raise _before_lookups(f"{entry['entry']}'s body file cannot be read: {rel} "
                                      f"({type(exc).__name__})") from exc
        if hashlib.sha256(bodies[rel]).hexdigest() != entry["body_sha256"]:
            failed.append(f"{entry['entry']} ({rel})")
    if failed:
        raise _before_lookups("the body file does not hash to its listed SHA-256 for " + ", ".join(failed))
    return bodies


def report_paths(root, stamp):
    """eval/results/eval_<UTC>.json and .md; a name already taken stops it (item 7)."""
    folder = Path(root) / RESULTS_DIR
    paths = (folder / f"eval_{stamp}.json", folder / f"eval_{stamp}.md")
    for path in paths:
        if os.path.lexists(path):
            raise _before_lookups(f"{RESULTS_DIR}/{path.name} already exists")
    return paths


def read_persona(root):
    try:
        persona = load_persona(Path(root) / PERSONA_FILE)
        check_persona(persona)
    except (RunError, Refusal) as exc:
        raise _before_lookups(str(exc)) from exc
    return persona


def find_postings(entries, bodies):
    """{entry: posting}, through agent/adapters.py as the agent reads a board body."""
    parsed, found = {}, {}
    for entry in entries:
        key = (entry["body_file"], entry["ats"])
        if key not in parsed:
            try:
                parsed[key] = {p["posting_id"]: p for p in adapters.ADAPTERS[entry["ats"]](bodies[entry["body_file"]])}
            except adapters.UnexpectedShape as exc:
                raise _before_lookups(f"{entry['entry']}'s body file is not a {entry['ats']} job list "
                                      f"({entry['body_file']})") from exc
        posting = parsed[key].get(entry["id"])
        if posting is None:
            raise _before_lookups(f"{entry['entry']}'s id is not in its body file ({entry['body_file']})")
        found[entry["entry"]] = posting
    return found


def failing_conditions(record):
    """FILTER v2's conditions that failed or are missing, named, with C4's reason."""
    named = []
    for condition, name in CONDITION_NAMES.items():
        status = record.get(condition)
        if status in (filter_v2.FAIL, filter_v2.MISSING):
            reason = f": {record['C4_reason']}" if condition == "C4" and record.get("C4_reason") else ""
            named.append(f"{condition} ({name}) {status}{reason}")
    return named


# ---------------------------------------------------------------- liveness (items 2, 4, 5)

def _liveness(state, text, source, lookup=None, detail=""):
    return {"state": state, "text": text, "source": source, "lookup": lookup, "detail": detail}


class StateV4:
    """state/state_v4.json, read once, for entries listed in Run 3's Notion list."""

    def __init__(self, root):
        self.root = Path(root)
        self._data, self._problem, self._read = None, None, False

    def liveness(self, entry):
        if not self._read:
            self._read = True
            try:
                data = json.loads((self.root / STATE_FILE).read_text(encoding="utf-8"))
            except (OSError, ValueError) as exc:
                self._problem = f"{STATE_FILE} cannot be read ({type(exc).__name__})"
            else:
                if not isinstance(data, dict) or data.get("version") != STATE_VERSION or \
                        not isinstance(data.get("boards"), dict):
                    self._problem = f"{STATE_FILE} is not a state version {STATE_VERSION} file"
                else:
                    self._data = data
        if self._problem:
            return _liveness(UNCHECKED, f"not confirmed in state version 4: unchecked ({self._problem})", SOURCE_STATE)
        section = self._data["boards"].get(entry["board"])
        record = section.get(entry["id"]) if isinstance(section, dict) else None
        if not isinstance(record, dict):
            return _liveness(UNCHECKED, "not listed in state version 4: unchecked", SOURCE_STATE)
        if record.get("flag") != "live":
            return _liveness(UNCHECKED, f"state version 4 flags it {record.get('flag')!r}, not live: unchecked",
                             SOURCE_STATE)
        return _liveness(LIVE, f"live in state version 4 ({NOTION_LIST})", SOURCE_STATE,
                         detail=f"observed at {record.get('observed_at')}")


class LookupRun:
    """The harness's lookups: its two budgets, every lookup sent, in order."""

    def __init__(self, root, board_names, started):
        self.tools = ToolLayer(Policy(root, [(GREENHOUSE_HOST, name) for name in sorted(board_names)]))
        self.started = started
        self.made = []
        self.stopped = None  # LOOKUP_BUDGET or SECONDS_BUDGET, once a lookup could not start

    def budget_stop(self):
        if len(self.made) >= HARNESS_MAX_LOOKUPS:
            return LOOKUP_BUDGET
        if HARNESS_MAX_SECONDS - (clock() - self.started) < LOOKUP_MIN_REMAINING:
            return SECONDS_BUDGET
        return None

    def lookup(self, label, entry_board, posting_id, constructed=False):
        """One lookup, never retried: its record, or None when a budget stops it. A URL that
        agent/policy.py refuses is not sent and spends nothing: its answer is "refused"."""
        url = lookup_url(entry_board.split(":", 1)[1], posting_id)
        record = {"for": label, "constructed": constructed, "board": entry_board, "id": posting_id, "url": url}
        try:
            self.tools.policy.check("fetch", url)
        except PolicyRefusal as exc:
            return {**record, "sent": False, "answer": "refused", "detail": str(exc), "status": None}
        self.stopped = self.budget_stop()
        if self.stopped:
            return None
        record.update({"n": len(self.made) + 1, "sent": True})
        self.made.append(record)
        result = error = None
        try:
            result = self.tools.fetch(url)
        except FetchError as exc:
            error = exc
        answer, detail = classify_lookup(posting_id, result, error)
        record.update({"answer": answer, "detail": detail, "status": result.status if result else None})
        return record


def from_lookup(made):
    if made["answer"] == FOUND:
        return _liveness(LIVE, f"live (lookup: {made['detail']})", SOURCE_LOOKUP, made, made["detail"])
    if made["answer"] == NOT_FOUND:
        return _liveness(DEAD, f"dead (lookup: {made['detail']})", SOURCE_LOOKUP, made, made["detail"])
    if made["answer"] == NO_ANSWER:
        return _liveness(UNCHECKED, f"lookup failed: unchecked ({made['detail']})", SOURCE_LOOKUP, made, made["detail"])
    return _liveness(UNCHECKED, "lookup refused by agent/policy.py, not sent: unchecked", SOURCE_NONE, made, made["detail"])


def run_controls(run, board):
    """CONTRACT.md v0.22 item 4: the fake id must come back not found, then 7737124 found."""
    controls = {"board": board, "fake_id": None, "known_live": None, "status": "", "reason": ""}
    for key, posting_id, expected, name in (("fake_id", FAKE_ID, NOT_FOUND, "the fake-id control"),
                                            ("known_live", KNOWN_LIVE, FOUND, "the known-live control")):
        made = run.lookup(name, board, posting_id)
        if made is None:
            controls["status"] = "did not complete"
            controls["reason"] = f"the controls did not complete: {name} ({posting_id} on {board}) could not start ({run.stopped})"
            return controls
        controls[key] = made
        if made["answer"] != expected:
            controls["status"] = "failed"
            controls["reason"] = (f"the controls failed: {name} ({posting_id} on {board}) came back {made['answer']} "
                                  f"({made['detail']}), expected {expected}")
            return controls
    controls["status"] = "passed"
    controls["reason"] = (f"the controls passed: {FAKE_ID} came back not found and {KNOWN_LIVE} came back found, "
                          f"on {board}")
    return controls


def plan_liveness(root, entries):
    """({entry: liveness} for entries not looked up, [entries to look up], the known-live entry)."""
    state, settled, pending = StateV4(root), {}, []
    for entry in entries:
        cell = entry["live_lookup"]
        if first_word(cell) == "yes":
            if entry["ats"] == "greenhouse":
                pending.append(entry)
            else:
                settled[entry["entry"]] = _liveness(UNCHECKED, "no single-posting lookup on Ashby: unchecked", SOURCE_NONE)
        elif NOTION_LIST in cell:
            settled[entry["entry"]] = state.liveness(entry)
        else:
            text = "constructed, not looked up" if entry["constructed_flag"] else "not looked up"
            settled[entry["entry"]] = _liveness(NOT_NEEDED, text, SOURCE_NONE)
    known = next((e for e in pending if e["id"] == KNOWN_LIVE), None)
    if known is None:
        raise _before_lookups(f"the set has no Greenhouse entry {KNOWN_LIVE} marked yes under Live lookup "
                              "(the known-live control)")
    if any(e["id"] == FAKE_ID for e in entries):
        raise _before_lookups(f"the fake id {FAKE_ID} is an entry, so it cannot be the fake-id control")
    return settled, pending, known


def look_up(root, entries, started):
    """(controls, {entry: liveness}, the LookupRun): the controls first, then the rest in table order."""
    settled, pending, known = plan_liveness(root, entries)
    run = LookupRun(root, {e["board_name"] for e in entries if e["ats"] == "greenhouse"}, started)
    controls = run_controls(run, known["board"])
    for entry in pending:
        name = entry["entry"]
        if entry is known:
            made = controls["known_live"]
            if made is None:
                why = "controls failed" if controls["status"] == "failed" else run.stopped
                settled[name] = _liveness(UNCHECKED, f"not looked up ({why})", SOURCE_NONE)
            elif controls["status"] != "passed":
                settled[name] = _liveness(UNCHECKED, f"lookup control failed: unchecked (came back {made['answer']})",
                                          SOURCE_LOOKUP, made, made["detail"])
            else:
                settled[name] = from_lookup(made)
                settled[name]["text"] += "; the known-live control's lookup, not repeated"
            continue
        if controls["status"] != "passed":
            why = "controls failed" if controls["status"] == "failed" else run.stopped
            settled[name] = _liveness(UNCHECKED, f"not looked up ({why})", SOURCE_NONE)
            continue
        made = None if run.stopped else run.lookup(name, entry["board"], entry["id"], entry["constructed_flag"])
        if made is None:
            settled[name] = _liveness(UNCHECKED, f"not looked up ({run.stopped})", SOURCE_NONE)
        else:
            settled[name] = from_lookup(made)
    return controls, settled, run


# ---------------------------------------------------------------- verdicts and numbers (items 6, 7)

def verdict(record, liveness):
    """(harness verdict, why): CONTRACT.md v0.22 item 6."""
    if record["verdict"] != filter_v2.RELEVANT:
        return SKIP, f"FILTER v2 says {record['verdict']}: " + "; ".join(failing_conditions(record))
    if liveness["state"] == DEAD:
        return SKIP, "dead: its lookup came back not found"
    if liveness["state"] == UNCHECKED:
        return UNCHECKED, "FILTER v2 keeps it, but a liveness it needed was not obtained"
    if liveness["state"] == LIVE:
        return KEEP, "FILTER v2 keeps it, and it is live"
    return KEEP, "FILTER v2 keeps it; its liveness is not looked up"


def notes(entry, liveness):
    found = []
    lookup = liveness.get("lookup") or {}
    if entry["kind"] == DEAD_KIND and lookup.get("answer") == FOUND:
        found.append(WRONG_WAY)
    if entry["kind"] == MUST_KEEP_KIND and liveness["state"] != LIVE and (
            liveness["source"] == SOURCE_STATE or lookup.get("answer") == NOT_FOUND):
        found.append(NOT_CONFIRMED)
    return found


def numbers(entries):
    """APPROVAL.md §5's numbers from entries holding entry, kind, verdict, hand and predicted.

    Unchecked entries are excluded from every rate and counted. A hand verdict whose first word is
    "skip" counts as skip; a prediction is compared on its first word when that word is keep or skip.
    """
    judged = [e for e in entries if e["verdict"] in (KEEP, SKIP)]
    skipped = [e for e in judged if e["verdict"] == SKIP]
    unchecked = [e["entry"] for e in entries if e["verdict"] == UNCHECKED]
    per_kind = {}
    for e in entries:
        kind = per_kind.setdefault(e["kind"], {"skipped": 0, "evaluated": 0, "unchecked": 0})
        if e["verdict"] == UNCHECKED:
            kind["unchecked"] += 1
        else:
            kind["evaluated"] += 1
            kind["skipped"] += e["verdict"] == SKIP
    right = [e["entry"] for e in skipped if first_word(e["hand"]) == SKIP]
    wrong = [e["entry"] for e in skipped if first_word(e["hand"]) != SKIP]
    must = [e for e in entries if e["kind"] == MUST_KEEP_KIND]
    compared = [e for e in entries if first_word(e["predicted"]) in (KEEP, SKIP)]
    matched = [e["entry"] for e in compared if first_word(e["predicted"]) == e["verdict"]]
    return {
        "skip_rate": {"skipped": len(skipped), "evaluated": len(judged), "unchecked": len(unchecked),
                      "unchecked_entries": unchecked},
        "per_kind": per_kind,
        "right_skips": {"count": len(right), "entries": right},
        "wrong_skips": {"count": len(wrong), "entries": wrong},
        "must_keep": {"kept": sum(e["verdict"] == KEEP for e in must), "must_keep": len(must),
                      "unchecked": sum(e["verdict"] == UNCHECKED for e in must)},
        "predictions": {"matched": len(matched), "compared": len(compared),
                        "not_matched": [e["entry"] for e in compared if e["entry"] not in matched]},
    }


def _fraction(part, whole):
    return f"{part}/{whole}" + (f" ({100 * part / whole:.0f}%)" if whole else "")


def numbers_lines(n, constructed=()):
    """The numbers as Markdown lines; an entry in constructed is named with its label."""
    rate = n["skip_rate"]
    kinds = "; ".join(f"{kind} {_fraction(v['skipped'], v['evaluated'])}"
                      + (f", {v['unchecked']} unchecked" if v["unchecked"] else "") for kind, v in n["per_kind"].items())
    def tagged(entries):
        return ", ".join(f"{e} [constructed]" if e in constructed else e for e in entries)

    def names(entries):
        return f" ({tagged(entries)})" if entries else ""

    must = n["must_keep"]
    return [
        f"- Skip rate, skipped ÷ evaluated: {_fraction(rate['skipped'], rate['evaluated'])}; "
        f"unchecked, excluded: {rate['unchecked']}{names(rate['unchecked_entries'])}",
        f"- Per kind, skipped ÷ evaluated: {kinds}",
        f"- Right skips (the hand verdict says skip): {n['right_skips']['count']}{names(n['right_skips']['entries'])}",
        f"- Wrong skips (it does not): {n['wrong_skips']['count']}{names(n['wrong_skips']['entries'])}",
        f"- Kept ÷ must-keep: {must['kept']}/{must['must_keep']}" + (f"; unchecked: {must['unchecked']}" if must["unchecked"] else ""),
        f"- Predictions matched, on the first word: {n['predictions']['matched']}/{n['predictions']['compared']}"
        + (f"; not matched: {tagged(n['predictions']['not_matched'])}" if n["predictions"]["not_matched"] else ""),
    ]


# ---------------------------------------------------------------- the report (item 7)

def _one_line(text):
    return " ".join(str(text).split())


def _quotes_text(found):
    if found == quotes.NOT_STATED:
        return quotes.NOT_STATED
    return " / ".join(f'"{_one_line(q["sentence"])}" ({q["field"]})' for q in found)


def entry_line(e):
    """One line per entry; a constructed entry's line carries "[constructed]" (item 6)."""
    tag = " [constructed]" if e["constructed"] else ""
    failing = f" ({'; '.join(e['filter']['failing'])})" if e["filter"]["failing"] else ""
    parts = [f"- {e['entry']}{tag}", e["kind"], f"{e['board']} {e['id']}",
             f"liveness: {e['liveness']} [source: {e['liveness_source']}]",
             f"FILTER v2: {e['filter']['verdict']}{failing}",
             f"pay: {_quotes_text(e['quotes']['pay'])}",
             f"work authorization: {_quotes_text(e['quotes']['work_authorization'])}",
             f"harness verdict: {e['verdict']} ({e['verdict_reason']})",
             f"hand: {e['hand']}", f"predicted: {e['predicted']}"]
    parts += [f"note: {note}" for note in e["notes"]]
    return _one_line(" | ".join(parts))


def markdown(report):
    controls = report["controls"]
    lines = [f"# Evaluation run {report['name']}", "",
             f"Set: {report['set']['file']} (SHA-256 {report['set']['sha256']}). Written by tools/eval_harness.py "
             f"(CONTRACT.md v0.22; GATE.md v0.8 §2), started {report['started_at']}.",
             f"FILTER v2 as the agent applies it ({report['filter']}), against {PERSONA_FILE}; quotes by agent/quotes.py.",
             f"Budgets: {report['budgets']['lookups']} lookups and {report['budgets']['seconds']} seconds; a lookup starts "
             f"only with at least {report['budgets']['min_remaining']} seconds left. Used: {report['lookups_made']} "
             f"lookups, {report['seconds_used']} seconds."
             + (f" Stopped by the {report['stopped']}: no further lookup started." if report["stopped"] else ""),
             f"Before any lookup: {report['checks']['sealed']}; {report['checks']['bodies']}.",
             "", "## Controls", "", f"- {controls['reason']}"]
    for key, name in (("fake_id", "fake id"), ("known_live", "known-live")):
        made = controls[key]
        lines.append(f"- {name} {made['id']} on {made['board']}: {made['answer']} ({made['detail']})" if made
                     else f"- {name}: not looked up")
    lines += ["", "## Lookups, in the order sent", ""]
    lines += [f"{m['n']}. {m['for']}{' [constructed]' if m['constructed'] else ''}: {m['url']}: {m['answer']} "
              f"({m['detail']})" for m in report["lookups"]] or ["None."]
    lines += ["", "## Entries", ""] + [entry_line(e) for e in report["entries"]]
    lines += ["", "## Numbers (APPROVAL.md v2.4 §5)", ""]
    if report["numbers"] is None:
        lines.append(f"- Withheld: {report['numbers_withheld']}")
    else:
        lines += numbers_lines(report["numbers"], {e["entry"] for e in report["entries"] if e["constructed"]})
    return "\n".join(lines) + "\n"


def write_report(paths, report, text):
    """Both files created exclusively; a name taken by now stops it before either is written."""
    paths[0].parent.mkdir(parents=True, exist_ok=True)
    claimed = []
    try:
        for path in paths:
            claimed.append(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644))
    except FileExistsError as exc:
        for fd, path in zip(claimed, paths):
            os.close(fd)
            os.unlink(path)
        raise HarnessStop(f"stopped before writing: {RESULTS_DIR}/{Path(exc.filename).name} already exists; "
                          "the lookups were made, nothing was written") from exc
    for fd, data in zip(claimed, (json.dumps(report, indent=2, ensure_ascii=False) + "\n", text)):
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as handle:
            handle.write(data)


def evaluate(root):
    """One harness run: (report, Markdown text, the two paths written)."""
    root = Path(root)
    started, moment = clock(), system_now()
    stamp = utc_stamp(moment)
    set_bytes, entries = read_set(root)
    check_sealed(root, entries)
    bodies = check_bodies(root, entries)
    paths = report_paths(root, stamp)
    persona = read_persona(root)
    postings = find_postings(entries, bodies)
    judged = {e["entry"]: filter_v2.judge(postings[e["entry"]], persona, filter_v2.V2_OPTIONS) for e in entries}
    controls, liveness, run = look_up(root, entries, started)

    rows = []
    for e in entries:
        record, live = judged[e["entry"]], liveness[e["entry"]]
        harness, why = verdict(record, live)
        rows.append({
            "entry": e["entry"], "kind": e["kind"], "board": e["board"], "id": e["id"],
            "body_file": e["body_file"], "body_sha256": e["body_sha256"],
            "constructed": e["constructed_flag"], "constructed_cell": e["constructed"],
            "label": "constructed" if e["constructed_flag"] else None,
            "live_lookup_cell": e["live_lookup"],
            "liveness": live["text"], "liveness_source": live["source"], "liveness_state": live["state"],
            "lookup": live["lookup"],
            "filter": {**{k: record.get(k) for k in ("verdict", "C1", "C2", "C3", "C4", "C4_reason", "title",
                                                     "location", "title_match", "location_match", "skills_found")},
                       "failing": failing_conditions(record)},
            "quotes": quotes.produce(postings[e["entry"]]),
            "verdict": harness, "verdict_reason": why, "notes": notes(e, live),
            "hand": e["hand"], "check": e["check"], "predicted": e["predicted"],
        })
    withheld = None if controls["status"] == "passed" else \
        f"{controls['reason']}; no skip rate is given (CONTRACT.md v0.22 item 4)"
    report = {
        "format": REPORT_FORMAT, "name": f"eval_{stamp}", "tool": "tools/eval_harness.py",
        "documents": {"CONTRACT.md": "v0.22", "GATE.md": "v0.8"},
        "set": {"file": SET_FILE, "sha256": hashlib.sha256(set_bytes).hexdigest(), "entries": len(entries)},
        "started_at": moment.isoformat(timespec="seconds"),
        "filter": "agent/filter.py V2_OPTIONS, on agent/rule.py",
        # APPROVAL.md v2.4 §5: the intersection is printed, as CONTRACT.md v0.22 item 2 allows: no id, no count.
        "checks": {"sealed": f"the set does not intersect the sealed list ({SEALED_FILE})",
                   "bodies": "every entry's body file hashes to its listed SHA-256"},
        "budgets": {"lookups": HARNESS_MAX_LOOKUPS, "seconds": HARNESS_MAX_SECONDS, "min_remaining": LOOKUP_MIN_REMAINING},
        "controls": controls, "lookups": run.made, "lookups_made": len(run.made),
        "seconds_used": round(clock() - started, 1), "stopped": run.stopped,
        "entries": rows,
        "numbers": None if withheld else numbers(rows), "numbers_withheld": withheld,
    }
    text = markdown(report)
    write_report(paths, report, text)
    return report, text, paths


def main(argv=None, out=None):
    out = out or sys.stdout
    parser = argparse.ArgumentParser(prog="tools/eval_harness.py",
                                     description="JS5's evaluation harness (CONTRACT.md v0.22; GATE.md v0.8 §2).")
    parser.add_argument("--root", default=str(_ROOT), help="the project folder (default: this tool's folder's parent)")
    args = parser.parse_args(argv)
    try:
        _, text, paths = evaluate(Path(args.root).resolve())
    except HarnessStop as stop:
        print(stop, file=out)
        return 1
    root = Path(args.root).resolve()
    print(text, end="", file=out)
    print(f"written: {paths[0].relative_to(root)} and {paths[1].relative_to(root)}", file=out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
