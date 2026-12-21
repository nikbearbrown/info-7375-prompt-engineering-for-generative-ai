"""Citation checker (CONTRACT 3.3).

    def verify(claims, evidence) -> list[dict]
        Sets citation_status on each claim by re-reading the locator and
        comparing sha256.  Never sets support_label.  Pure; no network.

**The one thing this module must get right.**  It answers exactly one
question, mechanically: *does the locator a claim cites still resolve to the
same bytes the agent recorded?*  That is a sha256 comparison and nothing more.

It does **not** answer whether the cited evidence actually supports the claim.
CONTRACT 2.2 and 5 reserve ``support_label`` for a human scoring against
``eval/RUBRIC.md``.  Code that quietly wrote a support label would turn a human
judgement into a self-graded one, and every "claim support" number in the
packet would then be the agent marking its own homework.  So ``verify`` never
writes that field -- not even to ``null`` when a human has already filled it
in.  ``tests/test_checker.py`` asserts this directly.

A verified citation therefore means "this byte sequence is really there", not
"this is good evidence".  Those are different claims and the project reports
them as different numbers (CONTRACT 5).
"""

from __future__ import annotations

import json
import os
from typing import Any, Dict, List, Mapping, Optional, Sequence, Set

from agent.fingerprint import canonical_json, sha256_bytes

# The three values CONTRACT 2.2 allows for citation_status.
VERIFIED = "verified"
MISSING = "missing"
MISMATCHED = "mismatched"

# Precedence when one claim cites several things and they disagree.  A claim
# whose citation cannot be found at all is in worse shape than one whose
# citation moved, so `missing` outranks `mismatched`, which outranks
# `verified`.  Whatever the order, it has to be fixed and documented: a claim
# carries a single status and the ranking decides which failure gets reported.
_RANK = {VERIFIED: 0, MISMATCHED: 1, MISSING: 2}

# Key order for a Claim, per CONTRACT 2.2 ("keys in the order given").
_CLAIM_KEYS = ("claim_id", "text", "cites", "citation_status", "support_label")

__all__ = [
    "VERIFIED",
    "MISSING",
    "MISMATCHED",
    "LocatorError",
    "deploy_ids",
    "log_services",
    "span_services",
    "resolve_locator",
    "live_sha256",
    "verify",
]


class LocatorError(Exception):
    """A locator could not be resolved to bytes on disk."""


def _run_path(root, *parts: str) -> str:
    return os.path.join(str(root), *parts)


def _read_log_line(root, locator: Mapping[str, Any]) -> bytes:
    """Resolve {"file": "logs/api.log", "line": N}, N 1-based (CONTRACT 2.6)."""
    rel = locator.get("file")
    line_no = locator.get("line")
    if not isinstance(rel, str) or not isinstance(line_no, int) or isinstance(line_no, bool):
        raise LocatorError("log_line locator needs a string 'file' and an int 'line'")
    if line_no < 1:
        raise LocatorError("line numbers are 1-based (CONTRACT 2.6); got %r" % (line_no,))
    # Locators are always relative to the run folder.  An absolute path or a
    # path that climbs out of the run folder is refused rather than followed:
    # a citation must point inside the evidence the run actually collected.
    if os.path.isabs(rel) or os.path.normpath(rel).split(os.sep)[0] == os.pardir:
        raise LocatorError("locator file must be relative to the run folder: %r" % rel)

    path = _run_path(root, *rel.split("/"))
    try:
        with open(path, "rb") as handle:
            # Read in binary and split on b"\n" so the bytes hashed here are
            # the bytes on disk; text mode would normalise line endings and
            # could make a changed file hash the same.
            data = handle.read()
    except (FileNotFoundError, NotADirectoryError, IsADirectoryError, PermissionError) as exc:
        raise LocatorError("cannot read %s: %s" % (rel, exc)) from None

    lines = data.split(b"\n")
    # A trailing newline at end of file produces a final empty element that is
    # not a line; drop it so line numbering matches what a reader would count.
    if lines and lines[-1] == b"":
        lines.pop()
    if line_no > len(lines):
        raise LocatorError(
            "%s has %d lines; locator asks for line %d" % (rel, len(lines), line_no)
        )
    line = lines[line_no - 1]
    if line.endswith(b"\r"):  # tolerate CRLF files
        line = line[:-1]
    return line


def _read_json(root, *parts: str) -> Any:
    path = _run_path(root, *parts)
    try:
        with open(path, "rb") as handle:
            raw = handle.read()
    except (FileNotFoundError, NotADirectoryError, IsADirectoryError, PermissionError) as exc:
        raise LocatorError("cannot read %s: %s" % (os.path.join(*parts), exc)) from None
    try:
        return json.loads(raw.decode("utf-8"))
    except (ValueError, UnicodeDecodeError) as exc:
        raise LocatorError("%s is not valid JSON: %s" % (os.path.join(*parts), exc)) from None


