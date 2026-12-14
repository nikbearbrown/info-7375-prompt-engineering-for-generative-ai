"""JS5 offline tests. Written by Claude Code on 2026-12-13 in the same session as the code, from
APPROVAL.md; NOT written before the code. Saloni's own tests, written from APPROVAL.md before reading
js5/, go in tests/test_saloni.py.

    python3 -m unittest discover -s tests -t . -v
"""
import copy
import datetime as dt
import json
import os
import tempfile
import time
import unittest

from js5 import eligibility, gate, packet_check, pii, propose, retention
from js5.act import export, simulated_closure
from js5.common import HERE, config, iso, sha256_file
from js5.fetch import FetchResult
from js5.filter import load_filter
from js5.fingerprint import fingerprint
from js5.policy import Policy
from js5.verify_source import a9_failures, fresh, read_ashby_page

NOW = dt.datetime(2026, 12, 13, 15, 0, tzinfo=dt.timezone.utc)
OWNERS = {"owner": "Saloni M", "approvers": ["Saloni M"], "pausers": ["Saloni M"],
          "escalation": {"work-authorization-ambiguous": "an international-student advisor"}}
GATE = {"attention_budget_items": 3, "expiry_hours": 24, "min_live_skip_rate": 0.5, "fresh_gets_per_verify": 20}
ELIG = config("eligibility")
NO_PAUSE = os.path.join(tempfile.gettempdir(), "js5-test-no-such-pause-file")


def wr(path, s, mode="w"):
    with open(path, mode) as f:
        f.write(s)


def posting(i, title="Machine Learning Engineer", location="Boston, MA", text=None, system="greenhouse"):
    board = "anthropic" if system == "greenhouse" else "openai"
    pid = str(1000 + i) if system == "greenhouse" else f"0000000{i}-0000-0000-0000-000000000000"
    return {"uid": f"{system}:{board}:{pid}", "system": system, "board": board, "id": pid, "title": title,
            "location": location, "url": f"https://example.invalid/{pid}",
            "text": text or ("Python SQL MLflow evaluation. " * 20)}


class EvalFile:
    """A real eval results file on disk, so A8 can check its sha256."""

    def __init__(self):
        self.dir = tempfile.mkdtemp()
        self.path = os.path.join(self.dir, "results-test.json")
        with open(self.path, "w") as f:
            json.dump({"filter_version": "1.0", "eligibility_version": ELIG["eligibility_version"]}, f)

    def ref(self):
        return {"file": os.path.relpath(self.path, HERE), "sha256": sha256_file(self.path), "filter_version": "1.0",
                "eligibility_version": ELIG["eligibility_version"], "skip_rate": 0.7, "leaks_by_category": {}}


def make_proposal(n=2, eval_ref=None, live=True, extra_skips=10, **kw):
    ps = [posting(i, **kw) for i in range(n)]
    reports = [{"key": "greenhouse:anthropic", "seen": True, "observed_utc": iso(NOW - dt.timedelta(hours=1))},
               {"key": "ashby:openai", "seen": True, "observed_utc": iso(NOW - dt.timedelta(hours=1))}]
    ps += [posting(100 + i, title="Account Executive") for i in range(extra_skips)]
    lv = [{"uid": p["uid"], "status": "live" if live else "unknown", "check": "test", "url": p["url"],
           "http_status": 200, "checked_utc": iso(NOW)} for p in ps]
    raw = {p["uid"]: "<p>content %s</p>" % p["uid"] for p in ps}
    props, queue, decisions, summary = propose.build(ps, reports, raw, lv, load_filter(), ELIG, GATE, NOW, eval_ref)
    return props, queue, decisions, summary, raw


