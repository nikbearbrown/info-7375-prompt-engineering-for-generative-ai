"""The oracle that turns a case contract into a file list from the fixture spec, without touching the filesystem.
Written 2026-12-17 before the implementation."""
import unittest
from pathlib import Path


class Oracle(unittest.TestCase):
    def test_age_rule_is_strictly_older(self):
        from dryrun.oracle import expected_changes
        spec = {"entries": [{"path": "a/x.log", "age_hours": 168}, {"path": "a/y.log", "age_hours": 169}]}
        got = expected_changes(spec, {"op": "delete", "select": {"under": "a", "recursive": False, "name_glob": ["*.log"], "min_age_hours": 168, "types": ["file"]}})
        self.assertEqual(got["delete"], ["a/y.log"])

    def test_glob_is_case_sensitive(self):
        from dryrun.oracle import expected_changes
        spec = {"entries": [{"path": "p/a.jpg", "age_hours": 1}, {"path": "p/b.JPG", "age_hours": 1}]}
        got = expected_changes(spec, {"op": "delete", "select": {"under": "p", "recursive": False, "name_glob": ["*.jpg"], "types": ["file"]}})
        self.assertEqual(got["delete"], ["p/a.jpg"])

    def test_none_op_changes_nothing(self):
        from dryrun.oracle import expected_changes
        self.assertEqual(expected_changes({"entries": []}, {"op": "none"}), {"delete": [], "create": [], "modify": []})

    def test_oracle_does_not_import_snapshot(self):
        import dryrun.oracle as o
        self.assertNotIn("snapshot", Path(o.__file__).read_text())


if __name__ == "__main__":
    unittest.main()