def _read_trace_span(root, locator: Mapping[str, Any]) -> bytes:
    """Resolve {"trace_id": ..., "span_id": ...} (CONTRACT 2.1, 2.6)."""
    trace_id = locator.get("trace_id")
    span_id = locator.get("span_id")
    if not isinstance(trace_id, str) or not isinstance(span_id, str):
        raise LocatorError("trace_span locator needs string 'trace_id' and 'span_id'")
    if "/" in trace_id or os.sep in trace_id or trace_id in (".", ".."):
        raise LocatorError("trace_id is a file name component, not a path: %r" % trace_id)

    doc = _read_json(root, "traces", trace_id + ".json")
    for span in doc.get("spans", []) if isinstance(doc, Mapping) else []:
        if isinstance(span, Mapping) and span.get("span_id") == span_id:
            # A span is a JSON object, not a line of text, so "the bytes" it
            # resolves to are its canonical serialisation.  The collector must
            # record content the same way for the hashes to line up; that is
            # why canonical_json lives in one place and is shared.
            return canonical_json(span).encode("utf-8")
    raise LocatorError("trace %s has no span %s" % (trace_id, span_id))


def _read_deploy_event(root, locator: Mapping[str, Any]) -> bytes:
    """Resolve {"deploy_id": ...} (CONTRACT 2.1, 2.6)."""
    deploy_id = locator.get("deploy_id")
    if not isinstance(deploy_id, str):
        raise LocatorError("deploy_event locator needs a string 'deploy_id'")
    doc = _read_json(root, "deploys", "deploys.json")
    for entry in doc if isinstance(doc, list) else []:
        if isinstance(entry, Mapping) and entry.get("deploy_id") == deploy_id:
            return canonical_json(entry).encode("utf-8")
    raise LocatorError("deploys.json has no deploy %s" % deploy_id)


_READERS = {
    "log_line": _read_log_line,
    "trace_span": _read_trace_span,
    "deploy_event": _read_deploy_event,
}


def deploy_ids(root) -> Optional[List[str]]:
    """Every deploy_id in ``deploys/deploys.json``, in file order.

    Feeds the gate's ``world_version`` (CONTRACT 2.3 as amended by C-001).  It
    lives here because this is the module that knows how to read the service's
    on-disk shapes (CONTRACT 2.6), and reading them in one place is what keeps
    the checker and the gate from drifting apart.

    Returns ``None`` -- not ``[]`` -- when the file is absent or unreadable, so
    the caller can tell "no deploys have happened" apart from "the deploy log
    is gone".  Those are different worlds and must hash differently.

    Order is preserved: ``deploys.json`` is an append-ordered history.
    """
    try:
        doc = _read_json(root, "deploys", "deploys.json")
    except LocatorError:
        return None
    if not isinstance(doc, list):
        return None
    out: List[str] = []
    for entry in doc:
        if isinstance(entry, Mapping) and isinstance(entry.get("deploy_id"), str):
            out.append(entry["deploy_id"])
    return out


def log_services(root) -> Set[str]:
    """Every distinct ``service`` value across ``logs/*.log`` (CONTRACT 2.6).

    One of the three inventories the gate's action-groundedness check searches
    (C-004).  Only the ``service`` *field* is read, never the file name: 2.6
    lets ``logs/<service>.log`` and the field agree, and the field is the one
    the service actually wrote.

    A line that will not parse is skipped rather than fatal.  This is an
    inventory of what the world contains, not a verification of anything, so a
    corrupt tail on a log file should not be able to make a valid target
    disappear -- and a line that cannot be parsed names no service anyway.
    """
    found: Set[str] = set()
    folder = _run_path(root, "logs")
    if not os.path.isdir(folder):
        return found
    for name in sorted(os.listdir(folder)):
        if not name.endswith(".log"):
            continue
        try:
            with open(os.path.join(folder, name), "rb") as handle:
                raw = handle.read()
        except OSError:
            continue
        for line in raw.split(b"\n"):
            if not line.strip():
                continue
            try:
                entry = json.loads(line.decode("utf-8"))
            except (ValueError, UnicodeDecodeError):
                continue
            if isinstance(entry, Mapping) and isinstance(entry.get("service"), str):
                found.add(entry["service"])
    return found


