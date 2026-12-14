"""Every canonical-JSON implementation in the project must agree, byte for byte.

This test exists because of a specific near-miss, recorded in docs/CONTRACT-CHANGES.md.
``canonical_json`` was implemented twice, in agent/tools and agent/fingerprint, by two
workstreams that never spoke. They happened to choose the same spelling. Nothing
checked that.

If one copy had later dropped ``sort_keys`` or changed ``separators``, the symptom
would have been every trace and deploy citation coming back "mismatched" -- which is
indistinguishable, from the outside, from the agent inventing references. The project's
central claim is that it can tell a real citation from a fabricated one. A formatting
drift would have faked the fabrication.

So: a battery of values chosen to break sloppy serialisers, asserted identical across
every implementation. If a fourth copy appears, add it to IMPLEMENTATIONS.
"""

import unittest

from agent import canon
from agent.fingerprint import canonical_json as fingerprint_canonical_json
from agent.tools import canonical_json as tools_canonical_json

IMPLEMENTATIONS = {
    "agent.canon": canon.canonical_json,
    "agent.tools": tools_canonical_json,
    "agent.fingerprint": fingerprint_canonical_json,
}

# Each case is chosen to catch one specific way a serialiser can drift.
CASES = [
    ("key order must not survive", {"b": 1, "a": 2}),
    ("reversed key order hashes the same", {"a": 2, "b": 1}),
    ("nested objects sort at every depth", {"z": {"y": 1, "x": {"w": 0, "v": 9}}}),
    ("no space after comma or colon", {"a": 1, "b": 2, "c": 3}),
    ("empty object", {}),
    ("empty list", []),
    ("empty string value", {"k": ""}),
    ("null is not dropped", {"k": None}),
    ("booleans stay lowercase json", {"t": True, "f": False}),
    ("non-ascii stays unescaped", {"msg": "café — naïve ☕"}),
    ("a quote inside a value", {"msg": 'he said "timeout"'}),
    ("a backslash inside a value", {"path": "C:\\temp\\x"}),
    ("a newline inside a value", {"msg": "line one\nline two"}),
    ("a tab inside a value", {"msg": "a\tb"}),
    ("integers are not floated", {"n": 1}),
    ("large integers keep precision", {"n": 9007199254740993}),
    ("negative zero", {"n": -0.0}),
    ("list order IS meaningful and preserved", {"spans": [3, 1, 2]}),
    ("a realistic trace span", {
        "span_id": "a1b2c3", "parent_id": None, "name": "GET /price",
        "start": "2026-12-14T18:30:00Z", "duration_ms": 412,
        "attrs": {"http.status": 500, "cache": "hit", "db.rows": 0},
    }),
    ("a realistic deploy event", {
        "deploy_id": "d-0042", "ts": "2026-12-14T17:05:00Z",
        "service": "api", "change": "bump cache ttl", "version": "1.4.2",
    }),
]


class CanonicalJsonImplementationsAgree(unittest.TestCase):
    def test_every_implementation_produces_identical_text(self):
        for label, value in CASES:
            spellings = {
                name: fn(value) for name, fn in IMPLEMENTATIONS.items()
            }
            distinct = set(spellings.values())
            self.assertEqual(
                len(distinct), 1,
                "canonical JSON diverged on %r -- %s" % (label, spellings),
            )

    def test_every_implementation_produces_identical_hashes(self):
        for label, value in CASES:
            digests = {
                name: canon.hashlib.sha256(fn(value).encode("utf-8")).hexdigest()
                for name, fn in IMPLEMENTATIONS.items()
            }
            self.assertEqual(
                len(set(digests.values())), 1,
                "hash diverged on %r -- %s" % (label, digests),
            )


class CanonicalJsonIsActuallyCanonical(unittest.TestCase):
    """The properties the hashing depends on, asserted directly rather than assumed."""

    def test_key_order_in_the_source_does_not_change_the_output(self):
        self.assertEqual(
            canon.canonical_json({"b": 1, "a": 2}),
            canon.canonical_json({"a": 2, "b": 1}),
        )

    def test_no_insignificant_whitespace(self):
        text = canon.canonical_json({"a": 1, "b": [1, 2]})
        self.assertNotIn(", ", text)
        self.assertNotIn(": ", text)

    def test_non_ascii_is_not_escaped(self):
        self.assertIn("café", canon.canonical_json({"k": "café"}))

    def test_list_order_is_preserved(self):
        self.assertNotEqual(
            canon.canonical_json([1, 2, 3]),
            canon.canonical_json([3, 2, 1]),
        )

    def test_sha256_of_matches_hashing_the_canonical_bytes_by_hand(self):
        value = {"deploy_id": "d-1", "ts": "2026-12-14T00:00:00Z"}
        by_hand = canon.hashlib.sha256(
            canon.canonical_json(value).encode("utf-8")
        ).hexdigest()
        self.assertEqual(canon.sha256_of(value), by_hand)


if __name__ == "__main__":
    unittest.main()
