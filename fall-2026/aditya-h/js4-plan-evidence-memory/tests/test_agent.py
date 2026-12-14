"""Agent-level tests added after the first live run (2026-12-06 22:09 EST) failed: worker A hit a policy
refusal and worker B then hung at the race barrier for its full timeout. Written before the fix."""
import pathlib
import tempfile
import threading
import time
import unittest

import agent
import memory


def post(i, board):
    return {"key": board, "id": f"{board}:{i}", "title": "Data Scientist", "text": "You will analyze data.",
            "location_name": "New York", "us_office": True, "published": "2026-12-05T00:00:00Z", "url": "u"}


class WorkerFailure(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.mem = pathlib.Path(self.tmp.name) / "state.json"
        self.orig = (agent.MEM, agent.collect)
        agent.MEM = self.mem
        memory.write_cas(self.mem, {"postings": {"greenhouse/stripe:1": {
            "status": "live", "first_seen": "x", "last_seen": "x", "last_checked_run": "d1", "seeded": True,
            "reappeared": False, "source": {"run": "d1", "file": "f", "sha256": "s"}}}, "notes": []}, 0)

    def tearDown(self):
        agent.MEM, agent.collect = self.orig
        self.tmp.cleanup()

    def test_policy_refusal_in_one_worker_stops_both_fast_and_nothing_is_written(self):
        def fake_collect(board, run_dir, policy, budget, trace, worker, t0):
            if worker == "A":
                raise PermissionError("query not allowed")
            return {"posts": [post(1, board)], "raw": "raw/x.json", "sha": "s"}, None
        agent.collect = fake_collect
        snap = memory.load(self.mem)
        run_dir = pathlib.Path(self.tmp.name) / "run"
        trace = agent.Trace(run_dir / "trace.jsonl")
        barrier, stop = threading.Barrier(2, timeout=30), threading.Event()
        out = {}

        def go(w, boards):
            try:
                out[w] = agent.worker(w, boards, snap, run_dir, "r", agent.Budget(), trace, False, barrier, stop=stop)
            except Exception as e:  # noqa: BLE001
                out[w] = e

        t0 = time.monotonic()
        ts = [threading.Thread(target=go, args=("A", ["greenhouse/stripe"])),
              threading.Thread(target=go, args=("B", ["ashby/openai"]))]
        [t.start() for t in ts]
        [t.join(20) for t in ts]
        self.assertLess(time.monotonic() - t0, 10, "worker B hung at the barrier")
        self.assertIsInstance(out["A"], PermissionError)
        self.assertEqual(out["B"]["s8"]["outcome"], "not written: run stopped (another worker hit a run error)")
        self.assertEqual(memory.load(self.mem)["version"], 1)

    def test_greenhouse_url_has_one_query(self):
        from jobwatch2 import ats
        self.assertEqual(agent.board_url("greenhouse/stripe").count("?"), 1)
        self.assertEqual(agent.board_url("greenhouse/stripe"), ats.url("greenhouse", "stripe"))


if __name__ == "__main__":
    unittest.main()


class S7IndependentRecount(unittest.TestCase):
    """Added after the final TA check: exercise the agent's S7 recount path, not only recount.board_counts."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.mem = pathlib.Path(self.tmp.name) / "state.json"
        self.orig = (agent.MEM, agent.collect)
        agent.MEM = self.mem
        memory.write_cas(self.mem, {"postings": {f"lever/palantir:{i}": {
            "status": "live", "first_seen": "x", "last_seen": "x", "last_checked_run": "d1", "seeded": True,
            "reappeared": False, "source": {"run": "d1", "file": "f", "sha256": "s"}} for i in (1, 2)}, "notes": []}, 0)
        self.run_dir = pathlib.Path(self.tmp.name) / "run"

    def tearDown(self):
        agent.MEM, agent.collect = self.orig
        self.tmp.cleanup()

    def go(self, raw_ids):
        import json as _j
        raw = self.run_dir / "raw" / "lever__palantir.json"
        raw.parent.mkdir(parents=True, exist_ok=True)
        raw.write_text(_j.dumps([{"id": i, "text": "Data Scientist"} for i in raw_ids]))

        def fake_collect(board, run_dir, policy, budget, trace, worker, t0):
            return {"posts": [post(i, board) for i in (1, 3)], "raw": "raw/lever__palantir.json", "sha": "s"}, None
        agent.collect = fake_collect
        snap = memory.load(self.mem)
        return agent.worker("B", ["lever/palantir"], snap, self.run_dir, "r", agent.Budget(),
                            agent.Trace(self.run_dir / "trace.jsonl"), False)

    def test_recount_agrees_and_memory_is_written(self):
        r = self.go([1, 3])
        self.assertEqual(r["s7"]["status"], "pass")
        self.assertEqual(memory.load(self.mem)["version"], 2)

    def test_recount_disagreement_fails_s7_and_blocks_the_write(self):
        r = self.go([1, 2, 3, 4])   # the saved raw file disagrees with what the diff was given
        self.assertEqual(r["s7"]["status"], "fail")
        self.assertEqual(r["s8"]["outcome"], "not written: S7 failed")
        self.assertEqual(memory.load(self.mem)["version"], 1)
