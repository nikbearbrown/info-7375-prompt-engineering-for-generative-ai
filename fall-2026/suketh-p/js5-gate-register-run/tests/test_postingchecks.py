"""jobwatch/postingchecks.py: the four checks APPROVAL.md asks for on each posting (liveness,
location, work authorization and pay), each pointing to its evidence; the content hash the
proposal records; and the agent's screening verdict under the student's outcome rules.

Written before the module exists. Every posting, capture and lookup here is made up (SYNTHETIC)."""

import gzip
import hashlib
import html
import json
import tempfile
import unittest
from pathlib import Path

from jobwatch import evidence, gate, postingchecks

CAPTURED = "2026-12-11T14:42:38Z"
U1, U2 = "https://jobs.ashbyhq.com/beta/u-1", "https://jobs.ashbyhq.com/beta/u-2"


def gh(key, title, where, text):
    return {"id": key, "title": title, "location": {"name": where},
            "absolute_url": f"https://job-boards.greenhouse.io/alpha/jobs/{key}",
            "content": html.escape(f"<p>{text}</p>")}


ALPHA = [
    gh(11, "Machine Learning Engineer", "Boston, MA",
       "Build tools. Visa sponsorship is decided case by case. Pay: $150,000 — $200,000 USD"),
    gh(12, "Data Engineer", "London, UK", "We are unable to sponsor visas for this role."),
    gh(13, "ML Engineer", "Remote", "U.S. citizenship is required for this role. Pay: $1 — $2 USD"),
    gh(14, "AI Engineer", "Seattle, WA", "Build things."),
]
BETA = [
    {"jobUrl": U1, "title": "ML Engineer", "location": "New York",
     "descriptionHtml": "<p>We sponsor visas for this role.</p>", "isListed": True},
    {"jobUrl": U2, "title": "Data Engineer", "location": "New York",
     "descriptionHtml": "<p>We sponsor visas. We do not sponsor visas for this team.</p>", "isListed": False},
]


def body_sha(jobs):
    return hashlib.sha256(json.dumps({"jobs": jobs}).encode("utf-8")).hexdigest()


def lookup(key, outcome, status, at):
    return {"board": "greenhouse/alpha", "key": str(key), "role": "shortlisted", "status": status,
            "outcome": outcome, "requested_at": at, "raw": f"raw/greenhouse-alpha-{key}.body.gz",
            "sha256": hashlib.sha256(f"answer {key} {at}".encode("utf-8")).hexdigest()}


def kept(**changes):
    """A filter record as jobwatch.screen writes it, with only the fields the verdict reads."""
    return dict({"fate": "kept", "reasons": [], "review_reasons": [], "location": {"text": "Boston, MA"}}, **changes)


def check(status, **fields):
    return dict({"status": status, "passage": "", "evidence": {"path": "x", "sha256": "0" * 64}}, **fields)


class Folder(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)

    def capture(self, failed=()):
        run = self.root / "runs" / "capture"
        events = []
        for board, jobs, raw in (("greenhouse/alpha", ALPHA, "raw/greenhouse-alpha.body.gz"),
                                 ("ashby/beta", BETA, "raw/ashby-beta.body.gz")):
            if board in failed:
                events.append({"event": "request", "board": board, "at": CAPTURED, "status": 500,
                               "outcome": "unusable", "raw": None, "sha256": None})
                continue
            (run / "raw").mkdir(parents=True, exist_ok=True)
            (run / raw).write_bytes(gzip.compress(json.dumps({"jobs": jobs}).encode("utf-8")))
            events.append({"event": "request", "board": board, "at": CAPTURED, "status": 200,
                           "outcome": "usable", "raw": raw, "sha256": body_sha(jobs)})
        (run / "trace.json").write_text(json.dumps({"run_id": "capture", "events": events}), encoding="utf-8")
        return run

    def postings(self):
        return postingchecks.read_capture(self.capture())

    def lookups(self, name, items):
        run = self.root / "runs" / name
        run.mkdir(parents=True)
        (run / "trace.json").write_text(json.dumps({"run_id": name, "items": items}), encoding="utf-8")
        return run