class TestFingerprint(unittest.TestCase):
    def setUp(self):
        self.ev = EvalFile()
        self.p = make_proposal(eval_ref=self.ev.ref())[0][0]

    def test_stable_and_64_hex(self):
        self.assertEqual(fingerprint(self.p), self.p["fingerprint"])
        self.assertEqual(len(self.p["fingerprint"]), 64)

    def test_one_changed_posting_changes_it(self):
        for change in (lambda q: q["items"][0].update(title=q["items"][0]["title"] + "!"),
                       lambda q: q["items"][0].update(text_sha256="0" * 64),
                       lambda q: q["items"][0].update(location="London, UK"),
                       lambda q: q["items"].pop(),
                       lambda q: q.update(expires_utc=iso(NOW + dt.timedelta(days=9))),
                       lambda q: q["eval_ref"].update(sha256="f" * 64)):
            q = copy.deepcopy(self.p)
            change(q)
            self.assertNotEqual(fingerprint(q), self.p["fingerprint"])

    def test_how_found_is_not_in_it(self):
        q = copy.deepcopy(self.p)
        q["items"][0]["score"] = 99
        q["items"][0]["liveness_t0"]["checked_utc"] = "2030-01-01T00:00:00+00:00"
        self.assertEqual(fingerprint(q), self.p["fingerprint"])


