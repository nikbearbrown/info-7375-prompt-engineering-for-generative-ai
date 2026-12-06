"""Two watchers, two days, end to end on FIXTURES (fake network, fake Claude). Nothing here is a real run."""
import json
import threading
import unittest

from helpers import (ANTHROPIC_HEDGE, ML_TEXT, NOTION_NO, FakeNet, ashby_body, ashby_job, claim, fake_claude,
                     gh_body, gh_job, load_cfg, make_root)

from js4 import edges, summary
from js4.watcher import Watcher

GH = "https://boards-api.greenhouse.io/v1/boards/acme/jobs?content=true"
BAD = "https://boards-api.greenhouse.io/v1/boards/nosuch/jobs?content=true"
AS = "https://api.ashbyhq.com/posting-api/job-board/beta"


def day_tables(day):
    gh1 = [gh_job(1, "ML Engineer", text=ML_TEXT), gh_job(2, "ML Engineer II", text=ML_TEXT), gh_job(3, "Recruiter", text="People work.")]
    as1 = [ashby_job("a1", "AI Engineer", loc="New York, New York", text=NOTION_NO, remote=True, wt="Hybrid"),
           ashby_job("a2", "Designer", text="Design.")]
    if day == 1:
        return {GH: (200, gh_body(gh1)), BAD: (404, b'{"status":404}'), AS: (200, ashby_body(as1))}
    gh2 = [gh1[0], gh1[2], gh_job(4, "Applied AI Engineer", text=ML_TEXT)]      # posting 2 gone, 4 new
    detail = lambda i: f"https://boards-api.greenhouse.io/v1/boards/acme/jobs/{i}?pay_transparency=true"
    t = {GH: (200, gh_body(gh2)), BAD: (404, b'{"status":404}'), AS: (200, ashby_body(as1[:1])),   # a2 gone from Ashby
         detail(1): (200, json.dumps({"id": 1}).encode()), detail(3): (200, json.dumps({"id": 3}).encode())}
    return t       # detail(2) is absent: the fake answers 404, as Greenhouse does for a closed job


def answer(prompt):
    if '"title": "Recruiter"' in prompt:
        return None                                                      # a failed call (review C4)
    if "AI Engineer\", \"location_field\": \"New York" in prompt:
        return claim(loc="New York, New York", remote="hybrid", spons="does-not-sponsor", sq=NOTION_NO, lo=None, hi=None)
    return claim(spons="sponsors", sq="We do sponsor visas!")            # the C1 mistake, on purpose


def run_day(root, run, day, hold=None, lww=False):
    cfg = load_cfg(root)
    net = FakeNet(day_tables(day))
    ws = [Watcher(root, run, n, cfg, mode="live", fetch=net, call_claude=fake_claude(answer), sleep=lambda s: None,
                  hold_writes=(hold == n), check_version=not lww) for n in ("W-GH", "W-AS")]
    out, ts = {}, []
    for w in ws:
        t = threading.Thread(target=lambda w=w: out.__setitem__(w.name, w.run()))
        ts.append(t); t.start()
    for t in ts:
        t.join(30)
    return out, net


