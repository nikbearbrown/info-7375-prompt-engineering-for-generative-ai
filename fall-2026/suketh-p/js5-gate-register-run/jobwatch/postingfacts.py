"""What a posting's text says about pay and work authorization. It decides nothing (no keep,
skip, approve or escalate): the gate and the student's rules do that with what this returns.

Both readers take the posting as plain text (jobwatch.evidence.plain: entities decoded, markup
removed, whitespace collapsed, case kept). Every span points into that text.

Claude Code's choices (2026-12-10), made from aggregate counts on the saved Nov 24 data
(runs/2026-11-24-js3-corpus) and open to the student's revision:

Pay
- A range is two amounts, each after a $, £ or € sign, joined by -, –, — or "to", with an
  optional code after it (USD, CAD, GBP or EUR). One amount alone is not a range, and neither
  is a pair whose second amount is smaller.
- An amount written with k, M, B or "million" is never read as pay: in the saved data such
  figures were company numbers (funding, account sizes). So a posting that writes its pay as
  "$120k" shows no range.
- Commas or dots in groups of three separate thousands ("€150.000"); a last group of two
  digits is cents. Amounts are kept exactly, in cents.
- £ alone means GBP and € alone EUR. $ alone names no currency: US, Canadian and other
  dollars all use it.
- Whether a range is hourly or yearly is not read; the text around the span says so.

Work authorization
- The text is cut into sentences at . ! or ? before a capital letter or a digit, except after
  dotted initials such as "U.S.". Markup is gone, so list items without a full stop run
  together into one long sentence.
- Each sentence gets at most one kind, tried in this order:
  1. A sentence about visas, about sponsorship next to work authorization, or about working
     "without ... sponsorship" is "hedged" if it limits sponsorship ("case by case", "may
     not", "not guaranteed", "depends on", or a negation with "every" or "all"), else
     "does-not-sponsor" if it negates it ("not", "n't", "unable", "cannot", "without",
     "no"), else "sponsors" if it says sponsor, sponsors, sponsoring or sponsorship, else
     "unclassified".
  2. A sentence about citizenship, U.S. citizens or a security clearance is left out when it
     says no clearance is needed ("No security clearance is required"). It is
     "citizen-or-clearance" when it requires one ("require", "required", "requires", "must",
     "minimum", "eligible", "eligibility", "restrictions") and is not about some roles only
     ("some", "may"), else "unclassified".
  3. A sentence about work authorization, being authorized to work, the right to work or a
     work permit is "unclassified".
- Words in other senses are not statements: "sponsorship" with no visa or work-authorization
  word ("executive sponsorship"), "clearance" without a security, government, secret,
  TS/SCI or high-level word before it ("trademark clearance"), and "citizen" outside
  "citizenship" and "U.S. citizen(s)" ("citizen services").
- The overall reading:
  - silent: no statement;
  - sponsors, or does-not-sponsor: every sorted statement says that;
  - citizen-or-clearance: a requirement, alone or with does-not-sponsor;
  - hedged: a stated limit, alone or with sponsors;
  - ambiguous: sorted statements that disagree, or only unclassified ones.
  Unclassified statements are listed for a person to read, but they change no reading that a
  sorted statement settles.
"""

import re
from dataclasses import dataclass

_AMOUNT = r"\d{1,3}(?:[.,]\d{3})+(?:[.,]\d{2})?|\d+(?:[.,]\d{2})?"
# Only the second amount needs this check: a k, M or B after the first one stands where the
# dash would have to be.
_RANGE = re.compile(
    rf"(?P<sign>[$£€])\s?(?P<low>{_AMOUNT})\s*(?:[-–—]|to)\s*"
    rf"[$£€]\s?(?P<high>{_AMOUNT})(?![\d.,]*\s?(?:[kKmMbB]\b|million\b))"
    rf"(?:\s?(?P<code>USD|CAD|GBP|EUR)\b)?")
_SIGN_CURRENCY = {"£": "GBP", "€": "EUR"}

_BOUNDARY = re.compile(r"[.!?](?=\s+[A-Z0-9])")
_DOTTED_INITIALS = re.compile(r"(?:[A-Za-z]\.){2,}")

_VISA = re.compile(r"\bvisas?\b", re.I)
_SPONSOR = re.compile(r"\bsponsor(?:s|ing)?\b|\bsponsorship\b", re.I)
_WITHOUT_SPONSORSHIP = re.compile(r"\bwithout\s+(?:\S+\s+){0,4}?sponsorship\b", re.I)
_WORK_AUTHORIZATION = re.compile(
    r"\bwork\s+authori[sz]ation\b|\bauthori[sz]ed\s+to\s+work\b|\bright\s+to\s+work\b"
    r"|\bwork\s+permits?\b", re.I)
