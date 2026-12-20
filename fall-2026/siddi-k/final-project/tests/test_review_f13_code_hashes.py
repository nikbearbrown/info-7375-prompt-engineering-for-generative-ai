"""Review finding 13, judged genuine by Siddi (D21); decided in D22: "Include Python source hashes in future implementation
records. Do not rerun the held-out evaluation or modify its original results."

Before this, a final held-out run logged only configuration, prompt and persona hashes (AGENT_CONFIG_GLOBS), so a run
on changed code would not be flagged. These tests use a temporary folder with a synthetic one-posting set; the real
held-out set is never loaded, and the real held-out log is checked to be byte-for-byte unchanged.
Written before the fix.  Run: python -m unittest discover -s tests -v"""
import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

PROJECT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT))
from js4 import policy  # noqa: E402
from js5 import evalset  # noqa: E402

REAL_LOG = PROJECT / "evidence" / "evalset" / "heldout-runs.jsonl"
LABELS = """# Labels: heldout set
Labelled by: Siddi Kommuri

### H01 · Data Analyst · Boston, MA
SYNTHETIC POSTING (test fixture).
Label (keep or skip): keep
Reason: test fixture
"""


class FinalRunsRecordTheAgentsCode(unittest.TestCase):

    def setUp(self):
        self.real_before = hashlib.sha256(REAL_LOG.read_bytes()).hexdigest()
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        for name, value in (("ROOT", self.root), ("REFUSALS", self.root / "refusals.jsonl")):
            p = mock.patch.object(policy, name, value)
            p.start()
            self.addCleanup(p.stop)
        for rel in ("config/gate.json", "js4/run.py", "js5/gate.py", "check/fingerprint_check.py"):
            (self.root / rel).parent.mkdir(parents=True, exist_ok=True)
            (self.root / rel).write_text("# synthetic\n", encoding="utf-8")
        folder = self.root / "eval" / "heldout"
        folder.mkdir(parents=True)
        post = {"set": "heldout", "postings": [{"id": "H01", "origin": "synthetic", "title": "Data Analyst",
                                                "location": "Boston, MA", "liveness": "live",
                                                "liveness_basis": "fixture", "text": "SYNTHETIC POSTING (fixture)."}]}
        (folder / "postings.json").write_text(json.dumps(post), encoding="utf-8")
        (folder / "LABELS.md").write_text(LABELS, encoding="utf-8")
        (folder / "written-as.json").write_text("{}", encoding="utf-8")
        hashes = {f"eval/heldout/{f}": hashlib.sha256((folder / f).read_bytes()).hexdigest()
                  for f in ("postings.json", "LABELS.md", "written-as.json")}
        (self.root / "eval" / "FROZEN.json").write_text(json.dumps({"sha256": hashes}), encoding="utf-8")
        self.log = self.root / evalset.HELDOUT_LOG

    def tearDown(self):
        self.assertEqual(hashlib.sha256(REAL_LOG.read_bytes()).hexdigest(), self.real_before,
                         "the real held-out log changed")

    def runs(self):
        return [json.loads(x) for x in self.log.read_text(encoding="utf-8").splitlines()]

    def test_a_final_run_records_every_python_source_file_of_the_agent(self):
        evalset.load_set("heldout", "final")
        code = self.runs()[0].get("agent_code_sha256") or {}
        self.assertEqual(sorted(code), ["check/fingerprint_check.py", "js4/run.py", "js5/gate.py"])
        for digest in code.values():
            self.assertRegex(digest, r"^[0-9a-f]{64}$")

    def test_a_run_after_a_code_change_is_flagged_and_names_the_file(self):
        evalset.load_set("heldout", "final")
        (self.root / "js5" / "gate.py").write_text("# changed\n", encoding="utf-8")
        second = evalset.load_set("heldout", "final")["final_run"]
        self.assertTrue(second["agent_changed_since_first_final_run"])
        self.assertIn("js5/gate.py", second["changed_files"])

    def test_if_the_first_run_recorded_no_code_a_later_run_is_not_clean(self):
        self.log.parent.mkdir(parents=True, exist_ok=True)
        first = {"at": "2026-12-20T02:40:22+00:00", "purpose": "final", "number": 1,
                 "agent_config_sha256": evalset._agent_config(), "agent_changed_since_first_final_run": False,
                 "changed_files": []}                       # as the real run 1 was logged: no code hashes
        self.log.write_text(json.dumps(first) + "\n", encoding="utf-8")
        second = evalset.load_set("heldout", "final")["final_run"]
        self.assertTrue(second["agent_changed_since_first_final_run"])
        self.assertTrue(second.get("code_not_recorded_in_first_final_run"))

    def test_an_unchanged_agent_is_still_clean(self):
        evalset.load_set("heldout", "final")
        second = evalset.load_set("heldout", "final")["final_run"]
        self.assertFalse(second["agent_changed_since_first_final_run"])


class TheRealHeldOutRecordIsUntouched(unittest.TestCase):
    def test_the_real_log_still_has_its_single_final_run(self):
        lines = [x for x in REAL_LOG.read_text(encoding="utf-8").splitlines() if x.strip()]
        self.assertEqual(len(lines), 1)
        self.assertEqual(json.loads(lines[0])["number"], 1)


if __name__ == "__main__":
    unittest.main()
