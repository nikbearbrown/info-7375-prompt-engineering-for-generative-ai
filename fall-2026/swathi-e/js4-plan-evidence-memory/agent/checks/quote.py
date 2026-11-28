"""K2 quote verification (PLAN.md section 5; EVIDENCE-MATRIX.md C4-C6)."""

import html
import re
import unicodedata

EXACT = "exact"
NORMALIZED = "normalized"
ABSENT = "absent"

_MAX_UNESCAPE_PASSES = 3
_TAG = re.compile(r"<[A-Za-z/][^>]*>")
_WHITESPACE = re.compile(r"\s+")
_REQUIRED = ("posting_id", "source_field", "rule")


class ClaimError(Exception):
    """A claim lacks its posting, source field or producing rule (section 4, S2 -> S3)."""


def _unescape(text):
    for _ in range(_MAX_UNESCAPE_PASSES):
        unescaped = html.unescape(text)
        if unescaped == text:
            break
        text = unescaped
    return text


def normalize(text):
    """PLAN.md v2.3 section 5, in order: unescape HTML entities until unchanged
    (at most 3 passes); replace every tag with one space; unescape again (at
    most 3 passes); Unicode NFKC; collapse whitespace runs to one space; trim.

    A tag is "<" followed by a letter or "/", up to the next ">"; text such as
    "a < b > c" is not a tag and stays. Case is kept.
    """
    text = _unescape(text)
    text = _TAG.sub(" ", text)
    text = _unescape(text)
    text = unicodedata.normalize("NFKC", text)
    text = _WHITESPACE.sub(" ", text)
    return text.strip()


def verify_quote(quote, source):
    """Return "exact", "normalized" or "absent" for one quote against one raw source field."""
    if quote and quote in source:
        return EXACT
    normalized = normalize(quote)
    if normalized and normalized in normalize(source):
        return NORMALIZED
    return ABSENT


def validate_claim(claim):
    """Raise ClaimError unless the claim names "posting_id", "source_field" and "rule"."""
    if not isinstance(claim, dict):
        raise ClaimError(f"claim is not an object: {claim!r}")
    for field in _REQUIRED:
        value = claim.get(field)
        if value is None or value == "":
            raise ClaimError(f"claim has no {field}")


def check_claim(claim, postings_by_id):
    """Check a claim's quote against the raw field of the posting it names.

    Returns {"posting_id", "outcome", "result"}: exact/normalized -> "passed",
    absent -> "failed", no quote -> outcome None and "insufficient".
    """
    validate_claim(claim)
    posting_id = str(claim["posting_id"])
    if posting_id not in postings_by_id:
        raise ClaimError(f"claim names posting {posting_id}, which is not in the raw data")
    source = postings_by_id[posting_id].get(claim["source_field"])
    quote = claim.get("quote")
    if quote is None or not isinstance(source, str):
        return {"posting_id": posting_id, "outcome": None, "result": "insufficient"}
    outcome = verify_quote(quote, source)
    return {"posting_id": posting_id, "outcome": outcome, "result": "failed" if outcome == ABSENT else "passed"}
