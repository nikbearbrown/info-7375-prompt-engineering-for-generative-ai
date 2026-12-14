"""The one canonical JSON spelling used anywhere a hash is taken.

WHY THIS MODULE EXISTS
----------------------
Two modules independently needed to turn a JSON object into bytes before hashing
it: ``agent/tools`` when it builds an EvidenceRecord for a trace span or a deploy
event, and ``agent/fingerprint`` when the checker re-resolves that locator and the
gate hashes a proposal's action.  Both arrived at the same spelling on their own.

That agreement was load-bearing and unenforced.  If either copy had changed its
``separators`` or stopped sorting keys, every trace and deploy citation in the
system would have failed verification -- and it would have failed *quietly*, as a
wave of ``citation_status: "mismatched"`` that looks exactly like the agent
fabricating references.  The thing the whole project exists to detect would have
been simulated by a formatting change.

So the spelling is written down once, here, and ``tests/test_canon.py`` asserts
that every other implementation still agrees with it byte for byte.

THE SPELLING, AND WHY EACH PART OF IT
-------------------------------------
``sort_keys=True``        key order in the source file is not part of an object's
                          meaning, and dict order would otherwise leak into a hash.
``separators=(",", ":")`` no insignificant whitespace, so a pretty-printed file and
                          a compact one hash alike.
``ensure_ascii=False``    non-ASCII characters stay themselves; the UTF-8 encode
                          below is the only thing that turns them into bytes.

This is NOT used for log lines.  A log line is a byte range on disk and is copied
verbatim, exactly as CONTRACT 2.1 says.  Canonicalisation applies only to objects
that live *inside* a JSON file and therefore have no byte range of their own.
"""

import hashlib
import json

__all__ = ["canonical_json", "canonical_bytes", "sha256_of"]


def canonical_json(obj):
    """The deterministic JSON text for ``obj``. See the module docstring."""
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def canonical_bytes(obj):
    """``canonical_json`` encoded the one way we ever encode it."""
    return canonical_json(obj).encode("utf-8")


def sha256_of(obj):
    """The hex digest a cited span or deploy event is recorded and re-checked by."""
    return hashlib.sha256(canonical_bytes(obj)).hexdigest()
