"""The CHECKER's own reading of the saved raw bytes (S4 and S6).

It must not import greenhouse.py, compare.py, textnorm.py or filter.py (tests/test_checks.py checks
this). Text is extracted with html.parser instead of the producer's regex tag stripper, money with its own
token pattern instead of the producer's range pattern, and ids straight from the JSON. Shared failure modes
that remain: both read the same bytes from the same source, so a wrong employer statement passes both.
"""
from __future__ import annotations

import html
import json
import re
from html.parser import HTMLParser
from pathlib import Path


class _Text(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []

    def handle_data(self, data):
        self.parts.append(data)

    def handle_starttag(self, tag, attrs):
        self.parts.append(" ")

    def handle_endtag(self, tag):
        self.parts.append(" ")


def text_of(escaped_html: str) -> str:
    """Greenhouse sends entity-escaped HTML: unescape once, then let HTMLParser drop the tags."""
    p = _Text()
    p.feed(html.unescape(escaped_html or ""))
    p.close()
    return " ".join("".join(p.parts).split())


def jobs_by_id(raw: bytes) -> dict:
    data = json.loads(raw.decode("utf-8"))
    return {str(j["id"]): j for j in data["jobs"]}


def ids_in(raw: bytes) -> set:
    return set(jobs_by_id(raw))


_AMOUNT = re.compile(r"\$\s?([0-9][0-9,]*(?:\.[0-9]+)?)\s?([kK])?")
_COMP = re.compile(r"salary|compensation|pay|base|wage|OTE|range", re.I)


_SENT_END = re.compile(r"[.!?](?=\s|$)")
UNIT_WORDS = {"per year": r"annual|annually|per year|/year|a year|yearly|per annum",
              "per hour": r"per hour|/hour|an hour|hourly|/hr"}
CURRENCY_WORDS = {"USD": r"\bUSD\b|US\$|U\.S\. dollars?|US dollars?", "CAD": r"\bCAD\b|C\$|CA\$|Canadian dollars?",
                  "EUR": r"\bEUR\b|€|\beuros?\b", "GBP": r"\bGBP\b|£|\bpounds? sterling\b"}


def _value(m) -> int:
    v = float(m.group(1).rstrip(",").replace(",", ""))
    return int(round(v * 1000)) if m.group(2) else int(round(v))


def pay_clause(text: str, lo: int, hi: int, reach: int = 200):
    """The checker's own idea of where a pay range sits: the sentence holding "$lo ... $hi" (the two amounts at most
    40 characters apart, with a compensation word before them), cut at `reach` characters on each side. Units and
    currencies count only if they appear in this clause, not anywhere in the posting. None if no such range exists."""
    spans = []
    for m in _AMOUNT.finditer(text):
        try:
            spans.append((m, _value(m)))
        except ValueError:
            continue
    for (m1, v1), (m2, v2) in zip(spans, spans[1:]):
        if v1 == lo and v2 == hi and m2.start() - m1.end() <= 40 and _COMP.search(text[max(0, m1.start() - 300): m1.start()]):
            ends_before = [e.end() for e in _SENT_END.finditer(text, 0, m1.start())]
            start = max([max(0, m1.start() - reach)] + ends_before)
            after = _SENT_END.search(text, m2.end())
            end = min(m2.end() + reach, after.end() if after else len(text))
            return text[start:end]
    return None


def comp_amounts(text: str) -> set:
    """Dollar amounts with a compensation word within 300 characters before them."""
    found = set()
    for m in _AMOUNT.finditer(text):
        if not _COMP.search(text[max(0, m.start() - 300): m.start()]):
            continue
        num = m.group(1).rstrip(",")
        try:
            v = float(num.replace(",", ""))
        except ValueError:
            continue
        found.add(int(round(v * 1000)) if m.group(2) else int(round(v)))
    return found


def squash(text: str) -> str:
    return " ".join(text.lower().split())


def raw_bytes(run_dir: Path, rel: str) -> bytes:
    return (Path(run_dir) / rel).read_bytes()
