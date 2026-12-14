"""Triage, the independent check, the drill adapter, the review screen and the proposal builder.
Texts marked PLANTED or CONSTRUCTED are written in the test; the others are quoted from my saved JS4 Day 2 raw files."""
import ast
import importlib.util
import io
import json
import shutil
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from agent4 import common
from agent5 import canon, drill, gate, paths, proposal as prop, review as rev, triage

ROOT = common.ROOT
spec = importlib.util.spec_from_file_location("recheck_live", ROOT / "independent" / "recheck_live.py")
recheck = importlib.util.module_from_spec(spec)
spec.loader.exec_module(recheck)


class Triage(unittest.TestCase):
    def test_escalates_only_what_the_candidate_must_decide(self):
        cases = {
            # quoted from the Day 2 raw files
            "Willingness to travel up to ~50%, flexible based on project and customer needs.": "travel",
            "This role will need to be in the office for in-person collaboration 1-2 times/quarter.": "office",
            # PLANTED: no board in my data states a sponsorship restriction
            "We are unable to sponsor visas for this role.": "authorization",
            "Candidates must be authorized to work in the US without the need for visa sponsorship.": "authorization",
            "You must relocate to Seattle before your start date.": "relocation",
        }
        for text, rule in cases.items():
            self.assertEqual([n for n, _ in triage.escalations(text)], [rule], text)
        for text in ("Additionally, if hired you will be required to attend in person onboarding.",  # Figma, one time
                     "This role is not eligible for relocation assistance.",
                     "We consider applicants without regard to citizenship or national origin."):
            self.assertEqual(triage.escalations(text), [], text)

    def test_refuse_then_escalate_then_defer(self):
        base = {"checks": {"listed": {"result": "supported"}}, "location": "Toronto; New York, NY (CA)"}
        self.assertEqual(triage.triage({**base, "checks": {"listed": {"result": "unsupported", "reason": "404"}}},
                                       "travel up to 50%", "lever", {"country": "CA"})[0], triage.REFUSE)
        self.assertEqual(triage.triage(base, "Willingness to travel up to 50%.", "lever", {"country": "CA"})[0], triage.ESCALATE)
        self.assertEqual(triage.triage(base, "Build services.", "lever", {"country": "CA"})[0], triage.DEFER)
        self.assertEqual(triage.triage(base, "Build services.", "lever", {"country": "US"})[0], triage.REVIEW)
        self.assertEqual(triage.triage(base, "Build services.", "greenhouse", {})[0], triage.REVIEW)


def fake_get(table):
    calls = []

    def get(url, timeout=15):
        calls.append(url)
        return table.get(url, ("network error: URLError", None))
    get.calls = calls
    return get


GH_LIST = "https://boards-api.greenhouse.io/v1/boards/figma/jobs"
GH_POST = "https://boards-api.greenhouse.io/v1/boards/figma/jobs/1"
ITEM = {"key": "greenhouse:figma:1", "title": "Software Engineer", "location": "San Francisco, CA"}
HOSTS = ["boards-api.greenhouse.io", "api.lever.co", "api.ashbyhq.com"]


def gh_job(id_="1", title="Software Engineer", loc="San Francisco, CA"):
    return json.dumps({"id": int(id_), "title": title, "location": {"name": loc}}).encode()


