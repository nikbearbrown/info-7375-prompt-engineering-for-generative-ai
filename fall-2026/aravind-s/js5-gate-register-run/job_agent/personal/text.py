"""How private mode reads a posting's words (PERSONAL.md, How the words are read).

- Sentences are split at line breaks and after ".", "!" or "?" followed by a space, except after a known
  abbreviation ("U.S.", "Dec.", "e.g."), so "You must start by Dec. 2026." stays one sentence (the course rule
  splits it, a known limit in JS2's README).
- Matching ignores case, and a word is a whole word: no letter or digit right before or after it.
- Dates are read as month and year ("June 2027", "Jun. 2027", "06/2027"), season and year ("Summer 2027",
  "Fall '26"), or a year alone (2020 to 2039). A season or a bare year is read as one month, which depends on
  whether the sentence is about starting or about graduating (SEASON_START, SEASON_GRADUATION).
- Quotes are the posting's own words with runs of whitespace collapsed: the whole sentence, or a window around
  the match cut at spaces when the sentence is long.
"""

from __future__ import annotations

import re

ABBREVIATIONS = {"u.s", "u.s.a", "e.g", "i.e", "etc", "inc", "sr", "jr", "st", "no", "vs", "approx", "jan", "feb",
                 "mar", "apr", "jun", "jul", "aug", "sep", "sept", "oct", "nov", "dec", "mr", "ms", "mrs", "dr",
                 "co", "corp", "ltd", "dept", "est", "a.m", "p.m", "ph.d", "b.s", "m.s", "b.a", "m.a"}
MONTHS = {name: number for number, names in enumerate(
    [("january", "jan"), ("february", "feb"), ("march", "mar"), ("april", "apr"), ("may",), ("june", "jun"),
     ("july", "jul"), ("august", "aug"), ("september", "sept", "sep"), ("october", "oct"), ("november", "nov"),
     ("december", "dec")], start=1) for name in names}
SEASON_START = {"winter": 1, "spring": 4, "summer": 6, "fall": 9, "autumn": 9}
SEASON_GRADUATION = {"winter": 12, "spring": 5, "summer": 8, "fall": 12, "autumn": 12}
NUMBER_WORDS = {"zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8,
                "nine": 9, "ten": 10, "eleven": 11, "twelve": 12, "fifteen": 15, "eighteen": 18, "twenty": 20,
                "twenty-four": 24, "thirty": 30, "thirty-six": 36}
NUMBER = r"(?:\d{1,3}|" + "|".join(sorted(NUMBER_WORDS, key=len, reverse=True)) + r")"

_MONTH_NAMES = "|".join(sorted(MONTHS, key=len, reverse=True))
_MONTH_YEAR = re.compile(rf"(?<![a-z])(?P<month>{_MONTH_NAMES})\.?,?\s+(?:of\s+)?(?P<year>20[0-9]{{2}})(?!\d)",
                         re.IGNORECASE)
_NUMERIC_MONTH_YEAR = re.compile(r"(?<![\d/])(?P<month>0?[1-9]|1[0-2])/(?P<year>20[0-9]{2})(?!\d)")
_SEASON_YEAR = re.compile(r"(?<![a-z])(?P<season>spring|summer|fall|autumn|winter)\s*(?:of\s+|semester\s+|term\s+)?"
                          r"(?:(?P<year>20[0-9]{2})|['’](?P<short>[0-9]{2}))(?!\d)", re.IGNORECASE)
_YEAR = re.compile(r"(?<![\d$£€.,])(?P<year>20[2-3][0-9])(?![\d,])")


def flat(text: str) -> str:
    return re.sub(r"\s+", " ", text or "").strip()


def sentences(text: str) -> list:
    out = []
    for line in re.split(r"\r\n|\r|\n", text or ""):
        line = flat(line)
        if not line:
            continue
        current = ""
        for piece in re.split(r"(?<=[.!?])\s+", line):
            current = f"{current} {piece}" if current else piece
            if current.endswith(".") and _ends_with_abbreviation(current):
                continue
            out.append(current)
            current = ""
        if current:
            out.append(current)
    return out


def _ends_with_abbreviation(text: str) -> bool:
    last = text.split()[-1].rstrip(".").lower()
    return last in ABBREVIATIONS or re.fullmatch(r"[a-z]", last) is not None


def has_word(text: str, phrase: str) -> bool:
    return find_word(text, phrase) is not None


def find_word(text: str, phrase: str):
    """The match of `phrase` as whole words in `text`, ignoring case and runs of whitespace, or None."""
    pattern = r"\s+".join(re.escape(piece) for piece in phrase.split())
    return re.search(rf"(?<![A-Za-z0-9]){pattern}(?![A-Za-z0-9])", text or "", re.IGNORECASE)


def number(word: str) -> int:
    word = word.lower()
    return int(word) if word.isdigit() else NUMBER_WORDS[word]


def dates(sentence: str, seasons: dict) -> list:
    """(year, month, words) for each date the sentence names, in order. A bare year reads as December."""
    found, taken = [], []
    for match in _MONTH_YEAR.finditer(sentence):
        found.append((int(match.group("year")), MONTHS[match.group("month").lower()], match.group(0), match.start()))
        taken.append(match.span())
    for match in _NUMERIC_MONTH_YEAR.finditer(sentence):
        found.append((int(match.group("year")), int(match.group("month")), match.group(0), match.start()))
        taken.append(match.span())
    for match in _SEASON_YEAR.finditer(sentence):
        year = int(match.group("year")) if match.group("year") else 2000 + int(match.group("short"))
        found.append((year, seasons[match.group("season").lower()], match.group(0), match.start()))
        taken.append(match.span())
    for match in _YEAR.finditer(sentence):
        if not any(start <= match.start() < end for start, end in taken):
            found.append((int(match.group("year")), 12, match.group(0), match.start()))
    return [(year, month, words) for year, month, words, _ in sorted(found, key=lambda item: item[3])]


def quote(sentence: str, match=None, width: int = 160) -> str:
    """The sentence, or a window of it around the match cut at spaces, as the posting wrote it."""
    text = flat(sentence)
    if len(text) <= 2 * width + 40 or match is None:
        return text if len(text) <= 2 * width + 40 else text[: 2 * width].rsplit(" ", 1)[0] + " ..."
    words = flat(match.group(0))
    at = text.lower().find(words.lower())
    if at < 0:
        return text[: 2 * width].rsplit(" ", 1)[0] + " ..."
    start, end = max(0, at - width), min(len(text), at + len(words) + width)
    if start > 0 and " " in text[start:at]:
        start = text.index(" ", start) + 1
    if end < len(text) and " " in text[at + len(words):end]:
        end = text.rindex(" ", at + len(words), end)
    return ("..." if start > 0 else "") + text[start:end].strip() + ("..." if end < len(text) else "")
