"""Tests of the agent loop (agent.py), proposal.classify, Gate.mark_changed (C9.3), gate_cli.py and the fixtures.

WRITTEN BY CLAUDE CODE on 2026-12-17. Not Yash's tests. Expected values come from CONTRACT.md (sections 1, 9-11),
EVALUATION-DESIGN.md (sections 2-4) and the agent's own stated exits. Data: the committed offline fixtures
(HISTORICAL public postings, none from the evaluation pool) and SYNTHETIC board answers. The network is blocked.
"""
import datetime
import hashlib
import json
import pathlib
import shutil
import tempfile
import unittest
import urllib.parse
from unittest import mock

import gate_harness  # noqa: F401  (loads the network guard)
from regression_support import scripted_transport

import agent as AGENT
import app as APP
import gate as GATE
import gate_cli as CLI
import liveness as LIVE
import pause as PAUSE
import policy
import proposal as PROP
import review_card as CARD

PROJECT = pathlib.Path(__file__).resolve().parent.parent
NOW = datetime.datetime(2026, 12, 17, 15, 0, 0, tzinfo=datetime.timezone.utc)
FIXTURES = PROJECT / "fixtures" / "listings"
GOOD = "SYNTHETIC test reason: my own words about this card."


def project(test):
    d = tempfile.TemporaryDirectory()
    test.addCleanup(d.cleanup)
    root = pathlib.Path(d.name) / "project"
    (root / "config").mkdir(parents=True)
    shutil.copy2(PROJECT / "config" / "approvers.json", root / "config" / "approvers.json")
    shutil.copytree(FIXTURES, root / "fixtures" / "listings")
    return root


def listing(board):
    return json.loads((FIXTURES / LIVE.LISTING_FILES[board]).read_text(encoding="utf-8"))


def files(root):
    return sorted(str(p.relative_to(root)) for p in root.rglob("*") if p.is_file())


class Clock:
    def __init__(self):
        self.now = NOW

    def __call__(self):
        return self.now


def answers(by_url):
    """A transport that answers each listing URL from a list of answers, in order (the last one repeats)."""
    calls = []

    def get(url):
        policy.check_request("GET", url)
        calls.append(url)
        seq = by_url[url]
        return dict(seq[min(sum(1 for c in calls if c == url) - 1, len(seq) - 1)])
    return get, calls


def ok(board):
    return {"status": 200, "body": json.dumps(listing(board)).encode("utf-8")}


