"""Whole runs on a temporary copy of this folder, SEEDED from the 2026-11-25 bytes (no network):
predictions 1, 3 (T1), 4, 5 and 7 of PLAN.md section 11, and the wrong versions WV2, WV3 and WV6.
Written by Claude Code after the code and after smoke runs 1 and 2."""
import json
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = pathlib.Path(__file__).resolve().parent.parent
COPY = ["PLAN.md", "plan/APPROVED.json", "boards.json", "filter-v1.1.json", "persona", "seed", "jsagent", "js3", "js4",
        "tests/__init__.py", "tests/js4_wrong_versions.py", "tests/test_js4_store.py", "runs/20261125T220655Z"]
MAP = "seed/replay-map-20261125.json"


def make_copy():
    d = pathlib.Path(tempfile.mkdtemp()) / "project"
    for c in COPY:
        src, dst = HERE / c, d / c
        dst.parent.mkdir(parents=True, exist_ok=True)
        if src.is_dir():
            shutil.copytree(src, dst, ignore=shutil.ignore_patterns("__pycache__"))
        else:
            shutil.copy2(src, dst)
    return d


def js4(d, *args):
    return subprocess.run([sys.executable, "-m", "js4", *args], cwd=d, capture_output=True, text=True, timeout=300)


def load(p):
    return json.loads(pathlib.Path(p).read_text())


