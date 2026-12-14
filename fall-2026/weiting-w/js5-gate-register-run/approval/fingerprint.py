"""The fingerprint that binds an approval to one exact proposal.

APPROVAL.md section 3 is the specification. This module is the only place the
canonical serialisation exists, because two implementations of a canonical form are
two canonical forms.

Two digests live here and they are not redundant:

* `fingerprint()` hashes a declared list of decision-relevant fields. It is stable
  against changes that do not matter and blind to anything outside the list.
* `bytes_digest()` hashes the file's raw bytes. It knows nothing about fields, so it
  cannot inherit the field list's blind spot, and it is over-sensitive on purpose.

At v1.0 the field list omits `location`. That is not an oversight; APPROVAL.md section
3.2 and failure/PREDICTION.md both say so, in commits that precede this file.
"""

from __future__ import annotations

import hashlib
import json
import pathlib

#: Fingerprint version. Changing FIELD_LIST must change this, and changing this
#: invalidates every approval issued under the previous version, which is the point.
FINGERPRINT_VERSION = "v1.0"

#: The declared, hand-maintained list of decision-relevant fields, in the order they
#: are emitted. Dictionary order is not used: the order below is the canonical order.
FIELD_LIST: tuple[str, ...] = (
    "identity",
    "board",
    "posting_id",
    "title",
    "job_family",
    "url",
    "score_total",
    "filter_version",
    "scoring_scheme",
    "corpus_observed_at",
)

#: Fields that a proposal item may carry which are deliberately NOT fingerprinted,
#: each with a written reason. A field in neither this mapping nor FIELD_LIST makes
#: `coverage_gaps()` complain, and the test suite turns that into a failure.
#:
#: `location` is in here at v1.0 with the reason that produced the controlled failure.
#: The entry is left exactly as it was written, and the recovery adds `location` to
#: FIELD_LIST at v1.1 rather than editing this text.
NOT_FINGERPRINTED: dict[str, str] = {
    "location": (
        "v1.0: judged presentational, on the assumption that the location gate had "
        "already done its work upstream. failure/PREDICTION.md predicts what this "
        "costs, and reports/controlled-failure.md records what it actually cost."
    ),
    "score_hits": (
        "The scorer's per-word hit list. Derived entirely from body text that is not "
        "in the proposal; `score_total` is the decision-relevant summary of it."
    ),
    "note": "Free text for the reviewer. Changing a note does not change the proposal.",
}


class ProposalShapeError(ValueError):
    """A proposal item carries a field that is in neither list."""


def coverage_gaps(items: list[dict]) -> list[str]:
    """Field names present on any item that neither list accounts for.

    This is the check the recovery in failure/PREDICTION.md section 6 turns on: a new
    field cannot silently escape coverage, because it fails here until someone decides
    which list it belongs to.
    """
    known = set(FIELD_LIST) | set(NOT_FINGERPRINTED)
    seen: set[str] = set()
    for item in items:
        seen |= set(item)
    return sorted(seen - known)


def canonical(items: list[dict]) -> str:
    """The canonical serialisation of a proposal's items.

    Items sorted by `identity`; within an item, keys emitted in FIELD_LIST order and
    no other; compact separators; ASCII-escaped; no trailing newline.
    """
    gaps = coverage_gaps(items)
    if gaps:
        raise ProposalShapeError(
            "proposal items carry fields that are in neither FIELD_LIST nor "
            f"NOT_FINGERPRINTED: {gaps}. Decide which list each belongs to."
        )
    rows = []
    for item in sorted(items, key=lambda i: i["identity"]):
        rows.append({key: item.get(key) for key in FIELD_LIST})
    return json.dumps(rows, separators=(",", ":"), ensure_ascii=True)


def fingerprint(items: list[dict]) -> str:
    """SHA-256 over the canonical serialisation. All 64 hex characters."""
    return hashlib.sha256(canonical(items).encode("utf-8")).hexdigest()


def bytes_digest(path: pathlib.Path | str) -> str:
    """SHA-256 over a file's raw bytes. Parses nothing, reads no fields."""
    return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()


def short(digest: str) -> str:
    """The first 8 characters, for reading aloud. Never for deciding."""
    return digest[:8]
