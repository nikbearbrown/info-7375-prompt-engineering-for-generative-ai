"""S0 plan check and the versioned store (PLAN.md v2 sections 3, 5, 7). Written before earlybird/plan.py and store.py."""
import copy
import json
import tempfile
import threading
import unittest
from pathlib import Path

from fixtures import PROJECT
from earlybird import gate, plan, store


def real_plan():
    return plan.extract((PROJECT / "PLAN.md").read_text(encoding="utf-8"))


def check(p, boards=10):
    return plan.check(p, boards, plan.GRANTED, gate.limits())


class PlanCheck(unittest.TestCase):
    def test_real_plan_is_acyclic_and_runnable(self):
        r = check(real_plan())
        self.assertEqual(r["errors"], [])
        self.assertEqual(r["order"][0], "S0")
        self.assertEqual(r["order"].index("S10") < r["order"].index("S11"), True)
        self.assertEqual(r["order"].index("S11") < r["order"].index("S12"), True)  # optional input memory_committed

    def test_last_json_block_wins(self):
        self.assertIn("S12", [s["id"] for s in real_plan()["steps"]])  # v1 stops at S11 without S12-as-report

    def test_cycle_is_refused(self):
        p = real_plan()
        next(s for s in p["steps"] if s["id"] == "S0")["needs"] = ["S12"]
        self.assertTrue(any("cycle" in e for e in check(p)["errors"]))

    def test_input_nobody_produces(self):
        p = real_plan()
        next(s for s in p["steps"] if s["id"] == "S4")["inputs"].append("ghost_artifact")
        self.assertTrue(any("ghost_artifact" in e for e in check(p)["errors"]))

    def test_acyclic_but_not_runnable_producer_is_not_an_ancestor(self):
        # S6 reads gone_evidence, which S5 produces, but S6 does not depend on S5: a valid order exists, the run is still wrong.
        p = real_plan()
        next(s for s in p["steps"] if s["id"] == "S6")["inputs"].append("gone_evidence")
        r = check(p)
        self.assertFalse(any("cycle" in e for e in r["errors"]))
        self.assertTrue(any("gone_evidence" in e and "S6" in e for e in r["errors"]))

    def test_permission_not_granted(self):
        p = real_plan()
        next(s for s in p["steps"] if s["id"] == "S3")["perms"].append("net-post")
        self.assertTrue(any("net-post" in e for e in check(p)["errors"]))

    def test_budget_worst_case_not_nominal(self):
        p = real_plan()
        self.assertTrue(any("worst case" in e for e in check(p, boards=14)["errors"]))  # 14*2+10 > 32

    def test_plan_budgets_must_equal_gate_constants(self):
        p = real_plan()
        p["budgets"]["requests"] = 33
        self.assertTrue(any("gate" in e for e in check(p)["errors"]))

    def test_duplicate_id_and_unknown_need(self):
        p = real_plan()
        p["steps"].append(copy.deepcopy(p["steps"][0]))
        p["steps"][1]["needs"] = ["S99"]
        errs = " ".join(check(p)["errors"])
        self.assertIn("duplicate", errs)
        self.assertIn("S99", errs)


class StoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "memory.json"

    def tearDown(self):
        self.tmp.cleanup()

    def test_missing_file_is_version_zero(self):
        v, data = store.Store(self.path, "t/1", {"items": []}).read()
        self.assertEqual((v, data), (0, {"items": []}))

    def test_write_bumps_version_and_persists(self):
        s = store.Store(self.path, "t/1", {"items": []})
        self.assertEqual(s.write(0, {"items": [1]}), 1)
        self.assertEqual(s.write(1, {"items": [1, 2]}), 2)
        on_disk = json.loads(self.path.read_text())
        self.assertEqual((on_disk["schema"], on_disk["version"], on_disk["items"]), ("t/1", 2, [1, 2]))

    def test_stale_write_is_rejected_and_file_unchanged(self):
        s = store.Store(self.path, "t/1", {"items": []})
        s.write(0, {"items": ["a"]})
        s.write(1, {"items": ["a", "b"]})
        with self.assertRaises(store.StaleWrite) as cm:
            s.write(1, {"items": ["stale"]})  # caller still believes the file is version 1
        self.assertEqual((cm.exception.expected, cm.exception.actual), (1, 2))
        self.assertEqual(s.read()[1]["items"], ["a", "b"])

    def test_update_retries_once_by_rereading(self):
        s = store.Store(self.path, "t/1", {"items": []})
        seen = []

        def intruder():  # a second writer sneaks in between our read and our write, once
            if not seen:
                seen.append(1)
                store.Store(self.path, "t/1", {"items": []}).write(0, {"items": ["other"]})

        s.before_write = intruder
        out = s.update(lambda d, v: {"items": d["items"] + ["mine"]}, retries=1)
        self.assertEqual((out["attempts"], out["version"]), (2, 2))
        self.assertEqual(s.read()[1]["items"], ["other", "mine"])

    def test_update_gives_up_after_retries(self):
        s = store.Store(self.path, "t/1", {"items": []})
        n = []

        def always():
            n.append(1)
            store.Store(self.path, "t/1", {"items": []}).write(len(n) - 1, {"items": [len(n)]})

        s.before_write = always
        with self.assertRaises(store.StaleWrite):
            s.update(lambda d, v: {"items": d["items"] + ["mine"]}, retries=1)

    def test_update_returning_none_writes_nothing(self):
        s = store.Store(self.path, "t/1", {"items": []})
        s.write(0, {"items": [1]})
        out = s.update(lambda d, v: None)
        self.assertEqual((out["changed"], out["version"]), (False, 1))

    def test_stale_lock_is_broken_fresh_lock_is_not(self):
        now = [1000.0]
        s = store.Store(self.path, "t/1", {"items": []}, lock_timeout=60, clock=lambda: now[0], lock_wait=0.2)
        lock = Path(str(self.path) + ".lock")
        lock.write_text(json.dumps({"pid": 1, "time": 1000.0 - 61}))
        s.write(0, {"items": [1]})  # lock was 61 s old: broken, reported
        self.assertEqual(s.broken_locks, 1)
        lock.write_text(json.dumps({"pid": 1, "time": now[0] - 5}))
        with self.assertRaises(store.LockBusy):
            s.write(1, {"items": [2]})

    def test_two_threads_never_lose_an_update(self):
        N = 40
        stores = [store.Store(self.path, "t/1", {"items": []}) for _ in range(2)]

        def worker(st, tag):
            for i in range(N):
                st.update(lambda d, v: {"items": d["items"] + [f"{tag}{i}"]}, retries=50)

        ts = [threading.Thread(target=worker, args=(stores[0], "a")), threading.Thread(target=worker, args=(stores[1], "b"))]
        [t.start() for t in ts]
        [t.join() for t in ts]
        v, data = stores[0].read()
        self.assertEqual(len(data["items"]), 2 * N)
        self.assertEqual(v, 2 * N)


if __name__ == "__main__":
    unittest.main()