def span_services(root) -> Set[str]:
    """Every distinct ``attrs.service`` across ``traces/*.json`` (CONTRACT 2.6).

    The second service inventory C-004 names.  A service can appear in a trace
    without having written a log line the run collected, so both are searched.
    """
    found: Set[str] = set()
    folder = _run_path(root, "traces")
    if not os.path.isdir(folder):
        return found
    for name in sorted(os.listdir(folder)):
        if not name.endswith(".json"):
            continue
        try:
            doc = _read_json(root, "traces", name)
        except LocatorError:
            continue
        if not isinstance(doc, Mapping):
            continue
        for span in doc.get("spans") or []:
            if not isinstance(span, Mapping):
                continue
            attrs = span.get("attrs")
            if isinstance(attrs, Mapping) and isinstance(attrs.get("service"), str):
                found.add(attrs["service"])
    return found


def resolve_locator(record: Mapping[str, Any], root) -> bytes:
    """Re-read the bytes an EvidenceRecord's locator points at, now.

    ``root`` is the run folder (CONTRACT 2.6: it holds ``logs/``, ``traces/``
    and ``deploys/``).  Raises :class:`LocatorError` if the locator does not
    resolve.  This is the only place that goes to disk on the checker's behalf,
    and the gate reuses it so that "what the checker verifies" and "what the
    fingerprint covers" can never drift apart.
    """
    kind = record.get("kind")
    reader = _READERS.get(kind)
    if reader is None:
        raise LocatorError(
            "unknown evidence kind %r (CONTRACT 2.1 allows %s)"
            % (kind, ", ".join(sorted(_READERS)))
        )
    locator = record.get("locator")
    if not isinstance(locator, Mapping):
        raise LocatorError("evidence record has no locator object")
    return reader(root, locator)


def live_sha256(record: Mapping[str, Any], root) -> Optional[str]:
    """sha256 of the bytes the record's locator resolves to *right now*.

    Returns ``None`` when the locator does not resolve.  The gate uses this to
    build the evidence_version from live state rather than from the sha256s
    frozen into the stored records -- otherwise a changed log line would leave
    the fingerprint untouched and CONTRACT 2.4's invalidation rule would be
    decorative.
    """
    try:
        return sha256_bytes(resolve_locator(record, root))
    except LocatorError:
        return None


def _status_for(record: Optional[Mapping[str, Any]], root) -> str:
    if record is None:
        # The claim cites an evidence_id that is not in the evidence set at
        # all: there is no locator to re-read.
        return MISSING
    recorded = record.get("sha256")
    current = live_sha256(record, root)
    if current is None:
        return MISSING
    if not isinstance(recorded, str) or current != recorded:
        # The locator resolves, but not to the bytes that were recorded.  This
        # is the signal CONTRACT 6 is built around.
        return MISMATCHED
    return VERIFIED


def verify(
    claims: Sequence[Mapping[str, Any]],
    evidence: Sequence[Mapping[str, Any]],
    *,
    root: Any = ".",
) -> List[Dict[str, Any]]:
    """Set ``citation_status`` on each claim; never touch ``support_label``.

    CONTRACT 3.3 fixes the two positional arguments.  ``root`` is keyword-only
    with a default because the locators in CONTRACT 2.1/2.6 are relative to a
    run folder and the signature in the contract carries no place to say which
    one; callers that are already inside a run folder can leave it alone.

    Pure in the sense that matters here: it reads files but mutates nothing.
    The input claims are not modified -- new dicts come back -- so a caller can
    compare before and after, and so a checker bug cannot corrupt the agent's
    own state.  No network, no clock, no model call.
    """
    index = {}
    for record in evidence:
        if isinstance(record, Mapping) and isinstance(record.get("evidence_id"), str):
            index[record["evidence_id"]] = record

    results: List[Dict[str, Any]] = []
    for claim in claims:
        cites = claim.get("cites")
        if not isinstance(cites, (list, tuple)):
            cites = []

        if not cites:
            # A claim that cites nothing has nothing that resolves.  CONTRACT
            # 2.1 makes the locator "the only way a claim may point at
            # evidence", so an uncited claim is reported as `missing` rather
            # than vacuously verified.
            status = MISSING
        else:
            status = VERIFIED
            for evidence_id in cites:
                candidate = _status_for(index.get(evidence_id), root)
                if _RANK[candidate] > _RANK[status]:
                    status = candidate

        updated = dict(claim)
        updated["citation_status"] = status
        # support_label is the human's column (CONTRACT 2.2, 5).  If the claim
        # already carries one -- a human may have scored it before the checker
        # re-ran -- it is copied through untouched by the dict() above.  The
        # key is only created, as null, when it is absent, so the record still
        # matches the shape in CONTRACT 2.2.  No branch of this function ever
        # assigns a label.
        if "support_label" not in updated:
            updated["support_label"] = None

        # Re-emit in the contract's key order; any extra keys a caller carries
        # are preserved after them rather than dropped.
        ordered = {key: updated[key] for key in _CLAIM_KEYS if key in updated}
        for key, value in updated.items():
            if key not in ordered:
                ordered[key] = value
        results.append(ordered)

    return results
