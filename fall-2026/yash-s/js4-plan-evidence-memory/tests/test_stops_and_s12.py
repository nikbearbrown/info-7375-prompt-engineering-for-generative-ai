"""Stop and refusal paths (PLAN §5), and S12 catching planted defects (PLAN §4, §8).
Every listing here is CONSTRUCTED; every check runs on a temporary copy."""
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import helpers
import build_memory_v1 as S0
import pins
import watcher as W

CONFIG = helpers.ROOT / "config" / "watch.json"


class FakeClock:
    def __init__(self):
        self.t, self.slept = 0.0, []

    def __call__(self):
        return self.t

    def sleep(self, s):
        self.slept.append(s)
        self.t += s


def memory_copy(root):
    S0.build(root / "memory")
    return root / "memory"


def listing_from_11_10(drop_first=0):
    g = json.loads((pins.JS2 / pins.RUN_1110 / "raw-greenhouse-anthropic-attempt1-http200.json").read_bytes())
    g["jobs"] = g["jobs"][drop_first:]
    return json.dumps(g).encode()


class Stops(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.base = Path(cls.tmp.name)
        cls.mem = memory_copy(cls.base)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def run_a(self, answers, run_id, clock=None, lookup=None):
        calls = []

        def make_get(policy):
            def get(url, timeout):
                pins.check_url(url)
                calls.append(url)
                if url == pins.LISTING_URLS["anthropic"]:
                    return answers.pop(0)
                return lookup(url) if lookup else {"status": 404, "body": b"{}"}
            return get
        mem = self.base / run_id / "memory"
        shutil.copytree(self.mem, mem)
        clock = clock or FakeClock()
        s, d = W.run_worker("anthropic", run_id, self.base / run_id / "runs", mem, CONFIG, "test", make_get, 20261205,
                            clock=clock, sleep=clock.sleep)
        return s, calls, clock

    def test_a_429_is_not_retried(self):
        s, calls, _ = self.run_a([{"status": 429, "body": b""}], "r429")
        self.assertEqual((s["status"], len(calls)), ("unavailable", 1))
        self.assertIsNone(s["memory_write"])

    def test_a_timeout_is_retried_once_after_the_wait(self):
        s, calls, clock = self.run_a([{"status": None, "error": "timeout"}, {"status": 200, "body": listing_from_11_10()}], "rtimeout")
        self.assertEqual(s["status"], "finished")
        self.assertEqual(clock.slept, [W.BUDGETS["retry_wait"]])

    def test_a_404_listing_fails_and_is_never_counted_as_empty(self):
        s, calls, _ = self.run_a([{"status": 404, "body": b"{}"}], "r404")
        self.assertEqual((s["status"], len(calls)), ("failed", 1))
        self.assertNotIn("new", s["counts"])

    def test_a_listing_redirect_stops_the_run(self):
        s, _, _ = self.run_a([{"status": "redirect", "error": "refusing redirect (301)"}], "rredir")
        self.assertEqual(s["status"], "error")

    def test_a_lookup_redirect_is_unknown(self):
        s, _, _ = self.run_a([{"status": 200, "body": listing_from_11_10(drop_first=3)}], "rlredir",
                             lookup=lambda url: {"status": "redirect", "error": "refusing redirect (302)"})
        self.assertEqual(s["status"], "finished")
        self.assertEqual(s["lookups"]["unknown"], 5)

    def test_the_time_rule_leaves_lookups_not_looked_up(self):
        clock = FakeClock()

        def slow_lookup(url):
            clock.t += 40                     # each lookup takes 40 s of the 180 s budget
            return {"status": 404, "body": b"{}"}
        s, _, _ = self.run_a([{"status": 200, "body": listing_from_11_10(drop_first=10)}], "rtime", clock=clock, lookup=slow_lookup)
        self.assertEqual(s["status"], "finished")
        self.assertGreater(s["lookups"]["not looked up"], 0)
        self.assertEqual(s["lookups"]["gone (lookup)"], 4)            # starts at 0, 40, 80, 120 s; the next would start at 160 > 130

    def test_a_suspicious_drop_is_flagged_and_its_evidence_kept(self):
        s, _, _ = self.run_a([{"status": 200, "body": listing_from_11_10(drop_first=400)}], "rdrop")
        self.assertEqual(s["status"], "finished")
        self.assertTrue(s["suspicious_drop"])
        doc = json.loads((self.base / "rdrop" / "memory" / "postings.json").read_bytes())
        flagged = [f for p in doc["postings"].values() for f in p["facts"] if f.get("flag") == "unconfirmed: suspicious drop"]
        self.assertEqual(len(flagged), 400)

    def test_live_and_seeded_runs_are_kept_apart(self):
        rc = W.main(["--worker", "anthropic", "--run-id", "x", "--mode", "live", "--runs-dir", str(self.base / "elsewhere")])
        self.assertEqual(rc, 2)
        rc = W.main(["--worker", "anthropic", "--run-id", "x", "--mode", "seeded", "--replay", str(self.base)])
        self.assertEqual(rc, 2)                 # seeded may not use runs/ and memory/


class S12CatchesPlantedDefects(unittest.TestCase):
    """Each test plants one defect in a COPY of a good run and expects S12 to name it."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        root = Path(cls.tmp.name)
        cls.mem = memory_copy(root)
        g = json.loads(listing_from_11_10(drop_first=4))
        g["jobs"].append(helpers.greenhouse_job(9900000003))          # CONSTRUCTED new posting, with a pay range
        body = json.dumps(g).encode()
        make_get = lambda policy: (lambda url, timeout: {"status": 200, "body": body} if "content=true" in url
                                   else {"status": 404, "body": b"{}"})
        W.run_worker("anthropic", "good", root / "runs", cls.mem, CONFIG, "test", make_get, 20261205)
        cls.root = root

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def plant_and_check(self, plant):
        with tempfile.TemporaryDirectory() as d:
            runs, mem = Path(d) / "runs", Path(d) / "memory"
            shutil.copytree(self.root / "runs", runs)
            shutil.copytree(self.mem, mem)
            if plant:
                plant(runs / "good" / "anthropic", mem)
            r = subprocess.run([sys.executable, str(helpers.ROOT / "s12_checks.py"), "--run-id", "good", "--runs-dir", str(runs),
                                "--memory-dir", str(mem), "--checks-dir", str(Path(d) / "checks"), "--no-record"],
                               capture_output=True, text=True)
            return r.returncode, r.stdout

    def test_the_good_run_passes(self):
        self.assertEqual(self.plant_and_check(None)[0], 0)

    def test_a_claim_moved_to_another_posting(self):
        def plant(w, mem):
            p = w / "claims.json"
            c = json.loads(p.read_text())
            pay = next(x for x in c["claims"] if x["type"] == "pay" and x["status"] == "stated")
            pay["posting_id"] = "123"
            p.write_text(json.dumps(c))
        rc, out = self.plant_and_check(plant)
        self.assertEqual(rc, 1)
        self.assertIn("which is posting", out)

    def test_a_tampered_raw_file(self):
        def plant(w, mem):
            raw = next(w.glob("raw-*-http200.json"))
            raw.write_bytes(raw.read_bytes() + b" ")
        rc, out = self.plant_and_check(plant)
        self.assertIn("trace sha256", out)

    def test_a_missing_snapshot(self):
        rc, out = self.plant_and_check(lambda w, mem: (mem / "postings.v2.json").unlink())
        self.assertIn("postings.v2.json does not match the write log", out)

    def test_posting_text_outside_quoted_untrusted(self):
        def plant(w, mem):
            n = json.loads((mem / "notes.json").read_text())
            raw = json.loads(next(w.glob("raw-*-http200.json")).read_bytes())
            job = next(j for j in raw["jobs"] if len(j["title"]) >= 25)
            n["notes"].append({"worker": "anthropic", "run": "good", "posting_key": f"anthropic:{job['id']}", "kind": "planted",
                               "comment": job["title"], "quoted_untrusted": {}})
            (mem / "notes.json").write_text(json.dumps(n))
        rc, out = self.plant_and_check(plant)
        self.assertIn("outside quoted_untrusted", out)

    def test_an_incorrect_not_stated_claim(self):
        """PLANTED: the constructed posting states a pay range, but its claim is changed to 'not stated'."""
        def plant(w, mem):
            p = w / "claims.json"
            c = json.loads(p.read_text())
            pay = next(x for x in c["claims"] if x["type"] == "pay" and x["status"] == "stated")
            pay.update(status="not stated", value="no pay range found in the posting text")
            pay["evidence"]["items"] = []
            p.write_text(json.dumps(c))
        rc, out = self.plant_and_check(plant)
        self.assertEqual(rc, 1)
        self.assertIn("pay is claimed 'not stated', but the pay-range block states an amount", out)
        self.assertEqual(out.count("  - "), 1, out)

    def test_a_lookup_outcome_that_contradicts_its_status(self):
        def plant(w, mem):
            p = w / "lookups.json"
            lk = json.loads(p.read_text())
            lk["lookups"][0]["outcome"] = "listed (lookup)"
            p.write_text(json.dumps(lk))
        rc, out = self.plant_and_check(plant)
        self.assertIn("outcome", out)


if __name__ == "__main__":
    unittest.main()
