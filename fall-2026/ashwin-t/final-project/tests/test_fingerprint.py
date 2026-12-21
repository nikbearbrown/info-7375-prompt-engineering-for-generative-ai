"""Tests for agent/fingerprint.py (CONTRACT 2.3).

The fingerprint is the only thing that ties a human approval to one exact
proposal, so these tests care about two properties:

* **stability** -- the same inputs give the same digest, today and on another
  machine, whatever order the evidence arrived in; and
* **sensitivity** -- any change to the diagnosis, the action or a cited
  sha256 gives a different digest.

Nothing here touches the clock, the network or a model (CONTRACT 0.5).
"""

import hashlib
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agent import fingerprint as fp  # noqa: E402


ACTION = {"name": "restart_worker", "target": "worker-1", "params": {}}
DIAGNOSIS = "the cache returned a value written before the price update"


class EvidenceVersionTests(unittest.TestCase):
    def test_order_of_evidence_does_not_matter(self):
        a = [("ev-0007", "aa" * 32), ("ev-0011", "bb" * 32)]
        self.assertEqual(fp.evidence_version(a), fp.evidence_version(list(reversed(a))))

    def test_accepts_whole_evidence_records(self):
        records = [
            {"evidence_id": "ev-0007", "sha256": "aa" * 32, "kind": "log_line"},
            {"evidence_id": "ev-0011", "sha256": "bb" * 32, "kind": "log_line"},
        ]
        pairs = [("ev-0007", "aa" * 32), ("ev-0011", "bb" * 32)]
        self.assertEqual(fp.evidence_version(records), fp.evidence_version(pairs))

    def test_changing_one_sha_changes_the_version(self):
        before = fp.evidence_version([("ev-0007", "aa" * 32)])
        after = fp.evidence_version([("ev-0007", "ab" + "a" * 62)])
        self.assertNotEqual(before, after)

    def test_adding_evidence_changes_the_version(self):
        before = fp.evidence_version([("ev-0007", "aa" * 32)])
        after = fp.evidence_version([("ev-0007", "aa" * 32), ("ev-0008", "bb" * 32)])
        self.assertNotEqual(before, after)

    def test_repeated_id_with_the_same_sha_is_tolerated(self):
        once = fp.evidence_version([("ev-0007", "aa" * 32)])
        twice = fp.evidence_version([("ev-0007", "aa" * 32), ("ev-0007", "aa" * 32)])
        self.assertEqual(once, twice)

    def test_repeated_id_with_different_sha_is_refused(self):
        # An evidence set that says two things about one id is inconsistent;
        # quietly choosing one would hide exactly the kind of change the
        # fingerprint exists to catch.
        with self.assertRaises(ValueError):
            fp.evidence_version([("ev-0007", "aa" * 32), ("ev-0007", "bb" * 32)])

    def test_id_and_sha_are_not_run_together(self):
        # Without length framing, an id ending in "b" followed by sha "cc..."
        # would hash the same as id "..." followed by sha "bcc...".
        self.assertNotEqual(
            fp.evidence_version([("ev-ab", "c" * 64)]),
            fp.evidence_version([("ev-a", "b" + "c" * 63)]),
        )


class WorldVersionTests(unittest.TestCase):
    """CONTRACT 2.3 as amended by C-001.

    ``world_version`` exists because ``evidence_version`` structurally could
    not see a deploy that nobody cited.  It hashes *every* deploy_id, so a new
    one moves it; and it hashes them in file order, because a reordered deploy
    history is a different history.
    """

    def test_a_new_deploy_changes_it(self):
        before = fp.world_version(["dp-0042"])
        after = fp.world_version(["dp-0042", "dp-0043"])
        self.assertNotEqual(before, after)

    def test_a_removed_deploy_changes_it(self):
        self.assertNotEqual(
            fp.world_version(["dp-0042", "dp-0043"]), fp.world_version(["dp-0042"])
        )

    def test_order_matters(self):
        # Unlike evidence_version, which sorts.
        self.assertNotEqual(
            fp.world_version(["dp-0042", "dp-0043"]),
            fp.world_version(["dp-0043", "dp-0042"]),
        )

    def test_the_same_list_is_stable(self):
        self.assertEqual(fp.world_version(["dp-0042"]), fp.world_version(["dp-0042"]))

    def test_no_deploys_differs_from_an_unreadable_deploy_log(self):
        # "nothing has ever been deployed" and "the deploy log is gone" are
        # different worlds, so they must not hash alike.
        self.assertNotEqual(fp.world_version([]), fp.world_version(None))

    def test_ids_are_not_run_together(self):
        self.assertNotEqual(
            fp.world_version(["dp-00", "42"]), fp.world_version(["dp-0", "042"])
        )

    def test_a_non_string_deploy_id_is_refused(self):
        with self.assertRaises(ValueError):
            fp.world_version(["dp-0042", 43])


