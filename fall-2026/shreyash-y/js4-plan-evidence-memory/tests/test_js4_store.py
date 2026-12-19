"""The shared notes store (PLAN.md section 8): versions, the stale-write rejection, the owner rule,
source labels, and the premortem's three triggers (section 10) run as real races between two
operating-system processes. Written by Claude Code before js4/store.py existed."""
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest

from jsagent import policy

HERE = pathlib.Path(__file__).resolve().parent.parent
WORKER = HERE / "tests" / "js4_race_worker.py"


def label(watcher="A", mode="LIVE", **kw):
    base = {"kind": "list", "url": "https://boards-api.greenhouse.io/v1/boards/oscar/jobs?content=true",
            "raw_file": "runs/x/raw.json", "sha256": "ab" * 32, "observed_at": "2026-11-30T20:00:00+00:00",
            "watcher": watcher, "run": "r1", "mode": mode, "http_status": 200}
    if mode == "SEEDED":
        base.update(replays="runs/20261125T220655Z", replayed_at="2026-11-30T20:00:00+00:00")
    base.update(kw)
    return base


def posting_changes(key, title, sid="src-1", watcher="A", mode="LIVE"):
    ats, token, pid = key.split(":")
    rec = {"ats": ats, "board": token, "id": pid, "watcher": watcher,
           "title": {"value": title, "source": sid},
           "status": {"value": "listed", "source": sid, "misses": 0},
           "first_seen": {"observed_at": "2026-11-30T20:00:00+00:00", "source": sid},
           "last_listed": {"observed_at": "2026-11-30T20:00:00+00:00", "source": sid}}
    return {"postings": {key: rec}, "boards": {}, "sources": {sid: label(watcher, mode)}}


class StoreTestCase(unittest.TestCase):
    def setUp(self):
        from js4 import store
        self.store_mod = store
        self.tmp = pathlib.Path(tempfile.mkdtemp())
        self.runs = self.tmp / "runs"
        self.runs.mkdir()
        self.s = store.Store(self.runs / "memory", runs_root=self.runs)
        self.s.init(run="test-init")


