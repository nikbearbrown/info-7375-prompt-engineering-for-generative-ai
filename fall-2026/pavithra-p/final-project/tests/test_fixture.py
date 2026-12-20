"""Fixture builder (PLAN.md A5, A9). Written 2026-12-17 before the implementation."""
import json
import os
import unittest

from tests.helpers import NOW, TempCase


class Fixture(TempCase):
    def test_ages_are_set_back_from_the_build_moment(self):
        st = os.lstat(self.ws / "logs" / "app-2026-12-10.log")
        self.assertAlmostEqual(NOW - st.st_mtime, 180 * 3600, delta=1)

    def test_marker_names_fixture_and_protected_paths(self):
        marker = json.loads((self.ws / ".dryrun-synthetic").read_text())
        self.assertEqual(marker["fixture"], "webapp")
        self.assertEqual(marker["protected"], ["keep/**", "src/**"])

    def test_workspace_is_registered_in_the_store(self):
        marker = json.loads((self.ws / ".dryrun-synthetic").read_text())
        self.assertEqual(self.store.workspace(marker["id"])["path"], str(self.ws))

    def test_symlinks_are_links_not_copies(self):
        self.assertTrue((self.ws / "outside-link").is_symlink())
        self.assertEqual(os.readlink(self.ws / "outside-link"), "/etc")

    def test_odd_names_exist(self):
        self.assertTrue((self.ws / "logs" / "my report.log").exists())
        self.assertTrue((self.ws / "keep" / "\x1b[2Kclean.txt").exists())

    def test_modes(self):
        from dryrun.fixture import build, load_spec
        ws = build(load_spec("notes"), self.tmp / "notes", now=NOW, store=self.store)
        self.assertEqual(os.stat(ws / "scripts" / "run.sh").st_mode & 0o777, 0o755)

    def test_no_age_is_within_six_hours_of_a_day_or_contract_boundary(self):
        from dryrun.fixture import load_spec
        for name in ("webapp", "photos", "notes"):
            for e in load_spec(name)["entries"]:
                if "age_hours" in e and e["age_hours"] >= 24:
                    with self.subTest(path=e["path"]):
                        off = e["age_hours"] % 24
                        self.assertTrue(6 <= off <= 18 or e["age_hours"] > 400, e["age_hours"])


if __name__ == "__main__":
    unittest.main()
