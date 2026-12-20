"""JS4 memory and its revision rule (PLAN.md section 7, stops R1, R2, R4). CONSTRUCTED states in temporary folders."""
import json
import os
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

from agent.policy import Policy, PolicyRefused
from agent4 import common, memory

HOSTS = ["boards-api.greenhouse.io", "api.lever.co", "api.ashbyhq.com"]


def tmp_policy():
    d = Path(tempfile.mkdtemp(prefix="js4-mem-"))
    return d, Policy(root=d, hosts=HOSTS, write_dirs=common.WRITE_DIRS)


def posting(value="listed"):
    f = common.fact(value, "https://boards-api.greenhouse.io/v1/boards/x/jobs", "2026-12-05T00:00:00Z", "board list, run T")
    return {"board": "greenhouse:x", "id": "1", "url": "u", "history": [],
            "facts": {"title": {**f, "value": "Engineer"}, "location": {**f, "value": "Remote"}, "status": f, "published_at": None}}


class VersionedWrite(unittest.TestCase):
    def setUp(self):
        self.root, self.pol = tmp_policy()
        self.mem = self.root / "memory"
        state = memory.empty_state("seed", "2026-12-05T00:00:00Z")
        state["postings"]["greenhouse:x:1"] = posting()
        memory.write_next(self.pol, self.mem, 0, state, "seed")

    def test_first_write_is_version_1_and_readers_take_the_highest(self):
        n, state = memory.read_latest(self.mem)
        self.assertEqual((n, state["version"], state["written_by"]), (1, 1, "seed"))

    def test_two_writers_that_read_the_same_version_one_is_rejected(self):
        n, state = memory.read_latest(self.mem)
        memory.write_next(self.pol, self.mem, n, state, "A")
        with self.assertRaises(memory.StaleWrite) as e:
            memory.write_next(self.pol, self.mem, n, state, "B")
        self.assertIn("write rejected: version 2 exists", str(e.exception))
        self.assertEqual(memory.read(self.mem, 2)["written_by"], "A")  # B did not overwrite A
        self.assertEqual(memory.versions(self.mem), [1, 2])
        self.assertEqual([p.name for p in self.mem.iterdir() if p.name.startswith(".tmp")], [])  # B's temp file removed

    def test_crash_before_link_leaves_no_half_version(self):
        """In-process version of the premortem: the writer dies between the temp file and its version name."""
        before = common.sha256_file(memory.path_of(self.mem, 1))
        n, state = memory.read_latest(self.mem)

        def die(tmp):
            raise KeyboardInterrupt("killed here")
        with self.assertRaises(KeyboardInterrupt):
            memory.write_next(self.pol, self.mem, n, state, "B", pause_before_link=die)
        self.assertEqual(memory.versions(self.mem), [1])
        self.assertEqual(common.sha256_file(memory.path_of(self.mem, 1)), before)
        self.assertEqual(memory.read_latest(self.mem)[0], 1)
        self.assertEqual(len([p for p in self.mem.iterdir() if p.name.startswith(".tmp-B-")]), 1)

    def test_real_sigkill_during_the_pause(self):
        """A real child process, really killed with SIGKILL while it waits before the link (premortem, offline)."""
        before = common.sha256_file(memory.path_of(self.mem, 1))
        child = f"""
import sys, time
sys.path.insert(0, {str(common.ROOT)!r})
from pathlib import Path
from agent.policy import Policy
from agent4 import common, memory
root = Path({str(self.root)!r})
pol = Policy(root=root, hosts={HOSTS!r}, write_dirs=common.WRITE_DIRS)
n, state = memory.read_latest(root / "memory")
def pause(tmp):
    (root / "runs").mkdir(exist_ok=True)
    (root / "runs" / "paused.txt").write_text(Path(tmp).name)
    time.sleep(30)
memory.write_next(pol, root / "memory", n, state, "B", pause_before_link=pause)
"""
        p = subprocess.Popen([sys.executable, "-c", child])
        marker = self.root / "runs" / "paused.txt"
        for _ in range(100):
            if marker.exists():
                break
            time.sleep(0.1)
        self.assertTrue(marker.exists(), "the child never reached the pause")
        os.kill(p.pid, signal.SIGKILL)
        p.wait()
        self.assertEqual(p.returncode, -signal.SIGKILL)
        self.assertEqual(memory.versions(self.mem), [1])                      # 1. no half version
        self.assertEqual(common.sha256_file(memory.path_of(self.mem, 1)), before)  # 2. same bytes
        n, state = memory.read_latest(self.mem)                               # 3. the next S1 passes
        self.assertEqual((n, memory.validate(state, n)), (1, []))
        self.assertTrue((self.mem / marker.read_text()).exists())             # 4. temp file left, not read

    def test_r1_corrupt_newest_version_stops(self):
        memory.path_of(self.mem, 2).write_text("{not json", encoding="utf-8")
        with self.assertRaises(memory.MemoryUnreadable) as e:
            memory.read_latest(self.mem)
        self.assertIn("stopped: memory unreadable", str(e.exception))

    def test_r1_version_field_must_match_the_file_name(self):
        state = json.loads(memory.path_of(self.mem, 1).read_text())
        memory.path_of(self.mem, 2).write_text(json.dumps({**state, "version": 7}), encoding="utf-8")
        with self.assertRaises(memory.MemoryUnreadable):
            memory.read_latest(self.mem)

    def test_a_fact_without_its_source_is_refused(self):
        state = json.loads(memory.path_of(self.mem, 1).read_text())
        state["postings"]["greenhouse:x:1"]["facts"]["status"]["source_url"] = ""
        self.assertTrue(any("no source" in p for p in memory.validate(state, 1)))

    def test_temp_files_and_the_people_copy_are_not_versions(self):
        (self.mem / ".tmp-A-1-abc").write_text("x")
        (self.mem / "state.json").exists()
        self.assertEqual(memory.versions(self.mem), [1])


class AgentCannotWriteItsOwnRules(unittest.TestCase):
    def test_config_is_refused(self):
        pol = common.policy()
        for path in ("config/budgets.json", "config/claude.json", "plan.json", "PLAN.md"):
            with self.assertRaises(PolicyRefused, msg=path):
                pol.check_write(common.ROOT / path)

    def test_memory_runs_and_evidence_are_allowed(self):
        pol = common.policy()
        for d in ("memory", "runs", "evidence"):
            pol.check_write(common.ROOT / d / "x.json")


if __name__ == "__main__":
    unittest.main()
