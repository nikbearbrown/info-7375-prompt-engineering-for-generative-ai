"""The approval gate: fingerprint, P1-P6, expiry, batches, deferred queue, escalation, revocation,
records (APPROVAL.md sections 2-5, 7). Every proposal here is SYNTHETIC; the network is a fake."""
import json
import re
import unittest

import helpers as H
import approve as AP
import fingerprint as FP
import gate as G

BATCH1 = [f"anthropic:{100 + i}" for i in range(8)] + ["openai:o0", "openai:o1"]


def fp_of(root):
    return FP.proposal_fingerprint(json.loads((root / "proposals" / "prop-r.json").read_text()))


def all_listed():
    return H.FakeNet(anthropic_ids=[100 + i for i in range(8)], openai_ids=[f"o{i}" for i in range(4)])


def approve(root, keys, hours=1.0, decision="approve", approver=H.APPROVER, confirm=None):
    return AP.record_decisions("prop-r", approver, confirm or fp_of(root)[:12], {k: decision for k in keys}, root, now=H.at(hours))


def apply(root, hours, net=None):
    net = net or all_listed()
    return G.apply("prop-r", net.get, root, now=H.at(hours), sleep=net.sleep), net


def tamper(root, n, **changes):
    p = root / "approvals" / f"prop-r.{n}.json"
    rec = json.loads(p.read_text())
    rec.update(changes)
    p.write_text(json.dumps(rec))


class Fingerprint(unittest.TestCase):
    def setUp(self):
        self.tmp, self.root, self.prop = H.make_root()

    def tearDown(self):
        self.tmp.cleanup()

    def test_key_order_does_not_matter_but_every_field_does(self):
        base = FP.proposal_fingerprint(self.prop)
        self.assertEqual(base, FP.proposal_fingerprint(json.loads(json.dumps(self.prop, sort_keys=False))))
        for change in (lambda p: p["items"][0]["quoted_untrusted"].update(title="Changed"),
                       lambda p: p["items"][0]["evidence"].update(raw_sha256="1" * 64),
                       lambda p: p["items"].pop(),
                       lambda p: p["items"].append(dict(p["items"][0], key="anthropic:999")),
                       lambda p: p["scope"].update(observation_date="2026-12-14"),
                       lambda p: p["scope"].update(boards=["anthropic"]),
                       lambda p: p.update(expires_at="2026-12-15T15:00:00Z"),
                       lambda p: p["deferred"]["items"][0].update(reason="other")):
            q = json.loads(json.dumps(self.prop))
            change(q)
            self.assertNotEqual(FP.proposal_fingerprint(q), base)

    def test_one_changed_posting_voids_the_old_approval(self):
        approve(self.root, BATCH1)
        p = self.root / "proposals" / "prop-r.json"
        doc = json.loads(p.read_text())
        doc["items"][3]["score"] = 99
        p.write_text(json.dumps(doc))
        s, net = apply(self.root, 2)
        self.assertTrue(all(st == "refused" and "fingerprint mismatch" in why for st, why in s["states"].values() if st != "pending"))
        self.assertEqual(net.calls, [])                     # nothing passed P1-P6, so no liveness request was made
        self.assertEqual(s["shortlist_version"], 0)