class Basics(StoreTestCase):
    def test_init_creates_version_0_once(self):
        self.assertEqual(self.s.versions(), [0])
        with self.assertRaises(FileExistsError):
            self.s.init(run="again")

    def test_an_accepted_write_names_its_parent_and_its_hash(self):
        n, notes, sha = self.s.newest()
        k = self.s.propose(n, sha, posting_changes("greenhouse:oscar:1", "Engineer"), "A", {"oscar"}, "r1", "LIVE")
        self.assertEqual(k, 1)
        v1, _ = self.s.load(1)
        self.assertEqual(v1["parent_version"], 0)
        self.assertEqual(v1["parent_sha256"], sha)
        self.assertEqual(v1["postings"]["greenhouse:oscar:1"]["title"]["value"], "Engineer")
        self.assertEqual(self.s.verify(), [])

    def test_a_stale_write_is_rejected_changes_nothing_and_is_recorded(self):
        n, _, sha = self.s.newest()
        self.s.propose(n, sha, posting_changes("greenhouse:oscar:1", "first"), "A", {"oscar"}, "r1", "LIVE")
        with self.assertRaises(self.store_mod.StaleWrite):
            self.s.propose(n, sha, posting_changes("greenhouse:oscar:1", "second"), "A", {"oscar"}, "r2", "LIVE")
        self.assertEqual(self.s.versions(), [0, 1])
        self.assertEqual(self.s.load(1)[0]["postings"]["greenhouse:oscar:1"]["title"]["value"], "first")
        results = sorted(json.loads(p.read_text())["result"] for p in (self.runs / "memory" / "attempts").iterdir())
        self.assertEqual(results, ["accepted", "rejected-stale"])

    def test_the_owner_rule_refuses_another_watchers_board_before_creating_anything(self):
        n, _, sha = self.s.newest()
        with self.assertRaises(self.store_mod.OwnershipRefused):
            self.s.propose(n, sha, posting_changes("lever:palantir:abc", "x", watcher="A"), "A", {"oscar"}, "r1", "LIVE")
        self.assertEqual(self.s.versions(), [0])

    def test_every_fact_needs_a_source_label(self):
        n, _, sha = self.s.newest()
        ch = posting_changes("greenhouse:oscar:1", "Engineer")
        ch["sources"] = {}
        with self.assertRaises(self.store_mod.BadProposal):
            self.s.propose(n, sha, ch, "A", {"oscar"}, "r1", "LIVE")
        ch = posting_changes("greenhouse:oscar:1", "Engineer")
        del ch["sources"]["src-1"]["sha256"]
        with self.assertRaises(self.store_mod.BadProposal):
            self.s.propose(n, sha, ch, "A", {"oscar"}, "r1", "LIVE")
        self.assertEqual(self.s.versions(), [0])

    def test_a_seeded_label_must_name_the_run_it_replays_and_the_replay_time(self):
        n, _, sha = self.s.newest()
        ch = posting_changes("greenhouse:oscar:1", "Engineer", mode="SEEDED")
        del ch["sources"]["src-1"]["replays"]
        with self.assertRaises(self.store_mod.BadProposal):
            self.s.propose(n, sha, ch, "A", {"oscar"}, "r1", "SEEDED")
        ok = posting_changes("greenhouse:oscar:1", "Engineer", mode="SEEDED")
        self.assertEqual(self.s.propose(n, sha, ok, "A", {"oscar"}, "r1", "SEEDED"), 1)

    def test_a_base_hash_that_does_not_match_the_stored_version_is_refused(self):
        n, _, _ = self.s.newest()
        with self.assertRaises(self.store_mod.BadProposal):
            self.s.propose(n, "00" * 32, posting_changes("greenhouse:oscar:1", "x"), "A", {"oscar"}, "r1", "LIVE")

    def test_a_tampered_version_fails_verify(self):
        n, _, sha = self.s.newest()
        self.s.propose(n, sha, posting_changes("greenhouse:oscar:1", "Engineer"), "A", {"oscar"}, "r1", "LIVE")
        _, sha1 = self.s.load(1)
        self.s.propose(1, sha1, posting_changes("greenhouse:oscar:2", "Other"), "A", {"oscar"}, "r1", "LIVE")
        p = self.runs / "memory" / "notes-v0001.json"
        os.chmod(p, 0o644)
        p.write_text(p.read_text().replace("Engineer", "Engineer (edited)"))
        problems = self.s.verify()
        self.assertTrue(any("v0002" in x and "parent_sha256" in x for x in problems), problems)

    def test_a_version_without_source_labels_fails_verify_so_it_cannot_become_a_base(self):
        # F12: a bad version written by hand (or by a bug) must stop the next read, not be inherited.
        n, notes, sha = self.s.newest()
        bad = dict(notes, version=1, parent_version=0, parent_sha256=sha, writer="A", run="r1", mode="LIVE",
                   changed=["postings/greenhouse:oscar:9"],
                   postings={"greenhouse:oscar:9": {"ats": "greenhouse", "board": "oscar", "id": "9", "watcher": "A",
                                                    "title": {"value": "no source"}}})
        (self.runs / "memory" / "notes-v0001.json").write_text(json.dumps(bad))
        self.assertTrue(any("v0001" in x for x in self.s.verify()))

    def test_nothing_in_the_store_is_overwritten(self):
        n, _, sha = self.s.newest()
        before = (self.runs / "memory" / "notes-v0000.json").read_bytes()
        self.s.propose(n, sha, posting_changes("greenhouse:oscar:1", "a"), "A", {"oscar"}, "r1", "LIVE")
        with self.assertRaises(self.store_mod.StaleWrite):
            self.s.propose(n, sha, posting_changes("greenhouse:oscar:1", "b"), "A", {"oscar"}, "r1", "LIVE")
        self.assertEqual((self.runs / "memory" / "notes-v0000.json").read_bytes(), before)
        self.assertFalse(any(p.name.startswith(".tmp") for p in (self.runs / "memory").iterdir()))

    def test_the_store_must_live_inside_runs(self):
        from js4 import store
        with self.assertRaises(policy.PolicyViolation):
            store.Store(self.tmp / "memory", runs_root=self.runs)
        with self.assertRaises(policy.PolicyViolation):
            store.Store(self.tmp / "runs-evil" / "memory", runs_root=self.runs)


