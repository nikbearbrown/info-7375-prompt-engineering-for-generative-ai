"""The independent quote check (CONTRACT.md §9). No model is involved.

A quote matches when its normalized form is a substring of the normalized source:
casefold, curly quotes mapped to straight ones, each run of Unicode whitespace collapsed to
one space, then trimmed. For `transcript` only, a leading `[hh:mm:ss] A (PM):`-style speaker
prefix is stripped from each line of either string before the lines are joined, so a quote
can span consecutive lines. No ellipsis matching, no word substitution. An empty normalized
quote never matches.
"""
import re

_QUOTES = {
    "\u2018": "'", "\u2019": "'", "\u201a": "'", "\u201b": "'",
    "\u201c": '"', "\u201d": '"', "\u201e": '"', "\u201f": '"',
}
_QUOTE_TABLE = str.maketrans(_QUOTES)
# One speaker letter and a nonempty parenthesized role.
_PREFIX = re.compile(r"^\s*\[\d{2}:\d{2}:\d{2}\]\s+[A-Za-z]\s+\([^()\s][^()]*\):[ \t]*")
_WS = re.compile(r"\s+")


def normalize(text, source):
    if source == "transcript":
        text = "\n".join(_PREFIX.sub("", line) for line in text.splitlines())
    text = text.casefold().translate(_QUOTE_TABLE)
    return _WS.sub(" ", text).strip()


def quote_matches(quote, source_text, source):
    if not isinstance(quote, str) or not isinstance(source_text, str):
        return False
    q = normalize(quote, source)
    if not q:
        return False
    return q in normalize(source_text, source)


def locate(quote, source_text, source):
    """Every (start, end) span, half-open, where the normalized quote occurs in the normalized source.

    Overlapping occurrences are all returned. An empty or unlocatable quote gives [].
    """
    if not isinstance(quote, str) or not isinstance(source_text, str):
        return []
    q = normalize(quote, source)
    if not q:
        return []
    hay = normalize(source_text, source)
    spans, start = [], hay.find(q)
    while start != -1:
        spans.append((start, start + len(q)))
        start = hay.find(q, start + 1)
    return spans


def shared_evidence(cites_a, cites_b, read):
    """True when some quote of A and some quote of B, both located in the same source, overlap.

    Decision recorded by the PM (CONTRACT-NOTES.md): shared evidence means overlapping located
    spans in normalized text; containment and identity are special cases. Spans are half-open,
    so adjacent quotes do not overlap. Unlocatable quotes, quotes from different sources and
    sources the reader refuses count as not shared.
    """
    from .policy import PolicyDenied

    texts = {}

    def spans(cite):
        source = cite.get("source")
        if source not in texts:
            try:
                texts[source] = read(source)
            except PolicyDenied:
                texts[source] = None
        if texts[source] is None:
            return source, []
        return source, locate(cite.get("quote"), texts[source], source)

    located_a = [spans(c) for c in cites_a]
    located_b = [spans(c) for c in cites_b]
    for src_a, sa in located_a:
        for src_b, sb in located_b:
            if src_a != src_b:
                continue
            if any(a0 < b1 and b0 < a1 for a0, a1 in sa for b0, b1 in sb):
                return True
    return False


def check_cites(cites, read):
    """Check every citation against its declared source.

    `read(source)` returns the permitted source text or raises policy.PolicyDenied.
    Returns a list of {"source", "quote", "ok", "reason"}; reason is None when ok.
    """
    from .policy import PolicyDenied

    results = []
    cache = {}
    for cite in cites:
        source, quote = cite.get("source"), cite.get("quote")
        try:
            if source not in cache:
                cache[source] = read(source)
            ok = quote_matches(quote, cache[source], source)
            results.append({"source": source, "quote": quote, "ok": ok,
                            "reason": None if ok else "quote_not_found"})
        except PolicyDenied as e:
            results.append({"source": source, "quote": quote, "ok": False, "reason": "policy:" + e.reason})
    return results
