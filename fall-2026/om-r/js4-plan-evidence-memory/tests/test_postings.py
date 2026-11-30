"""js4.postings: JS3's load_run plus the ATS location metadata (the claim
source for check 3) and a sha256 per evidence file. CONSTRUCTED fixtures."""
import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from js4 import postings


class Load(unittest.TestCase):
    def test_meta_and_hashes(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            (root / "evidence").mkdir()
            gh = json.dumps({"jobs": [{"id": 1, "title": "AI Eng", "content": "&lt;p&gt;Python&lt;/p&gt;",
                                       "absolute_url": "u", "location": {"name": "Remote, US"}}]}).encode()
            lv = json.dumps([{"id": "a", "text": "SWE", "descriptionPlain": "x", "hostedUrl": "v",
                              "categories": {"location": "Denver, CO"}, "workplaceType": "onsite"}]).encode()
            (root / "evidence" / "gitlab_S.json").write_bytes(gh)
            (root / "evidence" / "palantir_S.json").write_bytes(lv)
            rep = {"started_at": "T", "exit": "finished", "boards": {
                "gitlab": {"board_status": "ok", "postings_in_response": 1, "evidence_files": ["evidence/gitlab_S.json"]},
                "palantir": {"board_status": "ok", "postings_in_response": 1, "evidence_files": ["evidence/palantir_S.json"]},
                "stripe": {"board_status": "failed", "error": "HTTPError 404"}}}
            (root / "run.json").write_text(json.dumps(rep))
            report, ps, per_board, hashes = postings.load_run(root / "run.json", root)
            by = {p["board"]: p for p in ps}
            self.assertEqual(by["gitlab"]["meta"], {"location": "Remote, US", "workplace": None})
            self.assertEqual(by["palantir"]["meta"], {"location": "Denver, CO", "workplace": "onsite"})
            self.assertEqual(hashes["evidence/gitlab_S.json"], hashlib.sha256(gh).hexdigest())
            self.assertEqual(per_board["stripe"]["status"], "failed")
