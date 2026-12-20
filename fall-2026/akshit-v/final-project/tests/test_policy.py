"""TC-45 .. TC-48, TC-50, TC-51: the allow-lists, writes, EDGAR use and personal data."""
import io
import json
import shutil
import tempfile
import unittest
import urllib.parse
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

from sponsorscout import __main__ as cli, ats, formd, mask, names, policy, util
from sponsorscout.budget import Budget, StopRun
from sponsorscout.http import Http
from tests.helpers import CANARY, Env, FakeTransport, company, gh_routes, known_gh, lca_row


def http_for(stage, sec=None):
    t, logged, clock = FakeTransport(), [], util.FakeClock()
    h = Http(stage, t, Budget(clock), lambda kind, **kw: logged.append((kind, kw)), clock, sec_user_agent=sec)
    return h, t, logged


class AllowLists(unittest.TestCase):
    def assert_refused(self, stage, method, url, sec=None):
        h, t, logged = http_for(stage, sec)
        with self.assertRaises(StopRun) as cm:
            h.request(method, url)
        self.assertEqual(cm.exception.reason, "permission-denied")
        self.assertEqual(t.calls, [], "refused before sending")
        self.assertEqual(logged[0][0], "permission-denied")

    def test_TC45_refused_before_sending(self):
        self.assert_refused("fetch", "GET", "https://www.dol.gov/agencies/eta/foreign-labor/performance")
        self.assert_refused("fetch", "POST", "https://boards-api.greenhouse.io/v1/boards/alder/jobs")
        self.assert_refused("verdict", "GET", "https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany", sec="T t@example.org")
        self.assert_refused("verdict", "GET", "https://boards-api.greenhouse.io/v1/boards/alder")
        for stage in ("decide", "replay", "g0"):
            for url in ("https://boards-api.greenhouse.io/v1/boards/alder", "https://efts.sec.gov/LATEST/search-index?q=x"):
                self.assert_refused(stage, "GET", url, sec="T t@example.org")

    def test_TC45_archives_get_allowed_in_stage_3(self):
        h, t, logged = http_for("verdict", sec="T t@example.org")
        h.get("https://www.sec.gov/Archives/edgar/data/1234567/000123456726000001/primary_doc.xml")
        self.assertEqual(len(t.calls), 1)

    def test_TC45_llm_jobs_and_gates_per_stage(self):
        with self.assertRaises(policy.PermissionDenied):
            policy.check_llm("verdict", "alias")
        with self.assertRaises(policy.PermissionDenied):
            policy.check_llm("decide", "second_opinion")
        with self.assertRaises(policy.PermissionDenied):
            policy.check_gate("fetch", "G1")

    def test_TC45_a_refusal_stops_the_stage_and_is_logged(self):
        env = Env()
        self.addCleanup(env.__exit__)
        env.g0()
        with mock.patch.dict(ats.PROBE, {"greenhouse": "https://www.dol.gov/{slug}"}):
            self.assertEqual(env.fetch([company("Alder")]), "permission-denied")
        self.assertFalse(any("dol.gov" in u for u in env.transport.calls))
        self.assertTrue(any(e["kind"] == "permission-denied" for e in util.read_jsonl(env.run.path("run_log.jsonl"))))

    def test_TC46_writes_outside_out_are_refused(self):
        tmp = Path(tempfile.mkdtemp(prefix="ss-pol-"))
        self.addCleanup(shutil.rmtree, tmp, True)
        out = tmp / "out"
        for target in (tmp / "elsewhere.txt", out / ".." / "escape.txt", out):
            with self.assertRaises(policy.PermissionDenied):
                util.write_bytes(target, b"x", out)
        self.assertFalse((tmp / "elsewhere.txt").exists())
        self.assertFalse((tmp / "escape.txt").exists())

    def test_a_briefly_locked_file_is_retried(self):
        """live-1/live-2: Windows held manifest.json open for a moment and os.replace failed."""
        tmp = Path(tempfile.mkdtemp(prefix="ss-lock-"))
        self.addCleanup(shutil.rmtree, tmp, True)
        real, calls = util.os.replace, []

        def flaky(a, b):
            calls.append(1)
            if len(calls) < 3:
                raise PermissionError(5, "Access is denied")
            return real(a, b)
        with mock.patch.object(util.os, "replace", side_effect=flaky), mock.patch.object(util, "RETRY_SLEEP", 0):
            util.write_bytes(tmp / "out" / "manifest.json", b"{}", tmp / "out")
        self.assertEqual((tmp / "out" / "manifest.json").read_bytes(), b"{}")
        self.assertEqual(len(calls), 3)
        self.assertEqual([f.name for f in (tmp / "out").iterdir()], ["manifest.json"])   # no temp file left

    def test_a_crash_is_written_to_the_run_log(self):
        env = Env()
        self.addCleanup(env.__exit__)
        env.g0()
        real, n = util.os.replace, []

        def locked_after_setup(a, b):          # like live-2: the first saves work, a later one is locked
            n.append(1)
            if len(n) > 4:
                raise PermissionError(5, "Access is denied")
            return real(a, b)
        with mock.patch.object(util, "RETRIES", 1), mock.patch.object(util.os, "replace", side_effect=locked_after_setup):
            with self.assertRaises(PermissionError):
                env.fetch([company("Alder")])
        crashes = [e for e in util.read_jsonl(env.run.path("run_log.jsonl")) if e["kind"] == "crash"]
        self.assertTrue(crashes and "PermissionError" in crashes[0]["error"])


NETWORK_JOBS = [{"title": "Senior Data Engineer"}]


