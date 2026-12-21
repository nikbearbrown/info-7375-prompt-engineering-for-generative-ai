"""Fingerprint, evidence_version and world_version (CONTRACT 2.3, as amended).

CONTRACT 2.3, after change C-001 in ``docs/CONTRACT-CHANGES.md``, defines three
derived values on a Proposal:

    "evidence_version": "sha256 over the sorted evidence_ids and their sha256s"
    "world_version":    "sha256 over the ordered list of every deploy_id in
                         deploys/deploys.json"
    "fingerprint":      "sha256 over diagnosis + action + evidence_version
                         + world_version"

**Why two versions and not one digest over everything.**  C-001 rejected
folding a whole-file digest of every backing source into the fingerprint: a
live service appends log lines continuously, so an approval would expire the
instant it was granted, and a gate that always refuses teaches people to route
around it.  Deploys are rare, discrete and causally decisive, so they get their
own version; ordinary log noise does not.  The split is what keeps the gate
both honest and usable.

The contract fixes *what* is hashed but not the exact byte encoding, so this
module pins one and never changes it.  Two rules drive the encoding:

1.  **Domain separation.**  Each hash starts with a constant label, so a value
    produced here can never be confused with a hash computed for some other
    purpose (an evidence sha256, for example).

2.  **Unambiguous framing.**  Every field is written as its byte length, a
    newline, then the raw bytes.  Naive concatenation would let two different
    proposals collide: a diagnosis ending in "x" with action "y..." hashes the
    same as a diagnosis ending in "xy" with action "...".  Length framing makes
    that impossible, which matters because the fingerprint is the only thing
    standing between an approved proposal and a changed one (CONTRACT 2.4).

Nothing here touches the filesystem, the clock or the network: given the same
inputs it returns the same hex digest on any machine and any Python >= 3.9.
"""

from __future__ import annotations

import hashlib
import json
from typing import Any, Iterable, List, Mapping, Optional, Sequence, Tuple, Union

# Version-tagged domain labels.  If the encoding below ever has to change, the
# label changes with it, so old and new fingerprints are visibly different
# rather than silently incomparable.
_EVIDENCE_VERSION_LABEL = b"tracecase/evidence_version/v1"
_WORLD_VERSION_LABEL = b"tracecase/world_version/v1"
# v2: C-001 added world_version to the fingerprint.  The label carries the
# version so a v1 fingerprint can never be mistaken for a v2 one -- an
# approval taken under the old rule must not satisfy the new one.
_FINGERPRINT_LABEL = b"tracecase/fingerprint/v2"

# Written into evidence_version in place of a sha256 when a cited locator no
# longer resolves at all (file gone, line past end of file, span or deploy id
# absent).  A disappearing citation must move the fingerprint just as loudly as
# a changed one does -- CONTRACT 2.4 refuses release "for any reason".  The
# sentinel is not valid hex, so it can never collide with a real digest.
MISSING_SHA = "MISSING"

#: Hashed in place of the deploy list when ``deploys/deploys.json`` cannot be
#: read at all.  A deploy log that has gone missing is a change in the world,
#: not a reason to carry on as if nothing had happened.
UNREADABLE_DEPLOYS = "UNREADABLE"

__all__ = [
    "MISSING_SHA",
    "UNREADABLE_DEPLOYS",
    "canonical_json",
    "sha256_bytes",
    "sha256_text",
    "evidence_version",
    "world_version",
    "fingerprint",
    "proposal_fingerprint",
]


def sha256_bytes(data: bytes) -> str:
    """sha256 of raw bytes, lowercase hex."""
    return hashlib.sha256(data).hexdigest()


def sha256_text(text: str) -> str:
    """sha256 of text, hashed as UTF-8.

    CONTRACT 2.1 stores an EvidenceRecord's ``content`` as "the exact bytes
    read, verbatim" in a JSON string field, so UTF-8 is the round trip between
    the stored string and the bytes that were on disk.
    """
    return sha256_bytes(text.encode("utf-8"))


def canonical_json(obj: Any) -> str:
    """One deterministic JSON spelling of a value.

    Used for the Proposal's ``action`` (CONTRACT 2.3) and, in the checker, for
    re-serialising a trace span or deploy event before hashing it.  Keys are
    sorted and all insignificant whitespace is dropped so that two structurally
    equal objects always produce the same bytes.  ``ensure_ascii=False`` keeps
    non-ASCII characters as themselves; the UTF-8 encoding step below is what
    turns them into bytes.
    """
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def _framed(hasher: "hashlib._Hash", *parts: bytes) -> None:
    """Feed length-prefixed parts into a hasher (see rule 2 in the docstring)."""
    for part in parts:
        hasher.update(str(len(part)).encode("ascii"))
        hasher.update(b"\n")
        hasher.update(part)


EvidencePair = Tuple[str, str]
EvidenceItem = Union[Mapping[str, Any], Sequence[str]]


