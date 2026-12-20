"""The JS5 gate (APPROVAL.md A1-A7) on SEEDED fixture runs. No network, ever."""
import copy
import json
import unittest
from datetime import datetime, timedelta, timezone

from agent5 import gate
from agent5.config import job_url
from agent5.run import run
from tests.helpers import KEEP_CONTENT, cleanup, job, make_root, standard_jobs, transport

Q = dict(mode="seeded", sleep=lambda s: None)
ME = "Ashwin Thankachan"


class Gate(unittest.TestCase):
    def setUp(self):
        self.root = make_root()
        self.t0 = datetime.now(timezone.utc).replace(microsecond=0)

    def tearDown(self):
        cleanup(self.root)

    def make(self, rid, k=None, h=None, extra=None):
        k0, h0 = standard_jobs()
        k, h = k or k0, h or h0
        full = {job_url("klaviyo", str(j["id"])): (200, json.dumps(j).encode()) for j in k}  # per-job = full posting
        full.update(extra or {})
        self.assertEqual(run(self.root, transport=transport(k, h, full), run_id=rid, **Q), 0)
        st = json.loads((self.root / "runs" / rid / "status.json").read_text())
        self.sd = st["boards"]["greenhouse/klaviyo"]["observed_utc"][:10]
        return k, h

    def show(self, rid, at=0):
        return gate.show(self.root, rid, now=self.t0 + timedelta(minutes=at), scope_date=self.sd)

    def approve(self, rid, fp, at=1, who=ME):
        return gate.approve(self.root, rid, who, fp, "fixture yes", now=self.t0 + timedelta(minutes=at),
                            scope_date=self.sd)

    def fp(self, rid):
        return gate.fingerprint(gate.build_proposal(self.root, rid)[0])

    def log(self):
        return [json.loads(l) for l in (self.root / gate.LOG).read_text().splitlines()]

    def test_fingerprint_is_stable_and_show_writes_the_proposal(self):
        self.make("a-seeded")
        self.assertEqual(self.fp("a-seeded"), self.fp("a-seeded"))
        self.assertEqual(self.show("a-seeded"), 0)
        doc = json.loads((self.root / "runs/a-seeded/gate-proposal.json").read_text())
        self.assertEqual(doc["fingerprint"], self.fp("a-seeded"))
        self.assertEqual([i["key"] for i in doc["reviewed"]], ["greenhouse/klaviyo/8000"])
        self.assertEqual(doc["reviewed"][0]["sponsorship"], [])               # G2: shown as unknown
        md = (self.root / "runs/a-seeded/gate-proposal.md").read_text()
        self.assertIn("**unknown**", md)
        self.assertIn("nothing is contacted (G3)", md)
        self.assertEqual(self.log()[-1]["event"], "shown")

    def _edit_posting(self, rid, fn):
        """Edit job 8000 in the SAME run's saved list response (as failure.change_demo does on a copy)."""
        p = self.root / "runs" / rid / "raw/list__greenhouse__klaviyo__attempt-1.json"
        doc = json.loads(p.read_bytes())
        fn(next(j for j in doc["jobs"] if j["id"] == 8000))
        p.write_bytes(json.dumps(doc).encode())

    def test_each_A3_field_changes_the_fingerprint(self):
        """Ruling F7: one run, one field changed at a time in its saved bytes; the run_id never changes."""
        self.make("a-seeded")
        raw = self.root / "runs/a-seeded/raw/list__greenhouse__klaviyo__attempt-1.json"
        chk = self.root / "runs/a-seeded/checks.json"
        saved = (raw.read_bytes(), chk.read_bytes())
        base, _ = gate.build_proposal(self.root, "a-seeded")
        esc = lambda t: t.replace("<", "&lt;").replace(">", "&gt;")
        edits = {
            "title": lambda j: j.update(title="Software Engineer, Payments"),
            "location": lambda j: j.update(location={"name": "Cambridge, MA"}),
            "pay": lambda j: j.update(content=j["content"].replace("$120,000", "$125,000")),
            "sponsorship": lambda j: j.update(content=j["content"] + esc("<p>Visa sponsorship is available.</p>")),
            "description_sha256": lambda j: j.update(content=j["content"] + esc("<p>Extra line.</p>")),
        }
        for field, fn in edits.items():
            self._edit_posting("a-seeded", fn)
            q, _ = gate.build_proposal(self.root, "a-seeded")
            self.assertEqual(q["scope"]["run_id"], base["scope"]["run_id"])
            self.assertNotEqual(q["reviewed"][0][field], base["reviewed"][0][field], field)
            self.assertNotEqual(gate.fingerprint(q), gate.fingerprint(base), field)
            raw.write_bytes(saved[0])
        c = json.loads(chk.read_text())
        next(x for x in c["_liveness"] if x["id"] == "8000")["http_status"] = 404
        chk.write_text(json.dumps(c))
        q, _ = gate.build_proposal(self.root, "a-seeded")
        self.assertEqual(q["reviewed"][0]["availability"], "closed")
        self.assertNotEqual(gate.fingerprint(q), gate.fingerprint(base), "availability")
        chk.write_bytes(saved[1])
        self.assertEqual(gate.fingerprint(gate.build_proposal(self.root, "a-seeded")[0]), gate.fingerprint(base))

    def test_one_changed_posting_cannot_ride_an_old_yes(self):
        """Ruling F7: the same run, only one posting's title changed after the yes."""
        self.make("a-seeded")
        self.show("a-seeded")
        old = self.fp("a-seeded")
        self.assertEqual(self.approve("a-seeded", old), 0)
        self._edit_posting("a-seeded", lambda j: j.update(title="Software Engineer, Payments"))
        self.assertNotEqual(self.fp("a-seeded"), old)
        self.assertEqual(self.approve("a-seeded", old, at=3), 2)
        self.assertIn("A3", self.log()[-1]["why"])

    def test_wrong_approver_and_unshown_proposal_are_refused(self):
        self.make("a-seeded")
        fp = self.fp("a-seeded")
        self.assertEqual(self.approve("a-seeded", fp), 2)                    # never shown
        self.show("a-seeded")
        self.assertEqual(self.approve("a-seeded", fp, who="Supriya Sharma"), 2)
        self.assertEqual([e["event"] for e in self.log()].count("approved"), 0)

    def test_expiry_is_30_minutes_from_show(self):
        self.make("a-seeded")
        fp = self.fp("a-seeded")
        self.show("a-seeded")
        self.assertEqual(self.approve("a-seeded", fp, at=31), 2)
        self.assertEqual(self.approve("a-seeded", fp, at=29), 0)

    def test_F5_showing_again_does_not_extend_the_window(self):
        self.make("a-seeded")
        fp = self.fp("a-seeded")
        self.show("a-seeded")
        self.assertEqual(self.show("a-seeded", at=20), 0)                     # re-shown inside the window
        self.assertEqual(self.log()[-1]["expires_utc"], self.log()[-2]["expires_utc"])
        self.assertEqual(self.approve("a-seeded", fp, at=31), 2)            # 31 min after the FIRST show
        self.assertIn("first shown", self.log()[-1]["why"])
        self.assertEqual(self.show("a-seeded", at=40), 2)                     # expired: nothing to approve

    def test_F4_an_input_edited_after_show_blocks_approve_and_release(self):
        k, h = self.make("a-seeded")
        fp = self.fp("a-seeded")
        self.show("a-seeded")
        self.assertIn("decisions.json", self.log()[-1]["inputs_sha256"])
        p = self.root / "runs/a-seeded/decisions.json"
        original = p.read_bytes()
        p.write_bytes(original.replace(b'"score": 8', b'"score": 9'))
        self.assertEqual(self.approve("a-seeded", fp), 3)
        self.assertIn("decisions.json", self.log()[-1]["why"])
        p.write_bytes(original)
        self.assertEqual(self.approve("a-seeded", fp, at=2), 0)
        p.write_bytes(original + b" ")
        full = {job_url("klaviyo", str(j["id"])): (200, json.dumps(j).encode()) for j in k}
        self.assertEqual(gate.release(self.root, "a-seeded", transport(k, h, full),
                                      now=self.t0 + timedelta(minutes=3), sleep=lambda s: None,
                                      scope_date=self.sd), 2)
        self.assertIn("F4", self.log()[-1]["why"])

    def test_F4_a_legacy_show_without_input_hashes_is_not_yet(self):
        self.make("a-seeded")
        fp = self.fp("a-seeded")
        self.show("a-seeded")
        lines = (self.root / gate.LOG).read_text().splitlines()
        ev = json.loads(lines[-1]); ev.pop("inputs_sha256")
        (self.root / gate.LOG).write_text(json.dumps(ev) + "\n")
        self.assertEqual(self.approve("a-seeded", fp), 3)
        self.assertIn("legacy", self.log()[-1]["why"])

    def test_F6_a_board_outside_the_approved_scope_is_escalated(self):
        self.make("a-seeded")
        fp = self.fp("a-seeded")
        self.show("a-seeded")
        p = self.root / "runs/a-seeded/manifest.json"
        m = json.loads(p.read_text())
        m["boards"] = ["greenhouse/klaviyo", "greenhouse/otherboard"]
        p.write_text(json.dumps(m))
        self.assertEqual(self.approve("a-seeded", fp), 4)
        self.assertEqual(gate.show(self.root, "a-seeded", now=self.t0, scope_date=self.sd), 4)
        self.assertIn("otherboard", self.log()[-1]["why"])

    def test_release_rechecks_and_refuses_a_changed_title(self):
        k, h = self.make("a-seeded")
        self.show("a-seeded")
        self.approve("a-seeded", self.fp("a-seeded"))
        changed = dict(next(j for j in k if j["id"] == 8000), title="Software Engineer, Payments")
        t = transport(k, h, {job_url("klaviyo", "8000"): (200, json.dumps(changed).encode())})
        self.assertEqual(gate.release(self.root, "a-seeded", t, now=self.t0 + timedelta(minutes=2),
                                      sleep=lambda s: None, scope_date=self.sd), 2)
        self.assertEqual(self.log()[-1]["changes"], [{"key": "greenhouse/klaviyo/8000", "fields": ["title"]}])
        self.assertFalse((self.root / "runs/a-seeded/released-shortlist.md").exists())

    def test_release_refuses_a_closed_posting(self):
        k, h = self.make("a-seeded")
        self.show("a-seeded")
        self.approve("a-seeded", self.fp("a-seeded"))
        t = transport(k, h, {job_url("klaviyo", "8000"): (404, b'{"status":404}')})
        self.assertEqual(gate.release(self.root, "a-seeded", t, now=self.t0 + timedelta(minutes=2),
                                      sleep=lambda s: None, scope_date=self.sd), 2)
        self.assertEqual(self.log()[-1]["changes"][0]["fields"], ["availability"])

    def test_release_of_an_unchanged_approved_shortlist(self):
        k, h = self.make("a-seeded")
        self.show("a-seeded")
        self.approve("a-seeded", self.fp("a-seeded"))
        full = {job_url("klaviyo", str(j["id"])): (200, json.dumps(j).encode()) for j in k}
        self.assertEqual(gate.release(self.root, "a-seeded", transport(k, h, full),
                                      now=self.t0 + timedelta(minutes=2), sleep=lambda s: None,
                                      scope_date=self.sd), 0)
        md = (self.root / "runs/a-seeded/released-shortlist.md").read_text()
        self.assertIn("greenhouse/klaviyo/8000", md)
        self.assertIn("Nothing was applied for, emailed or contacted", md)

    def test_F3_sponsorship_restriction_refuses_unknown_escalates(self):
        base = {"availability": "live", "sponsorship": []}
        g = gate.item_outcome(base, False)
        self.assertEqual((g["outcome"], g["escalation"]["needed"]), ("approvable", True))   # unknown: flag
        g = gate.item_outcome(dict(base, sponsorship=["we are unable to sponsor employment visas for this role."]), False)
        self.assertEqual((g["outcome"], g["escalation"]["needed"]), ("refuse", False))     # restriction: no
        self.assertIn("unable to sponsor", g["why"])
        g = gate.item_outcome(dict(base, sponsorship=["visa sponsorship is available for this role."]), False)
        self.assertEqual((g["outcome"], g["escalation"]["needed"]), ("approvable", True))   # wording: read it

    def test_F3_a_restricted_posting_is_refused_at_the_gate(self):
        k0, h = standard_jobs()
        k = [j for j in k0 if j["id"] != 8000] + [job(8000, "Software Engineer",
                                                    KEEP_CONTENT + "<p>We cannot sponsor visas.</p>")]
        self.make("a-seeded", k, h)
        p, _ = gate.build_proposal(self.root, "a-seeded")
        self.assertEqual(p["reviewed"][0]["gate"]["outcome"], "refuse")
        self.assertEqual(gate.overall(p), "nothing-to-approve")

    def test_release_after_expiry_is_refused(self):
        k, h = self.make("a-seeded")
        self.show("a-seeded")
        self.approve("a-seeded", self.fp("a-seeded"))
        full = {job_url("klaviyo", str(j["id"])): (200, json.dumps(j).encode()) for j in k}
        self.assertEqual(gate.release(self.root, "a-seeded", transport(k, h, full),
                                      now=self.t0 + timedelta(minutes=40), sleep=lambda s: None,
                                      scope_date=self.sd), 2)                 # approval expired: no release

    def test_F1_a_failed_release_check_uses_up_the_approval(self):
        k, h = self.make("a-seeded")
        self.show("a-seeded")
        self.approve("a-seeded", self.fp("a-seeded"))
        t404 = transport(k, h, {job_url("klaviyo", "8000"): (404, b'{"status":404}')})
        self.assertEqual(gate.release(self.root, "a-seeded", t404, now=self.t0 + timedelta(minutes=2),
                                      sleep=lambda s: None, scope_date=self.sd), 2)
        full = {job_url("klaviyo", str(j["id"])): (200, json.dumps(j).encode()) for j in k}
        self.assertEqual(gate.release(self.root, "a-seeded", transport(k, h, full),
                                      now=self.t0 + timedelta(minutes=3), sleep=lambda s: None,
                                      scope_date=self.sd), 2)                 # the old yes no longer counts
        self.assertIn("F1", self.log()[-1]["why"])
        self.assertFalse((self.root / "runs/a-seeded/released-shortlist.md").exists())

    def test_F1_one_approval_releases_once(self):
        k, h = self.make("a-seeded")
        self.show("a-seeded")
        self.approve("a-seeded", self.fp("a-seeded"))
        full = {job_url("klaviyo", str(j["id"])): (200, json.dumps(j).encode()) for j in k}
        rel = lambda m: gate.release(self.root, "a-seeded", transport(k, h, full),
                                     now=self.t0 + timedelta(minutes=m), sleep=lambda s: None, scope_date=self.sd)
        self.assertEqual(rel(2), 0)
        self.assertEqual(rel(3), 2)

    def test_attention_budget_reviews_five_and_defers_the_rest(self):
        k = [job(8000 + i, "Software Engineer", KEEP_CONTENT) for i in range(7)] + [job(100)]
        self.make("a-seeded", k)
        p, _ = gate.build_proposal(self.root, "a-seeded")
        # liveness budget 5 (config/budgets.json, raised from 2 by Ashwin on 2026-12-13 to match A6): the five
        # top-ranked kept postings are rechecked and reviewed; the other two are deferred, none silently approved
        self.assertEqual([i["key"] for i in p["reviewed"]], [f"greenhouse/klaviyo/{8000 + i}" for i in range(5)])
        self.assertEqual(p["deferred"], ["greenhouse/klaviyo/8005", "greenhouse/klaviyo/8006"])
        self.assertEqual(p["deferred_why"]["greenhouse/klaviyo/8005"], "attention budget (A6)")
        self.assertEqual(gate.overall(p), "approvable")

    def test_F2_three_kept_on_one_board_all_checked_within_liveness_five(self):
        # With liveness 2 (before 2026-12-13) the third klaviyo posting was deferred; with liveness 5 all four kept
        # postings, on both boards, are rechecked, so nothing is deferred for an unchecked availability.
        k0, h = standard_jobs()
        k = k0 + [job(8001, "Software Engineer", KEEP_CONTENT), job(8002, "Software Engineer", KEEP_CONTENT)]
        self.make("a-seeded", k, h)
        live = json.loads((self.root / "runs/a-seeded/checks.json").read_text())["_liveness"]
        self.assertEqual([(c["board"], c["id"]) for c in live],
                         [("klaviyo", "8000"), ("klaviyo", "8001"), ("klaviyo", "8002"), ("hubspotjobs", "500")])
        p, _ = gate.build_proposal(self.root, "a-seeded")
        self.assertEqual(p["deferred"], [])
        self.assertEqual(gate.overall(p), "approvable")
        self.assertEqual(self.show("a-seeded"), 0)
        self.assertNotIn("availability not checked (F2)", (self.root / "runs/a-seeded/gate-proposal.md").read_text())

    def test_changed_report_is_not_yet_and_other_date_is_escalated(self):
        self.make("a-seeded")
        self.assertEqual(gate.show(self.root, "a-seeded", now=self.t0, scope_date="1999-01-01"), 4)
        (self.root / "runs/a-seeded/report.md").write_text("edited after the audit")
        self.assertEqual(self.show("a-seeded"), 3)
        self.assertEqual(self.log()[-1]["event"], "not-yet")