class CommitAfterStale(StoreTestCase):
    """P8 then P8b: re-read, compare what changed, propose again only without overlap."""

    def test_no_overlap_proposes_again_on_the_newer_version(self):
        n, _, sha = self.s.newest()
        # Each writer labels its own source (fixed after the first run: both used "src-1" with different
        # content, and the store refused B's write as relabeling A's source, which is the rule working).
        self.s.propose(n, sha, posting_changes("lever:palantir:p1", "B's", sid="src-B", watcher="B"), "B", {"palantir"}, "rB", "LIVE")
        out = self.s.commit(n, sha, posting_changes("greenhouse:oscar:1", "A's"), "A", {"oscar"}, "rA", "LIVE")
        self.assertEqual(out["result"], "accepted-after-reread")
        final, _ = self.s.load(out["version"])
        self.assertIn("lever:palantir:p1", final["postings"])
        self.assertIn("greenhouse:oscar:1", final["postings"])
        self.assertEqual(out["compare"]["overlap"], [])

    def test_overlap_withdraws_and_writes_nothing(self):
        n, _, sha = self.s.newest()
        self.s.propose(n, sha, posting_changes("greenhouse:oscar:1", "first copy"), "A", {"oscar"}, "rA1", "LIVE")
        out = self.s.commit(n, sha, posting_changes("greenhouse:oscar:1", "second copy"), "A", {"oscar"}, "rA2", "LIVE")
        self.assertEqual(out["result"], "withdrawn")
        self.assertEqual(out["compare"]["overlap"], ["postings/greenhouse:oscar:1"])
        self.assertEqual(self.s.versions(), [0, 1])


class Race(unittest.TestCase):
    """The premortem's triggers, each with two separate processes and a barrier (PLAN.md section 10)."""

    def race(self, workers, impl="real"):
        tmp = pathlib.Path(tempfile.mkdtemp())
        runs = tmp / "runs"
        runs.mkdir()
        subprocess.run([sys.executable, str(WORKER), "init", str(runs)], check=True, cwd=HERE)
        barrier = tmp / "barrier"
        barrier.mkdir()
        procs = [subprocess.Popen([sys.executable, str(WORKER), "race", str(runs), str(barrier), str(len(workers)),
                                   impl, *w], cwd=HERE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
                 for w in workers]
        outs = [p.communicate(timeout=90) for p in procs]
        for p, (o, e) in zip(procs, outs):
            self.assertEqual(p.returncode, 0, e)
        from js4 import store
        s = store.Store(runs / "memory", runs_root=runs)
        n, final, _ = s.newest()
        return [json.loads(o) for o, _ in outs], final, s

    def test_T1_both_read_the_same_version_one_is_rejected_and_both_updates_are_saved(self):
        res, final, s = self.race([["A", "oscar", "greenhouse:oscar:1", "A's"], ["B", "palantir", "lever:palantir:p1", "B's"]])
        self.assertEqual(sorted(r["read_version"] for r in res), [0, 0], "both must read the same version")
        self.assertEqual(sorted(r["result"] for r in res), ["accepted", "accepted-after-reread"])
        self.assertIn("greenhouse:oscar:1", final["postings"])
        self.assertIn("lever:palantir:p1", final["postings"])
        self.assertEqual(s.verify(), [])
        stale = [json.loads(p.read_text()) for p in (s.root / "attempts").iterdir()]
        self.assertEqual(sum(a["result"] == "rejected-stale" for a in stale), 1)

    def test_T2_the_wrong_version_loses_an_update_in_the_same_race(self):
        res, final, _ = self.race([["A", "oscar", "greenhouse:oscar:1", "A's"], ["B", "palantir", "lever:palantir:p1", "B's"]],
                                  impl="wv1")
        kept = {"greenhouse:oscar:1", "lever:palantir:p1"} & set(final["postings"])
        self.assertEqual(len(kept), 1, f"WV1 should lose one watcher's facts; final has {sorted(final['postings'])}")

    def test_T3_the_same_watcher_twice_overlaps_and_the_second_withdraws(self):
        res, final, _ = self.race([["A", "oscar", "greenhouse:oscar:1", "copy 1"], ["A", "oscar", "greenhouse:oscar:1", "copy 2"]])
        self.assertEqual(sorted(r["result"] for r in res), ["accepted", "withdrawn"])
        winner = next(r for r in res if r["result"] == "accepted")["value"]
        self.assertEqual(final["postings"]["greenhouse:oscar:1"]["title"]["value"], winner)


if __name__ == "__main__":
    unittest.main()
