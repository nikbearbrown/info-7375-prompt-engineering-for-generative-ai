"""The independent quote check (GATE §6, D11): every quote in an extraction must be in the posting
text, word for word.

Why it exists: the decide rules trust the extraction. If Claude bent a quote ("4+ years" when the
JD says "2+"), or invented one, the model would be deciding in disguise. This check uses no model,
only string comparison, so it cannot be fooled the same way the extractor can.

Why only these normalizations: HTML, entities, curly quotes and spacing differ between the board's
HTML and the text Claude reads, without changing a single word. Nothing else is forgiven.
"""

import html
import re

from .extraction import problems, quotes

_SPACE = re.compile(r"\s+")
# Closing block tags end a line; every other tag is removed with no space, so "<b>Python</b>, Go"
# reads "Python, Go" (a space there would make Claude's natural quote fail for no real reason).
_BLOCK = re.compile(r"(?i)<(br|/p|/li|/h[1-6]|/ul|/ol|/div|/tr|/td|/th|/blockquote)[^>]*>")
_TAG = re.compile(r"<[^>]+>")
_CURLY = str.maketrans({"\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"', "\xa0": " "})


def normalize(text: str) -> str:
    return _SPACE.sub(" ", html.unescape(text).translate(_CURLY)).strip()


def plain_text(content: str) -> str:
    """Board HTML to text, shared with agent/extract.py so Claude reads the exact words the check
    compares against.

    Greenhouse escapes its HTML once (&lt;p&gt;), so its text has no real "<" and is unescaped
    before the tags go. Ashby sends real HTML: unescaping it first would turn a text "&lt;2 years"
    into "<2 years", and the tag pattern would then delete words up to the next ">" (audit F7).
    So real HTML loses its tags first and is unescaped after. scripts/redecide_saved.py shows this
    changes the text of 1 of the 2,268 saved postings (an OpenAI product-manager JD, where the old
    order deleted "<18 users"), none of the 60 labeled ones, and no evaluation verdict (D29)."""
    t = content if "<" in content else html.unescape(content)
    return html.unescape(_TAG.sub("", _BLOCK.sub("\n", t)))


def posting_words(content: str) -> str:
    """The posting text as the check sees it: plain text, then normalized."""
    return normalize(plain_text(content))


def bad_quotes(extraction: dict, content: str) -> list[str]:
    """Quotes not found in the posting (empty list = every quote is there). An empty quote counts
    as not found: a claim with no source can't be checked, so it must not reach the rules."""
    if problems(extraction):
        return ["(extraction is not the GATE §2.1 shape)"]
    text = posting_words(content)
    bad = []
    for where, q in quotes(extraction):
        nq = normalize(q)
        if not nq:
            bad.append(f"(empty quote for {where})")
        elif nq not in text:
            bad.append(q)
    return bad