if __name__ == "__main__":
    unittest.main()


class LocationConflict(unittest.TestCase):
    """Ashwin's R5 decision: conflicting location fields are deferred to a person, never approvable."""

    def test_us_and_outside_us_fields_conflict(self):
        j = job(1, "Software Engineer", KEEP_CONTENT, loc="London, UK")
        j["offices"] = [{"name": "Boston"}]
        self.assertIn("outside-us", gate.location_conflict(j, "klaviyo"))
        it = gate.item_from_job(j, "klaviyo", "live")
        self.assertEqual(gate.item_outcome(it, False, gate.location_conflict(j, "klaviyo"))["outcome"], "defer")

    def test_agreeing_fields_are_no_conflict(self):
        j = job(2, "Software Engineer", KEEP_CONTENT, loc="Boston, MA")
        j["offices"] = [{"name": "Boston"}]
        self.assertIsNone(gate.location_conflict(j, "klaviyo"))


class RealRunsUnchanged(unittest.TestCase):
    """The fixes must not change what the real supervised run approved: same fingerprints from the same files."""

    def test_real_fingerprints(self):
        from pathlib import Path
        root = Path(__file__).resolve().parent.parent
        for rid, fp in (("2026-12-13T18-56-41Z-live", "3236ffbce16edfd030e66ef9d6a80705a6db988793e9892802a6346c40fc8c0d"),
                        ("2026-12-13T19-14-09Z-live", "fc3984e45cb191e895adcb1c5ac1a7ece23e547f8957fe7e35adcc4683f28d8a")):
            if (root / "runs" / rid).exists():
                self.assertEqual(gate.fingerprint(gate.build_proposal(root, rid)[0]), fp)
