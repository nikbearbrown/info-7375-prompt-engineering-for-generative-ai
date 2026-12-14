import unittest
import unicodedata

from js5.canon import CanonError, canonical_bytes, diff_paths, fingerprint


class TestFingerprint(unittest.TestCase):
    def test_key_order_does_not_matter(self):
        a = {"x": 1, "y": [1, 2], "z": {"b": 1, "a": 2}}
        b = {"z": {"a": 2, "b": 1}, "y": [1, 2], "x": 1}
        self.assertEqual(fingerprint(a), fingerprint(b))

    def test_list_order_matters(self):
        self.assertNotEqual(fingerprint({"covered": ["a", "b"]}), fingerprint({"covered": ["b", "a"]}))

    def test_any_leaf_change_changes_it(self):
        base = {"covered": [{"key": "k", "claims": [{"field": "workplace", "value": "conflicting"}]}], "expires_utc": "2026-12-13T20:54:51Z"}
        changed = {"covered": [{"key": "k", "claims": [{"field": "workplace", "value": "Fully remote"}]}], "expires_utc": "2026-12-13T20:54:51Z"}
        self.assertNotEqual(fingerprint(base), fingerprint(changed))
        self.assertEqual([d["path"] for d in diff_paths(base, changed)], ["$.covered[0].claims[0].value"])

    def test_nfc_normalized(self):
        composed = "café"
        decomposed = unicodedata.normalize("NFD", composed)
        self.assertNotEqual(composed, decomposed)
        self.assertEqual(fingerprint({"t": composed}), fingerprint({"t": decomposed}))

    def test_floats_refused(self):
        with self.assertRaises(CanonError):
            fingerprint({"score": 6.0})

    def test_bool_and_int_differ(self):
        self.assertNotEqual(fingerprint({"v": True}), fingerprint({"v": 1}))

    def test_compact_sorted_utf8(self):
        self.assertEqual(canonical_bytes({"b": "é", "a": 1}), '{"a":1,"b":"é"}'.encode("utf-8"))


if __name__ == "__main__":
    unittest.main()