def _pairs(evidence: Iterable[EvidenceItem]) -> List[EvidencePair]:
    """Normalise the input of :func:`evidence_version` to (id, sha256) pairs.

    Accepts either whole EvidenceRecords (CONTRACT 2.1) or bare
    ``(evidence_id, sha256)`` pairs.  The gate passes pairs because at release
    time the sha256 it cares about is the one recomputed from the live file,
    not the one frozen into the stored record; the convenience of passing
    records is kept for callers that only want the recorded view.
    """
    out: List[EvidencePair] = []
    for item in evidence:
        if isinstance(item, Mapping):
            try:
                eid = item["evidence_id"]
                digest = item["sha256"]
            except KeyError as exc:  # pragma: no cover - defensive
                raise ValueError(
                    "evidence record is missing %s (CONTRACT 2.1)" % exc
                ) from None
        else:
            eid, digest = item
        if not isinstance(eid, str) or not isinstance(digest, str):
            raise ValueError("evidence_id and sha256 must both be strings")
        out.append((eid, digest))
    return out


def evidence_version(evidence: Iterable[EvidenceItem]) -> str:
    """CONTRACT 2.3: "sha256 over the sorted evidence_ids and their sha256s".

    Sorting is on the evidence_id, so the digest does not depend on the order
    in which the agent happened to collect things.

    A duplicated evidence_id is tolerated only when both copies carry the same
    sha256; the same id with two different digests means the evidence set is
    internally inconsistent, and silently picking one would be exactly the kind
    of quiet choice this project is trying not to make.
    """
    seen = {}
    for eid, digest in _pairs(evidence):
        if eid in seen and seen[eid] != digest:
            raise ValueError(
                "evidence_id %r appears twice with different sha256 values "
                "(%s vs %s)" % (eid, seen[eid], digest)
            )
        seen[eid] = digest

    hasher = hashlib.sha256()
    _framed(hasher, _EVIDENCE_VERSION_LABEL)
    for eid in sorted(seen):
        _framed(hasher, eid.encode("utf-8"), seen[eid].encode("utf-8"))
    return hasher.hexdigest()


def world_version(deploy_ids: Optional[Iterable[str]]) -> str:
    """CONTRACT 2.3 (C-001): "sha256 over the ordered list of every deploy_id".

    Every deploy, not only the cited ones: a deploy that lands after a proposal
    is built was never cited and has no evidence id, which is exactly why
    ``evidence_version`` could not see it (C-001).

    **Ordered, deliberately not sorted.**  ``deploys.json`` is an append-ordered
    history, so the order is itself information: the same deploys in a different
    sequence describe a different world and must produce a different digest.
    That is the opposite of ``evidence_version``, which sorts because the order
    the agent happened to collect evidence in means nothing.

    ``None`` means the deploy log could not be read, which is hashed as its own
    distinct marker rather than as "no deploys".
    """
    hasher = hashlib.sha256()
    _framed(hasher, _WORLD_VERSION_LABEL)
    if deploy_ids is None:
        _framed(hasher, UNREADABLE_DEPLOYS.encode("ascii"))
    else:
        for deploy_id in deploy_ids:
            if not isinstance(deploy_id, str):
                raise ValueError("deploy_id must be a string, got %r" % (deploy_id,))
            _framed(hasher, deploy_id.encode("utf-8"))
    return hasher.hexdigest()


def fingerprint(
    diagnosis: str, action: Any, evidence_version_hex: str, world_version_hex: str
) -> str:
    """CONTRACT 2.3 (C-001): sha256 over diagnosis + action + evidence_version
    + world_version.

    ``action`` is the dict from CONTRACT 2.3 (``name``/``target``/``params``);
    it is canonicalised so that a re-ordered but otherwise identical action does
    not read as a different one, while any change to a name, target or
    parameter does.

    ``world_version_hex`` is required, not optional: a caller that forgets it
    gets a TypeError rather than a quietly weaker fingerprint.

    **What this still cannot see.**  The fingerprint covers the cited evidence
    and the deploy list, and nothing else: a configuration change made outside
    the deploy log -- a feature flag flipped, an environment variable edited in
    place -- moves neither version and would pass unnoticed.  C-001 narrowed
    this gap rather than closing it, and it is recorded in the Gap Account
    (``packet/audit-note.md``) rather than papered over here.
    """
    if not isinstance(diagnosis, str):
        raise ValueError("diagnosis must be a string")
    if not isinstance(evidence_version_hex, str):
        raise ValueError("evidence_version must be a string")
    if not isinstance(world_version_hex, str):
        raise ValueError("world_version must be a string")

    hasher = hashlib.sha256()
    _framed(
        hasher,
        _FINGERPRINT_LABEL,
        diagnosis.encode("utf-8"),
        canonical_json(action).encode("utf-8"),
        evidence_version_hex.encode("utf-8"),
        world_version_hex.encode("utf-8"),
    )
    return hasher.hexdigest()


def proposal_fingerprint(proposal: Mapping[str, Any]) -> str:
    """Recompute a stored Proposal's fingerprint from its own fields.

    Useful for checking that a ``proposal.json`` on disk has not been edited
    around its fingerprint.  It does *not* re-read the deploy log or re-resolve
    any locator, so it is not a substitute for the recomputation the gate does
    at release time.
    """
    return fingerprint(
        proposal["diagnosis"],
        proposal["action"],
        proposal["evidence_version"],
        proposal["world_version"],
    )