class FingerprintTests(unittest.TestCase):
    def setUp(self):
        self.version = fp.evidence_version([("ev-0007", "aa" * 32)])
        self.world = fp.world_version(["dp-0042"])
        self.base = fp.fingerprint(DIAGNOSIS, ACTION, self.version, self.world)

    def test_is_stable(self):
        self.assertEqual(self.base, fp.fingerprint(DIAGNOSIS, ACTION, self.version, self.world))

    def test_is_lowercase_hex_sha256(self):
        self.assertEqual(len(self.base), 64)
        self.assertEqual(self.base, self.base.lower())
        int(self.base, 16)  # raises if it is not hex

    def test_diagnosis_change_changes_it(self):
        self.assertNotEqual(self.base, fp.fingerprint(DIAGNOSIS + ".", ACTION, self.version, self.world))

    def test_action_change_changes_it(self):
        other = dict(ACTION, target="worker-2")
        self.assertNotEqual(self.base, fp.fingerprint(DIAGNOSIS, other, self.version, self.world))

    def test_action_params_change_changes_it(self):
        other = dict(ACTION, params={"force": True})
        self.assertNotEqual(self.base, fp.fingerprint(DIAGNOSIS, other, self.version, self.world))

    def test_evidence_version_change_changes_it(self):
        other = fp.evidence_version([("ev-0007", "bb" * 32)])
        self.assertNotEqual(self.base, fp.fingerprint(DIAGNOSIS, ACTION, other, self.world))

    def test_world_version_change_changes_it(self):
        # C-001: this is the path that was missing before the amendment.
        other = fp.world_version(["dp-0042", "dp-0043"])
        self.assertNotEqual(self.base, fp.fingerprint(DIAGNOSIS, ACTION, self.version, other))

    def test_world_version_is_required(self):
        # A caller that forgets it gets a loud TypeError, never a quietly
        # weaker fingerprint.
        with self.assertRaises(TypeError):
            fp.fingerprint(DIAGNOSIS, ACTION, self.version)

    def test_the_two_versions_are_not_interchangeable(self):
        # Swapping them must change the digest; if it did not, a deploy
        # change could masquerade as an evidence change and vice versa.
        self.assertNotEqual(
            fp.fingerprint(DIAGNOSIS, ACTION, self.version, self.world),
            fp.fingerprint(DIAGNOSIS, ACTION, self.world, self.version),
        )

    def test_action_key_order_does_not_matter(self):
        reordered = {"params": {}, "target": "worker-1", "name": "restart_worker"}
        self.assertEqual(self.base, fp.fingerprint(DIAGNOSIS, reordered, self.version, self.world))

    def test_field_boundaries_cannot_be_shifted(self):
        # Naive concatenation would make these two identical.  Length framing
        # is what stops a crafted diagnosis from impersonating another
        # proposal's action.
        left = fp.fingerprint("abc", {"name": "x"}, self.version, self.world)
        right = fp.fingerprint("ab", {"name": "cx"}, self.version, self.world)
        self.assertNotEqual(left, right)

    def test_proposal_fingerprint_reads_the_proposal_fields(self):
        proposal = {
            "diagnosis": DIAGNOSIS,
            "action": ACTION,
            "evidence_version": self.version,
            "world_version": self.world,
        }
        self.assertEqual(fp.proposal_fingerprint(proposal), self.base)


class EncodingTests(unittest.TestCase):
    """Pin the documented byte encoding by recomputing it independently."""

    @staticmethod
    def _framed(label, *parts):
        hasher = hashlib.sha256()
        for part in (label,) + parts:
            hasher.update(str(len(part)).encode("ascii"))
            hasher.update(b"\n")
            hasher.update(part)
        return hasher.hexdigest()

    def test_evidence_version_encoding(self):
        expected = self._framed(
            b"tracecase/evidence_version/v1",
            b"ev-0001",
            b"aa" * 32,
            b"ev-0002",
            b"bb" * 32,
        )
        self.assertEqual(
            fp.evidence_version([("ev-0002", "bb" * 32), ("ev-0001", "aa" * 32)]),
            expected,
        )

    def test_world_version_encoding(self):
        # Ordered, not sorted: the deploy log is an append-ordered history.
        expected = self._framed(
            b"tracecase/world_version/v1", b"dp-0042", b"dp-0041"
        )
        self.assertEqual(fp.world_version(["dp-0042", "dp-0041"]), expected)

    def test_world_version_encoding_when_the_deploy_log_is_unreadable(self):
        expected = self._framed(b"tracecase/world_version/v1", b"UNREADABLE")
        self.assertEqual(fp.world_version(None), expected)

    def test_fingerprint_encoding(self):
        version = "0" * 64
        world = "1" * 64
        expected = self._framed(
            # v2: C-001 added world_version, so the label moved with it.
            b"tracecase/fingerprint/v2",
            DIAGNOSIS.encode("utf-8"),
            b'{"name":"restart_worker","params":{},"target":"worker-1"}',
            version.encode("ascii"),
            world.encode("ascii"),
        )
        self.assertEqual(fp.fingerprint(DIAGNOSIS, ACTION, version, world), expected)

    def test_sha256_text_matches_utf8_bytes(self):
        text = "price mismatch: 1199 ≠ 1299"
        self.assertEqual(fp.sha256_text(text), hashlib.sha256(text.encode("utf-8")).hexdigest())

    def test_canonical_json_is_sorted_and_compact(self):
        self.assertEqual(fp.canonical_json({"b": 1, "a": [1, 2]}), '{"a":[1,2],"b":1}')


if __name__ == "__main__":
    unittest.main()
