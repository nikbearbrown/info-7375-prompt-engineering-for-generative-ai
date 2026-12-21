"""Flag v4.1 (CONTRACT.md section 2): JS5's flag v3 plus requirement words v3 does not know.

v3 (js5/flags.py) is unchanged and still runs first. v4 adds two kinds of match:
  - "active TS", "active Secret", "active Top Secret" (optionally "/SCI"), but only when what follows is a clearance
    word, the end of a phrase, or "with / or higher / required / level". So "an active TS shop" is not a match
    (eval/deliberate.json D3).
  - a polygraph requirement: "polygraph", "full scope poly", "CI poly".
  - v4.1, after the review (review finding 4): "Top Secret" on its own, as CONTRACT.md asks. v4 caught it only after
    "active" or before "clearance" / "/SCI". On the development fetch (1,057) and today's (1,072), v4.1 flags exactly
    the postings v4 flags: all 27 that say "Top Secret" were already flagged or optional. So today's proposal, made
    with v4, is what v4.1 would make.
Every match, old or new, is dropped when the next 120 characters say it is optional (v2/v3's window, unchanged).

Tuned on the development set only (eval/PLAN.md section 1). Finding while tuning (FINDINGS.md F1): JS5's four
"Security Systems Engineer" postings say the clearance "is a plus", so v3 was right not to flag them.
"""

import re

from js5.flags import AUTH, END, OPTIONAL, WHO

VERSION = "v4.1 (final/flags.py; v3 = js5/flags.py)"

EXTRA = re.compile(
    r"(?i)\b(?:"
    r"active\s+(?:ts|top\s+secret|secret)(?:\s*/\s*sci)?"
    r"(?=\s*(?:security\s+)?clearance\b|\s*(?:[.,;:)]|$)|\s+(?:with|or higher|required|level)\b)"
    r"|top\s+secret"
    r"|polygraph|full[- ]scope\s+poly|ci\s+poly"
    r")")


def _matches(text):
    found = [(m.start(), m.end(), m.group(0)) for m in AUTH.finditer(text)]
    found += [(m.start(), m.end(), m.group(0)) for m in EXTRA.finditer(text)]
    return sorted(found)


def escalation(text):
    """None, or the flag: who the item needs and the words that triggered it (first three, verbatim)."""
    text = text or ""
    words = []
    for _, end, matched in _matches(text):
        after = END.split(text[end:end + 120])[0]
        if OPTIONAL.search(after):
            continue
        if matched.lower() not in (w.lower() for w in words):
            words.append(matched)
        if len(words) == 3:
            break
    if not words:
        return None
    return {"needs": WHO, "because": words}