_LIMIT = re.compile(
    r"\bcase[- ]by[- ]case\b|\bmay\s+not\b|\bnot\s+guaranteed\b|\bdepend(?:s|ing)?\s+on\b", re.I)
_EVERY = re.compile(r"\b(?:every|all)\b", re.I)
_NEGATION = re.compile(r"\bnot\b|n['’]t\b|\bunable\b|\bcannot\b|\bwithout\b|\bno\b", re.I)
_CITIZEN = re.compile(r"\bcitizenship\b|\bU\.?\s?S\.?\s+citizens?\b", re.I)
_CLEARANCE = re.compile(
    r"\b(?:security|government|secret|TS/SCI|high-level)\s+(?:\S+\s+){0,2}?clearances?\b", re.I)
_NONE_NEEDED = re.compile(
    r"\bno\s+(?:\S+\s+){0,2}?clearance\b|\bclearance\s+is\s+not\s+required\b", re.I)
_REQUIRED = re.compile(
    r"\brequired?\b|\brequires\b|\bmust\b|\bminimum\b|\beligib(?:le|ility)\b|\brestrictions?\b",
    re.I)
_SOME_ONLY = re.compile(r"\bsome\b|\bmay\b", re.I)


@dataclass(frozen=True)
class PayRange:
    low_cents: int
    high_cents: int
    currency: str | None
    text: str
    start: int
    end: int


@dataclass(frozen=True)
class Statement:
    kind: str
    sentence: str
    start: int
    end: int


@dataclass(frozen=True)
class Authorization:
    overall: str
    statements: tuple


def _cents(amount):
    whole, cents = amount, "00"
    if len(amount) > 3 and amount[-3] in ".,":
        whole, cents = amount[:-3], amount[-2:]
    return int(whole.replace(",", "").replace(".", "")) * 100 + int(cents)


def pay_ranges(text):
    found = []
    for match in _RANGE.finditer(text):
        low, high = _cents(match["low"]), _cents(match["high"])
        if low > high:
            continue
        currency = match["code"] or _SIGN_CURRENCY.get(match["sign"])
        found.append(PayRange(low, high, currency, match.group(0), match.start(), match.end()))
    return tuple(found)


def _sentences(text):
    """-> [(start, end)], each span trimmed of surrounding spaces."""
    cuts, start = [], 0
    for boundary in _BOUNDARY.finditer(text):
        word_start = boundary.end() - 1
        while word_start > 0 and not text[word_start - 1].isspace():
            word_start -= 1
        if _DOTTED_INITIALS.fullmatch(text[word_start:boundary.end()]):
            continue
        cuts.append((start, boundary.end()))
        start = boundary.end()
    cuts.append((start, len(text)))
    spans = []
    for begin, end in cuts:
        while begin < end and text[begin].isspace():
            begin += 1
        while end > begin and text[end - 1].isspace():
            end -= 1
        if begin < end:
            spans.append((begin, end))
    return spans


def _kind(sentence):
    """The sentence's kind, or None when it is not a statement about work authorization."""
    if (_VISA.search(sentence) or _WITHOUT_SPONSORSHIP.search(sentence)
            or (_SPONSOR.search(sentence) and _WORK_AUTHORIZATION.search(sentence))):
        negated = _NEGATION.search(sentence)
        if _LIMIT.search(sentence) or (negated and _EVERY.search(sentence)):
            return "hedged"
        if negated:
            return "does-not-sponsor"
        if _SPONSOR.search(sentence):
            return "sponsors"
        return "unclassified"
    if _CITIZEN.search(sentence) or _CLEARANCE.search(sentence):
        if _NONE_NEEDED.search(sentence):
            return None
        if _REQUIRED.search(sentence) and not _SOME_ONLY.search(sentence):
            return "citizen-or-clearance"
        return "unclassified"
    if _WORK_AUTHORIZATION.search(sentence):
        return "unclassified"
    return None


def _overall(kinds):
    if not kinds:
        return "silent"
    sorted_kinds = set(kinds) - {"unclassified"}
    if sorted_kinds == {"sponsors"}:
        return "sponsors"
    if sorted_kinds == {"does-not-sponsor"}:
        return "does-not-sponsor"
    if "citizen-or-clearance" in sorted_kinds and sorted_kinds <= {"citizen-or-clearance",
                                                                  "does-not-sponsor"}:
        return "citizen-or-clearance"
    if "hedged" in sorted_kinds and sorted_kinds <= {"hedged", "sponsors"}:
        return "hedged"
    return "ambiguous"


def authorization(text):
    statements = []
    for start, end in _sentences(text):
        kind = _kind(text[start:end])
        if kind is not None:
            statements.append(Statement(kind, text[start:end], start, end))
    return Authorization(_overall([s.kind for s in statements]), tuple(statements))
