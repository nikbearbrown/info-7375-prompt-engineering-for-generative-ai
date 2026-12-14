"""agent/propose.py on synthetic fixtures only (no real run, no network)."""
import gzip
import json
import pathlib
import tempfile
import unittest

from agent import propose

CONFIG = {"owner": "Lavanya R", "expiry_hours": 24, "max_items": 8,
          "refuse_phrases": ["U.S. citizens only", "do not provide visa sponsorship"],
          "yes_phrases": ["will sponsor"],
          "escalate_phrases": ["visa sponsorship may be available"],
          "defer_phrases": ["U.S. work authorization required"]}
RUN = "runs/2026-12-13T150000Z-live"


def gh_job(i, content="<p>Build ML systems.</p>"):
    return {"id": i, "title": f"ML Engineer {i}", "content": content,
            "absolute_url": f"https://example.test/gh/{i}",
            "location": {"name": "Boston, MA"}, "offices": [],
            "metadata": [{"name": "Employment Type", "value": "Full-time"}]}


def note(key, a_verdict, score, b_verdict):
    return {"A": [{"key": key, "worker": "A", "run": RUN, "verdict": a_verdict,
                   "reason": f"score {score}", "quote": "MLflow",
                   "source": {"score": score, "rejected_by": []}}],
            "B": [{"key": key, "worker": "B", "run": RUN, "verdict": b_verdict,
                   "reason": "fits", "quote": "q"}]}


def write_run(tmp, gh_jobs=(), lever_jobs=(), ashby_jobs=()):
    run = pathlib.Path(tmp) / RUN
    (run / "raw").mkdir(parents=True)
    bodies = {"greenhouse-acme-attempt1-http200.body.gz": {"jobs": list(gh_jobs)},
              "lever-lev-attempt1-http200.body.gz": list(lever_jobs),
              "ashby-ash-attempt1-http200.body.gz": {"jobs": list(ashby_jobs)}}
    for name, obj in bodies.items():
        (run / "raw" / name).write_bytes(gzip.compress(json.dumps(obj).encode()))
    (run / "gate.json").write_text(json.dumps(
        {"kind": "live", "observed_at": "2026-12-13T15:00:00Z"}))
    boards = pathlib.Path(tmp) / "boards.json"
    boards.write_text(json.dumps({"boards": [
        {"ats": "greenhouse", "board": "acme"}, {"ats": "lever", "board": "lev"},
        {"ats": "ashby", "board": "ash"}]}))
    return run, boards


class TestStatus(unittest.TestCase):
    def test_open_closed_unknown(self):
        listing = {"g/a/1", "g/a/2"}
        live = {"g/a/1": {"direct": "live"}, "g/a/3": {"direct": "gone"}}
        self.assertEqual(propose.status("g/a/1", listing, live), "open")
        self.assertEqual(propose.status("g/a/2", listing, live), "open")   # no GET, in listing
        self.assertEqual(propose.status("g/a/3", listing, live), "closed")
        self.assertEqual(propose.status("g/a/4", listing, live), "unknown")

    def test_gone_beats_listing(self):
        self.assertEqual(propose.status("k", {"k"}, {"k": {"direct": "gone"}}),
                         "closed")


class TestAuthorizationText(unittest.TestCase):
    def test_extracts_only_matching_sentences_from_config_lists(self):
        text = ("We build models. Open to U.S. citizens only. Great team!\n"
                "We do not provide visa sponsorship at this time. Optional perks.")
        got = propose.authorization_text(text, CONFIG)
        self.assertEqual(got, "Open to U.S. citizens only. "
                              "We do not provide visa sponsorship at this time.")

    def test_all_four_lists_are_collected(self):
        text = ("We will sponsor. Visa sponsorship may be available. "
                "U.S. work authorization required. Free lunch.")
        self.assertEqual(propose.authorization_text(text, CONFIG),
                         "We will sponsor. Visa sponsorship may be available. "
                         "U.S. work authorization required.")

    def test_initialism_does_not_end_a_sentence(self):
        self.assertEqual(propose.sentences("Work in the U.S. office. Apply now."),
                         ["Work in the U.S. office.", "Apply now."])

    def test_none_gives_empty_string(self):
        self.assertEqual(propose.authorization_text(
            "Optional on-site days. Great benefits.", CONFIG), "")

    def test_lists_come_from_config(self):
        cfg = dict(CONFIG, refuse_phrases=["green card"], yes_phrases=[],
                   escalate_phrases=[], defer_phrases=[])
        self.assertEqual(propose.authorization_text(
            "Green card holders only. Visa ok.", cfg), "Green card holders only.")