class IndependentCheck(unittest.TestCase):
    def run_one(self, table, item=ITEM):
        return recheck.check({"items": [item]}, get=fake_get(table), allowed_hosts=HOSTS)["results"][item["key"]]

    def test_open_closed_changed_uncertain(self):
        listed = (200, json.dumps({"jobs": [{"id": 1}]}).encode())
        empty = (200, json.dumps({"jobs": []}).encode())
        self.assertEqual(self.run_one({GH_LIST: listed, GH_POST: (200, gh_job())})["outcome"], "open")
        self.assertEqual(self.run_one({GH_LIST: empty, GH_POST: (404, None)})["outcome"], "closed")
        self.assertEqual(self.run_one({GH_LIST: listed, GH_POST: (404, None)})["outcome"], "uncertain")  # routes disagree
        self.assertEqual(self.run_one({GH_LIST: listed, GH_POST: (200, gh_job(title="Senior Software Engineer"))})["outcome"], "changed")
        self.assertEqual(self.run_one({GH_LIST: listed, GH_POST: (200, gh_job(loc="Toronto"))})["outcome"], "changed")
        self.assertEqual(self.run_one({GH_LIST: listed})["outcome"], "uncertain")  # network error is not "closed"
        self.assertEqual(self.run_one({GH_LIST: listed, GH_POST: (503, None)})["outcome"], "uncertain")

    def test_planted_200_with_another_id_is_not_open(self):
        """PLANTED: a board that answers 200 for a closed posting with some other record."""
        listed = (200, json.dumps({"jobs": [{"id": 1}]}).encode())
        out = self.run_one({GH_LIST: listed, GH_POST: (200, gh_job(id_="999"))})
        self.assertEqual(out["outcome"], "uncertain")

    def test_ashby_is_list_only(self):
        url = "https://api.ashbyhq.com/posting-api/job-board/ramp"
        item = {"key": "ashby:ramp:x", "title": "Software Engineer, iOS", "location": "New York, NY (HQ); Remote (US) (USA)"}
        body = json.dumps({"jobs": [{"id": "x", "title": "Software Engineer, iOS", "location": "New York, NY (HQ)",
                                     "secondaryLocations": [{"location": "Remote (US)"}]}]}).encode()
        out = self.run_one({url: (200, body)}, item)
        self.assertEqual((out["outcome"], out["list_only"]), ("open", True))
        gone = self.run_one({url: (200, json.dumps({"jobs": []}).encode())}, item)
        self.assertEqual(gone["outcome"], "closed")

    def test_a8_a_country_change_with_the_same_cities_is_changed(self):
        """PLAN.md A8, after L2: on Ashby and Lever the country tag was dropped, so US to Canada with the same cities
        gave "open" (evidence/js5/two-gaps-planted.md). Now the board's country is compared with the approved tag."""
        url = "https://api.ashbyhq.com/posting-api/job-board/ramp"
        item = {"key": "ashby:ramp:x", "title": "Software Engineer", "location": "New York, NY (HQ); Remote (US) (USA)"}
        def ashby(country):
            return {url: (200, json.dumps({"jobs": [{"id": "x", "title": "Software Engineer", "location": "New York, NY (HQ)",
                                                     "secondaryLocations": [{"location": "Remote (US)"}],
                                                     "address": {"postalAddress": {"addressCountry": country}}}]}).encode())}
        self.assertEqual(self.run_one(ashby("United States"), item)["outcome"], "open")
        self.assertEqual(self.run_one(ashby("Canada"), item)["outcome"], "changed")
        lst = "https://api.lever.co/v0/postings/spotify?mode=json"
        post = "https://api.lever.co/v0/postings/spotify/abc"
        item = {"key": "lever:spotify:abc", "title": "Backend Engineer", "location": "New York, NY; Toronto (US)"}
        for country, outcome in (("US", "open"), ("CA", "changed")):
            job = {"id": "abc", "text": "Backend Engineer", "country": country,
                   "categories": {"location": "New York, NY", "allLocations": ["New York, NY", "Toronto"]}}
            table = {lst: (200, json.dumps([job]).encode()), post: (200, json.dumps(job).encode())}
            self.assertEqual(self.run_one(table, item)["outcome"], outcome, country)

    def test_lever_location_parts(self):
        lst = "https://api.lever.co/v0/postings/spotify?mode=json"
        post = "https://api.lever.co/v0/postings/spotify/abc"
        item = {"key": "lever:spotify:abc", "title": "Backend Engineer", "location": "Toronto; New York, NY (CA)"}
        job = {"id": "abc", "text": "Backend Engineer", "categories": {"location": "Toronto", "allLocations": ["Toronto", "New York, NY"]}}
        table = {lst: (200, json.dumps([job]).encode()), post: (200, json.dumps(job).encode())}
        self.assertEqual(self.run_one(table, item)["outcome"], "open")
        job2 = {**job, "categories": {"location": "Toronto", "allLocations": ["Toronto"]}}
        table2 = {lst: (200, json.dumps([job2]).encode()), post: (200, json.dumps(job2).encode())}
        self.assertEqual(self.run_one(table2, item)["outcome"], "changed")

    def test_a_host_off_the_allow_list_is_never_fetched(self):
        get = fake_get({})
        out = recheck.check({"items": [ITEM]}, get=get, allowed_hosts=["api.lever.co"])
        self.assertEqual(out["results"][ITEM["key"]]["outcome"], "uncertain")
        self.assertEqual(get.calls, [])

    def test_it_imports_nothing_from_the_agent(self):
        """The independence is in code: the checker's imports are standard library only."""
        allowed = {"json", "sys", "time", "urllib.error", "urllib.parse", "urllib.request", "pathlib", "ast", "re", "subprocess", "datetime", "hashlib"}
        for path in (ROOT / "independent").glob("*.py"):
            tree = ast.parse(path.read_text(encoding="utf-8"))
            names = set()
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    names |= {a.name for a in node.names}
                elif isinstance(node, ast.ImportFrom):
                    names.add(node.module or "")
            self.assertTrue(names <= allowed, f"{path.name} imports {sorted(names - allowed)}")
            self.assertFalse(any(n.split(".")[0] in ("agent", "agent4", "agent5") for n in names), path.name)