class OfflineRun(unittest.TestCase):
    def test_a_finished_run_writes_only_under_simulated_and_records_every_step(self):
        root = project(self)
        before = files(root)
        end = AGENT.start_run(root, "offline", "t-run", clock=Clock())
        self.assertEqual((end["status"], end["requests_used"]), ("finished", 2))
        new = [f for f in files(root) if f not in before]
        self.assertTrue(new and all(f.startswith("simulated/") for f in new), new)
        store = root / "simulated"
        events = [json.loads(x) for x in (store / "runs/t-run/timeline.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assertEqual([(e["step"], e["event"]) for e in events],
                         [("preflight", "passed"), ("observe", "response"), ("observe", "response"),
                          ("decide", "classified"), ("propose", "written"), ("compare", "done")])
        for e in events[1:3]:
            self.assertEqual(hashlib.sha256((store / e["raw_file"]).read_bytes()).hexdigest(), e["sha256"])
        prop = CARD.load_proposal(store, "prop-t-run")
        self.assertEqual((prop["data_label"], prop["scope"]["observation_date"]), ("SIMULATED", prop["observed_at"][:10]))
        self.assertEqual(prop["counts"]["evaluated"], len(listing("anthropic")["jobs"]) + len(listing("openai")["jobs"]))
        self.assertEqual(prop["counts"]["in_batch_1"], min(10, prop["counts"]["proposed"]))

    def test_the_proposal_goes_through_the_gate_and_adds_only_a_simulated_entry(self):
        root = project(self)
        clock = Clock()
        AGENT.start_run(root, "offline", "t-run", clock=clock)
        gate = GATE.Gate(root, simulated=True, transport=LIVE.fixture_get(root / "fixtures" / "listings"), clock=clock)
        app = APP.ReviewApp(gate, port=8765)
        prop = CARD.load_proposal(root / "simulated", "prop-t-run")
        key = prop["items"][0]["key"]
        status, _, body = app.handle("GET", "/api/card?" + urllib.parse.urlencode({"proposal_id": "prop-t-run", "key": key}),
                                     {"Host": "127.0.0.1:8765"})
        card = json.loads(body)
        form = {"proposal_id": "prop-t-run", "posting_key": key, "card_hash": card["card_hash"],
                "proposal_fingerprint": card["proposal_fingerprint"], "decision": "approve", "reason": GOOD,
                "approver": "Yash Saraf", "token": app.session_token}
        status, _, body = app.handle("POST", "/decide", {"Host": "127.0.0.1:8765", "Origin": "http://127.0.0.1:8765",
                                                          "Content-Type": APP.FORM_TYPE}, urllib.parse.urlencode(form).encode())
        self.assertEqual(json.loads(body)["result"], "added")
        entry = gate.shortlist_entry(key)
        self.assertEqual((entry["simulated"], entry["liveness"]), (True, "simulated"))
        self.assertFalse((root / "shortlist").exists())                 # nothing in the real shortlist (C10.4)

    def test_paused_before_the_start_is_refused_and_writes_nothing(self):
        root = project(self)
        PAUSE.pause("Yash Saraf", "SYNTHETIC: paused before the run", root=root)
        before = files(root)
        with self.assertRaises(AGENT.Refused):
            AGENT.start_run(root, "offline", "t-run", clock=Clock())
        self.assertEqual(files(root), before)

    def test_a_pause_during_the_run_stops_it_without_a_proposal(self):
        root = project(self)
        fixtures = LIVE.fixture_get(root / "fixtures" / "listings")

        def pausing(url):
            if PAUSE.state(root)[0] == "running":
                PAUSE.pause("Yash Saraf", "SYNTHETIC: paused during the run", root=root)
            return fixtures(url)
        end = AGENT.start_run(root, "offline", "t-run", transport=pausing, clock=Clock())
        self.assertEqual((end["status"], end["reason"], end["proposal"]), ("stopped", "paused", None))
        self.assertFalse((root / "simulated" / "proposals").exists())

    def test_d1_a_board_that_answers_404_stops_the_run_with_no_proposal_and_no_retry(self):
        root = project(self)
        get, calls = answers({LIVE.LISTING_URLS["anthropic"]: [{"status": 404, "body": b'{"error":"not found"}'}],
                              LIVE.LISTING_URLS["openai"]: [ok("openai")]})
        end = AGENT.start_run(root, "offline", "t-run", transport=get, clock=Clock())
        self.assertEqual((end["status"], end["reason"], end["proposal"]), ("stopped", "board_fetch_failed", None))
        self.assertEqual(calls, [LIVE.LISTING_URLS["anthropic"]])
        self.assertFalse((root / "simulated" / "proposals").exists())

    def test_a_503_is_retried_and_every_attempt_is_saved(self):
        root = project(self)
        get, calls = answers({LIVE.LISTING_URLS["anthropic"]: [{"status": 503, "body": b"busy"}, {"status": 503, "body": b"busy"},
                                                               ok("anthropic")],
                              LIVE.LISTING_URLS["openai"]: [ok("openai")]})
        end = AGENT.start_run(root, "offline", "t-run", transport=get, clock=Clock())
        self.assertEqual((end["status"], end["requests_used"]), ("finished", 4))
        saved = sorted(p.name for p in (root / "simulated/runs/t-run/anthropic").iterdir())
        self.assertEqual(saved, ["raw-greenhouse-anthropic-attempt1-http503.json", "raw-greenhouse-anthropic-attempt2-http503.json",
                                 "raw-greenhouse-anthropic-attempt3-http200.json"])

    def test_three_failures_stop_the_board_and_the_budget_is_enforced(self):
        root = project(self)
        busy = {LIVE.LISTING_URLS[b]: [{"status": 503, "body": b"busy"}] for b in AGENT.BOARDS}
        get, calls = answers(busy)
        end = AGENT.start_run(root, "offline", "t-run", transport=get, clock=Clock())
        self.assertEqual((end["reason"], len(calls)), ("board_fetch_failed", 3))
        root2 = project(self)
        get, calls = answers(busy)
        with mock.patch.object(AGENT, "MAX_REQUESTS", 2):
            end = AGENT.start_run(root2, "offline", "t-run", transport=get, clock=Clock())
        self.assertEqual((end["reason"], len(calls), end["requests_used"]), ("budget_exhausted", 2, 2))

    def test_c102_the_request_budget_is_14_for_a_run_and_for_a_liveness_check(self):
        self.assertEqual((AGENT.MAX_REQUESTS, LIVE.MAX_GETS_PER_CHECK), (14, 14))

    def test_an_empty_listing_stops_the_run(self):
        root = project(self)
        get, _ = answers({LIVE.LISTING_URLS["anthropic"]: [{"status": 200, "body": b'{"jobs": []}'}],
                          LIVE.LISTING_URLS["openai"]: [ok("openai")]})
        end = AGENT.start_run(root, "offline", "t-run", transport=get, clock=Clock())
        self.assertEqual((end["status"], end["reason"]), ("stopped", "board_fetch_failed"))

    def test_a_run_id_is_used_once_and_must_be_safe(self):
        root = project(self)
        AGENT.start_run(root, "offline", "t-run", clock=Clock())
        for bad in ("t-run", "../escape", "a b"):
            with self.subTest(bad):
                with self.assertRaises(AGENT.Refused):
                    AGENT.start_run(root, "offline", bad, clock=Clock())


class LiveRun(unittest.TestCase):
    def approve(self, root, run_id="live-1", by="Yash Saraf", reason="SYNTHETIC: approving this live test run"):
        (root / "config" / "live-approval.json").write_text(json.dumps(
            {"run_id": run_id, "approved_by": by, "reason": reason, "approved_on": "2026-12-17"}), encoding="utf-8")

    def unseal(self, root):
        d = root / "evaluation" / "heldout"
        d.mkdir(parents=True)
        for name, seal in (("key_map.json", "key_map.sha256"), ("labels.csv", "labels.sha256")):
            (d / name).write_bytes(b"SYNTHETIC")
            (d / seal).write_text(hashlib.sha256(b"SYNTHETIC").hexdigest() + f"  heldout-{name}\n", encoding="utf-8")

    def test_live_needs_a_recorded_approval_of_this_run_id(self):
        root = project(self)
        self.unseal(root)
        for setup in (lambda: None, lambda: self.approve(root, run_id="live-2"), lambda: self.approve(root, by="Someone Else"),
                      lambda: self.approve(root, reason="short")):
            setup()
            with self.assertRaises(AGENT.Refused):
                AGENT.start_run(root, "live", "live-1", transport=scripted_transport(), clock=Clock())
        self.assertFalse((root / "runs").exists())

    def test_live_is_refused_while_the_held_out_set_is_sealed(self):
        root = project(self)
        self.approve(root)
        with self.assertRaises(AGENT.Refused) as e:
            AGENT.start_run(root, "live", "live-1", transport=scripted_transport(), clock=Clock())
        self.assertIn("not unsealed", str(e.exception))
        self.unseal(root)
        (root / "evaluation" / "heldout" / "labels.csv").write_bytes(b"changed")
        with self.assertRaises(AGENT.Refused):
            AGENT.start_run(root, "live", "live-1", transport=scripted_transport(), clock=Clock())

    def test_an_approved_live_run_after_unsealing_writes_the_real_store(self):
        root = project(self)
        self.approve(root)
        self.unseal(root)
        get, _ = answers({LIVE.LISTING_URLS[b]: [ok(b)] for b in AGENT.BOARDS})
        end = AGENT.start_run(root, "live", "live-1", transport=get, clock=Clock())
        self.assertEqual(end["status"], "finished")
        self.assertEqual(CARD.load_proposal(root, "prop-live-1")["data_label"], "LIVE")
        self.assertFalse((root / "simulated").exists())


class Classify(unittest.TestCase):
    """proposal.classify on a fixture posting JS5 proposed, then with one authorization sentence added (C1.4, N8)."""

    def posting(self, extra=None):
        doc = listing("openai")
        rules = PROP.load_rules(PROJECT)
        for i, job in enumerate(doc["jobs"]):
            out = PROP.classify(job, "openai", i, doc, "f.json", "0" * 64, "t", rules)
            if out["outcome"] == "propose":
                break
        else:
            self.skipTest("no proposed posting in the fixtures")
        if extra:
            job = dict(job, descriptionHtml=job["descriptionHtml"] + f"<p>{extra}</p>")
            doc = dict(doc, jobs=doc["jobs"][:i] + [job] + doc["jobs"][i + 1:])
            out = PROP.classify(job, "openai", i, doc, "f.json", "0" * 64, "t", rules)
        return out

    def test_a_proposed_posting_has_the_fields_the_card_needs(self):
        out = self.posting()
        for field in ("key", "category", "score", "reasons", "claims", "authorization", "authorization_matches",
                      "quoted_untrusted", "evidence"):
            self.assertIn(field, out)

    def test_explicit_citizenship_wording_skips_and_uncertain_wording_escalates(self):
        self.assertEqual(self.posting("U.S. citizenship is required for this role.")["outcome"], "skip")
        self.assertEqual(self.posting("This role is subject to ITAR.")["outcome"], "escalate")
        self.assertEqual(self.posting("We are unable to sponsor visas.")["outcome"], "escalate")

    def test_recorded_advice_resolves_an_escalation(self):
        base = self.posting("This role is subject to ITAR.")
        rules = PROP.load_rules(PROJECT)
        doc = listing("openai")
        i = int(base["evidence"]["json_path"][5:-1])
        job = dict(doc["jobs"][i], descriptionHtml=doc["jobs"][i]["descriptionHtml"] + "<p>This role is subject to ITAR.</p>")
        doc = dict(doc, jobs=doc["jobs"][:i] + [job] + doc["jobs"][i + 1:])
        stop = {base["key"]: {"key": base["key"], "outcome": "do-not-proceed", "date": "2026-12-17"}}
        go = {base["key"]: {"key": base["key"], "outcome": "proceed", "date": "2026-12-17"}}
        self.assertEqual(PROP.classify(job, "openai", i, doc, "f.json", "0" * 64, "t", rules, stop)["outcome"], "skip")
        self.assertEqual(PROP.classify(job, "openai", i, doc, "f.json", "0" * 64, "t", rules, go)["outcome"], "propose")


class LaterRun(unittest.TestCase):
    """C9.3: a later run that finds a posting's content changed marks its entry needs_re_review."""

    def test_a_later_run_marks_a_changed_entry_and_leaves_the_others(self):
        root = project(self)
        clock = Clock()
        AGENT.start_run(root, "offline", "run-1", clock=clock)
        gate = GATE.Gate(root, simulated=True, transport=LIVE.fixture_get(root / "fixtures" / "listings"), clock=clock)
        app = APP.ReviewApp(gate, port=8765)
        prop = CARD.load_proposal(root / "simulated", "prop-run-1")
        keys = [i["key"] for i in prop["items"][:2]]
        for key in keys:
            card = CARD.show_card(root / "simulated", "prop-run-1", key, True)
            out = gate.submit(GATE.RequestCheck(1, 1, 1), "prop-run-1", key, card["card_hash"], card["proposal_fingerprint"],
                              "approve", GOOD, "Yash Saraf")
            self.assertEqual(out.result, "added")
        board, pid = keys[0].split(":", 1)
        path = root / "fixtures" / "listings" / LIVE.LISTING_FILES[board]
        doc = json.loads(path.read_text(encoding="utf-8"))
        for job in doc["jobs"]:
            if str(job["id"]) == pid:
                job["title"] = job["title"] + " (SYNTHETIC change)"
        path.write_text(json.dumps(doc), encoding="utf-8")
        clock.now = NOW + datetime.timedelta(hours=1)
        end = AGENT.start_run(root, "offline", "run-2", clock=clock)
        self.assertEqual(end["marked_needs_re_review"], [keys[0]])
        self.assertEqual((gate.shortlist_entry(keys[0])["status"], gate.shortlist_entry(keys[0])["status_reason"]),
                         ("needs_re_review", "posting_changed"))
        self.assertEqual(gate.shortlist_entry(keys[1])["status"], "approved")

    def test_mark_changed_ignores_unlisted_and_unchanged_entries(self):
        root = project(self)
        gate = GATE.Gate(root, simulated=True, clock=Clock())
        self.assertEqual(gate.mark_changed({}, "runs/x/"), [])
        self.assertEqual(gate._versions(), [])


class GateCli(unittest.TestCase):
    def test_show_staleness_and_refusals(self):
        root = project(self)
        code, text = CLI.run(["show", "--offline"], root=root)
        self.assertEqual((code, json.loads(text)["currently_approved"]), (0, []))
        self.assertEqual(CLI.run(["staleness"], root=root, clock=Clock())[0], 0)
        self.assertEqual(CLI.run(["verify", "anthropic:1"], root=root, transport=scripted_transport())[0], 1)
        PAUSE.pause("Yash Saraf", "SYNTHETIC: paused", root=root)
        self.assertEqual(CLI.run(["staleness"], root=root)[0], 2)


class Fixtures(unittest.TestCase):
    def test_the_manifest_matches_the_fixture_files(self):
        manifest = json.loads((PROJECT / "fixtures" / "MANIFEST.json").read_text(encoding="utf-8"))
        for name, info in manifest["listings"].items():
            data = (FIXTURES / name).read_bytes()
            self.assertEqual(hashlib.sha256(data).hexdigest(), info["sha256"])
            self.assertEqual(len(json.loads(data)["jobs"]), info["postings"])

    def test_no_fixture_posting_is_in_the_evaluation_pool(self):
        import sys
        sys.path.insert(0, str(PROJECT / "evaluation"))
        import build_pool as POOL
        try:
            pool, counts = POOL.build()
        except OSError:
            self.skipTest("the JS3 and JS5 folders are not next to this one")
        self.assertEqual(counts["pool"], 532)
        keys = {p["key"] for p in json.loads((PROJECT / "fixtures" / "MANIFEST.json").read_text(encoding="utf-8"))["postings"]}
        self.assertEqual(keys & set(pool), set())


if __name__ == "__main__":
    unittest.main()