class Predicate(unittest.TestCase):
    def setUp(self):
        self.tmp, self.root, self.prop = H.make_root()

    def tearDown(self):
        self.tmp.cleanup()

    def test_a_valid_batch_is_added_with_its_records(self):
        approve(self.root, BATCH1)
        s, net = apply(self.root, 2)
        added = [k for k, (st, _) in s["states"].items() if st == "added"]
        self.assertEqual(sorted(added), sorted(BATCH1))
        doc = json.loads((self.root / "shortlist" / "approved.json").read_text())
        e = doc["entries"][0]
        for field in ("proposal_id", "proposal_fingerprint", "approval_file", "approval_sha256", "item_fingerprint", "p7"):
            self.assertIn(field, e)
        self.assertEqual(e["proposal_fingerprint"], fp_of(self.root))
        self.assertLessEqual(len(net.calls), G.REQUEST_BUDGET)

    def test_p1_only_the_allowed_approver(self):
        with self.assertRaises(AP.Refused):
            approve(self.root, BATCH1, approver="Someone Else")
        approve(self.root, BATCH1)
        tamper(self.root, 1, approver="Someone Else")
        s, _ = apply(self.root, 2)
        self.assertTrue(all("P1" in why for st, why in s["states"].values() if st == "refused"))
        self.assertEqual(s["shortlist_version"], 0)

    def test_p2_the_confirm_prefix_must_match(self):
        with self.assertRaises(AP.Refused):
            approve(self.root, BATCH1, confirm="000000000000")
        approve(self.root, BATCH1)
        tamper(self.root, 1, confirm="000000000000")
        s, _ = apply(self.root, 2)
        self.assertTrue(any("--confirm" in why for _, why in s["states"].values()))
        self.assertEqual(s["shortlist_version"], 0)

    def test_p3_scope_and_date_must_match(self):
        approve(self.root, BATCH1)
        tamper(self.root, 1, observation_date="2026-12-14")
        s, _ = apply(self.root, 2)
        self.assertTrue(any("P3" in why for _, why in s["states"].values()))
        self.assertEqual(s["shortlist_version"], 0)

    def test_p4_expires_24_hours_after_approval(self):
        approve(self.root, BATCH1, hours=1)
        s, _ = apply(self.root, 1 + 24.01)
        self.assertTrue(all("P4" in why for st, why in s["states"].values() if st == "refused"))
        self.assertEqual(s["shortlist_version"], 0)

    def test_p4_never_outlives_the_proposal(self):
        """Approved at hour 20; the proposal expires at hour 24; applying at hour 25 is refused (the EARLIER limit)."""
        approve(self.root, BATCH1, hours=20)
        s, _ = apply(self.root, 25)
        self.assertTrue(any("P4: expired" in why for _, why in s["states"].values()))
        self.assertEqual(s["shortlist_version"], 0)
        with self.assertRaises(AP.Refused):
            approve(self.root, ["openai:o2"], hours=24.5)            # no approval after the proposal expired

    def test_p5_a_batch_has_at_most_ten_decisions(self):
        with self.assertRaises(AP.Refused):
            approve(self.root, BATCH1 + ["openai:o2"])
        approve(self.root, BATCH1)
        tamper(self.root, 1, decisions={k: "approve" for k in BATCH1 + ["openai:o2"]})
        s, _ = apply(self.root, 2)
        self.assertTrue(any("P5" in why for _, why in s["states"].values()))
        self.assertEqual(s["shortlist_version"], 0)


class DeferredAndEscalated(unittest.TestCase):
    def setUp(self):
        self.tmp, self.root, self.prop = H.make_root(extra=[H.outcome("openai:esc", outcome="escalate"),
                                                            H.outcome("anthropic:999", outcome="skip")])

    def tearDown(self):
        self.tmp.cleanup()

    def test_beyond_ten_items_are_deferred_counted_and_never_added(self):
        self.assertEqual(self.prop["counts"]["in_batch_1"], 10)
        self.assertEqual(self.prop["deferred"]["count"], 2)
        self.assertEqual([d["key"] for d in self.prop["deferred"]["items"]], ["openai:o2", "openai:o3"])
        approve(self.root, BATCH1)
        s, _ = apply(self.root, 2)
        self.assertEqual(s["states"]["openai:o2"][0], "pending")
        on = json.loads((self.root / "shortlist" / "approved.json").read_text())["entries"]
        self.assertNotIn("openai:o2", [e["key"] for e in on])
        q = G.deferred_queue(self.prop, G.load(self.root, "prop-r")[2], H.at(2))
        self.assertEqual([d["review_status"] for d in q], ["pending", "pending"])
        self.assertEqual([d["review_status"] for d in G.deferred_queue(self.prop, {}, H.at(30))], ["expired unreviewed"] * 2)

    def test_a_later_batch_and_my_own_defer_use_the_latest_decision(self):
        approve(self.root, BATCH1[:9] + ["openai:o1"], decision="approve")
        approve(self.root, ["openai:o1"], hours=1.5, decision="defer")
        approve(self.root, ["openai:o2", "openai:o3"], hours=1.6)
        s, _ = apply(self.root, 2)
        self.assertEqual(s["states"]["openai:o1"][0], "deferred")
        self.assertEqual(s["states"]["openai:o2"][0], "added")
        q = G.deferred_queue(self.prop, G.load(self.root, "prop-r")[2], H.at(2))
        self.assertTrue(all(d["review_status"].startswith("reviewed in approval 3") for d in q))

    def test_escalated_items_cannot_be_approved_in_this_proposal(self):
        with self.assertRaises(AP.Refused):
            approve(self.root, ["openai:esc"])                       # pre-review escalation: not decidable here
        approve(self.root, ["anthropic:100"], decision="escalate")
        approve(self.root, ["anthropic:100"], hours=1.2, decision="approve")
        s, _ = apply(self.root, 2)
        self.assertEqual(s["states"]["anthropic:100"][0], "escalated")
        self.assertEqual(s["shortlist_version"], 0)

    def test_counts_keep_every_outcome_separate(self):
        c = self.prop["counts"]
        self.assertEqual((c["proposed"], c["skipped"], c["escalated"], c["deferred"]), (12, 1, 1, 2))
        self.assertEqual(c["evaluated"], c["proposed"] + c["skipped"] + c["escalated"])