class TestGate(unittest.TestCase):
    def setUp(self):
        self.ev = EvalFile()
        self.p = make_proposal(eval_ref=self.ev.ref())[0][0]

    def approve(self, p=None, by="Saloni M"):
        p = p or self.p
        return gate.make_decision(p, "approve", by, "read all items", OWNERS, GATE, NOW, p["fingerprint"][:12], NO_PAUSE)

    def live_fresh(self, p=None):
        return {it["uid"]: {"status": "live", "changed": []} for it in (p or self.p)["items"]}

    def check(self, rec, p=None, now=NOW, fresh_=None, revoked=frozenset()):
        p = p or self.p
        return gate.check_approval(rec, p, OWNERS, GATE, now, self.live_fresh(p) if fresh_ is None else fresh_,
                                   revoked=revoked, pause_file=NO_PAUSE)

    def test_ready_then_approval_counts(self):
        self.assertEqual(gate.auto_outcome(self.p, OWNERS, GATE, NOW, NO_PAUSE)[0], "ready")
        res = self.check(self.approve())
        self.assertTrue(res["counts"], res)

    def test_A2_unknown_person_cannot_decide(self):
        with self.assertRaises(gate.GateRefused):
            self.approve(by="Claude")

    def test_reviewed_prefix_must_match(self):
        with self.assertRaises(gate.GateRefused):
            gate.make_decision(self.p, "approve", "Saloni M", "ok", OWNERS, GATE, NOW, "deadbeef0000", NO_PAUSE)

    def test_reason_required(self):
        with self.assertRaises(gate.GateRefused):
            gate.make_decision(self.p, "approve", "Saloni M", "  ", OWNERS, GATE, NOW, self.p["fingerprint"][:12], NO_PAUSE)

    def test_A1_a_refusal_never_counts(self):
        rec = gate.make_decision(self.p, "refuse", "Saloni M", "no", OWNERS, GATE, NOW, self.p["fingerprint"][:12], NO_PAUSE)
        self.assertIn("A1", self.check(rec)["failed"])

    def test_A3_changed_posting_does_not_ride_on_old_yes(self):
        rec = self.approve()
        q = copy.deepcopy(self.p)
        q["items"][0]["title"] = "Machine Learning Engineer (changed)"
        self.assertIn("A3", self.check(rec, p=q)["failed"])

    def test_A4_expiry(self):
        rec = self.approve()
        self.assertIn("A4", self.check(rec, now=NOW + dt.timedelta(hours=30))["failed"])

    def test_A5_revoked_and_paused(self):
        rec = self.approve()
        self.assertIn("A5", self.check(rec, revoked={rec["record_id"]})["failed"])
        with tempfile.NamedTemporaryFile("w", delete=False) as f:
            f.write("paused by Saloni for the test")
        res = gate.check_approval(rec, self.p, OWNERS, GATE, NOW, self.live_fresh(), revoked=set(), pause_file=f.name)
        self.assertIn("A5", res["failed"])
        self.assertEqual(gate.auto_outcome(self.p, OWNERS, GATE, NOW, f.name)[0], "refuse")

    def test_A6_items_reviewed_must_equal_items(self):
        rec = self.approve()
        rec["items_reviewed"] = rec["items_reviewed"][:1]
        self.assertIn("A6", self.check(rec)["failed"])

    def test_A8_missing_or_changed_eval(self):
        p = make_proposal(eval_ref=None)[0][0]
        self.assertEqual(gate.auto_outcome(p, OWNERS, GATE, NOW, NO_PAUSE)[0], "refuse")
        with open(self.ev.path, "a") as f:
            f.write(" ")
        self.assertEqual(gate.auto_outcome(self.p, OWNERS, GATE, NOW, NO_PAUSE)[0], "refuse")

    def test_A8_proposal_under_older_rules_is_refused(self):
        q = copy.deepcopy(self.p)
        q["scope"]["eligibility_version"] = "0.9"
        q["eval_ref"]["eligibility_version"] = "0.9"
        q["fingerprint"] = fingerprint(q)
        outcome, reasons = gate.auto_outcome(q, OWNERS, GATE, NOW, NO_PAUSE)
        self.assertEqual(outcome, "refuse")
        self.assertTrue(any("current rules" in r for r in reasons))

    def test_A9_closed_or_changed_at_use(self):
        rec = self.approve()
        uid = self.p["items"][0]["uid"]
        f = self.live_fresh()
        f[uid] = {"status": "gone", "why": "HTTP 404"}
        self.assertIn("A9", self.check(rec, fresh_=f)["failed"])
        f[uid] = {"status": "live", "changed": ["text"]}
        self.assertIn("A9", self.check(rec, fresh_=f)["failed"])

    def test_A9_not_checked_means_not_counted(self):
        rec = self.approve()
        res = gate.check_approval(rec, self.p, OWNERS, GATE, NOW, None, revoked=set(), pause_file=NO_PAUSE)
        self.assertIn("A9", res["failed"])

    def test_every_failed_condition_is_named(self):
        rec = self.approve()
        rec["decision"], rec["by"] = "defer", "Somebody"
        res = self.check(rec, now=NOW + dt.timedelta(days=3))
        self.assertTrue({"A1", "A2", "A4"} <= set(res["failed"]))

    def test_defer_when_liveness_unknown(self):
        p = make_proposal(eval_ref=self.ev.ref(), live=False)[0][0]
        self.assertEqual(gate.auto_outcome(p, OWNERS, GATE, NOW, NO_PAUSE)[0], "defer")
        with self.assertRaises(gate.GateRefused):
            self.approve(p)

    def test_defer_when_run_skips_less_than_half(self):
        p = make_proposal(eval_ref=self.ev.ref(), n=3, extra_skips=1)[0][0]
        self.assertEqual(gate.auto_outcome(p, OWNERS, GATE, NOW, NO_PAUSE)[0], "defer")

    def test_escalate_blocks_approval_and_names_who(self):
        p = make_proposal(eval_ref=self.ev.ref(), text="Python SQL. " * 30 + " Applicants must be a U.S. person under export control rules.")[0][0]
        outcome, reasons = gate.auto_outcome(p, OWNERS, GATE, NOW, NO_PAUSE)
        self.assertEqual(outcome, "escalate")
        self.assertIn("international-student advisor", reasons[0])
        with self.assertRaises(gate.GateRefused):
            self.approve(p)
        rec = gate.make_decision(p, "escalate", "Saloni M", "not mine to judge", OWNERS, GATE, NOW, p["fingerprint"][:12], NO_PAUSE)
        self.assertIn("advisor", rec["escalated_to"])

    def test_refuse_and_defer_always_possible_for_an_approver(self):
        for d in ("refuse", "defer"):
            rec = gate.make_decision(self.p, d, "Saloni M", "not today", OWNERS, GATE, NOW, self.p["fingerprint"][:12], NO_PAUSE)
            self.assertEqual(rec["decision"], d)


