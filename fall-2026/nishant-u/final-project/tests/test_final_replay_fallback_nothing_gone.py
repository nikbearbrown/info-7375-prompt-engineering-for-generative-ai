"""Tests for agent5.replay_fallback --nothing-gone: a SIMULATED re-check replay in which every posting in the
reviewed batch answers unchanged from the saved list bodies. Needed to finish the SIMULATED recovery (apply
on a recovery decision inside the snapshot). Written before the code (2026-12-18).

Still no default: the caller passes exactly one of --gone KEY or --nothing-gone.
"""
import json
import unittest

from tests.test_final_replay_fallback import make_root, run_recheck


class NothingGone(unittest.TestCase):
    def setUp(self):
        from agent5 import replay_fallback
        self.rf = replay_fallback

    def test_nothing_gone_every_posting_same_and_ok(self):
        root, path, proposal = make_root(self)
        manifest = self.rf.build(root, path, None, root / "replay", nothing_gone=True)
        r = run_recheck(root, proposal, manifest)
        self.assertEqual({e["result"] for e in r["entries"]}, {"same"})
        self.assertTrue(r["ok"])
        self.assertEqual(r["reasons"], [])

    def test_neither_gone_nor_nothing_gone_refused(self):
        root, path, _ = make_root(self)
        with self.assertRaises(ValueError):
            self.rf.build(root, path, None, root / "replay")
        self.assertFalse((root / "replay").exists())

    def test_both_gone_and_nothing_gone_refused(self):
        root, path, _ = make_root(self)
        with self.assertRaises(ValueError):
            self.rf.build(root, path, "greenhouse:faire:101", root / "replay", nothing_gone=True)
        self.assertFalse((root / "replay").exists())

    def test_nothing_gone_files_say_simulated_and_nothing_closed(self):
        root, path, _ = make_root(self)
        manifest = self.rf.build(root, path, None, root / "replay", nothing_gone=True)
        data = json.loads(manifest.read_text(encoding="utf-8"))
        self.assertIn("SIMULATED", data["_label"]["status"])
        self.assertIsNone(data["_label"]["gone"])
        self.assertTrue(data["_label"]["nothing_gone"])
        label = (manifest.parent / "LABEL.md").read_text(encoding="utf-8")
        self.assertIn("SIMULATED", label)
        self.assertIn("No posting is answered as closed", label)
        self.assertNotIn("404", json.dumps({k: v for k, v in data.items() if not k.startswith("_")}))

    def test_cli_nothing_gone_builds(self):
        root, path, _ = make_root(self)
        self.rf.main(["--root", str(root), "--proposal", str(path), "--out", str(root / "replay"), "--nothing-gone"])
        self.assertTrue((root / "replay" / "manifest.json").exists())

    def test_cli_both_flags_refused(self):
        root, path, _ = make_root(self)
        with self.assertRaises(SystemExit):
            self.rf.main(["--root", str(root), "--proposal", str(path), "--out", str(root / "replay"),
                          "--gone", "greenhouse:faire:101", "--nothing-gone"])
        self.assertFalse((root / "replay").exists())


if __name__ == "__main__":
    unittest.main()