class RecordsAndRevocation(unittest.TestCase):
    def setUp(self):
        self.tmp, self.root, self.prop = H.make_root()

    def tearDown(self):
        self.tmp.cleanup()

    def test_revocation_invalidates_without_erasing(self):
        approve(self.root, BATCH1)
        apply(self.root, 2)
        AP.revoke("prop-r", 1, H.APPROVER, "SYNTHETIC test", self.root, now=H.at(3))
        s, _ = apply(self.root, 3.5)
        self.assertEqual(s["shortlist_version"], 2)
        v2 = json.loads((self.root / "shortlist" / "approved.v2.json").read_text())
        self.assertEqual(v2["entries"], [])
        self.assertEqual(sorted(r["key"] for r in v2["removed"]), sorted(BATCH1))
        self.assertTrue((self.root / "shortlist" / "approved.v1.json").is_file())
        self.assertTrue((self.root / "approvals" / "prop-r.1.json").is_file())
        self.assertTrue(all(st == "refused" and "revoked" in why for st, why in s["states"].values() if st != "pending"))

    def test_records_are_never_overwritten_and_duplicates_are_not_added(self):
        approve(self.root, BATCH1)
        with self.assertRaises(FileExistsError):
            AP.write_new(self.root / "approvals" / "prop-r.1.json", {"x": 1})
        apply(self.root, 2)
        s, net = apply(self.root, 2.5)
        self.assertEqual(s["shortlist_version"], 1)
        self.assertEqual(net.calls, [])
        self.assertTrue(all(st == "already on the shortlist" for k, (st, _) in s["states"].items() if k in BATCH1))
        with self.assertRaises(FileExistsError):
            G.write_shortlist(self.root, 1, {}, [], H.at(3))

    def test_a_review_item_is_never_labeled_confirmed(self):
        approve(self.root, BATCH1)
        apply(self.root, 2)
        entries = {e["key"]: e for e in json.loads((self.root / "shortlist" / "approved.json").read_text())["entries"]}
        self.assertEqual(entries["anthropic:100"]["category"], "confirmed")
        self.assertTrue(all(entries[k]["category"] == "review" for k in BATCH1[1:]))

    def test_every_write_is_logged(self):
        approve(self.root, BATCH1)
        apply(self.root, 2)
        AP.revoke("prop-r", 1, H.APPROVER, "SYNTHETIC test", self.root, now=H.at(3))
        events = [json.loads(x)["event"] for x in (self.root / "shortlist" / "log.jsonl").read_text().splitlines()]
        for e in ("approval recorded", "added", "shortlist version", "revocation recorded"):
            self.assertIn(e, events)


class Boundaries(unittest.TestCase):
    def test_the_proposal_step_has_no_path_to_approval_records(self):
        src = (H.ROOT / "proposal.py").read_text()
        self.assertNotIn("approvals", src)
        self.assertIsNone(re.search(r"^\s*(import|from)\s+(approve|gate)\b", src, re.M))

    def test_gate_and_proposal_use_only_the_allow_listed_urls(self):
        for url in list(G.LISTING_URLS.values()) + [G.LOOKUP_URL.format(id=123)]:
            self.assertTrue(url.startswith(("https://boards-api.greenhouse.io/", "https://api.ashbyhq.com/")))

    def test_budgets_equal_approval_md(self):
        text = (H.ROOT / "APPROVAL.md").read_text()
        self.assertIn("at most 10", text)
        self.assertIn("at most 14 requests", text)
        self.assertEqual((G.MAX_BATCH, AP.MAX_DECISIONS, G.REQUEST_BUDGET, G.APPROVAL_HOURS, H.PR.LIFETIME_HOURS), (10, 10, 14, 24, 24))


if __name__ == "__main__":
    unittest.main()