def efts_body(name, date, cik="0001234567"):
    return json.dumps({"hits": {"hits": [{"_id": f"{cik}-26-000001:primary_doc.xml", "_source": {
        "form": "D", "display_names": [f"{name}  (CIK {cik})"], "ciks": [cik], "file_date": date,
        "adsh": f"{cik}-26-000001"}}]}}).encode()


def search_url(name):
    return formd.SEARCH.format(q=urllib.parse.quote(f'"{names.norm_name(name).title()}"'))


class Edgar(unittest.TestCase):
    def network_env(self, companies, boards, lca_rows, sec, extra=None):
        env = Env()
        self.addCleanup(env.__exit__)
        known, routes = {}, dict(extra or {})
        for name, slug, jobs in boards:
            known.update(known_gh(name, slug))
            routes.update(gh_routes(slug, name, jobs))
        env.g0()
        env.fetch([company(n) for n in companies], lca_rows, known, routes)
        env.decide()
        self.assertEqual(env.verdict(sec=sec), "done")
        return env

    def test_TC47_unset_vs_set(self):
        args = (["Alder Analytics"], [("Alder Analytics", "alder", NETWORK_JOBS)], [lca_row("Alder Analytics, Inc.")])
        off = self.network_env(*args, sec=None)
        self.assertFalse(any(h in u for u in off.transport.calls for h in policy.SEC_HOSTS))
        self.assertEqual(off.card("Alder Analytics")["funding"], "funding: not checked")
        ua = "Test Person test@example.org"
        on = self.network_env(*args, sec=ua, extra={search_url("Alder Analytics"): (200, efts_body("Alder Analytics, Inc.", "2026-03-01"))})
        self.assertTrue(any("efts.sec.gov" in u for u in on.transport.calls))
        self.assertIn(ua, [h.get("User-Agent") for h in on.transport.headers])
        strip = lambda e: {k: (v["verdict"], v["rule"]) for k, v in e.verdicts().items()}
        self.assertEqual(strip(off), strip(on))
        for f in on.out.rglob("*"):
            if f.is_file():
                self.assertNotIn(b"test@example.org", f.read_bytes(), f)
                self.assertNotIn(b"Test Person", f.read_bytes(), f)

    def test_TC48_form_d_only_for_network_and_ordered(self):
        companies = ["Alder Analytics", "Birch Works", "Cedar Labs", "Dogwood Data", "Elm Insights"]
        boards = [("Alder Analytics", "alder", NETWORK_JOBS), ("Birch Works", "birch", NETWORK_JOBS),
                  ("Cedar Labs", "cedar", NETWORK_JOBS), ("Dogwood Data", "dogwood", [{"title": "Data Analyst"}]),
                  ("Elm Insights", "elm", NETWORK_JOBS)]
        lca_rows = [lca_row(f"{n}, Inc.") for n in companies[:4]]          # Elm: no filing -> MANUAL-CHECK rule 5
        extra = {search_url("Alder Analytics"): (200, efts_body("Alder Analytics, Inc.", "2026-03-01", "0000000001")),
                 search_url("Birch Works"): (200, efts_body("Birch Works LLC", "2026-09-01", "0000000002")),
                 search_url("Cedar Labs"): (200, json.dumps({"hits": {"hits": []}}).encode())}
        on = self.network_env(companies, boards, lca_rows, sec="Test Person test@example.org", extra=extra)
        v = on.verdicts()
        self.assertEqual([v[n]["verdict"] for n in companies], ["NETWORK", "NETWORK", "NETWORK", "APPLY-TAILOR", "MANUAL-CHECK"])
        searched = [u for u in on.transport.calls if "efts.sec.gov" in u]
        self.assertEqual(sorted(searched), sorted(search_url(n) for n in companies[:3]))
        self.assertEqual(on.run.read_json("verdicts.json")["network_order"], ["Birch Works", "Alder Analytics", "Cedar Labs"])
        off = self.network_env(companies, boards, lca_rows, sec=None)
        self.assertEqual({k: x["verdict"] for k, x in off.verdicts().items()}, {k: x["verdict"] for k, x in v.items()})


class PersonalData(unittest.TestCase):
    def test_TC50_raw_kept_byte_for_byte_outputs_masked(self):
        env = Env()
        self.addCleanup(env.__exit__)
        text = "Questions? Email jordan.fictional@alder.example or call (212) 555-0147. Join our data team."
        routes = gh_routes("alder", "Alder", [{"title": "Data Analyst", "text": text}])
        served = routes["https://boards-api.greenhouse.io/v1/boards/alder/jobs?content=true"][1]
        env.full([company("Alder")], [lca_row("Alder Inc")], known_gh("Alder", "alder"), routes)
        self.assertEqual(util.sha256_file(env.run.path("raw/greenhouse/alder/jobs.body")), util.sha256_bytes(served))
        self.assertIn(b"jordan.fictional@alder.example", env.run.read_bytes("raw/greenhouse/alder/jobs.body"))
        card = json.dumps(env.card("Alder"))
        self.assertIn("[email removed]", card)
        self.assertIn("[phone removed]", card)
        self.assertEqual(mask.find(env.llm.calls[0]["user"]), [])
        self.assertEqual(mask.scan_paths([env.out]), [])

    def test_TC51_planted_email_fails_the_scan(self):
        env = Env()
        self.addCleanup(env.__exit__)
        env.run.log("fetch", "note", text="contact planted.person@example.org")
        self.assertTrue(mask.scan_paths([env.out]))
        with mock.patch.object(cli, "OUT", env.out), redirect_stdout(io.StringIO()) as s:
            self.assertEqual(cli.main(["scan"]), 1)
        self.assertIn("build fails", s.getvalue())


if __name__ == "__main__":
    unittest.main()