class CaptureTest(Folder):
    def test_each_posting_is_read_with_where_it_came_from(self):
        run = self.capture()
        postings = postingchecks.read_capture(run)
        self.assertEqual(sorted(postings), [("ashby/beta", U1), ("ashby/beta", U2), ("greenhouse/alpha", "11"),
                                            ("greenhouse/alpha", "12"), ("greenhouse/alpha", "13"),
                                            ("greenhouse/alpha", "14")])
        self.assertEqual(postings[("greenhouse/alpha", "12")], {
            "board": "greenhouse/alpha", "key": "12", "title": "Data Engineer", "location": "London, UK",
            "description": ALPHA[1]["content"], "url": "https://job-boards.greenhouse.io/alpha/jobs/12",
            "listed": None, "captured_at": CAPTURED,
            "source": {"path": f"{run.as_posix()}/raw/greenhouse-alpha.body.gz", "sha256": body_sha(ALPHA),
                       "index": 1}})
        second = postings[("ashby/beta", U2)]
        self.assertEqual((second["location"], second["description"], second["url"], second["listed"],
                          second["source"]["index"], second["source"]["sha256"]),
                         ("New York", BETA[1]["descriptionHtml"], U2, False, 1, body_sha(BETA)))

    def test_a_board_whose_request_failed_is_not_read(self):
        postings = postingchecks.read_capture(self.capture(failed=("ashby/beta",)))
        self.assertEqual({board for board, _ in postings}, {"greenhouse/alpha"})

    def test_a_body_that_does_not_match_its_trace_hash_is_refused(self):
        run = self.capture()
        trace = json.loads((run / "trace.json").read_text(encoding="utf-8"))
        trace["events"][0]["sha256"] = "0" * 64
        (run / "trace.json").write_text(json.dumps(trace), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "greenhouse-alpha.body.gz"):
            postingchecks.read_capture(run)