class TestRefusedStaysRefused(unittest.TestCase):
    """Regression (audit 2026-12-14): a refused proposal could still be approved. APPROVAL.md section 5."""

    def setUp(self):
        self.ev = EvalFile()
        self.p = make_proposal(eval_ref=self.ev.ref())[0][0]
        self.dir = tempfile.mkdtemp()
        self.log = os.path.join(self.dir, "decisions.jsonl")
        self.approvals = os.path.join(self.dir, "approvals")
        os.makedirs(self.approvals)
        self.old = getattr(gate, "DECISIONS_LOG", None), getattr(gate, "APPROVALS_DIR", None)
        gate.DECISIONS_LOG, gate.APPROVALS_DIR = self.log, self.approvals  # the history make_decision reads

    def tearDown(self):
        gate.DECISIONS_LOG, gate.APPROVALS_DIR = self.old

    def record(self, rec, log=True, file=True):
        """Store a decision the way `js5.gate decide` does: a record file and a line in the log."""
        if file:
            wr(os.path.join(self.approvals, rec["record_id"] + ".json"), json.dumps(rec))
        if log:
            wr(self.log, json.dumps(dict(rec, result="recorded")) + "\n", "a")

    def decide(self, decision, p=None, now=NOW):
        p = p or self.p
        return gate.make_decision(p, decision, "Saloni M", "my words", OWNERS, GATE, now, p["fingerprint"][:12], NO_PAUSE)

    def test_refused_then_approve_is_rejected(self):
        self.record(self.decide("refuse"))
        with self.assertRaises(gate.GateRefused) as cm:
            self.decide("approve", now=NOW + dt.timedelta(minutes=5))
        self.assertIn("was refused", str(cm.exception))
        self.assertIn("cannot be approved later", str(cm.exception))

    def test_either_history_source_alone_is_enough(self):
        rec = self.decide("refuse")
        self.record(rec, log=False)  # only the record file
        self.assertEqual([r for _, r in gate.refusals(self.p["proposal_id"])], [rec["record_id"]])
        os.remove(os.path.join(self.approvals, rec["record_id"] + ".json"))
        self.record(rec, file=False)  # only the log line
        self.assertEqual([r for _, r in gate.refusals(self.p["proposal_id"])], [rec["record_id"]])

    def test_unrefused_proposal_still_approves(self):
        other = copy.deepcopy(self.p)
        other["proposal_id"] = self.p["proposal_id"] + "0"  # P-...-10 must not match P-...-1
        self.record(self.decide("refuse", p=other))
        self.record(self.decide("defer"))  # a defer is not a refusal
        rec = self.decide("approve")
        res = gate.check_approval(rec, self.p, OWNERS, GATE, NOW, {it["uid"]: {"status": "live", "changed": []}
                                  for it in self.p["items"]}, revoked=set(), pause_file=NO_PAUSE)
        self.assertTrue(res["counts"], res)

    def test_approval_stops_counting_once_a_refusal_is_recorded(self):
        rec = self.decide("approve")
        self.record(self.decide("refuse", now=NOW + dt.timedelta(minutes=1)))
        res = gate.check_approval(rec, self.p, OWNERS, GATE, NOW, {it["uid"]: {"status": "live", "changed": []}
                                  for it in self.p["items"]}, revoked=set(), pause_file=NO_PAUSE)
        self.assertFalse(res["counts"])
        self.assertIn("was refused", res["failed"]["A1"])

    def test_history_is_read_not_rewritten(self):
        self.record(self.decide("refuse"))
        before = {n: sha256_file(os.path.join(self.approvals, n)) for n in os.listdir(self.approvals)}
        before["log"] = sha256_file(self.log)
        with self.assertRaises(gate.GateRefused):
            self.decide("approve")
        after = {n: sha256_file(os.path.join(self.approvals, n)) for n in os.listdir(self.approvals)}
        after["log"] = sha256_file(self.log)
        self.assertEqual(before, after)


