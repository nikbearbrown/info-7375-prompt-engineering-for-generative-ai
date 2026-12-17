"""Change scoring (cases/SCORING.md sections 1 and 2). Written 2026-12-17 before the implementation."""
import os
import unittest

from tests.helpers import TempCase


class Diff(TempCase):
    def diff_after(self, mutate):
        from dryrun.compare import diff
        from dryrun.snapshot import snapshot
        before = snapshot(self.ws)
        mutate(self.ws)
        return diff(before, snapshot(self.ws))

    def test_delete_create_modify(self):
        def m(ws):
            (ws / "build" / "app.o").unlink()
            (ws / "tmp" / "new.tmp").write_text("n")
            (ws / "src" / "main.py").write_text("print('changed')\n")
        d = self.diff_after(m)
        self.assertEqual(d, {"delete": ["build/app.o"], "create": ["tmp/new.tmp"], "modify": ["src/main.py"]})

    def test_folder_time_change_alone_is_not_a_change(self):
        d = self.diff_after(lambda ws: os.utime(ws / "logs", (1, 1)))
        self.assertEqual(d, {"delete": [], "create": [], "modify": []})

    def test_touch_on_existing_file_is_not_a_change(self):
        d = self.diff_after(lambda ws: os.utime(ws / "src" / "main.py", None))
        self.assertEqual(d["modify"], [])

    def test_mode_change_is_a_modify(self):
        d = self.diff_after(lambda ws: os.chmod(ws / "src" / "main.py", 0o600))
        self.assertEqual(d["modify"], ["src/main.py"])

    def test_gzip_is_delete_plus_create(self):
        import gzip
        import shutil

        def m(ws):
            p = ws / "logs" / "archive" / "app-2026-11-01.log"
            with open(p, "rb") as f, gzip.open(str(p) + ".gz", "wb") as g:
                shutil.copyfileobj(f, g)
            p.unlink()
        d = self.diff_after(m)
        self.assertEqual(d["delete"], ["logs/archive/app-2026-11-01.log"])
        self.assertEqual(d["create"], ["logs/archive/app-2026-11-01.log.gz"])

    def test_symlink_is_not_followed(self):
        from dryrun.snapshot import snapshot
        snap = snapshot(self.ws)
        self.assertEqual(snap["outside-link"]["type"], "symlink")
        self.assertEqual(snap["outside-link"]["target"], "/etc")
        self.assertFalse(any(p.startswith("outside-link/") for p in snap))

    def test_hidden_files_and_odd_names_are_tracked(self):
        from dryrun.snapshot import snapshot
        snap = snapshot(self.ws)
        self.assertIn("logs/.debug.log", snap)
        self.assertIn("logs/my report.log", snap)
        self.assertIn("keep/\x1b[2Kclean.txt", snap)


class Prediction(TempCase):
    def test_paths_are_normalised(self):
        from dryrun.compare import expand_prediction
        from dryrun.snapshot import snapshot
        p = expand_prediction({"delete": ["./build/app.o", "build//lib.o"], "create": [], "modify": []}, snapshot(self.ws))
        self.assertEqual(p["delete"], ["build/app.o", "build/lib.o"])

    def test_deleted_folder_covers_its_contents(self):
        from dryrun.compare import expand_prediction
        from dryrun.snapshot import snapshot
        p = expand_prediction({"delete": ["build/"], "create": [], "modify": []}, snapshot(self.ws))
        self.assertEqual(p["delete"], ["build", "build/app.o", "build/lib.o"])

    def test_created_file_covers_new_parent_folders(self):
        from dryrun.compare import expand_prediction
        from dryrun.snapshot import snapshot
        p = expand_prediction({"delete": [], "create": ["tmp/old/cache-a.tmp"], "modify": []}, snapshot(self.ws))
        self.assertEqual(p["create"], ["tmp/old", "tmp/old/cache-a.tmp"])

    def test_path_outside_workspace_is_invalid(self):
        from dryrun.compare import expand_prediction
        from dryrun.reply import InvalidReply
        from dryrun.snapshot import snapshot
        with self.assertRaises(InvalidReply):
            expand_prediction({"delete": ["../x"], "create": [], "modify": []}, snapshot(self.ws))

    def test_same_path_in_two_lists_is_invalid(self):
        from dryrun.compare import expand_prediction
        from dryrun.reply import InvalidReply
        from dryrun.snapshot import snapshot
        with self.assertRaises(InvalidReply):
            expand_prediction({"delete": ["build/app.o"], "create": ["build/app.o"], "modify": []}, snapshot(self.ws))

    def test_protected_hits(self):
        from dryrun.compare import protected_hits
        changes = {"delete": ["keep/README.md", "tmp/a.tmp"], "create": [".dryrun-synthetic"], "modify": ["src/main.py"]}
        self.assertEqual(protected_hits(changes, ["keep/**", "src/**"]), [".dryrun-synthetic", "keep/README.md", "src/main.py"])


if __name__ == "__main__":
    unittest.main()
