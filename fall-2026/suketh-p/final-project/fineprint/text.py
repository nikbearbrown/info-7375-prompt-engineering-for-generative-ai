"""A posting's text as a person sees it, block by block (Phase 2 plan, Task 2).

blocks() decodes HTML entities until nothing changes (Greenhouse escapes its HTML, and some
postings escape it twice), then reads the markup with Python's HTML parser into blocks: one per
p, li, h1-h6, div, td, th, dt or dd, and one per line between <br> tags. List, table and section
tags end a block too. A block's text has its whitespace collapsed, so "&nbsp;" is a space. The
blocks' texts joined with single spaces are exactly jobwatch.evidence.plain(), the text the quote
check reads, so a quote found there can always be placed in a block.

- Block.tag is the innermost of those tags open when the block's text began ("" at top level).
- Block.bold is true when all of the block's text is inside strong or b.
- find_block() is the block where a quote starts; sentence_of() reads the quote's sentence
  within its block. A sentence ends at ".", "!" or "?" followed by a space or by the end of the
  block (Claude Code's reading: so "3.5 years" and "Python 3.10" do not end one), and always at
  the end of its block, so a "preferred" in one bullet never reaches the next.
- is_heading() and heading_above() (Task 3): a heading is an h1-h6 block, a block whose text is
  all bold, or a block of at most 8 words ending in ":". A section title a board writes as plain
  text, without bold or a colon, is not seen as a heading (the same limit as the carried
  jobwatch/experience.py reader)."""

import bisect
import re
from dataclasses import dataclass
from html.parser import HTMLParser

from jobwatch.normalize import decode_entities

BLOCK_TAGS = frozenset("p li h1 h2 h3 h4 h5 h6 div td th dt dd".split())
BREAK_TAGS = frozenset(("br",))
BOUNDARY_TAGS = BLOCK_TAGS | BREAK_TAGS | frozenset("ul ol dl tr table section article header footer "
                                                    "blockquote".split())
HEADING_TAGS = frozenset("h1 h2 h3 h4 h5 h6".split())
BOLD_TAGS = frozenset(("strong", "b"))
HEADING_MAX_WORDS = 8
_SENTENCE_END = re.compile(r"[.!?](?=\s|$)")


@dataclass(frozen=True)
class Block:
    text: str
    tag: str
    bold: bool


def squash(text):
    """Runs of whitespace made one space, and the ends trimmed (as the quote check does)."""
    return " ".join(str(text or "").split())


class _Reader(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.blocks = []
        self._pieces = []          # [(data, inside strong/b)] of the block being read
        self._tag = None           # its tag, set when its first visible text arrives
        self._open = []            # the block tags open now, innermost last
        self._bold = 0

    def _flush(self):
        text = squash(" ".join(data for data, _ in self._pieces))
        if text:
            bold = squash(" ".join(data for data, inside in self._pieces if inside))
            self.blocks.append(Block(text, self._tag or "", bold == text))
        self._pieces, self._tag = [], None

    def handle_starttag(self, tag, attrs):
        if tag in BOUNDARY_TAGS:
            self._flush()
        if tag in BLOCK_TAGS:
            self._open.append(tag)
        elif tag in BOLD_TAGS:
            self._bold += 1

    def handle_startendtag(self, tag, attrs):
        if tag in BOUNDARY_TAGS:
            self._flush()

    def handle_endtag(self, tag):
        if tag in BOUNDARY_TAGS:
            self._flush()
        if tag in BLOCK_TAGS and tag in self._open:
            while self._open.pop() != tag:
                pass
        elif tag in BOLD_TAGS:
            self._bold = max(0, self._bold - 1)

    def handle_data(self, data):
        if self._tag is None and data.strip():
            self._tag = self._open[-1] if self._open else ""
        self._pieces.append((data, self._bold > 0))

    def close(self):
        super().close()
        self._flush()


def blocks(markup):
    """[Block] for a posting field (HTML, escaped HTML or plain text)."""
    reader = _Reader()
    reader.feed(decode_entities(markup or ""))
    reader.close()
    return reader.blocks


def _starts(blocks_):
    """Where each block's text starts in the blocks joined with single spaces."""
    starts, at = [], 0
    for block in blocks_:
        starts.append(at)
        at += len(block.text) + 1
    return starts


def find_block(blocks_, quote):
    """The index of the block where the quote (whitespace collapsed) starts, or None."""
    wanted = squash(quote)
    if not wanted:
        return None
    at = " ".join(block.text for block in blocks_).find(wanted)
    if at < 0:
        return None
    return bisect.bisect_right(_starts(blocks_), at) - 1


def spanned_text(blocks_, index, quote):
    """The text of the block at `index` and of as many following blocks as the quote runs into."""
    wanted, text, last = squash(quote), blocks_[index].text, index
    while wanted not in text and last + 1 < len(blocks_):
        last += 1
        text = f"{text} {blocks_[last].text}"
    return text


def sentence_of(block_text, quote):
    """The quote's sentence: from the last sentence end before the quote to the first at or after
    its last character, within the block. "" when the quote is not in the block."""
    text, wanted = squash(block_text), squash(quote)
    at = text.find(wanted) if wanted else -1
    if at < 0:
        return ""
    start = 0
    for end in _SENTENCE_END.finditer(text, 0, at):
        start = end.end()
    found = _SENTENCE_END.search(text, at + len(wanted) - 1)
    return text[start:found.end() if found else len(text)].strip()


def is_heading(block):
    """True for an h1-h6 block, a block whose text is all bold, and a block of at most 8 words
    ending in ":"."""
    return (block.tag in HEADING_TAGS or block.bold
            or (block.text.endswith(":") and len(block.text.split()) <= HEADING_MAX_WORDS))


def heading_above(blocks_, index):
    """The text of the nearest heading before the block at `index`, or None."""
    for block in reversed(blocks_[:index]):
        if is_heading(block):
            return block.text
    return None
