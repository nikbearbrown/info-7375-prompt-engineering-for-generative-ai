"""Replay client (found by the fresh-clone check, 2026-11-29): a saved body is read through a
resolved path, and an unreadable saved body is "not in replay", never a transient network error."""
import json
import unittest

from tests.js4_helpers import mod, tmp

URL = "https://api.ashbyhq.com/posting-api/job-board/poshmark"


class ReplayClient(unittest.TestCase):
    def _manifest(self, root, body):
        (root / "m").mkdir()
        path = root / "m" / "manifest.json"
        path.write_text(json.dumps({URL: {"status": 200, "body": body, "fetched_at": "2026-11-10T18:08:03+00:00"}}),
                        encoding="utf-8")
        return path

    def test_a_dotdot_body_path_is_resolved_before_reading(self):
        root = tmp(self)
        (root / "saved.body").write_bytes(b'{"jobs": []}')
        client = mod("http").ReplayClient(self._manifest(root, "../saved.body"))
        self.assertEqual(client.body_path(URL), (root / "saved.body").resolve())
        self.assertEqual(client(URL, 20), (200, b'{"jobs": []}'))

    def test_an_unreadable_saved_body_is_not_in_replay_and_not_an_oserror(self):
        root = tmp(self)
        client = mod("http").ReplayClient(self._manifest(root, "../missing.body"))
        with self.assertRaises(mod("http").NotInReplay):
            client(URL, 20)
        try:
            client(URL, 20)
        except mod("http").NotInReplay as exc:
            self.assertNotIsInstance(exc, OSError)


if __name__ == "__main__":
    unittest.main()