class TestEmploymentTypeAndUrl(unittest.TestCase):
    def test_employment_type_per_ats(self):
        self.assertEqual(propose.employment_type("ashby", {"employmentType": "FullTime"}),
                         "FullTime")
        self.assertEqual(propose.employment_type(
            "lever", {"categories": {"commitment": "Internship/Co-op"}}),
            "Internship/Co-op")
        self.assertEqual(propose.employment_type("greenhouse", gh_job(1)), "Full-time")
        self.assertIsNone(propose.employment_type("greenhouse", {"metadata": None}))

    def test_url_field_per_ats(self):
        with tempfile.TemporaryDirectory() as tmp:
            lever = {"id": "L1", "text": "ML Eng", "hostedUrl": "https://example.test/lever/L1",
                     "categories": {"location": "Boston, MA", "commitment": "Full-time"},
                     "descriptionPlain": "Build models."}
            ashby = {"id": "A1", "title": "AI Eng", "jobUrl": "https://example.test/ashby/A1",
                     "location": "Remote - US", "descriptionPlain": "Agents.",
                     "employmentType": "FullTime"}
            run, boards = write_run(tmp, [gh_job(1)], [lever], [ashby])
            keys = ["greenhouse/acme/1", "lever/lev/L1", "ashby/ash/A1"]
            notes = {"version": 1, "notes": {
                k: note(k, "keep", 9 - i, "yes") for i, k in enumerate(keys)}}
            p = propose.make(run, boards, notes, {}, CONFIG, "2026-12-13T16:00:00Z")
            urls = [i["url"] for i in p["shortlist"]]
            self.assertEqual(urls, ["https://example.test/gh/1",
                                    "https://example.test/lever/L1",
                                    "https://example.test/ashby/A1"])
            self.assertEqual(p["scope"]["search_date"], "2026-12-13")
            self.assertEqual(p["scope"]["boards"],
                             ["greenhouse/acme", "lever/lev", "ashby/ash"])
            self.assertEqual(p["scope"]["persona"], "Priya Nair (fictional)")


class TestMake(unittest.TestCase):
    def test_only_a_keep_and_b_yes_in_score_order(self):
        with tempfile.TemporaryDirectory() as tmp:
            run, boards = write_run(tmp, [gh_job(i) for i in (1, 2, 3)])
            notes = {"version": 1, "notes": {
                "greenhouse/acme/1": note("greenhouse/acme/1", "keep", 5, "yes"),
                "greenhouse/acme/2": note("greenhouse/acme/2", "keep", 8, "yes"),
                "greenhouse/acme/3": note("greenhouse/acme/3", "keep", 9, "no")}}
            p = propose.make(run, boards, notes, {}, CONFIG, "2026-12-13T16:00:00Z")
            self.assertEqual([i["key"] for i in p["shortlist"]],
                             ["greenhouse/acme/2", "greenhouse/acme/1"])
            self.assertIn("worker B yes: fits", p["shortlist"][0]["reason"])

    def test_more_than_eight_goes_to_queue(self):
        with tempfile.TemporaryDirectory() as tmp:
            run, boards = write_run(tmp, [gh_job(i) for i in range(1, 11)])
            notes = {"version": 1, "notes": {
                f"greenhouse/acme/{i}": note(f"greenhouse/acme/{i}", "keep", 20 - i, "yes")
                for i in range(1, 11)}}
            p = propose.make(run, boards, notes, {}, CONFIG, "2026-12-13T16:00:00Z")
            self.assertEqual(len(p["shortlist"]), 8)
            self.assertEqual([i["key"] for i in p["queue"]],
                             ["greenhouse/acme/9", "greenhouse/acme/10"])
            self.assertEqual(p["expires_at"], "2026-12-14T16:00:00Z")

    def test_closed_posting_and_authorization_reach_the_item(self):
        with tempfile.TemporaryDirectory() as tmp:
            job = gh_job(1, "<p>Build ML. Open to U.S. citizens only.</p>")
            run, boards = write_run(tmp, [job])
            notes = {"version": 1, "notes": {
                "greenhouse/acme/1": note("greenhouse/acme/1", "keep", 5, "yes")}}
            live = {"greenhouse/acme/1": {"direct": "gone"}}
            p = propose.make(run, boards, notes, live, CONFIG, "2026-12-13T16:00:00Z")
            item = p["shortlist"][0]
            self.assertEqual(item["status"], "closed")
            self.assertEqual(item["authorization_text"], "Open to U.S. citizens only.")
            self.assertEqual(item["employment_type"], "Full-time")


if __name__ == "__main__":
    unittest.main()