class TestAttentionBudget(unittest.TestCase):
    def test_only_n_proposed_rest_queued_never_dropped(self):
        props, queue, decisions, summary, _ = make_proposal(n=7)
        self.assertEqual(len(props[0]["items"]), GATE["attention_budget_items"])
        self.assertEqual(len(queue), 7 - GATE["attention_budget_items"])
        self.assertTrue(all(q["why"] == "over attention budget" for q in queue))
        self.assertEqual(summary["candidates"], 7)

    def test_ties_are_interleaved_across_boards(self):
        # found in the first live run: ties sorted by uid put every ashby: uid before greenhouse:
        ps = [posting(i, system="ashby") for i in range(4)] + [posting(10 + i) for i in range(4)]
        reports = [{"key": "greenhouse:anthropic", "seen": True, "observed_utc": iso(NOW)},
                   {"key": "ashby:openai", "seen": True, "observed_utc": iso(NOW)}]
        props = propose.build(ps, reports, {}, [], load_filter(), ELIG, GATE, NOW, None)[0]
        systems = [i["uid"].split(":")[0] for i in props[0]["items"]]
        self.assertEqual(set(systems), {"ashby", "greenhouse"})

    def test_a_list_longer_than_n_cannot_be_approved(self):
        ev = EvalFile()
        p = make_proposal(n=2, eval_ref=ev.ref())[0][0]
        small = dict(GATE, attention_budget_items=1)
        self.assertEqual(gate.auto_outcome(p, OWNERS, small, NOW, NO_PAUSE)[0], "defer")


class TestProposalContent(unittest.TestCase):
    def test_no_posting_text_or_contact_details_in_proposal(self):
        props = make_proposal(n=1, text="Python SQL MLflow. " * 20 + " Contact jane.doe@corp.com or (617) 555-0101.",
                              title="ML Engineer jane.doe@corp.com")[0]
        blob = json.dumps(props)
        self.assertNotIn("jane.doe@corp.com", blob)
        self.assertNotIn("Python SQL MLflow. Python", blob)

    def test_skip_stages_recorded(self):
        _, _, decisions, summary, _ = make_proposal(n=1, extra_skips=4)
        self.assertEqual(summary["skipped_by_stage"]["filter"], 4)
        self.assertTrue(all("stage" in d for d in decisions))

    def test_excluded_by_reviewer_is_skipped_and_logged(self):
        ps = [posting(0), posting(1)]
        reports = [{"key": "greenhouse:anthropic", "seen": True, "observed_utc": iso(NOW)}]
        props, _, decisions, _ = propose.build(ps, reports, {}, [], load_filter(), ELIG, GATE, NOW, None, exclude={ps[0]["uid"]})
        self.assertEqual([i["uid"] for i in props[0]["items"]], [ps[1]["uid"]])
        self.assertEqual(props[0]["excluded_by_reviewer"], [ps[0]["uid"]])


class TestOnly(unittest.TestCase):
    """APPROVAL section 10, G4: --only proposes just the postings the reviewer already read."""

    def setUp(self):
        self.ps = [posting(i) for i in range(5)] + [posting(50, location="London, UK")]
        self.reports = [{"key": "greenhouse:anthropic", "seen": True, "observed_utc": iso(NOW)}]
        self.lv = [{"uid": p["uid"], "status": "live", "check": "t", "url": p["url"], "http_status": 200,
                    "checked_utc": iso(NOW)} for p in self.ps]

    def build(self, only, lv=None):
        return propose.build(self.ps, self.reports, {}, self.lv if lv is None else lv, load_filter(), ELIG, GATE,
                             NOW, None, only=only)

    def test_only_selected_items_are_proposed_and_fingerprinted(self):
        only = {self.ps[1]["uid"], self.ps[3]["uid"]}
        props, queue, decisions, summary = self.build(only)
        self.assertEqual({i["uid"] for i in props[0]["items"]}, only)
        self.assertEqual(props[0]["fingerprint"], fingerprint(props[0]))
        self.assertEqual(props[0]["only_selected_by_reviewer"], sorted(only))
        self.assertEqual(queue, [])

    def test_only_does_not_bypass_eligibility_or_liveness(self):
        london, gone = self.ps[5]["uid"], self.ps[2]["uid"]
        lv = [dict(r, status="gone") if r["uid"] == gone else r for r in self.lv]
        props, _, _, summary = self.build({london, gone, self.ps[0]["uid"]}, lv=lv)
        self.assertEqual([i["uid"] for i in props[0]["items"]], [self.ps[0]["uid"]])
        self.assertIn("eligibility", summary["only_not_proposed"][london])
        self.assertIn("liveness", summary["only_not_proposed"][gone])

    def test_only_unknown_uid_is_reported_not_ignored(self):
        _, _, _, summary = self.build({"greenhouse:anthropic:999999", self.ps[0]["uid"]})
        self.assertIn("not on any board", summary["only_not_proposed"]["greenhouse:anthropic:999999"])

    def test_only_list_still_obeys_the_attention_budget(self):
        props, queue, _, _ = self.build({p["uid"] for p in self.ps[:5]})
        self.assertEqual(len(props[0]["items"]), GATE["attention_budget_items"])
        self.assertEqual(len(queue), 5 - GATE["attention_budget_items"])


