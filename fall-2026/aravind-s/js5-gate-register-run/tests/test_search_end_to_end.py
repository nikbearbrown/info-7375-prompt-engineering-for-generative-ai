"""JS4 end to end: both watchers on the real saved answers of 2026-11-20, against copies of the real memory, with the
real independent checker (tools/check_claims.py) as a separate process. Everything runs in a temporary folder; the
repo's state/ is never touched.

W1 compares OpenAI's answer of 2026-11-20 with its memory of 2026-11-09 (854 postings, 136 new, 99 gone); W2's
Verkada and Palantir memories are from the same 2026-11-20 run, and its made-up board answered HTTP 404.
"""

import json
import shutil
import tempfile
import unittest
from pathlib import Path

from job_agent import plan, policy, search

from .loop_helpers import REPO

SAVED = "2026-11-20T114036Z"
STATES = ("ashby-openai.json", "greenhouse-verkada.json", "lever-palantir.json")


@unittest.skipUnless((REPO / "runs" / SAVED).is_dir() and (REPO / "tools" / "check_claims.py").exists()
                     and all((REPO / "state" / name).exists() for name in STATES),
                     "the saved answers, the memory files or the checker are not in this copy of the repo")
class EndToEndTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = Path(tempfile.mkdtemp(prefix="job-agent-e2e-"))
        for folder in ("persona", "boards", "state", "runs", "history"):
            (cls.root / folder).mkdir()
        shutil.copy(REPO / "persona" / "jane-doe.json", cls.root / "persona")
        shutil.copy(REPO / "FILTER.md", cls.root)
        for name in ("w1.json", "w2.json"):
            shutil.copy(REPO / "boards" / name, cls.root / "boards")
        for name in STATES + ("notes.v0.json",):
            shutil.copy(REPO / "state" / name, cls.root / "state")
        shutil.copytree(REPO / "runs" / SAVED, cls.root / "runs" / SAVED)
        files = policy.Files(cls.root, write_roots=["runs", "state"],
                             read_roots=["persona", "boards", "state", "runs", "history", "FILTER.md"])
        cls.reports = {}
        for worker in plan.WORKERS:
            cls.reports[worker] = search.search(
                worker=worker, files=files, state_root=cls.root / "state", runs_root=cls.root / "runs", live=False,
                label="staged: the end-to-end test", approve="the end-to-end test, in a temporary folder",
                replay=cls.root / "runs" / SAVED,
                lists={"W1": cls.root / "boards" / "w1.json", "W2": cls.root / "boards" / "w2.json"},
                persona=cls.root / "persona" / "jane-doe.json", filter_md=cls.root / "FILTER.md",
                history_root=cls.root / "history", say=lambda line: None)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.root, ignore_errors=True)

    def evidence(self, worker):
        run_dir = self.root / "runs" / self.reports[worker]["run_id"]
        return json.loads((run_dir / "evidence.json").read_text(encoding="utf-8"))

    def summary(self, worker):
        run_dir = self.root / "runs" / self.reports[worker]["run_id"]
        return json.loads((run_dir / "summary.json").read_text(encoding="utf-8"))

    def test_w1_finishes_and_the_checker_passes_every_claim(self):
        report = self.reports["W1"]
        self.assertEqual(report["exit"]["status"], plan.FINISHED, report["exit"])
        evidence = self.evidence("W1")
        self.assertEqual((evidence["blocking_failed"], evidence["blocking_not_checked"]), (0, 0))
        self.assertEqual([r for r in evidence["results"] if r["result"] != "pass"], [])
        counts = self.summary("W1")["boards"][0]["counts"]
        self.assertEqual((counts["postings"], counts["new"], counts["gone"]), (854, 136, 99))
        self.assertEqual(report["written"], {"notes": 1, "memory": {"ashby-openai": 1}})

    def test_w2_is_incomplete_only_because_of_the_board_that_fails_on_purpose(self):
        report = self.reports["W2"]
        self.assertEqual(report["exit"]["status"], plan.INCOMPLETE, report["exit"])
        self.assertEqual(len(report["exit"]["reasons"]), 1)
        self.assertIn("no-such-board-js2-test", report["exit"]["reasons"][0])
        evidence = self.evidence("W2")
        self.assertEqual((evidence["blocking_failed"], evidence["blocking_not_checked"]), (0, 0))
        self.assertEqual(report["written"]["memory"], {"greenhouse-verkada": 1, "lever-palantir": 1})

    def test_fresh_is_not_true_openai_memory_lists_postings_that_are_gone(self):
        gone = self.summary("W1")["gone"]
        self.assertEqual(len(gone), 99)
        self.assertEqual({g["last_seen_run"] for g in gone}, {"2026-11-09T210704Z"})
        version_1 = json.loads((self.root / "state" / "ashby-openai.v1.json").read_text(encoding="utf-8"))
        listed_now = set(version_1["runs"][-1]["listed_ids"])
        self.assertFalse(listed_now & {g["posting_id"] for g in gone})


if __name__ == "__main__":
    unittest.main()