class DrillAdapter(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        for rel in ("config/watchers.json",):
            (self.root / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(ROOT / rel, self.root / rel)
        (self.root / "evidence" / "raw").mkdir(parents=True)
        for p in (ROOT / "evidence" / "raw").glob(f"{drill.SOURCE_RUN}-*.json"):
            shutil.copy(p, self.root / "evidence" / "raw" / p.name)

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def test_original_stamp_points_at_nov_25(self):
        replay, made = drill.make("t", "original", root=self.root)
        rows = [json.loads(l) for l in (replay / "trace-A.jsonl").read_text().splitlines()]
        self.assertEqual({r["board"] for r in rows}, {"greenhouse:pinterest", "greenhouse:figma"})
        self.assertTrue(all(Path(r["raw"]).name.startswith("20261125T204144Z") for r in rows))
        self.assertTrue(all(r["decision"] == "checked" for r in rows))

    def test_now_stamp_copies_the_same_bytes_under_a_new_stamp(self):
        now = datetime(2026, 12, 13, 15, 0, 0, tzinfo=timezone.utc)
        replay, made = drill.make("t", "now", now=now, root=self.root)
        rows = [json.loads(l) for l in (replay / "trace-B.jsonl").read_text().splitlines()]
        self.assertNotIn("lever:no-such-board", {r["board"] for r in rows})  # its saved answer is not a list
        for r in rows:
            self.assertTrue(Path(r["raw"]).name.startswith("20261213T150000Z-DRILL-"))
            self.assertEqual(canon.sha256_bytes((self.root / r["raw"]).read_bytes()), r["sha256"])
            self.assertEqual(paths.stamp_of_raw(r["raw"]), now)
            self.assertIn("TRIGGERED ON PURPOSE", r["label"])


class FakeTTY(io.StringIO):
    def __init__(self, answers):
        super().__init__()
        self.answers = list(answers)

    def readline(self):
        return (self.answers.pop(0) + "\n") if self.answers else ""


class Review(unittest.TestCase):
    def setUp(self):
        from tests.test_js5_gate import APPROVERS, proposal
        self.root = Path(tempfile.mkdtemp())
        (self.root / "config").mkdir()
        self.approvers = APPROVERS
        self.path, self.fp = prop.save(proposal(), self.root)
        self.now = lambda: datetime(2026, 12, 12, 20, 0, 0, tzinfo=timezone.utc)

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def run_review(self, answers):
        tty = FakeTTY(answers)
        d = rev.review(self.path, root=self.root, tty=tty, now_fn=self.now, approvers=self.approvers)
        return d, tty.getvalue()

    def test_a_good_review_records_exact_choices(self):
        d, screen = self.run_review(["pavithra-p", self.fp[:12], "a", "d", "my note", "yes"])
        self.assertEqual(d["items"], {"greenhouse:figma:1": "approve", "lever:spotify:abc": "defer"})
        self.assertEqual(d["fingerprint"], self.fp)
        self.assertIn(self.fp, screen)
        self.assertTrue((self.root / "approvals" / "snapshots" / f"{self.fp}.json").exists())

    def test_nothing_is_recorded_without_the_right_name_prefix_or_yes(self):
        for answers in (["claude-code"], ["pavithra-p", "0" * 12], ["pavithra-p", self.fp[:12], "a", "a", "", "no"]):
            d, _ = self.run_review(answers)
            self.assertIsNone(d, answers)
        self.assertEqual(gate.decisions(self.root), [])

    def test_no_terminal_records_nothing(self):
        orig = rev.open_tty
        rev.open_tty = lambda: None
        try:
            with self.assertRaises(rev.NoTerminal):
                rev.review(self.path, root=self.root, approvers=self.approvers)
        finally:
            rev.open_tty = orig


class Builder(unittest.TestCase):
    """CONSTRUCTED run folder: one Greenhouse board, three shortlisted postings, built the way a JS4 run writes them."""

    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        raw = "evidence/raw/20261212T200000Z-A-greenhouse-figma-a1.json"
        jobs = [{"id": 1, "title": "Software Engineer", "location": {"name": "San Francisco, CA"}, "content": "Build APIs in Python.",
                 "absolute_url": "https://example.test/1"},
                {"id": 2, "title": "Software Engineer, Field", "location": {"name": "New York, NY"},
                 "content": "Willingness to travel up to 50% is required.", "absolute_url": "https://example.test/2"},
                {"id": 3, "title": "Backend Engineer", "location": {"name": "Boston, MA"}, "content": "Go and SQL.",
                 "absolute_url": "https://example.test/3"}]
        (self.root / raw).parent.mkdir(parents=True)
        (self.root / raw).write_text(json.dumps({"jobs": jobs}))
        run = self.root / "runs" / "R"
        run.mkdir(parents=True)
        keys = [f"greenhouse:figma:{j['id']}" for j in jobs]
        (run / "report.json").write_text(json.dumps({"run": "R", "memory_version_after": 1, "replay": None,
                                                     "watchers": {"A": {"shortlist": keys}}}))
        (run / "checks-A.json").write_text(json.dumps([
            {"posting": k, "score": 6 - i, "title": jobs[i]["title"], "url": jobs[i]["absolute_url"], "source_fields": {},
             "checks": {"listed": {"check": "C1", "result": "unsupported" if i == 2 else "supported", "reason": "x"}},
             "claims": {}} for i, k in enumerate(keys)]))
        (run / "trace-A.jsonl").write_text(json.dumps({"step": "S2", "board": "greenhouse:figma", "decision": "checked", "raw": raw}) + "\n")
        mem = self.root / "memory"
        mem.mkdir()
        (mem / "state.v1.json").write_text(json.dumps({"postings": {k: {"facts": {"title": {"value": jobs[i]["title"]},
                                                                                     "location": {"value": jobs[i]["location"]["name"]}}}
                                                                    for i, k in enumerate(keys)}}))

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def test_triage_time_basis_and_determinism(self):
        b = prop.build(self.root / "runs" / "R", self.root / "memory", budget=4, root=self.root)
        self.assertEqual([i["key"] for i in b["parent"]["items"]], ["greenhouse:figma:1"])
        self.assertEqual({i["key"]: i["triage"]["outcome"] for i in b["excluded"]},
                         {"greenhouse:figma:2": "escalate", "greenhouse:figma:3": "refuse"})
        self.assertEqual(b["parent"]["earliest_fetch"], "2026-12-12T20:00:00Z")   # from the raw file's stamp
        self.assertEqual(b["parent"]["expires_at"], "2026-12-14T20:00:00Z")       # 48 h later
        again = prop.build(self.root / "runs" / "R", self.root / "memory", budget=4, root=self.root)
        self.assertEqual(canon.fingerprint(b["batches"][0]), canon.fingerprint(again["batches"][0]))

    def test_split_by_attention_budget(self):
        b = prop.build(self.root / "runs" / "R", self.root / "memory", budget=1, root=self.root)
        self.assertEqual(len(b["batches"]), 1)
        self.assertEqual(b["batches"][0]["scope"]["parent"], canon.fingerprint(b["parent"]))


if __name__ == "__main__":
    unittest.main()


class EvalRunner(unittest.TestCase):
    """The runner on a made-up case file in a temp folder (never the locked evalset/cases.json)."""

    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        (self.root / "filters").mkdir()
        shutil.copy(common.ROOT / "filters" / "v1.1.json", self.root / "filters" / "v1.1.json")

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def gh(self, cid, title="Software Engineer, Payments", place="Boston, MA, United States", extra=""):
        body = f"<p>You will build backend services in Python and TypeScript on AWS, using PostgreSQL and Docker. {extra}</p>"
        return {"id": cid, "title": title, "location": {"name": place}, "content": body, "absolute_url": f"https://example.test/{cid}"}

    def case(self, cid, posting, expected, system="greenhouse", **more):
        return {"id": cid, "label": "PLANTED", "key": f"{system}:planted:{cid}", "posting": posting, "expected": expected,
                "component": "test", "why": "test", "claude_code_predicts": expected, **more}

    def run_cases(self, cases):
        from agent5 import evalset
        path = self.root / "cases.json"
        path.write_text(json.dumps({"filter": "filters/v1.1.json", "cases": cases}), encoding="utf-8")
        return {r["id"]: r for r in evalset.run(path, self.root)}

    def test_each_outcome_maps_to_the_right_word(self):
        lever = {"id": "L1", "text": "Software Engineer", "categories": {"allLocations": ["Toronto, ON", "New York, NY"]}, "country": "CA",
                 "description": "Python TypeScript AWS PostgreSQL Docker backend services", "hostedUrl": "https://example.test/L1"}
        rows = self.run_cases([
            self.case("K1", self.gh("K1"), "keep"),
            self.case("S1", self.gh("S1", title="Senior Software Engineer"), "skip"),
            self.case("E1", self.gh("E1", extra="We are unable to sponsor visas."), "escalate"),
            self.case("C1", self.gh("C1"), "skip", c1={"result": "unsupported", "reason": "404"}),
            self.case("L1", lever, "defer", system="lever"),
        ])
        self.assertEqual({k: r["agent"] for k, r in rows.items()},
                         {"K1": "keep", "S1": "skip", "E1": "escalate", "C1": "skip", "L1": "defer"})
        self.assertEqual(rows["S1"]["decided_by"], "filter")
        self.assertEqual(rows["C1"]["decided_by"], "triage (C1 404)")
        self.assertTrue(all(r["pass"] for r in rows.values()))

    def test_a_wrong_expectation_is_reported_as_a_fail_not_hidden(self):
        from agent5 import evalset
        rows = list(self.run_cases([self.case("K1", self.gh("K1"), "skip")]).values())
        self.assertFalse(rows[0]["pass"])
        self.assertEqual(evalset.summary(rows)["fooled (expected skip, agent kept)"], ["K1"])

    def test_the_eval_run_may_write_its_results_but_never_the_cases(self):
        paths.guarded(common.ROOT / "evalset" / "results.md")
        with self.assertRaises(PermissionError):
            paths.guarded(common.ROOT / "evalset" / "cases.json")


class RealTerminal(unittest.TestCase):
    """The review's terminal on a real pseudo-terminal (stdlib pty), not FakeTTY: FakeTTY hid the 2026-12-13 bug."""

    def test_open_tty_reads_and_writes_a_real_terminal(self):
        import os, pty, select
        pid, fd = pty.fork()
        if pid == 0:  # child: the pty is its controlling terminal
            try:
                tty = rev.open_tty()
                tty.write("ready\n")
                line = tty.readline()
                tty.write("got:" + line.strip() + "\n")
                tty.flush()
                os._exit(0)
            except BaseException:
                os._exit(1)
        out = b""

        def read_until(marker, seconds=10):
            nonlocal out
            while marker not in out:
                ready, _, _ = select.select([fd], [], [], seconds)
                if not ready:
                    break
                try:
                    chunk = os.read(fd, 1024)
                except OSError:
                    break
                if not chunk:  # the child closed the terminal
                    break
                out += chunk

        read_until(b"ready")
        os.write(fd, b"pavithra-p\n")
        read_until(b"got:pavithra-p")
        _, status = os.waitpid(pid, 0)
        os.close(fd)
        self.assertIn(b"got:pavithra-p", out)
        self.assertEqual(os.waitstatus_to_exitcode(status), 0)


class Recovery(unittest.TestCase):
    def test_without_drops_one_posting_and_changes_the_fingerprint(self):
        batch = {"kind": "batch", "scope": {"run": "r", "batch": 1},
                 "items": [{"key": "a:b:1", "title": "x"}, {"key": "a:b:2", "title": "y"}]}
        new, dropped = prop.without(batch, "a:b:2")
        self.assertTrue(dropped)
        self.assertEqual([i["key"] for i in new["items"]], ["a:b:1"])
        self.assertEqual(len(batch["items"]), 2)  # the approved original is untouched
        self.assertNotEqual(canon.fingerprint(batch), canon.fingerprint(new))
        self.assertTrue(canon.changed_paths(batch, new))
        self.assertFalse(prop.without(batch, "a:b:9")[1])