class TestExport(unittest.TestCase):
    def test_closed_posting_blocks_the_whole_export(self):
        ev = EvalFile()
        p = make_proposal(n=2, eval_ref=ev.ref())[0][0]
        p["items"][0]["text_sha256"] = None  # compare title/location only in this fixture
        p["items"][1]["text_sha256"] = None
        p["fingerprint"] = fingerprint(p)
        rec = gate.make_decision(p, "approve", "Saloni M", "ok", OWNERS, GATE, NOW, p["fingerprint"][:12], NO_PAUSE)

        def fake(url, timeout):
            pid = url.rsplit("/", 1)[1]
            it = next(i for i in p["items"] if i["uid"].endswith(pid))
            return FetchResult(200, json.dumps({"id": int(pid), "title": it["title"], "location": {"name": it["location"]},
                                                "content": "x"}).encode(), None)
        closed = {f"https://boards-api.greenhouse.io/v1/boards/anthropic/jobs/{p['items'][0]['uid'].rsplit(':', 1)[1]}"}
        old = gate.paused
        gate.paused = lambda *a: None
        try:
            ok, res = export(rec, p, fake, OWNERS, GATE, 5, NOW)
            self.assertTrue(ok, res["failed"])
            ok, res = export(rec, p, simulated_closure(fake, closed), OWNERS, GATE, 5, NOW)
            self.assertFalse(ok)
            self.assertIn("A9", res["failed"])
            ok_naive, _ = export(rec, p, simulated_closure(fake, closed), OWNERS, GATE, 5, NOW, naive=True)
            self.assertTrue(ok_naive)  # the naive path would have exported the closed posting
        finally:
            gate.paused = old


class TestFreshSource(unittest.TestCase):
    def test_greenhouse_id_mismatch_is_not_live(self):
        it = {"uid": "greenhouse:anthropic:1", "title": "t", "location": "l", "text_sha256": None}
        f = lambda u, t: FetchResult(200, b'{"id": 2, "title": "t"}', None)  # noqa: E731
        self.assertEqual(fresh([it], f, 5, {"gets": 5})["greenhouse:anthropic:1"]["status"], "unknown")

    def test_budget_exhaustion_gives_unknown_records(self):
        items = [{"uid": f"greenhouse:anthropic:{i}", "title": "t", "location": "l"} for i in range(3)]
        f = lambda u, t: FetchResult(404, b"", None)  # noqa: E731
        r = fresh(items, f, 5, {"gets": 1})
        self.assertEqual(sorted(x["status"] for x in r.values()), ["gone", "unknown", "unknown"])

    def test_ashby_page_null_posting_is_gone(self):
        body = b'<script>window.__appData = {"posting":null};\n</script>'
        self.assertIsNone(read_ashby_page(body, "x")[0])
        it = {"uid": "ashby:openai:00000000-0000-0000-0000-000000000001", "title": "t", "location": "l"}
        r = fresh([it], lambda u, t: FetchResult(200, body, None), 5, {"gets": 1})
        self.assertEqual(r[it["uid"]]["status"], "gone")
        self.assertTrue(a9_failures(r, [it]))


