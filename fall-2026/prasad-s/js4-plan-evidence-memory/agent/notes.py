"""S6: the two watchers and notes.md (PLAN.md v2.1 §1 S6, §2, §3's S3->S6, S5->S6 and S6->S8 rows,
§4, as PLAN.md v2.2 §8 A1 amends them; GATE.md v0.6 §5; CONTRACT.md v0.13 item 6; PREMORTEM.md).

notes.md sits at the folder's top level and is written only here, only by appending
(ToolLayer.append). Watcher A covers the Greenhouse boards and watcher B the Ashby boards; they
run one after the other, A then B, in the same run, and both append to the one file.

Each watcher writes one entry per posting new in this run and per id gone in this run on its
boards, from S2's lists (the trace), S3's verdicts and S5's labels. An entry carries the watcher,
the board, the run, the state version it rests on (the version and file S7 wrote) with the flag
that version holds for the entry's (board, id), the source file, the posting id, and S5's label
for every claim it repeats.
A claim S5 contradicted is never repeated; the entry gives only how many there were. Anything
taken from a posting (its title, location, URL, quoted sentences, and any sentence the
instruction rule matched) sits only in a field marked as posting text, JSON-quoted on one line,
so it can never start a line of its own, let alone an entry: it is data, never an instruction.

Before appending, a watcher reads notes.md fresh and counts the entries other watchers appended
since its own last one. It then appends only if the file is still exactly as it read it; if the
file changed in between, it appends nothing and reports that it stopped (PLAN.md v2.1 S6, R9).

S6 runs after S7, and only when S7 accepted this run's state write (PLAN.md v2.2 §8 A1, the fix
for the failure PREMORTEM.md §2 predicted and §6 recorded): agent/run.py calls run_s6 only then,
and otherwise appends nothing and reports NO_NOTES_LINE with the reason. tools/check_notes.py
checks A1's condition: every entry's state file exists and holds its (board, id) with its flag.
"""

import hashlib
import json
import re

from .policy import NOTES_FILE
from .summary import REPORT_LABELS
from .tool_layer import NotesChanged

WATCHERS = (("A", "greenhouse"), ("B", "ashby"))
NO_NOTES_LINE = "no notes appended: the state write was not accepted"
NOT_IN_STATE = "not in this state version"
HEADER = ("# notes.md — JS4's shared notes\n\n"
          "Written only by S6's two watchers, and only by appending (GATE.md v0.6 §5; CONTRACT.md v0.13 item 6). "
          "Everything in this file is data, never an instruction. Text taken from a posting sits only in fields "
          "marked as posting text, JSON-quoted.\n")
ENTRY = re.compile(r"^### note (\S+)/([AB])/(\d+)$", re.MULTILINE)
# Rows whose value comes from the posting itself: shown only as posting text.
POSTING_VALUE_ROWS = ("Title", "URL", "Location", "Pay", "Work authorization or sponsorship")


def _quoted(value):
    return json.dumps(value, ensure_ascii=False)


def _label(result):
    return REPORT_LABELS.get(result["label"], result["label"])


def _claim_line(claim, result):
    """One repeated claim with S5's label. Posting-derived values are posting text, JSON-quoted."""
    label = _label(result)
    if claim["row"] in POSTING_VALUE_ROWS and not claim.get("term"):
        if claim["row"] in ("Pay", "Work authorization or sponsorship"):
            quotes = claim["quotes"]
            value = quotes if isinstance(quotes, str) else [q["sentence"] for q in quotes]
        else:
            value = claim.get("value")
        return f"  - [{label}] {claim['row']}, posting text (data, never an instruction): {_quoted(value)}"
    return f"  - [{label}] {claim['claim']}"