class TwoDays(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = make_root()
        cls.d1, _ = run_day(cls.root, "2026-11-30T00-00-00Z-fx1", 1)
        cls.d2, cls.net2 = run_day(cls.root, "2026-11-30T00-00-01Z-fx2", 2, hold="W-AS")
        cls.mem = json.loads((cls.root / "state/memory.json").read_text())

    def test_bad_board_is_an_error_not_zero(self):
        b = next(x for x in self.d1["W-GH"]["boards"] if x["board"] == "greenhouse/nosuch")
        self.assertEqual((b["result"], b["postings"]), ("error", None))

    def test_day1_is_a_baseline(self):
        d = json.loads((self.root / "runs/2026-11-30T00-00-00Z-fx1/W-GH/diff.json").read_text())
        self.assertTrue(d["boards"]["greenhouse/acme"]["baseline"])

    def test_fresh_is_not_true_gone_after_404(self):
        st = self.mem["postings"]["greenhouse/acme/2"]["facts"]["status"]
        self.assertEqual((st["value"], st["source"]["kind"], st["source"]["http_status"]), ("gone", "detail-get", 404))

    def test_ashby_gone_by_list_recheck_is_labelled(self):
        st = self.mem["postings"]["ashby/beta/a2"]["facts"]["status"]
        self.assertEqual((st["value"], st["source"]["kind"]), ("gone", "list-recheck"))

    def test_new_posting_found(self):
        d = json.loads((self.root / "runs/2026-11-30T00-00-01Z-fx2/W-GH/diff.json").read_text())
        self.assertEqual(d["boards"]["greenhouse/acme"]["new"], ["4"])

    def test_p1_stale_write_rejected_then_re_merged_all_boards_kept(self):
        mw = self.d2["W-AS"]["memory_write"]
        self.assertEqual(mw["attempts"][0]["result"], "rejected: stale")
        self.assertEqual(mw["result"], "written")
        self.assertEqual(set(self.mem["boards"]), {"greenhouse/acme", "ashby/beta"})

    def test_c1_wrong_sponsors_claim_is_never_stored(self):
        for k, p in self.mem["postings"].items():
            f = p["facts"].get("sponsorship_claim_checked")
            if f:
                self.assertNotEqual(f["value"]["value"], "sponsors", k)

    def test_failed_call_is_not_not_stated(self):
        self.assertGreaterEqual(self.d1["W-GH"]["call_failed"], 1)
        self.assertNotIn("sponsorship_claim_checked", self.mem["postings"]["greenhouse/acme/3"]["facts"])

    def test_every_fact_has_a_source(self):
        for p in self.mem["postings"].values():
            for f in p["facts"].values():
                self.assertIn(f["source"]["kind"], ("board-list", "board-list-REPLAYED", "detail-get", "list-recheck", "claude-claim-checked", "human"))

    def test_summary_check_passes_and_catches_a_planted_number(self):
        rd = self.root / "runs/2026-11-30T00-00-01Z-fx2"
        facts = summary.facts_from_reports(rd)
        text = summary.render(rd.name, facts, "live")
        self.assertTrue(summary.check(self.root, rd, text, None)["pass"])
        planted = text.replace("- `greenhouse/acme.postings`: 3", "- `greenhouse/acme.postings`: 99")
        self.assertNotEqual(planted, text)
        res = summary.check(self.root, rd, planted, None)
        self.assertFalse(res["pass"])
        bad = [r for r in res["summary_rows"] if not r["pass"]]
        self.assertEqual((bad[0]["claimed"], bad[0]["recomputed"]), (99, 3))
        self.assertFalse(summary.check(self.root, rd, text, "The watcher saw 42 postings.")["pass"])

    def test_edges_verify_on_fixture_runs(self):
        rd = self.root / "runs/2026-11-30T00-00-01Z-fx2"
        res = edges.verify(self.root, rd)
        watcher_edges = [e for e in res["edges"] if e["edge"].startswith("W-")]
        self.assertTrue(all(e["pass"] for e in watcher_edges), [e for e in watcher_edges if not e["pass"]])


class OldReplayAfterNewerDay(unittest.TestCase):
    def test_replaying_an_older_list_cannot_overwrite_newer_facts(self):
        """Fact-time rule (PLAN §4 rule 2): day 1's list replayed AFTER day 2 is version-fresh but observation-stale."""
        from js4.store import Store
        root = make_root()
        run_day(root, "2026-11-30T00-00-00Z-a", 1)
        run_day(root, "2026-11-30T00-00-01Z-b", 2)
        cfg = load_cfg(root)
        old = {k: v for k, v in day_tables(1).items()}
        net = FakeNet(old)
        w = Watcher(root, "2026-11-30T00-00-02Z-c", "W-GH", cfg, mode="live", fetch=net, call_claude=None, sleep=lambda s: None)
        w.s2_fetch_orig = w.s2_fetch
        def older():
            res = w.s2_fetch_orig()
            w.mode = "replay"                                         # as a real replay: no live liveness checks
            for r in res:
                r["observed_at"] = "2026-01-01T00:00:00Z"            # this list is older than everything in memory
                r["source_kind"] = "board-list-REPLAYED"
            return res
        w.s2_fetch = older
        rep = w.run()
        mem = json.loads((root / "state/memory.json").read_text())
        self.assertEqual(mem["postings"]["greenhouse/acme/2"]["facts"]["status"]["value"], "gone")   # not resurrected
        self.assertEqual(mem["postings"]["greenhouse/acme/4"]["facts"]["status"]["value"], "listed")  # not marked missing by an old list
        self.assertGreater(rep["memory_write"]["refused_older_facts"], 0)


class LastWriterWins(unittest.TestCase):
    def test_p1_without_the_version_check_loses_greenhouse(self):
        root = make_root()
        run_day(root, "2026-11-30T00-00-00Z-lww", 1, hold="W-AS", lww=True)
        mem = json.loads((root / "state/memory.json").read_text())
        self.assertEqual(set(mem["boards"]), {"ashby/beta"})


if __name__ == "__main__":
    unittest.main()
