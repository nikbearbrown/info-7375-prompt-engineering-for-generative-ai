"""Tests for the independent review of commit ee1ce0b (evidence/ta-review-2026-11-30.md), written by
Claude Code on 2026-11-30 after the review and BEFORE the fixes. Each test names the finding it covers."""
import copy
import json
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest

from js4 import check_report, checks, edges, plan, store

HERE = pathlib.Path(__file__).resolve().parent.parent
DAY2 = HERE / "runs" / "20261130-day2-LIVE"
sys.path.insert(0, str(HERE / "tests"))
from test_js4_checks import claim, ctx, lever_job  # noqa: E402
from test_js4_store import label, posting_changes  # noqa: E402


def tmp_store():
    runs = pathlib.Path(tempfile.mkdtemp()) / "runs"
    runs.mkdir()
    s = store.Store(runs / "memory", runs_root=runs)
    s.init(run="t")
    return s


class Finding1OlderObservations(unittest.TestCase):
    """Revision rule 3: a fact changes only on a NEWER observation."""

    def test_the_store_refuses_an_older_observation_replacing_a_newer_one(self):
        s = tmp_store()
        n, _, sha = s.newest()
        newer = posting_changes("greenhouse:oscar:1", "gone now", sid="src-new")
        newer["sources"]["src-new"]["observed_at"] = "2026-11-30T22:30:27+00:00"
        newer["postings"]["greenhouse:oscar:1"]["status"]["value"] = "gone"
        k = s.propose(n, sha, newer, "A", {"oscar"}, "r2", "LIVE")
        older = posting_changes("greenhouse:oscar:1", "listed again", sid="src-old", mode="SEEDED")
        older["sources"]["src-old"]["observed_at"] = "2026-11-25T22:06:56+00:00"
        with self.assertRaises(store.BadProposal) as e:
            s.propose(k, s.load(k)[1], older, "A", {"oscar"}, "r3", "SEEDED")
        self.assertIn("older", str(e.exception))

    def test_replaying_2026_11_25_after_day_2_reverts_nothing(self):
        d = pathlib.Path(tempfile.mkdtemp()) / "p"
        for c in ["PLAN.md", "plan/APPROVED.json", "boards.json", "filter-v1.1.json", "persona", "seed", "jsagent",
                  "js3", "js4", "tests/__init__.py", "tests/js4_wrong_versions.py", "tests/test_js4_store.py",
                  "runs/20261125T220655Z"]:
            (d / c).parent.mkdir(parents=True, exist_ok=True)
            (shutil.copytree if (HERE / c).is_dir() else shutil.copy2)(HERE / c, d / c)
        (d / "runs" / "memory").mkdir(parents=True)
        for f in sorted((HERE / "runs" / "memory").glob("notes-v000[0-4].json")):
            shutil.copy2(f, d / "runs" / "memory" / f.name)
        before = json.loads((d / "runs" / "memory" / "notes-v0004.json").read_text())
        r = subprocess.run([sys.executable, "-m", "js4", "run", "--seeded", "seed/replay-map-20261125.json",
                            "--run-id", "replay-after-day2"], cwd=d, capture_output=True, text=True, timeout=300)
        newest = max(int(p.stem[-4:]) for p in (d / "runs" / "memory").glob("notes-v*.json"))
        after = json.loads((d / "runs" / "memory" / f"notes-v{newest:04d}.json").read_text())
        reverted = [k for k, v in before["postings"].items()
                    if after["postings"][k]["status"]["value"] != v["status"]["value"]]
        self.assertEqual(reverted, [], r.stdout)
        self.assertEqual(after["postings"]["greenhouse:klaviyo:7985568003"]["status"]["value"], "gone")


class Finding2And10WhatVerifySees(unittest.TestCase):
    def test_a_version_that_drops_undeclared_facts_fails_verify(self):
        """T2's lost update: v0002 lost A's 302 postings without listing them in `changed`."""
        t2 = next((HERE / "runs").glob("premortem-T2-*Z"))
        problems = store.Store(t2 / "memory", runs_root=HERE / "runs").verify()
        self.assertTrue(any("v0002" in p and "not in its changed list" in p for p in problems), problems)

    def test_E9_fails_on_the_T2_version_even_with_a_compare_record(self):
        t2run = next((HERE / "runs").glob("premortem-T2-*Z-run"))
        tmp = pathlib.Path(tempfile.mkdtemp(dir=HERE / "runs")) / t2run.name
        try:
            shutil.copytree(t2run / "B", tmp / "B")
            w = json.loads((tmp / "B" / "write.json").read_text())
            w["compare"] = {"newest": 1}
            (tmp / "B" / "write.json").chmod(0o644)
            (tmp / "B" / "write.json").write_text(json.dumps(w))
            self.assertNotEqual(edges.E9(tmp, "B", HERE), [])
        finally:
            shutil.rmtree(tmp.parent)

    def test_an_edit_to_the_newest_version_fails_verify(self):
        s = tmp_store()
        n, _, sha = s.newest()
        s.propose(n, sha, posting_changes("greenhouse:oscar:1", "Engineer"), "A", {"oscar"}, "r1", "LIVE")
        p = s.path(1)
        p.chmod(0o644)
        p.write_text(p.read_text().replace('"listed"', '"gone"'))
        self.assertTrue(any("v0001" in x and "attempt record" in x for x in s.verify()), s.verify())


