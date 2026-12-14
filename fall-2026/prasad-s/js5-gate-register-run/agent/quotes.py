"""The quote producer (EVIDENCE_MATRIX.md v1.1 rows "Work authorization or sponsorship" and "Pay").

From a posting's own text (FILTER.md §2: F1's cleaned title, location and text, read through
agent/rule.py's posting_field), it quotes, whole, every sentence holding one of its phrases, or
it says "not stated". It never paraphrases, never truncates, and never reads a field outside
the posting's own text, so Ashby's compensation field is never quoted. Its checks are
agent/checks.py's, written separately.

Phrases, case-insensitive substrings as FILTER F2 matches:
- pay: salary, pay range, base pay, compensation range;
- work authorization: sponsor (so any form of it), visa, work authorization, authorized to work.

Sentences (rule decided 2026-11-27). The title and the location are each one whole sentence.
In the cleaned text a sentence ends after ".", "!" or "?", plus any closing quote or bracket
right after it, when whitespace follows and the next character is not a lowercase letter; the
end of the text also ends one. These never end a sentence: an abbreviation from ABBREVIATIONS,
and a decimal such as "$120.50" (no space follows the point). No boundary is invented where a
bullet became a space, so a quote can run over several bullets but is never cut short.

Each quote records its field and its start and end offsets in that cleaned field, so a check
can find exactly those characters.
"""

from .rule import posting_field

NOT_STATED = "not stated"
PHRASES = {
    "pay": ("salary", "pay range", "base pay", "compensation range"),
    "work_authorization": ("sponsor", "visa", "work authorization", "authorized to work"),
}
ABBREVIATIONS = ("e.g.", "i.e.", "etc.", "U.S.", "Sr.", "Jr.", "Inc.", "Ltd.", "Co.", "No.", "vs.", "approx.")
_ENDS = ".!?"
_CLOSERS = "\"')]”’"
_OPENERS = "\"'([“‘"
_ABBREVIATIONS = {a.lower() for a in ABBREVIATIONS}
FIELDS = (("title", "title"), ("location", "location.name"), ("text", "content"))


def own_fields(posting):
    """{"title", "location", "text"}: F1's cleaned value, or None when absent or empty once trimmed."""
    fields = {}
    for name, rule_name in FIELDS:
        value = posting_field(posting, rule_name)
        fields[name] = value if value is not None and value.strip() else None
    return fields


def _abbreviation_before(text, end):
    """Whether the word ending at text[end - 1] (a ".") is on the abbreviation list."""
    begin = end
    while begin > 0 and not text[begin - 1].isspace():
        begin -= 1
    return text[begin:end].lstrip(_OPENERS).lower() in _ABBREVIATIONS


def sentences(text):
    """[(start, end)] of every sentence in a cleaned text, edges trimmed of whitespace."""
    spans, start, n = [], 0, len(text)
    i = 0
    while i < n:
        if text[i] in _ENDS:
            j = i + 1
            while j < n and text[j] in _CLOSERS:
                j += 1
            boundary = j == n or (text[j].isspace() and not (j + 1 < n and text[j + 1].islower()))
            if boundary and text[i] == "." and _abbreviation_before(text, i + 1):
                boundary = False
            if boundary:
                spans.append((start, j))
                start, i = j, j
                continue
        i += 1
    spans.append((start, n))
    trimmed = []
    for begin, end in spans:
        while begin < end and text[begin].isspace():
            begin += 1
        while end > begin and text[end - 1].isspace():
            end -= 1
        if begin < end:
            trimmed.append((begin, end))
    return trimmed


def _units(fields):
    """(field, start, end) for every sentence: the title and location whole, the text split."""
    for name in ("title", "location"):
        value = fields[name]
        if value is not None:
            begin = len(value) - len(value.lstrip())
            yield name, begin, len(value.rstrip())
    if fields["text"] is not None:
        for begin, end in sentences(fields["text"]):
            yield "text", begin, end


def produce(posting):
    """{"pay": [quote, ...] or NOT_STATED, "work_authorization": [...] or NOT_STATED}.

    posting: one posting as the adapters give it (posting_id, title, location.name, content, ats).
    A quote is {"sentence", "field", "start", "end", "phrases"}: field[start:end] == sentence.
    A sentence holding phrases of both kinds is quoted under both.
    """
    fields = own_fields(posting)
    quotes = {kind: [] for kind in PHRASES}
    for name, begin, end in _units(fields):
        sentence = fields[name][begin:end]
        lowered = sentence.lower()
        for kind, phrases in PHRASES.items():
            found = [phrase for phrase in phrases if phrase in lowered]
            if found:
                quotes[kind].append({"sentence": sentence, "field": name, "start": begin, "end": end, "phrases": found})
    return {kind: found or NOT_STATED for kind, found in quotes.items()}
