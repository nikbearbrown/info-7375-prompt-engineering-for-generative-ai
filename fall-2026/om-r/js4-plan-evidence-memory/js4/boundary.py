"""JS4's input boundary in front of Worker B (JS3's shortlist judge).

The weakness (logs/25, fixture INJ-5, CONSTRUCTED): js3.shortlist.build_user_message
puts `field_text(posting, ...)` between literal <posting> ... </posting> tags.
field_text unescapes Greenhouse HTML twice, so double-escaped text in a posting
becomes a literal "</posting>" in the prompt: a forged closing delimiter, with
the posting's next words sitting outside the posting block.

JS3 is a submitted deliverable and is NOT modified. JS4 defends here instead:

1. sanitize_posting(p): if JS3's own field_text(p, title|content) contains a
   delimiter pattern (<posting, </posting, <resume, </resume; any case, any
   spacing, any attributes), the field is replaced with JS3's plain text with
   the angle brackets of each delimiter changed to U+2039/U+203A
   ("‹/posting›"). The text stays visible to the judge; it just can no
   longer be a delimiter. The result is checked to be a fixed point of
   field_text, so JS3's unescaping cannot rebuild a tag from it. A posting with
   no delimiter pattern is returned with its fields unchanged, so every other
   prompt is byte-identical to what JS3 would have sent.
2. check_prompt(msg): the delimiter structure of the final user message must be
   exactly <resume> </resume> <posting> </posting>, else DelimiterForgery.
3. prompt_for(p, resume): sanitize, build with JS3's unchanged function, check.

Stdlib only; no network, no API key.
"""
import re

from js4 import deps

FIELDS = ("title", "content")
EXPECTED = ["<resume", "</resume", "<posting", "</posting"]
_TAG = re.compile(r"<\s*/?\s*(?:posting|resume)\b", re.I)
_NEUTRALIZE = re.compile(r"<(\s*/?\s*(?:posting|resume)\b[^<>]*)(>?)", re.I)
MAX_ROUNDS = 8


class DelimiterForgery(Exception):
    pass


def _sl():
    return deps.js3("shortlist")


def _field_text(text):
    return _sl().field_text({"f": text}, "f")


def neutralize(text):
    return _NEUTRALIZE.sub(lambda m: "‹" + m.group(1) + ("›" if m.group(2) else ""), text)


def _sanitize_field(posting, field):
    s = _sl().field_text(posting, field)
    if not _TAG.search(s):
        return posting.get(field)
    for _ in range(MAX_ROUNDS):
        n = neutralize(s)
        t = _field_text(n)
        if t == n and not _TAG.search(n):
            return n
        s = t
    raise DelimiterForgery(f"{field}: no delimiter-free fixed point after {MAX_ROUNDS} rounds")


def sanitize_posting(posting):
    q = dict(posting)
    for f in FIELDS:
        q[f] = _sanitize_field(posting, f)
    return q


def delimiter_tags(msg):
    return [re.sub(r"\s+", "", m.group(0)).lower() for m in _TAG.finditer(msg)]


def check_prompt(msg):
    found = delimiter_tags(msg)
    if found != EXPECTED or msg.count("</posting>") != 1 or msg.count("<posting>") != 1:
        raise DelimiterForgery(f"delimiter structure {found}, expected {EXPECTED}")
    return msg


def prompt_for(posting, resume):
    return check_prompt(_sl().build_user_message(sanitize_posting(posting), resume))
