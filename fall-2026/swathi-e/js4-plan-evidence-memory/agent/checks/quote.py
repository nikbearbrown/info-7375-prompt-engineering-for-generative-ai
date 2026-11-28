"""K2 quote verification (PLAN.md section 5; EVIDENCE-MATRIX.md C4-C6)."""

EXACT = "exact"
NORMALIZED = "normalized"
ABSENT = "absent"


class ClaimError(Exception):
    """A claim lacks its posting, source field or producing rule (section 4, S2 -> S3)."""


def normalize(text):
    """PLAN.md v2.3 section 5, in order: unescape HTML entities until unchanged
    (at most 3 passes); replace every tag with one space; unescape again (at
    most 3 passes); Unicode NFKC; collapse whitespace runs to one space; trim.

    A tag is "<" followed by a letter or "/", up to the next ">"; text such as
    "a < b > c" is not a tag and stays. Case is kept.
    """
    raise NotImplementedError


def verify_quote(quote, source):
    """Return "exact", "normalized" or "absent" for one quote against one raw source field."""
    raise NotImplementedError


def validate_claim(claim):
    """Raise ClaimError unless the claim names "posting_id", "source_field" and "rule"."""
    raise NotImplementedError


def check_claim(claim, postings_by_id):
    """Check a claim's quote against the raw field of the posting it names.

    Returns {"posting_id", "outcome", "result"}: exact/normalized -> "passed",
    absent -> "failed", no quote -> outcome None and "insufficient".
    """
    raise NotImplementedError