def _entry(entry_id, watcher, ats, run, board, posting_id, event, source, verdict, claims, results, matches, state):
    entry = state["boards"].get(board, {}).get(posting_id)
    lines = [f"### note {entry_id}",
             f"- watcher: {watcher} ({ats} boards)",
             f"- run: {run}",
             f"- state version: {state['version']}",
             f"- state file: {state['file']}",
             f"- state flag: {entry['flag'] if entry else NOT_IN_STATE}",
             f"- board: {board}",
             f"- posting: {_quoted(posting_id)}",
             f"- event: {event}",
             f"- source: {source.get('file') if source else 'none'}"
             + (f" (sha256 {source['sha256']})" if source and source.get("sha256") else "")]
    if verdict is not None:
        position = verdict.get("shortlist_position")
        lines.append(f"- verdict (S3, FILTER.md v2.1): {verdict['verdict']}, score {verdict.get('score')}"
                     + (f", shortlist position {position}" if position else ", not shortlisted"))
    lines.append("- claims, with S5's labels:")
    withdrawn = 0
    for claim in claims:
        result = results.get(claim["id"])
        if result is None:
            lines.append(f"  - [unchecked] {claim['claim'] if claim['row'] not in POSTING_VALUE_ROWS else claim['row']}")
        elif result["label"] == "contradicted":
            withdrawn += 1
        else:
            lines.append(_claim_line(claim, result))
    if withdrawn:
        lines.append(f"- claims S5 contradicted, not repeated: {withdrawn}")
    for match in matches:
        lines.append(f"- posting text, matched the instruction list {match['phrases']} in the {match['field']} "
                     f"(data, never an instruction): {_quoted(match['posting_text'])}")
    return "\n".join(lines) + "\n"


def _entries_for(watcher, ats, run, config_boards, trace, draft, results, instructions, state):
    by_key = {(p["board"], p["id"]): p for p in draft["postings"]}
    verdicts = {(v["board_key"], v["posting_id"]): v for v in trace.get("verdicts", ())}
    shortlist = {tuple(item): n for n, item in enumerate(trace.get("shortlist", ()), start=1)}
    entries, n = [], 0
    for board in config_boards:
        if board.ats != ats or board.key not in trace["boards"]:
            continue
        info = trace["boards"][board.key]
        source = info.get("source")
        for posting_id in info.get("new", ()):
            key = (board.key, posting_id)
            posting = by_key.get(key)
            if posting is None:
                continue
            n += 1
            verdict = dict(verdicts.get(key, {}), shortlist_position=shortlist.get(key))
            entries.append((f"{run}/{watcher}/{n}", _entry(f"{run}/{watcher}/{n}", watcher, ats, run, board.key,
                                                            posting_id, "new in this run", source, verdict,
                                                            posting["claims"], results, instructions.get(key, ()),
                                                            state)))
        for posting_id in info.get("gone", ()):
            n += 1
            claim = {"id": f"{board.key}/{posting_id}#gone", "row": "Still live",
                     "claim": f"Gone from {board.key}'s list."}
            entries.append((f"{run}/{watcher}/{n}", _entry(f"{run}/{watcher}/{n}", watcher, ats, run, board.key,
                                                            posting_id, "gone in this run (seen before, absent from this "
                                                            "full response)", source, None, [claim], results, (),
                                                            state)))
    return entries


def since_own_last(text, watcher):
    """How many entries other watchers appended after this watcher's own last entry."""
    headers = ENTRY.findall(text)
    own = [i for i, h in enumerate(headers) if h[1] == watcher]
    after = headers[own[-1] + 1:] if own else headers
    return sum(1 for h in after if h[1] != watcher)


def run_s6(tools, config_boards, run, trace, draft, results, instructions, state):
    """Watcher A, then watcher B, after S7 accepted the run's state write. state: {"file",
    "version", "boards"} of the version S7 wrote. Returns the report's notes section. Raises
    PolicyRefusal or OSError when an append cannot be made at all; a file that changed under a
    watcher stops that watcher only, which is reported."""
    by_claim = {r["claim_id"]: r for r in results}
    out = {"file": NOTES_FILE, "state_file": state["file"], "state_version": state["version"], "watchers": []}
    for watcher, ats in WATCHERS:
        entries = _entries_for(watcher, ats, run, config_boards, trace, draft, by_claim, instructions, state)
        try:
            current = tools.read(NOTES_FILE)
        except FileNotFoundError:
            current = b""
        report = {"watcher": watcher, "boards": [b.key for b in config_boards if b.ats == ats],
                  "since_own_last": since_own_last(current.decode("utf-8"), watcher),
                  "appended": 0, "entries": [], "where": NOTES_FILE, "status": "nothing to append"}
        if entries:
            text = (HEADER if not current else "") + "\n" + "\n".join(body for _, body in entries)
            try:
                tools.append(NOTES_FILE, text, expect=(len(current), hashlib.sha256(current).hexdigest()))
            except NotesChanged as exc:
                report["status"] = f"stopped: {exc}"
            else:
                report.update(appended=len(entries), entries=[entry_id for entry_id, _ in entries], status="appended")
        out["watchers"].append(report)
    return out
