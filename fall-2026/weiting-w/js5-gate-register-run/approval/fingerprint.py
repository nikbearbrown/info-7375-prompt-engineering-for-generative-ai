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

#: Fingerprint version. Changing FIELD_LIST or TOP_LEVEL_IN_MEANING must change this,
#: and changing this invalidates every approval issued under the previous version,
#: which is the point.
#:
#: v1.0 -> v1.1 is amendment A1 (reports/a1-predicted-effect.txt, written before this
#: code): the proposal's top-level fields enter the digest, because `"narrowed"` had
#: escaped coverage entirely. `location` is still outside FIELD_LIST at v1.1, on
#: purpose; see NOT_FINGERPRINTED.
FINGERPRINT_VERSION = "v1.1"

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


#: The proposal's own top-level keys, each declared as either part of what the
#: fingerprint's meaning depends on or explicitly outside it.
#:
#: This list exists because the first version of `coverage_gaps` looked only at items.
#: A read-only review on 2026-12-13 found that `"narrowed": false` -- the single most
#: decision-relevant top-level fact in the file, whether the location narrowing was
#: applied -- had been added by a later commit and escaped coverage silently, with no
#: test failure, while `failure/PREDICTION.md` section 6.1 claimed the recovery
#: "addresses the class rather than the instance". It did not. The review's finding 8
#: is judged genuine in packet/09-audit-note.md section 2, and this is the fix.
TOP_LEVEL_IN_MEANING: tuple[str, ...] = ("narrowed", "scope_boards",
                                        "corpus_observed_at", "fingerprint_version")

TOP_LEVEL_NOT_IN_MEANING: dict[str, str] = {
    "proposed_by": "prose. Changing it does not change what is proposed.",
    "proposes": "prose, stating that the proposal is a list to read and nothing else.",
    "source": "provenance of the derivation, not a decision-relevant field; "
              "corpus_observed_at carries the part that matters.",
    "items": "the items themselves, hashed field by field through FIELD_LIST.",
    "narrowing": "the narrowing's rule, reason and the postings it dropped. Its "
                 "presence is covered by `narrowed`, which is in meaning; its "
                 "contents are an explanation of a decision already recorded.",
}


class ProposalShapeError(ValueError):
    """A proposal carries a field that is in none of the declared lists."""


def coverage_gaps(items: list[dict], proposal: dict | None = None) -> list[str]:
    """Field names that none of the declared lists accounts for.

    This is the check the recovery in failure/PREDICTION.md section 6 turns on: a new
    field cannot silently escape coverage, because it fails here until someone decides
    which list it belongs to.

    Item fields are checked against FIELD_LIST and NOT_FINGERPRINTED. If `proposal` is
    given, its top-level keys are checked too, against TOP_LEVEL_IN_MEANING and
    TOP_LEVEL_NOT_IN_MEANING; a gap there is reported with a `top-level:` prefix so a
    reader can tell the two kinds apart. The parameter is optional only so that the
    item-level tests can call it with items alone; every caller that has a whole
    proposal passes it.
    """
    known = set(FIELD_LIST) | set(NOT_FINGERPRINTED)
    seen: set[str] = set()
    for item in items:
        seen |= set(item)
    gaps = sorted(seen - known)

    if proposal is not None:
        top_known = set(TOP_LEVEL_IN_MEANING) | set(TOP_LEVEL_NOT_IN_MEANING)
        gaps += [f"top-level:{k}" for k in sorted(set(proposal) - top_known)]
    return gaps


def canonical(items: list[dict], proposal: dict | None = None) -> str:
    """The canonical serialisation of a proposal.

    At v1.1 this is a two-element array: a header object of the TOP_LEVEL_IN_MEANING
    values, then the items. Items sorted by `identity`; within an item, keys emitted
    in FIELD_LIST order and no other; header keys in TOP_LEVEL_IN_MEANING order.
    Compact separators; ASCII-escaped; no trailing newline.

    `proposal` is optional only so the item-level tests can call this with items
    alone. A1's prediction names that as the most likely way for the amendment to be
    wrong, so a call without it emits a header of `null`s rather than no header: the
    two cases produce different digests and cannot be confused.
    """
    gaps = coverage_gaps(items, proposal)
    if gaps:
        raise ProposalShapeError(
            "the proposal carries fields that are in none of the declared lists: "
            f"{gaps}. Decide which list each belongs to."
        )
    rows = []
    for item in sorted(items, key=lambda i: i["identity"]):
        rows.append({key: item.get(key) for key in FIELD_LIST})
    header = {key: (proposal or {}).get(key) for key in TOP_LEVEL_IN_MEANING}
    return json.dumps([header, rows], separators=(",", ":"), ensure_ascii=True)


def fingerprint(items: list[dict], proposal: dict | None = None) -> str:
    """SHA-256 over the canonical serialisation. All 64 hex characters."""
    return hashlib.sha256(canonical(items, proposal).encode("utf-8")).hexdigest()


def bytes_digest(path: pathlib.Path | str) -> str:
    """SHA-256 over a file's raw bytes. Parses nothing, reads no fields."""
    return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()


def short(digest: str) -> str:
    """The first 8 characters, for reading aloud. Never for deciding."""
    return digest[:8]