class ContentHashTest(Folder):
    def test_the_content_hash_covers_board_key_title_location_and_description(self):
        posting = self.postings()[("greenhouse/alpha", "11")]
        canonical = json.dumps({"board": "greenhouse/alpha", "key": "11", "title": "Machine Learning Engineer",
                                "location": "Boston, MA", "description": ALPHA[0]["content"]},
                               sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        self.assertEqual(postingchecks.content_sha256(posting), hashlib.sha256(canonical.encode("utf-8")).hexdigest())
        for field in ("board", "key", "title", "location", "description"):
            with self.subTest(field=field):
                changed = dict(posting, **{field: posting[field] + " "})
                self.assertNotEqual(postingchecks.content_sha256(changed), postingchecks.content_sha256(posting))
        unrelated = dict(posting, url="https://example.com/other", listed=True, captured_at="2026-12-12T00:00:00Z")
        self.assertEqual(postingchecks.content_sha256(unrelated), postingchecks.content_sha256(posting))


class LocationTest(Folder):
    def test_the_location_check_follows_the_filter_s_reading_of_the_field(self):
        postings = self.postings()
        for key, status in (("11", "match"), ("12", "mismatch"), ("13", "unclear")):
            with self.subTest(key=key):
                posting = postings[("greenhouse/alpha", key)]
                self.assertEqual(postingchecks.location_check(posting), {
                    "status": status, "passage": posting["location"],
                    "evidence": {"path": posting["source"]["path"], "sha256": body_sha(ALPHA),
                                 "field": f"jobs[{posting['source']['index']}].location.name"}})
        linear = postingchecks.location_check(postings[("ashby/beta", U1)])
        self.assertEqual((linear["status"], linear["evidence"]["field"]), ("match", "jobs[0].location"))


class AuthorizationTest(Folder):
    def test_each_reading_is_shown_with_the_sentence_that_decided_it(self):
        postings = self.postings()
        cases = {("greenhouse/alpha", "11"): ("hedged", "Visa sponsorship is decided case by case."),
                 ("greenhouse/alpha", "12"): ("does-not-sponsor", "We are unable to sponsor visas for this role."),
                 ("greenhouse/alpha", "13"): ("citizen-or-clearance", "U.S. citizenship is required for this role."),
                 ("ashby/beta", U1): ("sponsors", "We sponsor visas for this role."),
                 ("ashby/beta", U2): ("ambiguous", "We sponsor visas.")}
        for where, (status, passage) in cases.items():
            with self.subTest(where=where):
                posting = postings[where]
                result = postingchecks.authorization_check(posting)
                self.assertEqual((result["status"], result["passage"]), (status, passage))
                start, end = result["evidence"]["span"]
                self.assertEqual(evidence.plain(posting["description"])[start:end], passage)
                field = "content" if where[0].startswith("greenhouse/") else "descriptionHtml"
                self.assertEqual(result["evidence"]["field"], f"jobs[{posting['source']['index']}].{field}")
                self.assertEqual(result["evidence"]["sha256"], posting["source"]["sha256"])

    def test_the_passage_is_the_first_sentence_of_the_deciding_kind(self):
        posting = dict(self.postings()[("greenhouse/alpha", "11")],
                       description=html.escape("<p>We sponsor visas. Visa sponsorship is decided case by case.</p>"))
        result = postingchecks.authorization_check(posting)
        self.assertEqual((result["status"], result["passage"]), ("hedged", "Visa sponsorship is decided case by case."))

    def test_a_silent_posting_has_no_passage_and_no_span(self):
        result = postingchecks.authorization_check(self.postings()[("greenhouse/alpha", "14")])
        self.assertEqual((result["status"], result["passage"]), ("silent", ""))
        self.assertNotIn("span", result["evidence"])


class PayTest(Folder):
    def test_a_range_is_stated_a_tiny_one_is_a_placeholder_and_none_is_not_stated(self):
        postings = self.postings()
        for key, status, passage in (("11", "stated", "$150,000 — $200,000 USD"),
                                     ("13", "placeholder", "$1 — $2 USD")):
            with self.subTest(key=key):
                posting = postings[("greenhouse/alpha", key)]
                result = postingchecks.pay_check(posting)
                self.assertEqual((result["status"], result["passage"]), (status, passage))
                start, end = result["evidence"]["span"]
                self.assertEqual(evidence.plain(posting["description"])[start:end], passage)
        silent = postingchecks.pay_check(postings[("greenhouse/alpha", "14")])
        self.assertEqual((silent["status"], silent["passage"]), ("not stated", ""))
        self.assertEqual(silent["evidence"], {"path": postings[("greenhouse/alpha", "14")]["source"]["path"],
                                              "sha256": body_sha(ALPHA), "field": "jobs[3].content"})

    def test_a_placeholder_tops_out_at_10_in_its_currency(self):
        posting = self.postings()[("greenhouse/alpha", "14")]
        for text, status in (("Pay: $5 — $10 USD", "placeholder"), ("Pay: $5 — $11 USD", "stated")):
            with self.subTest(text=text):
                changed = dict(posting, description=html.escape(f"<p>{text}</p>"))
                self.assertEqual(postingchecks.pay_check(changed)["status"], status)


class LiveTest(Folder):
    def test_the_latest_lookup_of_each_posting_counts(self):
        first = self.lookups("lookups-1", [lookup(11, "not found", 404, "2026-12-11T15:00:00Z"),
                                           lookup(12, "open", 200, "2026-12-11T15:00:01Z")])
        second = self.lookups("lookups-2", [lookup(11, "open", 200, "2026-12-11T16:00:00Z")])
        found = postingchecks.read_lookups([first, second])
        self.assertEqual(found[("greenhouse/alpha", "11")], {
            "outcome": "open", "status": 200, "requested_at": "2026-12-11T16:00:00Z",
            "path": f"{second.as_posix()}/raw/greenhouse-alpha-11.body.gz",
            "sha256": lookup(11, "open", 200, "2026-12-11T16:00:00Z")["sha256"]})
        self.assertEqual(found[("greenhouse/alpha", "12")]["path"], f"{first.as_posix()}/raw/greenhouse-alpha-12.body.gz")

    def test_a_greenhouse_posting_is_live_only_on_an_open_lookup(self):
        run = self.lookups("lookups", [lookup(11, "open", 200, "2026-12-11T16:00:00Z")])
        record = postingchecks.read_lookups([run])[("greenhouse/alpha", "11")]
        self.assertEqual(postingchecks.live_check("greenhouse/alpha", lookup=record), {
            "status": "live", "checked_at": "2026-12-11T16:00:00Z",
            "evidence": {"path": record["path"], "sha256": record["sha256"], "field": "id"}})
        for outcome, status in (("not found", "unavailable"), ("redirect not followed", "unverified"),
                                ("HTTP 500", "unverified"), ("unverified: the answer names posting 99, not 11", "unverified")):
            with self.subTest(outcome=outcome):
                result = postingchecks.live_check("greenhouse/alpha", lookup=dict(record, outcome=outcome))
                self.assertEqual((result["status"], result["checked_at"]), (status, "2026-12-11T16:00:00Z"))
                self.assertEqual(result["evidence"], {"path": record["path"], "sha256": record["sha256"]})
        self.assertIsNone(postingchecks.live_check("greenhouse/alpha", posting=self.postings()[("greenhouse/alpha", "11")]))

    def test_a_linear_posting_is_listed_as_of_the_capture(self):
        postings = self.postings()
        self.assertEqual(postingchecks.live_check("ashby/beta", posting=postings[("ashby/beta", U1)]), {
            "status": "listed", "checked_at": CAPTURED,
            "evidence": {"path": postings[("ashby/beta", U1)]["source"]["path"], "sha256": body_sha(BETA),
                         "field": "jobs[0].isListed"}})
        unlisted = postingchecks.live_check("ashby/beta", posting=postings[("ashby/beta", U2)])
        self.assertEqual((unlisted["status"], unlisted["checked_at"]), ("unverified", CAPTURED))
        self.assertIsNone(postingchecks.live_check("ashby/beta"))

    def test_checks_for_gives_the_four_checks_and_liveness_only_when_there_is_evidence(self):
        postings = self.postings()
        record = postingchecks.read_lookups([self.lookups("lookups", [lookup(11, "open", 200, "2026-12-11T16:00:00Z")])])
        posting = postings[("greenhouse/alpha", "11")]
        found = postingchecks.checks_for("greenhouse/alpha", posting, record[("greenhouse/alpha", "11")])
        self.assertEqual(found, {"live": postingchecks.live_check("greenhouse/alpha", lookup=record[("greenhouse/alpha", "11")]),
                                 "location": postingchecks.location_check(posting),
                                 "authorization": postingchecks.authorization_check(posting),
                                 "pay": postingchecks.pay_check(posting)})
        self.assertEqual(set(postingchecks.checks_for("greenhouse/alpha", postings[("greenhouse/alpha", "12")])),
                         {"location", "authorization", "pay"})
        remembered = postingchecks.checks_for("greenhouse/alpha", None, dict(record[("greenhouse/alpha", "11")],
                                                                             outcome="not found"))
        self.assertEqual(set(remembered), {"live"})


class VerdictTest(unittest.TestCase):
    def test_a_posting_the_filter_rejects_is_skipped_with_the_filter_s_reasons(self):
        result = postingchecks.verdict(kept(fate="rejected", reasons=["location", "experience"]), {})
        self.assertEqual(result, {"verdict": "skip", "reasons": ["the filter rejects it (location, experience)"]})

    def test_a_hard_mismatch_is_a_skip(self):
        cases = {"authorization mismatch (citizen-or-clearance)": {"authorization": check("citizen-or-clearance")},
                 "authorization mismatch (does-not-sponsor)": {"authorization": check("does-not-sponsor")},
                 "location mismatch (London, UK)": {"location": check("mismatch", passage="London, UK")},
                 "unavailable at its own address (checked 2026-12-11T14:43:15Z)":
                     {"live": check("unavailable", checked_at="2026-12-11T14:43:15Z")}}
        for reason, checks in cases.items():
            with self.subTest(reason=reason):
                self.assertEqual(postingchecks.verdict(kept(), checks), {"verdict": "skip", "reasons": [reason]})

    def test_qualified_or_conflicting_sponsorship_wording_is_escalated(self):
        for status in ("hedged", "ambiguous"):
            with self.subTest(status=status):
                self.assertEqual(postingchecks.verdict(kept(), {"authorization": check(status)}),
                                 {"verdict": "escalate", "reasons": [f"sponsorship wording is {status}"]})

    def test_review_an_unclear_location_unverified_liveness_and_no_record_are_deferred(self):
        cases = [("the filter holds it for review (location unresolved)",
                  kept(fate="review", review_reasons=["location unresolved"]), {}),
                 ("location needs clarification (Remote)", kept(), {"location": check("unclear", passage="Remote")}),
                 ("liveness unverified (checked 2026-12-11T16:00:00Z)", kept(),
                  {"live": check("unverified", checked_at="2026-12-11T16:00:00Z")}),
                 ("not in the capture, and no lookup", None, {})]
        for reason, record, checks in cases:
            with self.subTest(reason=reason):
                self.assertEqual(postingchecks.verdict(record, checks), {"verdict": "defer", "reasons": [reason]})

    def test_a_posting_missing_from_the_capture_is_judged_by_its_lookup(self):
        self.assertEqual(postingchecks.verdict(None, {"live": check("unavailable", checked_at="T")}),
                         {"verdict": "skip", "reasons": ["unavailable at its own address (checked T)"]})

    def test_silent_sponsorship_is_kept_with_a_note_for_the_approver(self):
        result = postingchecks.verdict(kept(), {"authorization": check("silent"), "location": check("match"),
                                                "pay": check("not stated"), "live": check("live", checked_at="T")})
        self.assertEqual(result, {"verdict": "keep", "reasons": [
            "sponsorship unknown: on a list only if the approver acknowledges it"]})
        self.assertEqual(postingchecks.verdict(kept(), {"authorization": check("sponsors")}),
                         {"verdict": "keep", "reasons": []})

    def test_skip_wins_over_escalate_and_defer_and_every_reason_is_kept(self):
        result = postingchecks.verdict(kept(fate="review", review_reasons=["location unresolved"]),
                                       {"authorization": check("hedged"),
                                        "live": check("unavailable", checked_at="T")})
        self.assertEqual(result["verdict"], "skip")
        self.assertEqual(sorted(result["reasons"]), sorted([
            "the filter holds it for review (location unresolved)", "sponsorship wording is hedged",
            "unavailable at its own address (checked T)"]))
        self.assertEqual(postingchecks.verdict(kept(fate="review", review_reasons=["description blank"]),
                                               {"authorization": check("ambiguous")})["verdict"], "escalate")


class GateItemTest(Folder):
    def test_the_gate_item_carries_the_posting_its_content_hash_and_its_checks(self):
        posting = self.postings()[("greenhouse/alpha", "11")]
        record = postingchecks.read_lookups([self.lookups("lookups", [lookup(11, "open", 200, "2026-12-11T16:00:00Z")])])
        checks = postingchecks.checks_for("greenhouse/alpha", posting, record[("greenhouse/alpha", "11")])
        item = postingchecks.gate_item(posting, checks)
        self.assertEqual(item, {"board": "greenhouse/alpha", "key": "11", "title": "Machine Learning Engineer",
                                "location": "Boston, MA", "url": "https://job-boards.greenhouse.io/alpha/jobs/11",
                                "content_sha256": postingchecks.content_sha256(posting), "checks": checks})
        proposal = gate.new_proposal("P-TEST-1", items=[item], scope={"boards": ["greenhouse/alpha"]},
                                     issued_at="2026-12-11T17:00:00Z")
        self.assertEqual(proposal["items"], [item])


class AfterTheCodeTest(Folder):
    """Written after the code, for what statement sweep 5 found (evidence/test-runs/)."""

    def test_a_capture_folder_given_as_text_is_read_the_same_way(self):
        run = self.capture()
        self.assertEqual(postingchecks.read_capture(str(run)), postingchecks.read_capture(run))


if __name__ == "__main__":
    unittest.main()