class TestEligibility(unittest.TestCase):
    def c(self, location="Boston, MA", text=""):
        return eligibility.check({"location": location, "text": text}, ELIG)

    def test_location(self):
        self.assertEqual(self.c("London, UK")["decision"], "skip")
        self.assertEqual(self.c("San Francisco, CA | London, UK")["decision"], "ok")
        self.assertEqual(self.c("Remote - EMEA")["decision"], "skip")
        self.assertIn("location not recognised", self.c("Remote")["flags"][0])

    def test_authorization(self):
        self.assertEqual(self.c(text="We are unable to sponsor visas.")["decision"], "skip")
        self.assertEqual(self.c(text="This role requires U.S. citizenship.")["decision"], "skip")
        self.assertEqual(self.c(text="Candidates must be a U.S. person (export control).")["decision"], "escalate")
        self.assertEqual(self.c(text="We do sponsor visas! However, we aren't able to successfully sponsor every role.")["decision"], "ok")
        self.assertIn("authorization not stated", self.c(text="Python.")["flags"][0])

    def test_accents_are_folded_v1_1(self):
        # found in the first live run (2026-12-13): 'São Paulo' was "not recognised"
        self.assertEqual(self.c("São Paulo")["decision"], "skip")

    def test_whole_words_only(self):
        self.assertEqual(self.c(text="I play guitar; our status is good.")["decision"], "ok")

    def test_conflicting_wording_escalates(self):
        self.assertEqual(self.c(text="We sponsor visas. For this team we cannot sponsor.")["decision"], "escalate")


class TestPolicy(unittest.TestCase):
    def setUp(self):
        src = config("sources")
        self.pol = Policy(HERE, os.path.join(HERE, "out"), src["allowed_hosts"], allowed_paths=src["allowed_paths"])

    def test_ashby_page_host_only_job_pages(self):
        ok = "https://jobs.ashbyhq.com/openai/01091aed-427d-4e10-8cdb-fb500cf55bb9"
        self.assertEqual(self.pol.check_request("GET", ok).outcome, "allow")
        for bad in ("https://jobs.ashbyhq.com/api/non-user-graphql", "https://jobs.ashbyhq.com/openai",
                    ok + "?x=1", "https://jobs.ashbyhq.com/openai/01091aed-427d-4e10-8cdb-fb500cf55bb9/application"):
            self.assertEqual(self.pol.check_request("GET", bad).outcome, "deny", bad)

    def test_no_post_no_other_host(self):
        self.assertEqual(self.pol.check_request("POST", "https://boards-api.greenhouse.io/v1/x").outcome, "deny")
        self.assertEqual(self.pol.check_request("GET", "https://www.linkedin.com/jobs").outcome, "deny")

    def test_writes_only_in_out(self):
        self.assertEqual(self.pol.check_write(os.path.join(HERE, "config", "owners.json")).outcome, "deny")


class TestPII(unittest.TestCase):
    def test_scrub(self):
        s = pii.scrub("Email a.b@c.io or call 617-555-0101, ref 2026-12-13")
        self.assertNotIn("a.b@c.io", s)
        self.assertNotIn("617-555-0101", s)
        self.assertIn("2026-12-13", s)


class TestRetention(unittest.TestCase):
    def test_dry_run_lists_old_files_only(self):
        root = tempfile.mkdtemp()
        os.makedirs(os.path.join(root, "out", "runs"))
        old, new = os.path.join(root, "out", "runs", "old.json"), os.path.join(root, "out", "runs", "new.json")
        for p in (old, new):
            wr(p, "{}")
        t = time.time() - 90 * 86400
        os.utime(old, (t, t))
        due = retention.due({"out/runs": 60}, dt.datetime.now(dt.timezone.utc), root=root)
        self.assertEqual([d[0] for d in due], ["out/runs/old.json"])
        self.assertTrue(os.path.exists(old))  # due() never deletes


class TestPacketValidator(unittest.TestCase):
    def test_empty_short_symlink_complete(self):
        d = tempfile.mkdtemp()
        self.assertEqual(len(packet_check.validate_packet(d)["issues"]), 10)
        wr(os.path.join(d, "brief.md"), "short")
        self.assertIn("brief: insufficient content", packet_check.validate_packet(d)["issues"])
        os.remove(os.path.join(d, "brief.md"))
        os.symlink("/etc/hosts", os.path.join(d, "brief.md"))
        self.assertIn("brief: outside packet", packet_check.validate_packet(d)["issues"])
        os.remove(os.path.join(d, "brief.md"))
        for n in packet_check.ARTIFACTS:
            wr(os.path.join(d, n + ".md"), "x" * 50)
        self.assertTrue(packet_check.validate_packet(d)["structurally_complete"])


if __name__ == "__main__":
    unittest.main()
