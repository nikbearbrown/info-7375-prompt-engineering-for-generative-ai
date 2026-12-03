# Written by Claude Code (Opus 5.5) on 2026-12-03 from APPROVAL.md (commit 9bbce585), before any gate code.
"""Posting IDs and the fingerprint: APPROVAL.md sections 1.1, 3.1 and 3.2."""

import copy
import hashlib
import json
import unittest

from _support import block_network, load_run_record, record_posting, unblock_network
from agent import gate

setUpModule = block_network
tearDownModule = unblock_network


class PostingIdTests(unittest.TestCase):
    # C3b instruction: the run record stores IDs as str in postings and as int in k1.
    def test_numeric_and_string_id_for_the_same_posting_are_equal(self):
        self.assertTrue(gate.same_posting(8128744, "8128744"))
        self.assertEqual(gate.posting_key("stripe", 8128744), gate.posting_key("stripe", "8128744"))

    def test_different_ids_are_not_equal(self):
        self.assertFalse(gate.same_posting(8128744, "8128745"))

    def test_same_id_on_another_board_is_a_different_posting(self):
        self.assertNotEqual(gate.posting_key("stripe", 6606581), gate.posting_key("databricks", 6606581))


class ProposalContentTests(unittest.TestCase):
    def setUp(self):
        self.record = load_run_record()
        self.key = gate.posting_key("stripe", "8128744")
        self.proposal = gate.build_proposal(self.record, [self.key])

    def test_proposal_names_the_run_and_the_stripe_source(self):
        # 1.1: names the run it came from (run ID and raw source file hashes); 3.1: source timestamps.
        self.assertEqual(self.proposal["run_id"], "c7-live-2026-11-28")
        stripe = [s for s in self.proposal["sources"] if s["board"] == "stripe"]
        self.assertEqual(len(stripe), 1)
        self.assertEqual(stripe[0]["sha256"], "17af113cbbabe94d0dd28c385db09f4dfd92188fba90bf5a7ddd258ea3d97b11")
        self.assertEqual(stripe[0]["requested_at"], "2026-11-28T22:54:26.535708+00:00")

    def test_proposal_posting_carries_the_recorded_fields(self):
        # 1.1 and 3.1: posting ID, title, employer, location, score, R1-R7, K2 and K3.
        recorded = record_posting(self.record, "stripe", "8128744")
        (p,) = self.proposal["postings"]
        self.assertTrue(gate.same_posting(p["posting_id"], 8128744))
        for field in ("title", "location", "score", "rules", "k2", "k3"):
            self.assertEqual(p[field], recorded[field], field)
        self.assertIn("employer", p)
        self.assertEqual(p["score"], 5)  # case 12: scored 5


