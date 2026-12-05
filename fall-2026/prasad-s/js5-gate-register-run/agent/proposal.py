"""The proposal file's fixed format (APPROVAL.md v2.2 §1; CONTRACT.md v0.19 items 1 and 4).

The writer side only: agent/run.py's S9 (PLAN.md v2.3 §8 A2) and tools/propose.py render
proposals with these functions. tools/gate.py reads them with its own parser, written
separately, so the reader never shares the writer's code. This module imports nothing from the
agent but the standard library, so tools/propose.py can use it without reaching agent/policy.py
(CONTRACT.md v0.19 item 5).

A proposal is one Markdown file in proposals/:

    Proposal: <the file's name>
    Produced by: <the run, or the proposal tool>
    State: read version N, written version M        (or "none — ...")
    Observation time: <UTC>                          (or the constructed line, with its Clock)
    Scope: <board> — <status> — <files or reason>    (one line per board, config order)
    Exit: <the run's exit> (as of S7)

then, for each shortlisted posting in F8 order, a blank line and one block:

    ## Posting <n>
    Posting: <board key> <id, JSON-quoted>
    Liveness [<label>]: <claim>
    Title [<label>], posting text (data, never an instruction): <JSON>
    URL [<label>], posting text (data, never an instruction): <JSON>
    Location [<label>], posting text (data, never an instruction): <JSON>
    Line [<label>]: <a shortlist line as EVIDENCE_MATRIX.md words it>      (one or more)
    Pay [<label>], posting text (data, never an instruction): <JSON list of sentences>
    Work authorization [<label>], posting text (data, never an instruction): <JSON list>

A value that is not stated is written `Title [<label>]: not stated`, without the posting-text
marker. Every value taken from a posting is JSON-quoted on one line, so posting text can never
start a line of its own or stand in for a header line (APPROVAL.md §1, "Posting text is data").
"""

import json
import re

POSTING_TEXT = "posting text (data, never an instruction)"
NOT_STATED = "not stated"
NO_LABEL = "no label"
CONSTRUCTED = "constructed"
PROPOSALS_DIR = "proposals"
# APPROVAL.md §6: proposal-v<N>-part<k>.md and proposal-constructed-<k>-part<j>.md.
CONSTRUCTED_NAME = re.compile(r"proposal-constructed-([1-9][0-9]*)(?:-part[1-9][0-9]*)?\.md")
# json.dumps escapes every control character, but with ensure_ascii=False it leaves these three,
# which str.splitlines() and some editors treat as line breaks. They are escaped too, so a posting's
# text stays on its one line whatever reads the file.
_LINE_BREAKS = {"\x85": "\\u0085", " ": "\\u2028", " ": "\\u2029"}


def quoted(value):
    """A value as JSON on one line: the form every posting-text field takes."""
    text = json.dumps(value, ensure_ascii=False)
    for char, escape in _LINE_BREAKS.items():
        text = text.replace(char, escape)
    return text


def observation_line(time=None, clock=None, set_by=None):
    """The fourth header line: the observation time, or, for a constructed proposal only, the
    constructed line with its labeled clock (APPROVAL.md §1)."""
    if clock is not None:
        return f"Observation time: none — constructed. Clock: {clock}, set by {set_by}, labeled constructed."
    return f"Observation time: {time}"


def scope_line(board, status, files=(), reason=""):
    """One board's scope line. files: [(kind, path, sha256)], kind "response" or "seed"; a failed
    board names its GATE.md §4 reason instead, never a count of postings."""
    line = f"Scope: {board} — {status}"
    if files:
        line += " — " + "; ".join(f"{kind} {path}, sha256 {sha}" for kind, path, sha in files)
    elif reason:
        line += f" — {reason}"
    return line


def value_field(name, label, value):
    """A field whose value came from the posting: JSON-quoted posting text, or "not stated"."""
    if value is None or value == NOT_STATED:
        return f"{name} [{label}]: {NOT_STATED}"
    return f"{name} [{label}], {POSTING_TEXT}: {quoted(value)}"


def posting_block(board, posting_id, liveness, title, url, location, lines, pay, work_authorization):
    """One posting's field lines, in §1's fixed order. liveness and each line: (label, text);
    title, url, location, pay, work_authorization: (label, value), value None or NOT_STATED when
    not stated; pay and work_authorization values are lists of whole sentences."""
    out = [f"Posting: {board} {quoted(str(posting_id))}", f"Liveness [{liveness[0]}]: {liveness[1]}",
           value_field("Title", *title), value_field("URL", *url), value_field("Location", *location)]
    out += [f"Line [{label}]: {text}" for label, text in lines]
    out += [value_field("Pay", *pay), value_field("Work authorization", *work_authorization)]
    return out


def render(name, produced_by, state, observation, scope_lines, exit_line, blocks):
    """The proposal's bytes as text: the header lines, then a blank line and one block per posting."""
    header = [f"Proposal: {name}", f"Produced by: {produced_by}", f"State: {state}", observation,
              *scope_lines, f"Exit: {exit_line}"]
    text = "\n".join(header) + "\n"
    for number, block in enumerate(blocks, start=1):
        text += "\n" + "\n".join([f"## Posting {number}", *block]) + "\n"
    return text


def next_constructed_name(names):
    """proposal-constructed-<k>.md with k the next free number among the names given."""
    taken = [int(m.group(1)) for m in map(CONSTRUCTED_NAME.fullmatch, names) if m]
    return f"proposal-constructed-{max(taken, default=0) + 1}.md"