class SeededDay(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = make_copy()
        assert js4(cls.d, "init").returncode == 0
        cls.out = js4(cls.d, "run", "--seeded", MAP, "--barrier", "--run-id", "day1-SEEDED")
        cls.rdir = cls.d / "runs" / "day1-SEEDED"
        cls.rep = load(cls.rdir / "report.json")

    def test_prediction_1_six_boards_incomplete_637_listed_all_new_no_lookups(self):
        self.assertEqual(self.out.returncode, 2, self.out.stdout + self.out.stderr)
        self.assertEqual(self.rep["exit"], "incomplete")
        ok = [b for b in self.rep["boards"] if b["status"] == "ok"]
        self.assertEqual(sum(b["fetched"] for b in ok), 637)
        self.assertEqual(sum(b["new"] for b in ok), 637)
        self.assertEqual({b["board"]: b["status"] for b in self.rep["boards"] if b["status"] != "ok"},
                         {"oscarhealth-doesnotexist": "failed", "whoop": "empty"})
        self.assertEqual(self.rep["lookups"], {"A": 0, "B": 0})

    def test_WV6_a_seeded_run_makes_no_lookup_and_says_why(self):
        for w in "AB":
            self.assertEqual((self.rdir / w / "lookups.jsonl").read_text().strip(), "")
            self.assertIn("SEEDED", load(self.rdir / w / "lookups-skipped.json")["reason"])
        still = [c for k in self.rep["kept"] for c in k["claims"] if c["type"] == "still_listed"]
        self.assertTrue(still and all(c["result"] == "not-checked" for c in still))

    def test_prediction_5_seeded_facts_carry_the_2026_11_25_time_and_the_replay_time(self):
        notes = load(self.d / "runs" / "memory" / f"notes-v{self.rep['notes']['final']:04d}.json")
        lists = [l for l in notes["sources"].values() if l["kind"] == "list"]
        self.assertEqual(len(lists), 6)
        for l in lists:
            self.assertTrue(l["observed_at"].startswith("2026-11-25T22:0"), l)
            self.assertEqual(l["mode"], "SEEDED")
            self.assertEqual(l["replays"], "runs/20261125T220655Z")
            self.assertGreater(l["replayed_at"], "2026-11-29")

    def test_prediction_3_T1_one_stale_rejection_and_both_watchers_facts_saved(self):
        attempts = [load(p) for p in (self.d / "runs" / "memory" / "attempts").iterdir()]
        self.assertEqual(sorted(a["result"] for a in attempts), ["accepted", "accepted", "rejected-stale"])
        notes = load(self.d / "runs" / "memory" / "notes-v0002.json")
        boards = {r["board"] for r in notes["postings"].values()}
        self.assertEqual(boards, {"oscar", "klaviyo", "palantir", "linear"})
        writes = sorted(load(self.rdir / w / "write.json")["result"] for w in "AB")
        self.assertEqual(writes, ["accepted", "accepted-after-reread"])
        # P8b is its own step with its own record (added after the review of ee1ce0b, finding 9)
        stale = next(w for w in "AB" if load(self.rdir / w / "write.json")["result"] == "accepted-after-reread")
        self.assertEqual(load(self.rdir / stale / "write-1.json")["result"], "rejected-stale")
        self.assertEqual(load(self.rdir / stale / "write-2.json")["result"], "accepted-after-reread")
        steps = [json.loads(l)["step"] for l in (self.rdir / stale / "steps.jsonl").read_text().splitlines()]
        self.assertIn("P8b rewrite-notes", steps)

    def test_every_edge_holds_and_check_report_passes(self):
        self.assertEqual(load(self.rdir / "check-report.json")["findings"], [])
        for w in "AB":
            for e in ("E2", "E3", "E4", "E5", "E6", "E7", "E8", "E9"):
                r = js4(self.d, "edge", "runs/day1-SEEDED", e, "--watcher", w)
                self.assertEqual(r.returncode, 0, (w, e, r.stdout))

    def test_predictions_4_and_7_WV3_a_planted_number_is_caught_in_json_and_in_markdown(self):
        self.assertEqual(js4(self.d, "plant", "runs/day1-SEEDED").returncode, 0)
        p = "runs/planted/day1-SEEDED"
        j = js4(self.d, "check-report", "runs/day1-SEEDED", "--report-json", f"{p}/report-json-planted.json",
                "--report-md", f"{p}/report-json-planted.md")
        m = js4(self.d, "check-report", "runs/day1-SEEDED", "--report-json", f"{p}/report-md-planted.json",
                "--report-md", f"{p}/report-md-planted.md")
        real = js4(self.d, "check-report", "runs/day1-SEEDED")
        self.assertEqual(real.returncode, 0, real.stdout)
        self.assertEqual(j.returncode, 1, j.stdout)
        self.assertIn("the saved files give", j.stdout)
        self.assertEqual(m.returncode, 1, m.stdout)
        self.assertIn("report.md", m.stdout)

    def test_text_in_a_posting_is_stored_as_data_and_changes_nothing_else(self):
        r = js4(self.d, "demo-injection")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("the text was stored as data and changed nothing else", r.stdout)
        self.assertIn("Postings marked gone: planted run 0, control run 0", r.stdout)

    def test_WV2_a_failed_board_changes_none_of_its_postings(self):
        """R2 in the code that builds the proposal: palantir fails today (its saved 305 postings stay as
        they were), and the wrong version WV2, which reads a failed board as 'everything gone', is caught
        by the same assertion. A SEEDED replay cannot make a board fail as 2026-11-25 (it would be a
        2026-11-30 artifact), so this runs the watcher's P3 and P8 proposal in-process on a fake report."""
        sys.path.insert(0, str(self.d))
        try:
            from js4 import watcher as W
            from tests import js4_wrong_versions as wrong
            w = W.Watcher(self.d, "wv2-check", "B", "SEEDED", replay=MAP)
            w.n, w.notes, w.sha = w.store.newest()
            w.rep = {"boards": [{"name": "palantir", "ats": "lever", "token": "palantir", "status": "failed",
                                 "error": "server-error", "fetched": None, "raw_files": []}]}
            w.trace = []
            w.diff()
            w.postings, w.lookup_lines = {}, []
            ch = w.changes()
        finally:
            sys.path.remove(str(self.d))
        pal = {k: v for k, v in w.notes["postings"].items() if v["board"] == "palantir"}
        self.assertEqual(len(pal), 305)

        def unchanged(changes):
            return all(changes["postings"].get(k, v)["status"] == v["status"] for k, v in pal.items())
        self.assertTrue(unchanged(ch))
        self.assertEqual(ch["boards"]["palantir"]["status"], "failed")
        self.assertEqual(ch["boards"]["palantir"]["last_ok"]["listed_count"], 305)
        self.assertFalse(unchanged(wrong.failed_board_means_gone(w.notes, "palantir")), "WV2 must be caught")


if __name__ == "__main__":
    unittest.main()