class FingerprintTests(unittest.TestCase):
    def setUp(self):
        self.record = load_run_record()
        self.p12 = gate.posting_key("stripe", "8128744")
        self.p9 = gate.posting_key("databricks", "8843577002")
        self.proposal = gate.build_proposal(self.record, [self.p12])
        self.fp = gate.fingerprint(self.proposal)

    def test_fingerprint_is_sha256_of_the_canonical_json(self):
        # 3.1: SHA-256 over the canonical proposal.
        self.assertEqual(self.fp, hashlib.sha256(gate.canonical_json(self.proposal)).hexdigest())

    def test_same_input_gives_the_same_fingerprint(self):
        # 3.1: identical data from the same run produces the same fingerprint.
        again = gate.build_proposal(load_run_record(), [self.p12])
        self.assertEqual(gate.fingerprint(again), self.fp)

    def test_canonical_json_is_utf8_with_sorted_keys(self):
        # 3.1: canonical JSON in UTF-8 with sorted keys.
        data = gate.canonical_json(self.proposal)
        self.assertIsInstance(data, bytes)
        loaded = json.loads(data.decode("utf-8"))
        self.assertEqual(list(loaded), sorted(loaded))
        for posting in loaded["postings"]:
            self.assertEqual(list(posting), sorted(posting))

    def test_key_order_does_not_change_the_fingerprint(self):
        reordered = {k: self.proposal[k] for k in reversed(list(self.proposal))}
        reordered["postings"] = [{k: p[k] for k in reversed(list(p))} for p in self.proposal["postings"]]
        self.assertEqual(gate.fingerprint(reordered), self.fp)

    def test_postings_are_sorted_by_board_then_posting_id(self):
        # 3.1: postings are sorted by board and posting ID before calculating SHA-256.
        both = gate.build_proposal(self.record, [self.p12, self.p9])
        swapped = copy.deepcopy(both)
        swapped["postings"].reverse()
        self.assertEqual(gate.fingerprint(swapped), gate.fingerprint(both))
        loaded = json.loads(gate.canonical_json(swapped).decode("utf-8"))
        self.assertEqual([p["board"] for p in loaded["postings"]], ["databricks", "stripe"])

    def _changed(self, mutate):
        changed = copy.deepcopy(self.proposal)
        mutate(changed)
        return gate.fingerprint(changed)

    def test_one_posting_field_change_gives_a_new_fingerprint(self):
        # 3.1 fields; 3.2: if the title, location, score or any included field of 8128744 changes.
        changes = {
            "posting_id": lambda p: p["postings"][0].update(posting_id="8128745"),
            "title": lambda p: p["postings"][0].update(title=p["postings"][0]["title"] + " II"),
            "employer": lambda p: p["postings"][0].update(employer="Another Employer"),
            "location": lambda p: p["postings"][0].update(location="Dublin"),
            "score": lambda p: p["postings"][0].update(score=4),
            "rules.R4": lambda p: p["postings"][0]["rules"].update(R4="fail"),
            "k2": lambda p: p["postings"][0].update(k2="failed"),
            "k3": lambda p: p["postings"][0].update(k3="passed"),
        }
        for name, mutate in changes.items():
            with self.subTest(field=name):
                self.assertNotEqual(self._changed(mutate), self.fp)

    def test_one_run_or_source_field_change_gives_a_new_fingerprint(self):
        # 3.1: run ID, source hashes, board names, source timestamps; "a new run requires a new approval".
        changes = {
            "run_id": lambda p: p.update(run_id="c7-live-2026-11-29"),
            "sources.sha256": lambda p: p["sources"][0].update(sha256="0" * 64),
            "sources.board": lambda p: p["sources"][0].update(board="other-board"),
            "sources.requested_at": lambda p: p["sources"][0].update(requested_at="2026-11-29T00:00:00+00:00"),
        }
        for name, mutate in changes.items():
            with self.subTest(field=name):
                self.assertNotEqual(self._changed(mutate), self.fp)

    def test_included_k1_result_and_timestamp_are_fingerprinted(self):
        # 3.1: if a K1 liveness lookup is included in the proposal, its result and timestamp are included.
        with_k1 = copy.deepcopy(self.proposal)
        with_k1["postings"][0]["k1"] = {"result": "passed", "requested_at": "2026-11-28T22:54:27+00:00"}
        base = gate.fingerprint(with_k1)
        self.assertNotEqual(base, self.fp)
        for field, value in (("result", "failed"), ("requested_at", "2026-11-28T22:54:28+00:00")):
            changed = copy.deepcopy(with_k1)
            changed["postings"][0]["k1"][field] = value
            with self.subTest(k1_field=field):
                self.assertNotEqual(gate.fingerprint(changed), base)

    def test_adding_or_removing_a_posting_gives_a_new_fingerprint(self):
        # 3.2: the fingerprint also changes if a posting is added to or removed from the shortlist.
        added = gate.build_proposal(self.record, [self.p12, self.p9])
        self.assertNotEqual(gate.fingerprint(added), self.fp)
        removed = gate.build_proposal(self.record, [])
        self.assertNotEqual(gate.fingerprint(removed), self.fp)


if __name__ == "__main__":
    unittest.main()
