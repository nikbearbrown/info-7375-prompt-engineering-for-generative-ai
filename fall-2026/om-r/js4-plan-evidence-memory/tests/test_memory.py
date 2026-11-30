"""js4.memory.apply_run: memory v + one run's fetch + its check rows -> memory
v+1 content. JS2's state format per board, plus provenance on every fact."""
import unittest

from js4 import memory

SRC0 = {"run": "R0", "at": "2026-01-01T00:00:00+00:00"}
SRC1 = {"run": "R1", "at": "2026-01-02T00:00:00+00:00"}


def fetch(**boards):
    return {b: {"status": "ok", "ids": ids, "evidence_files": {f"evidence/{b}.json": "sha"}, "titles": {}}
            for b, ids in boards.items()}


class Apply(unittest.TestCase):
    def test_first_run_is_baseline_and_every_fact_has_a_source(self):
        m = memory.apply_run(None, fetch(gitlab=[1, 2]), [], SRC0)
        b = m["boards"]["gitlab"]
        self.assertEqual((b["seen_ids"], b["last_fetch_ids"]), ([1, 2], [1, 2]))
        self.assertTrue(b["runs"][0]["baseline"])
        self.assertEqual(b["runs"][0]["new_ids"], [])
        for f in m["postings"].values():
            for k in ("first_seen", "status_source"):
                self.assertEqual(set(f[k]) >= {"run", "check", "at", "evidence_file"}, True, (k, f[k]))
        self.assertEqual(memory.unsourced_facts(m), [])

    def test_second_run_new_removed_and_gone_from_live_check(self):
        m0 = memory.apply_run(None, fetch(gitlab=[1, 2]), [], SRC0)
        rows = [{"check": "live", "board": "gitlab", "id": 1, "result": "live"},
                {"check": "live", "board": "gitlab", "id": 2, "result": "gone", "detail": "absent"}]
        m1 = memory.apply_run(m0, fetch(gitlab=[1, 3]), rows, SRC1)
        run = m1["boards"]["gitlab"]["runs"][-1]
        self.assertEqual((run["new_ids"], run["removed_ids"], run["baseline"]), ([3], [2], False))
        self.assertEqual(m1["boards"]["gitlab"]["seen_ids"], [1, 2, 3])
        gone = m1["postings"]["gitlab:2"]
        self.assertEqual(gone["status"], "gone")
        self.assertEqual(gone["status_source"]["run"], "R1")
        self.assertEqual(gone["status_source"]["check"], "live")
        self.assertEqual(gone["first_seen"]["run"], "R0")
        self.assertEqual(m1["postings"]["gitlab:1"]["last_seen_live"]["run"], "R1")

    def test_cannot_verify_keeps_old_status_and_old_timestamp(self):
        m0 = memory.apply_run(None, fetch(gitlab=[1]), [], SRC0)
        f = {"gitlab": {"status": "failed", "error": "HTTPError 503", "ids": set(), "evidence_files": {}, "titles": {}}}
        rows = [{"check": "live", "board": "gitlab", "id": 1, "result": "cannot_verify", "detail": "503"}]
        m1 = memory.apply_run(m0, f, rows, SRC1)
        p = m1["postings"]["gitlab:1"]
        self.assertEqual(p["status"], "live")
        self.assertEqual(p["status_source"]["run"], "R0")
        self.assertEqual(p["last_check"]["result"], "cannot_verify")
        self.assertEqual(m1["boards"]["gitlab"]["last_fetch_ids"], [1])  # failed fetch never updates state

    def test_returning_id_is_live_again_not_new(self):
        m0 = memory.apply_run(None, fetch(gitlab=[1, 2]), [], SRC0)
        m1 = memory.apply_run(m0, fetch(gitlab=[1]), [{"check": "live", "board": "gitlab", "id": 2, "result": "gone"}], SRC1)
        m2 = memory.apply_run(m1, fetch(gitlab=[1, 2]), [{"check": "live", "board": "gitlab", "id": 2, "result": "gone"}],
                              {"run": "R2", "at": "x"})
        # Rows for check 1 cover only postings memory lists as LIVE; 2 was gone, so the row above is ignored.
        self.assertEqual(m2["postings"]["gitlab:2"]["status"], "live")
        self.assertEqual(m2["boards"]["gitlab"]["runs"][-1]["new_ids"], [])

    def test_unsourced_fact_is_detected(self):
        m = memory.apply_run(None, fetch(gitlab=[1]), [], SRC0)
        del m["postings"]["gitlab:1"]["first_seen"]["run"]
        self.assertEqual(memory.unsourced_facts(m), ["gitlab:1.first_seen"])

    def test_int_and_str_ids_stay_distinct(self):
        m = memory.apply_run(None, fetch(gitlab=[5], palantir=["5"]), [], SRC0)
        self.assertIn("gitlab:5", m["postings"])
        self.assertEqual(m["postings"]["palantir:5"]["id"], "5")
        self.assertEqual(m["postings"]["gitlab:5"]["id"], 5)
