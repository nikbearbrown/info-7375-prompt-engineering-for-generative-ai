"""Tests for the claim-to-evidence graph (offline, against the saved records)."""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import claim_graph  # noqa: E402


class Graph(unittest.TestCase):
    def setUp(self):
        self.rows = {r["id"]: r["status"] for r in claim_graph.evaluate()}

    def test_a_claim_with_no_record_is_unsupported(self):
        self.assertEqual(self.rows["D1"], "UNSUPPORTED")

    def test_a_claim_the_record_contradicts_is_caught(self):
        self.assertEqual(self.rows["D2"], "CONTRADICTED")
