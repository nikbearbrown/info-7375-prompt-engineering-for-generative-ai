"""Memory (PLAN.md v2 P1, P7, P8; PREMORTEM failure 1; counterexample #1)."""
import json
import unittest

from tests.js4_helpers import RUN, check, fact, key, mod, read_json, record, tmp, write_memory

A = key("greenhouse", "faire", 101)
B = key("ashby", "poshmark", "b-1")


class P1Edge(unittest.TestCase):
    def test_missing_status_fails_the_p1_edge(self):
        rec = record()
        del rec["status"]
        with self.assertRaises(mod("memory").EdgeFailed) as cm:
            mod("memory").validate({"version": 3, "postings": {A: rec}})
        self.assertEqual(cm.exception.edge, "P1->P3")

    def test_version_must_be_an_int_not_a_string_or_bool(self):
        for bad in ("3", True, None):
            with self.subTest(version=bad), self.assertRaises(mod("memory").EdgeFailed):
                mod("memory").validate({"version": bad, "postings": {}})

    def test_snapshot_is_saved_in_the_run_dir(self):
        root = tmp(self)
        mem = write_memory(root, 3, {A: record()})
        run_dir = root / "runs" / RUN
        snap = mod("memory").snapshot(mem, run_dir)
        self.assertEqual(snap["version"], 3)
        self.assertEqual(read_json(run_dir / "snapshot.json"), snap)


class Commit(unittest.TestCase):
    def setUp(self):
        self.root = tmp(self)
        self.mem = write_memory(self.root, 3, {A: record()})

    def _propose(self, run, changes):
        run_dir = self.root / "runs" / run
        mod("memory").snapshot(self.mem, run_dir)
        return mod("memory").propose(run_dir, changes, run)

    def test_commit_bumps_the_version_by_one(self):
        p = self._propose(RUN, [{"key": A, "record": {"last_seen": RUN}}])
        result = mod("memory").commit(self.mem, p, [], RUN)
        self.assertEqual(result["status"], "committed")
        self.assertEqual(result["version"], 4)
        self.assertEqual(read_json(self.mem)["version"], 4)
        self.assertEqual(read_json(self.mem)["postings"][A]["last_seen"], RUN)

    def test_stale_write_rejected_memory_unchanged_proposal_kept_no_retry(self):
        m = mod("memory")
        gh_dir, ash_dir = self.root / "runs" / "gh", self.root / "runs" / "ash"
        m.snapshot(self.mem, gh_dir)
        m.snapshot(self.mem, ash_dir)  # both snapshots taken at version 3, before either commits
        gh = m.propose(gh_dir, [{"key": A, "record": {"last_seen": "gh"}}], "gh")
        ash = m.propose(ash_dir, [{"key": B, "record": record(system="ashby", board="poshmark")}], "ash")
        self.assertEqual(m.commit(self.mem, gh, [], "gh")["status"], "committed")
        before = self.mem.read_bytes()
        result = m.commit(self.mem, ash, [], "ash")
        self.assertEqual(result["status"], "stale")
        self.assertEqual(self.mem.read_bytes(), before)            # memory unchanged
        self.assertEqual(read_json(self.mem)["version"], 4)        # no auto-retry to 5
        self.assertNotIn(B, read_json(self.mem)["postings"])
        kept = read_json(ash_dir / "proposal.json")                 # proposal kept for review
        self.assertEqual(kept["expected_version"], 3)

    def test_counterexample_1_expected_version_comes_from_the_saved_snapshot(self):
        m = mod("memory")
        run_dir = self.root / "runs" / RUN
        m.snapshot(self.mem, run_dir)
        # Another worker commits in between: the live file is now version 9.
        write_memory(self.root, 9, {A: record(), B: record(system="ashby", board="poshmark")})
        p = m.propose(run_dir, [{"key": A, "record": {"last_seen": RUN}}], RUN)
        self.assertEqual(p["expected_version"], 3)
        self.assertEqual(m.commit(self.mem, p, [], RUN)["status"], "stale")

    def test_propose_works_without_the_live_memory_file(self):
        m = mod("memory")
        run_dir = self.root / "runs" / RUN
        m.snapshot(self.mem, run_dir)
        self.mem.unlink()  # if propose re-read memory.json, it could not run
        self.assertEqual(m.propose(run_dir, [], RUN)["expected_version"], 3)


class GoneNeedsP4(unittest.TestCase):
    def setUp(self):
        self.root = tmp(self)
        self.mem = write_memory(self.root, 3, {A: record()})
        run_dir = self.root / "runs" / RUN
        mod("memory").snapshot(self.mem, run_dir)
        self.p = mod("memory").propose(run_dir, [{"key": A, "record": {"status": "gone"}}], RUN)

    def _commit(self, checks):
        before = self.mem.read_bytes()
        result = mod("memory").commit(self.mem, self.p, checks, RUN)
        return result, before

    def test_gone_without_any_check_is_rejected(self):
        result, before = self._commit([])
        self.assertEqual(result["status"], "rejected")
        self.assertEqual(self.mem.read_bytes(), before)

    def test_gone_with_a_404_from_another_run_is_rejected(self):
        result, before = self._commit([check(A, 404, run_id="2026-11-10-1")])
        self.assertEqual(result["status"], "rejected")
        self.assertEqual(self.mem.read_bytes(), before)

    def test_gone_with_a_200_is_rejected(self):
        self.assertEqual(self._commit([check(A, 200)])[0]["status"], "rejected")

    def test_gone_with_a_404_or_410_from_this_run_commits(self):
        for status in (404, 410):
            with self.subTest(status=status):
                self.setUp()
                self.assertEqual(self._commit([check(A, status)])[0]["status"], "committed")
                self.assertEqual(read_json(self.mem)["postings"][A]["status"], "gone")


class FactProvenance(unittest.TestCase):
    def setUp(self):
        self.root = tmp(self)
        self.mem = write_memory(self.root, 3, {A: record()})
        self.run_dir = self.root / "runs" / RUN
        mod("memory").snapshot(self.mem, self.run_dir)

    def _commit_fact(self, f):
        p = mod("memory").propose(self.run_dir, [{"key": A, "record": {"facts": [f]}}], RUN)
        return mod("memory").commit(self.mem, p, [], RUN)

    def test_a_fact_missing_any_provenance_field_is_rejected(self):
        for field in ("source", "run_id", "observed_at", "kind"):
            with self.subTest(missing=field):
                f = fact()
                del f[field]
                self.assertEqual(self._commit_fact(f)["status"], "rejected")
                self.assertEqual(read_json(self.mem)["version"], 3)

    def test_kind_must_be_verbatim_or_derived(self):
        self.assertEqual(self._commit_fact(fact(kind="paraphrase"))["status"], "rejected")

    def test_a_fact_with_full_provenance_is_stored_with_it(self):
        self.assertEqual(self._commit_fact(fact(kind="derived"))["status"], "committed")
        stored = read_json(self.mem)["postings"][A]["facts"][0]
        for field in ("source", "run_id", "observed_at", "kind"):
            self.assertIn(field, stored)
        self.assertEqual(stored["kind"], "derived")


if __name__ == "__main__":
    unittest.main()