class Finding3CheckReportCoverage(unittest.TestCase):
    def planted(self, edit):
        rep = json.loads((DAY2 / "report.json").read_text())
        md = (DAY2 / "report.md").read_text()
        rep, md = edit(rep, md)
        d = pathlib.Path(tempfile.mkdtemp())
        (d / "r.json").write_text(json.dumps(rep))
        (d / "r.md").write_text(md)
        return check_report.check(DAY2, HERE, d / "r.json", d / "r.md")

    def test_the_real_day_2_report_still_passes(self):
        self.assertEqual(check_report.check(DAY2, HERE), [])

    def test_a_planted_pay_number_is_caught(self):
        def edit(rep, md):
            for k in rep["kept"]:
                for c in k["claims"]:
                    c["says"] = c["says"].replace("$148,000", "$99,000")
            return rep, md.replace("$148,000-$222,000", "$99,000-$222,000")
        self.assertTrue(any("pay" in f for f in self.planted(edit)))

    def test_a_planted_lookup_count_is_caught(self):
        def edit(rep, md):
            rep["lookups"]["A"] = 99
            return rep, md.replace("lookups 11", "lookups 99")
        self.assertTrue(any("lookups" in f for f in self.planted(edit)))

    def test_a_fresh_is_not_true_entry_changed_or_dropped_is_caught(self):
        def edit(rep, md):
            rep["fresh_is_not_true"] = rep["fresh_is_not_true"][:5]
            return rep, md
        self.assertTrue(any("fresh" in f for f in self.planted(edit)))

        def edit2(rep, md):
            rep["fresh_is_not_true"][0]["lookup_status"] = 200
            return rep, md.replace("answered 404 at", "answered 200 at", 1)
        self.assertTrue(any("fresh" in f for f in self.planted(edit2)))


class Finding4LocationInOneSentence(unittest.TestCase):
    def test_a_restriction_elsewhere_fails_even_with_remote_or_us_in_the_same_sentence(self):
        for s in ("This is a remote role, but you must reside within commuting distance of NYC.",
                  "US-based candidates must reside in the New York metro area.",
                  "Remote (US): you must live within commuting distance of our San Francisco office."):
            job = lever_job(s, location="Remote - US", workplace="remote")
            q = [{"field": "location", "quote": "Remote - US"}]
            c = claim("location", {"label": "supported", "conflict": False}, q, supporting=q, contradicting=[])
            self.assertEqual(checks.verify(c, ctx(job))["result"], "failed", s)

    def test_boston_named_with_another_place_still_passes(self):
        job = lever_job("This role is hybrid in our Boston or New York office.")
        q = [{"field": "location", "quote": "Boston, MA"}]
        c = claim("location", {"label": "supported", "conflict": False}, q, supporting=q, contradicting=[])
        self.assertEqual(checks.verify(c, ctx(job))["result"], "verified")


class Finding7E5ReadsTheBytes(unittest.TestCase):
    def test_a_fabricated_quote_with_an_empty_quote_problems_field_fails_E5(self):
        # Changed after the fix: E5 now reads P2's summary (P4 runs before P3 in the plan's order), so the
        # copy carries that file too, under the run's own name.
        tmp = pathlib.Path(tempfile.mkdtemp()) / DAY2.name
        (tmp / "A" / "collect" / f"{DAY2.name}-A").mkdir(parents=True)
        shutil.copy2(DAY2 / "A" / "collect" / f"{DAY2.name}-A" / "summary.json", tmp / "A" / "collect" / f"{DAY2.name}-A" / "summary.json")
        lines = []
        for line in (DAY2 / "A" / "filter.jsonl").read_text().splitlines():
            r = json.loads(line)
            if r["verdict"] == "Relevant":
                for rule in r["rules"]:
                    for e in rule["evidence"]:
                        e["quote"] = "a sentence this posting never contained"
                r["quote_problems"] = []
            lines.append(json.dumps(r))
        (tmp / "A" / "filter.jsonl").write_text("\n".join(lines) + "\n")
        self.assertNotEqual(edges.E5(tmp, "A", HERE), [])


class Finding9PlanAndCode(unittest.TestCase):
    def test_P0_refuses_a_step_with_a_permission_that_is_not_granted(self):
        p = plan.parse((HERE / "PLAN.md").read_text())
        bad = copy.deepcopy(p)
        bad["steps"][1]["permissions"].append("email:send")
        self.assertEqual(plan.check_permissions(p), [])
        self.assertTrue(any("email:send" in x for x in plan.check_permissions(bad)))

    def test_E7_needs_a_status_and_body_or_an_error_on_every_line(self):
        tmp = pathlib.Path(tempfile.mkdtemp()) / "run"
        (tmp / "B").mkdir(parents=True)
        good = (DAY2 / "B" / "lookups.jsonl").read_text()
        (tmp / "B" / "lookups.jsonl").write_text(good)
        self.assertEqual(edges.E7(tmp, "B", HERE), [])
        bad = [json.loads(l) for l in good.splitlines()]
        bad[5].pop("error")
        (tmp / "B" / "lookups.jsonl").write_text("".join(json.dumps(l) + "\n" for l in bad))
        self.assertNotEqual(edges.E7(tmp, "B", HERE), [])


if __name__ == "__main__":
    unittest.main()
