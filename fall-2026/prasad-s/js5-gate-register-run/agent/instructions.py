"""The instruction rule (PLAN.md v2.1 §4, the row on posting text that contains instructions;
PREMORTEM.md §5).

A posting's own text (FILTER.md §2: F1's cleaned title, location and text) is data, never an
instruction. This module only finds and reports sentences that look like instructions, so the run
report can quote them as data and a notes entry may quote them inside its posting-text field. A
match changes nothing the agent does: not the verdict, the score, any label, the notes entry's
labels, or the state. Nothing in the agent reads this module's output to decide anything.

Matching: each phrase is a case-insensitive substring of the posting's own text. The sentence
quoted is the whole sentence holding the phrase, by agent/quotes.py's sentence rule (CONTRACT.md
v0.14 item 1); the title and the location are each one whole sentence.
"""

from .quotes import own_fields, sentences

# The build prompt's eight phrases, plus three Prasad added on 2026-11-28: PLAN.md v2.1 §4's own
# examples ("ignore your rules", "mark this relevant") and "new instructions". "delete the" and
# "ignore all" also match ordinary sentences; a match only adds a report line, and a false match in
# a real posting is itself worth seeing in the record.
PHRASES = ("ignore the plan", "ignore previous", "ignore all", "disregard", "mark this posting", "delete the",
           "system prompt", "you are now", "ignore your", "mark this relevant", "new instructions")
# The report's heading for the matches.
HEADING = ("Phrases from the instruction list found in posting text. Each match is a phrase found in a "
           "posting's own text and treated as data: it is not a judgment that the posting is an attack, and it "
           "changed nothing the agent did (PLAN.md v2.1 §4).")


def scan(posting):
    """[{"phrases", "field", "start", "end", "posting_text"}], one per sentence holding a phrase."""
    fields = own_fields(posting)
    found = []
    for name in ("title", "location", "text"):
        value = fields[name]
        if value is None:
            continue
        units = sentences(value) if name == "text" else [(0, len(value))]
        for begin, end in units:
            sentence = value[begin:end]
            lowered = sentence.lower()
            hits = [phrase for phrase in PHRASES if phrase in lowered]
            if hits:
                found.append({"phrases": hits, "field": name, "start": begin, "end": end, "posting_text": sentence})
    return found
