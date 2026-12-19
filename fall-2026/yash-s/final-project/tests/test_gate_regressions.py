"""Regression tests for the 2026-12-17 amendments and the most important known gaps.

WRITTEN BY CLAUDE CODE on 2026-12-17, at Yash's request: "Add regression tests for the changes and the most important
known gaps." These are NOT Yash's own tests (his are tests/test_my_gate.py and tests/my-cases/). Every expected
value below is taken from a signed rule in CONTRACT.md, or from one of Yash's decisions of 2026-12-17 (CONTRACT.md
section 15, AM1-AM15, recorded in CONTRACT-ISSUES.md). Each test names its rule. Where a rule left a choice open
and Yash has not decided it, there is no test for it.

Checklist rows (tests/my-cases/README.md, Part C) are named "T<n>". All data is SYNTHETIC; the network is blocked.
    python3 -B -m unittest tests.test_gate_regressions -v      (or the whole suite: discover -s tests)
"""
import ast
import datetime
import hashlib
import json
import pathlib
import tempfile
import unittest

from regression_support import Project, scripted_transport
from gate_harness import APPROVER, START
import fingerprint as FP
import liveness as LIVE
import pause as PAUSE
import policy as POLICY
import review_card as CARD

PROJECT = pathlib.Path(__file__).resolve().parent.parent
GOOD = "SYNTHETIC test reason: my own words about this card."      # 20+ characters, not the agent's
SECOND = datetime.timedelta(seconds=1)


def make(test, **kw):
    folder = tempfile.TemporaryDirectory()
    test.addCleanup(folder.cleanup)
    return Project(pathlib.Path(folder.name), **kw)


def at(p, delta):
    p.clock.now = START + delta


class Amendments(unittest.TestCase):
    """CONTRACT.md section 15, amendments of 2026-12-17."""

    def test_am1_card_file_has_no_proposal_fingerprint_but_the_view_does(self):
        p = make(self)
        card = p.view_card(1)
        data = (p.store / card["card_file"]).read_bytes()
        self.assertEqual(hashlib.sha256(data).hexdigest(), card["card_hash"])
        self.assertNotIn("proposal_fingerprint", json.loads(data))
        self.assertEqual(card["proposal_fingerprint"], FP.proposal_fingerprint(CARD.load_proposal(p.store, p.proposal_id)))

    def test_am1_t14_another_item_changed_is_proposal_changed_only(self):
        p = make(self)
        card = p.view_card(1)
        p.change_on_disk(2, "score", 5)                     # card 2's data in the same proposal (T14, A3)
        out = p.decide(card, "approve", GOOD)
        self.assertEqual((out["result"], out["reason_code"]), ("refused", "proposal_changed"))
        self.assertEqual(out["failing"], ["proposal_changed"])
        self.assertIsNone(p.shortlist_entry(1))

    def test_am1_own_text_changed_is_card_changed_only(self):
        p = make(self)
        card = p.view_card(1)
        p.change_on_disk(1, "text", "SYNTHETIC changed text, after the card was shown.")
        out = p.decide(card, "approve", GOOD)
        self.assertEqual(out["failing"], ["card_changed"])

    def test_am2_get_saves_only_the_card_snapshot(self):
        p = make(self)
        before = p.files()
        p.view_card(1)
        p.view_card(1)
        p.shortlist_view()
        after = p.files()
        new = sorted(set(after) - set(before))
        self.assertEqual(len(new), 1)
        self.assertTrue(new[0].startswith(f"cards/{p.proposal_id}/"))
        self.assertEqual({k: after[k] for k in before}, before)        # nothing that existed was changed

    def test_am2_get_after_an_approval_changes_nothing(self):
        p = make(self)
        self.assertEqual(p.submit(p.view_card(1), "approve", GOOD).result, "added")
        before = p.files()
        p.view_card(1)
        p.shortlist_view()
        p.request("GET", "/api/shortlist")
        self.assertEqual(p.files(), before)

    def test_am4_board_content_differs_at_adding_is_refused_and_the_decision_stays(self):
        p = make(self)
        card = p.view_card(1)
        p.change_on_board(1, "text", "SYNTHETIC: the board now serves other text.")
        out = p.submit(card, "approve", GOOD)
        self.assertEqual((out.result, out.reason_code), ("refused", "posting_changed"))
        self.assertIsNone(p.shortlist_entry(1))
        self.assertEqual(len(p.gate._decisions(p.proposal_id)), 1)

    def test_am5_old_card_for_a_needs_re_review_entry_is_posting_changed(self):
        p = make(self)
        self.assertEqual(p.submit(p.view_card(1), "approve", GOOD).result, "added")
        p.change_on_board(1, "text", "SYNTHETIC: the board now serves other text.")
        self.assertEqual(p.verify_entry(1).reason_code, "posting_changed")
        out = p.submit(p.view_card(1), "approve", GOOD)
        self.assertEqual((out.result, out.reason_code), ("refused", "posting_changed"))
        self.assertEqual(p.shortlist_entry(1)["status"], "needs_re_review")
        self.assertEqual(len(p.gate._decisions(p.proposal_id)), 1)     # refused at submission (A7): no record (AM14)

    def test_am6_text_unavailable_comes_after_card_checks_and_before_the_reason(self):
        p = make(self, empty_text={1})
        card = p.view_card(1)
        out = p.decide(card, "approve", "too short")
        self.assertEqual(out["failing"], ["text_unavailable", "reason_too_short"])

    def test_am7_duplicate_approval_is_recorded_with_no_new_version_or_check(self):
        p = make(self)
        self.assertEqual(p.submit(p.view_card(1), "approve", GOOD).result, "added")
        versions, requests = len(p.gate._versions()), len(p.board.requests)
        before = p.shortlist_entry(1)
        out = p.submit(p.view_card(1), "approve", GOOD + " Again.")
        self.assertEqual((out.result, out.reason_code), ("recorded", None))
        self.assertEqual(len(p.gate._versions()), versions)
        self.assertEqual(len(p.board.requests), requests)
        self.assertEqual(p.shortlist_entry(1), before)
        self.assertEqual(len(p.gate._decisions(p.proposal_id)), 2)

    def test_am8_a_batch_2_card_can_be_decided_within_the_expiry(self):
        p = make(self, cards=11)
        prop = CARD.load_proposal(p.store, p.proposal_id)
        self.assertEqual(prop["deferred"]["count"], 1)
        self.assertEqual(prop["deferred"]["items"][0]["reason_code"], "attention_budget")
        n = next(n for n, k in p.keys.items() if any(i["key"] == k and i["batch"] == 2 for i in prop["items"]))
        card = p.view_card(n)
        self.assertEqual(card["batch"], 2)
        self.assertEqual(p.submit(card, "approve", GOOD).result, "added")

    def test_am9_needs_advice_on_an_approved_entry_marks_it(self):
        p = make(self)
        card = p.view_card(1)
        self.assertEqual(p.submit(card, "approve", GOOD).result, "added")
        before = p.shortlist_entry(1)
        out = p.submit(card, "needs_advice", GOOD)
        self.assertEqual((out.result, out.reason_code), ("marked", "needs_advice"))
        self.assertEqual(p.effect_since(1, before), "needs_re_review")
        self.assertEqual(p.shortlist_entry(1)["status_reason"], "needs_advice")
        view = p.shortlist_view()
        self.assertEqual((view["currently_approved"], view["needs_re_review"]), ([], [1]))

    def test_am9_defer_leaves_an_approved_entry_unchanged(self):
        p = make(self)
        card = p.view_card(1)
        self.assertEqual(p.submit(card, "approve", GOOD).result, "added")
        before, versions = p.shortlist_entry(1), len(p.gate._versions())
        out = p.submit(card, "defer", GOOD)
        self.assertEqual((out.result, out.reason_code), ("recorded", None))
        self.assertEqual(p.shortlist_entry(1), before)
        self.assertEqual(len(p.gate._versions()), versions)

    def test_am9_verification_never_clears_needs_advice(self):
        p = make(self)
        card = p.view_card(1)
        p.submit(card, "approve", GOOD)
        p.submit(card, "needs_advice", GOOD)
        out = p.verify_entry(1)
        self.assertEqual((out.result, out.reason_code), ("recorded", "needs_advice"))
        self.assertEqual(p.shortlist_entry(1)["status"], "needs_re_review")
        p.change_on_board(1, "text", "SYNTHETIC: the board now serves other text.")
        out = p.verify_entry(1)
        self.assertEqual((out.result, out.reason_code), ("recorded", "posting_changed"))
        self.assertEqual(p.shortlist_entry(1)["status"], "needs_re_review")

    def test_am9_same_proposal_cannot_approve_after_needs_advice(self):
        p = make(self)
        card = p.view_card(1)
        p.submit(card, "approve", GOOD)
        p.submit(card, "needs_advice", GOOD)
        out = p.submit(p.view_card(1), "approve", GOOD)
        self.assertEqual((out.result, out.reason_code), ("refused", "needs_advice"))

    def test_am9_p4_a_new_proposal_can_approve_after_needs_advice(self):
        p = make(self)
        card = p.view_card(1)
        p.submit(card, "approve", GOOD)
        p.submit(card, "needs_advice", GOOD)
        p.advance_clock(hours=1)
        second = p.add_proposal("synthetic-second-run")
        out = p.submit(p.view_card_in(second, 1), "approve", GOOD)
        self.assertEqual((out.result, out.reason_code), ("added", None))
        entry = p.shortlist_entry(1)
        self.assertEqual((entry["status"], entry["proposal_id"]), ("approved", second))

    def test_am10_t25_approval_one_second_before_expiry_is_added(self):
        p = make(self)
        at(p, datetime.timedelta(hours=24) - SECOND)
        self.assertEqual(p.submit(p.view_card(1), "approve", GOOD).result, "added")

    def test_am10_t25_approval_exactly_at_expiry_is_expired(self):
        p = make(self)
        at(p, datetime.timedelta(hours=24))
        out = p.submit(p.view_card(1), "approve", GOOD)
        self.assertEqual((out.result, out.reason_code), ("refused", "expired"))

    def test_am10_t27_exactly_7_days_is_not_stale_and_one_second_more_is(self):
        p = make(self)
        p.submit(p.view_card(1), "approve", GOOD)
        at(p, datetime.timedelta(days=7))
        self.assertEqual(p.update_staleness(), [])
        at(p, datetime.timedelta(days=7) + SECOND)
        self.assertEqual(p.update_staleness(), [1])

    def test_am11_a_successful_verification_restarts_the_clock(self):
        p = make(self)
        p.submit(p.view_card(1), "approve", GOOD)
        at(p, datetime.timedelta(days=5))
        self.assertEqual(p.verify_entry(1).result, "recorded")
        at(p, datetime.timedelta(days=12))
        self.assertEqual(p.update_staleness(), [])
        at(p, datetime.timedelta(days=12) + SECOND)
        self.assertEqual(p.update_staleness(), [1])

    def test_am11_an_inconclusive_verification_does_not_restart_the_clock(self):
        p = make(self)
        p.submit(p.view_card(1), "approve", GOOD)
        at(p, datetime.timedelta(days=5))
        p.make_board_unreachable()
        out = p.verify_entry(1)
        self.assertEqual((out.result, out.reason_code), ("deferred", "liveness_unknown"))
        at(p, datetime.timedelta(days=7) + SECOND)
        self.assertEqual(p.update_staleness(), [1])

    def test_am12_pausing_from_the_command_line_needs_an_approver(self):
        p = make(self)
        out = PAUSE.command(["pause", "--by", "Someone Else", "--reason", "SYNTHETIC: an unlisted person pauses"],
                            root=p.root)
        self.assertEqual((out["exit"], out["code"]), (2, "approver_not_allowed"))
        self.assertEqual(PAUSE.state(p.root)[0], "running")
        self.assertFalse((p.root / "config" / "PAUSED").exists())

    def test_am12_pausing_from_the_page_needs_an_approver(self):
        p = make(self)
        status, _, out = p.request("POST", "/pause", {"by": "Someone Else", "reason": "SYNTHETIC: unlisted"})
        self.assertEqual((status, out["result"], out["reason_code"]), (200, "refused", "approver_not_allowed"))
        self.assertEqual(PAUSE.state(p.root)[0], "running")
        status, _, out = p.request("POST", "/pause", {"by": APPROVER, "reason": "SYNTHETIC: paused from the page"})
        self.assertEqual(out["result"], "recorded")
        self.assertEqual(PAUSE.state(p.root)[0], "paused")

    def test_am12_an_unreadable_approver_list_means_no_one_can_pause(self):
        p = make(self)
        (p.root / "config" / "approvers.json").unlink()
        out = PAUSE.command(["pause", "--by", APPROVER], root=p.root)
        self.assertEqual((out["exit"], out["code"]), (2, "approver_not_allowed"))

    def test_am13_current_json_names_the_newest_version_and_old_versions_stay(self):
        p = make(self)
        p.submit(p.view_card(1), "approve", GOOD)
        v1 = (p.store / "shortlist" / "shortlist.v1.json").read_bytes()
        p.submit(p.view_card(2), "approve", GOOD)
        pointer = json.loads((p.store / "shortlist" / "current.json").read_text(encoding="utf-8"))
        v2 = (p.store / "shortlist" / "shortlist.v2.json").read_bytes()
        self.assertEqual(pointer, {"version": 2, "file": "shortlist.v2.json", "sha256": hashlib.sha256(v2).hexdigest()})
        self.assertEqual((p.store / "shortlist" / "shortlist.v1.json").read_bytes(), v1)
        self.assertEqual(json.loads(v2)["previous_sha256"], hashlib.sha256(v1).hexdigest())

    def test_am14_t21_refusal_logs_every_failing_condition_in_the_c64_order(self):
        p = make(self)
        card = p.view_card(1)
        p.change_on_disk(1, "text", "SYNTHETIC changed text, after the card was shown.")
        at(p, datetime.timedelta(hours=25))
        p.pause()
        out = p.decide(card, "approve", GOOD, origin="https://another.example", token="wrong")
        expected = ["paused", "bad_origin", "bad_token", "card_changed", "expired"]
        self.assertEqual((out["result"], out["reason_code"], out["failing"]), ("refused", "paused", expected))
        last = p.log_lines()[-1]
        self.assertEqual((last["event"], [f["code"] for f in last["failing"]]), ("refused", expected))
        self.assertFalse((p.store / "decisions").exists())          # a refusal is never a decision record

    def test_am15_observation_date_must_be_the_utc_date_of_observed_at(self):
        p = make(self, observation_date="2026-12-15")
        out = p.decide(p.view_card(1), "approve", GOOD)
        self.assertEqual((out["result"], out["reason_code"], out["failing"]), ("refused", "scope_mismatch", ["scope_mismatch"]))

    # ---- AM16 (issue 16), Yash's decision of 2026-12-18
    def test_am16_refuse_defer_and_needs_advice_on_a_text_unavailable_card_are_recorded_and_add_nothing(self):
        p = make(self, empty_text={1, 2, 3})
        for n, decision in ((1, "refuse"), (2, "defer"), (3, "needs_advice")):
            with self.subTest(decision):
                card = p.view_card(n)
                self.assertFalse(card["text_available"])
                out = p.submit(card, decision, GOOD)
                self.assertEqual((out.result, out.reason_code), ("recorded", None))
                self.assertIsNone(p.shortlist_entry(n))
        records = [(rec["posting_key"], rec["decision"], rec["reason"]) for _, _, rec in p.gate._decisions(p.proposal_id)]
        self.assertEqual(records, [(p.keys[1], "refuse", GOOD), (p.keys[2], "defer", GOOD), (p.keys[3], "needs_advice", GOOD)])
        self.assertEqual(p.gate._versions(), [])                       # no shortlist version was written

    def test_am16_a_text_unavailable_card_still_needs_a_valid_reason_and_still_cannot_be_approved(self):
        p = make(self, empty_text={1})
        card = p.view_card(1)
        out = p.decide(card, "refuse", "too short")
        self.assertEqual((out["result"], out["reason_code"], out["failing"]), ("refused", "reason_too_short", ["reason_too_short"]))
        out = p.decide(card, "approve", GOOD)
        self.assertEqual((out["result"], out["reason_code"], out["failing"]), ("refused", "text_unavailable", ["text_unavailable"]))
        self.assertEqual(list(p.gate._decisions(p.proposal_id)), [])  # both refused at submission: no record (AM14)
        self.assertIsNone(p.shortlist_entry(1))

    def test_am16_with_c63_and_am9_an_existing_entry_is_removed_or_marked_never_added(self):
        """Claude Code's reading of AM16 together with C6.3 and AM9, confirmed by Yash on 2026-12-18 (CONTRACT-ISSUES.md
        item 16): a recorded refusal still removes an existing entry, and needs_advice still marks it. Neither adds anything."""
        p = make(self)
        self.assertEqual(p.submit(p.view_card(1), "approve", GOOD).result, "added")
        self.assertEqual(p.submit(p.view_card(2), "approve", GOOD).result, "added")
        p.change_on_board(1, "text", "")
        p.change_on_board(2, "text", "")
        p.advance_clock(hours=1)
        second = p.add_proposal("synthetic-second-run")
        c1, c2 = p.view_card_in(second, 1), p.view_card_in(second, 2)
        self.assertEqual((c1["text_available"], c2["text_available"]), (False, False))
        self.assertEqual(p.submit(c1, "approve", GOOD).reason_code, "text_unavailable")
        self.assertEqual(p.shortlist_entry(1)["status"], "approved")            # a refused approval changes nothing
        self.assertEqual(p.submit(c1, "refuse", GOOD).result, "removed")         # C6.3
        self.assertIsNone(p.shortlist_entry(1))
        out = p.submit(c2, "needs_advice", GOOD)
        self.assertEqual((out.result, out.reason_code), ("marked", "needs_advice"))   # AM9
        self.assertEqual(p.shortlist_entry(2)["status"], "needs_re_review")


class KnownGaps(unittest.TestCase):
    """Checklist rows that no test covered before 2026-12-17 (wrong_versions.py KNOWN_GAPS)."""

    def test_t2_a_location_change_is_card_changed(self):
        p = make(self)
        card = p.view_card(1)
        p.change_on_disk(1, "location", "SYNTHETIC: Remote")
        self.assertEqual(p.decide(card, "approve", GOOD)["failing"], ["card_changed"])

    def test_t2_c32_the_score_shown_is_inside_the_card_hash(self):
        p = make(self)
        card = p.view_card(1)
        payload = CARD.build_card(p.store, p.proposal_id, p.keys[1])
        self.assertEqual(payload["score"], card["score"])
        self.assertNotEqual(CARD.card_hash(dict(payload, score=payload["score"] + 1)), card["card_hash"])

    def test_t3_a_hash_that_matches_no_card(self):
        p = make(self)
        card = dict(p.view_card(1), card_hash="0" * 64)
        self.assertEqual(p.submit(card, "approve", GOOD).reason_code, "card_changed")

    def test_t5_a_card_without_text_cannot_be_approved(self):
        # C2.2 and AM16: such a card cannot be APPROVED. The other decisions are tested with AM16 above.
        p = make(self, empty_text={1})
        card = p.view_card(1)
        self.assertFalse(card["text_available"])
        out = p.submit(card, "approve", GOOD)
        self.assertEqual((out.result, out.reason_code), ("refused", "text_unavailable"))
        self.assertIsNone(p.shortlist_entry(1))

    def test_t4_only_whitespace_in_the_text_changes(self):
        """T4 (C3.1, C3.2, C3.4), written by Claude Code on 2026-12-18 at Yash's request. Expected values follow from
        the signed rules: the card holds the raw file's SHA-256 (C2.1), everything in C2.1 is inside the hash (C3.2),
        and a changed hash is refused with card_changed (C3.4). Case 1 also depends on Claude Code's conversion
        function (C2.2: one fixed conversion), which collapses spaces inside a line and drops empty lines. Yash accepted
        case 1 on 2026-12-18: a raw-file byte change invalidates the card even when the visible text is identical."""
        for case in ("spaces the conversion removes", "a line break the conversion keeps"):
            with self.subTest(case):
                p = make(self)
                shown = p.view_card(1)
                old = shown["text"]
                if case.startswith("spaces"):
                    p.change_on_disk(1, "text", old.replace(" ", "   ", 1).replace("\n", "\n\n", 1) + " ")
                else:
                    p.change_on_disk(1, "text", old.replace(" ", "\n", 1))
                now = p.view_card(1)
                self.assertNotEqual(now["raw_sha256"], shown["raw_sha256"])      # the saved posting's bytes changed
                if case.startswith("spaces"):
                    self.assertEqual((now["text"], now["text_sha256"]), (old, shown["text_sha256"]))
                else:
                    self.assertNotEqual(now["text_sha256"], shown["text_sha256"])
                self.assertNotEqual(now["card_hash"], shown["card_hash"])
                out = p.submit(shown, "approve", GOOD)
                self.assertEqual((out.result, out.reason_code), ("refused", "card_changed"))
                self.assertIsNone(p.shortlist_entry(1))

    def test_t6_a_posting_over_6000_characters_is_never_shortened(self):
        p = make(self)
        long_text = " ".join(f"SYNTHETIC word{i:05d}" for i in range(500))          # 9,499 characters, one line
        p.change_on_disk(1, "text", long_text)                                       # before the card is shown
        card = p.view_card(1)
        self.assertEqual((card["text"], card["text_length"]), (long_text, len(long_text)))
        self.assertGreater(len(long_text), 6000)

    def test_t8_t9_empty_spaces_short_and_exact_reasons(self):
        p = make(self)
        card = p.view_card(1)
        self.assertEqual(p.submit(card, "approve", "").reason_code, "reason_missing")
        self.assertEqual(p.submit(card, "approve", "     ").reason_code, "reason_missing")
        self.assertEqual(p.submit(card, "approve", "   " + "x" * 19 + "   ").reason_code, "reason_too_short")
        self.assertEqual(p.submit(card, "approve", "y" * 20).result, "added")

    def test_t10_a_reason_copied_from_the_agent_is_refused(self):
        p = make(self)
        card = p.view_card(1)
        copied = card["agent_reasons"][0]
        self.assertEqual(p.submit(card, "approve", copied).reason_code, "reason_copied")
        self.assertEqual(p.submit(card, "approve", "  " + copied + "  ").reason_code, "reason_copied")

    def test_t11_refuse_and_defer_need_a_reason(self):
        p = make(self)
        card = p.view_card(1)
        self.assertEqual(p.submit(card, "refuse", "").reason_code, "reason_missing")
        self.assertEqual(p.submit(card, "defer", "").reason_code, "reason_missing")

    def test_t15_skipped_and_escalated_items_cannot_be_approved(self):
        p = make(self, kinds={2: "skip", 3: "escalate"})
        skipped, escalated = p.view_card(2), p.view_card(3)
        self.assertEqual(p.submit(skipped, "approve", GOOD).reason_code, "item_skipped")
        self.assertEqual(p.submit(escalated, "approve", GOOD).reason_code, "item_escalated")
        self.assertEqual(p.submit(skipped, "refuse", GOOD).result, "recorded")
        self.assertIsNone(p.shortlist_entry(2))

    def test_t17_a_batch_of_11_is_refused(self):
        p = make(self, cards=11)
        path = p.store / "proposals" / f"{p.proposal_id}.json"
        p._rewrite_json(path, lambda doc: [it.update(batch=1) for it in doc["items"]])
        out = p.submit(p.view_card(1), "approve", GOOD)
        self.assertEqual((out.result, out.reason_code), ("refused", "batch_over_limit"))

    def test_t19_refusing_an_item_not_on_the_shortlist(self):
        p = make(self)
        out = p.submit(p.view_card(1), "refuse", GOOD)
        self.assertEqual((out.result, out.reason_code), ("recorded", None))
        self.assertEqual(p.gate._versions(), [])

    def test_t20_refusing_an_item_on_the_shortlist_removes_it(self):
        p = make(self)
        card = p.view_card(1)
        p.submit(card, "approve", GOOD)
        before = p.shortlist_entry(1)
        out = p.submit(card, "refuse", GOOD)
        self.assertEqual((out.result, p.effect_since(1, before)), ("removed", "removed"))
        self.assertEqual(p.gate.current_shortlist()["removed"][-1]["by"], "refusal")

    def test_t22_t23_a_deferred_card_can_be_decided_only_while_its_hash_matches(self):
        p = make(self)
        card = p.view_card(1)
        self.assertEqual(p.submit(card, "defer", GOOD).result, "recorded")
        self.assertEqual(p.submit(card, "approve", GOOD).result, "added")
        card2 = p.view_card(2)
        p.submit(card2, "defer", GOOD)
        p.change_on_disk(2, "text", "SYNTHETIC changed text, after the card was shown.")
        self.assertEqual(p.submit(card2, "approve", GOOD).reason_code, "card_changed")

    def test_t29_revoking_needs_a_reason_and_happens_once(self):
        p = make(self)
        p.submit(p.view_card(1), "approve", GOOD)
        self.assertEqual(p.revoke(1, "").reason_code, "reason_missing")
        self.assertEqual(p.revoke(1, "x" * 19).reason_code, "reason_too_short")
        self.assertEqual(p.revoke(1, GOOD).result, "removed")
        out = p.revoke(1, GOOD)
        self.assertEqual((out.result, out.reason_code), ("refused", "revoked"))

    def test_t30_a_newer_proposal_with_changed_content_cannot_reuse_the_entry(self):
        p = make(self)
        p.submit(p.view_card(1), "approve", GOOD)
        p.change_on_board(1, "text", "SYNTHETIC: the board now serves other text.")
        p.advance_clock(hours=1)
        second = p.add_proposal("synthetic-second-run")
        card = p.view_card_in(second, 1)
        self.assertNotEqual(CARD.content_sha256(CARD.card_content(card)), p.shortlist_entry(1)["content_sha256"])
        self.assertEqual(p.submit(card, "approve", GOOD).result, "added")     # P1: the new card shows the new content
        self.assertEqual(p.shortlist_entry(1)["proposal_id"], second)

    def test_t31_an_inconclusive_lookup_defers_the_approval(self):
        p = make(self)
        card = p.view_card(1)
        p.gate.transport = scripted_transport([], {str(900001): {"status": 429, "body": b""}})
        out = p.submit(card, "approve", GOOD)
        self.assertEqual((out.result, out.reason_code), ("deferred", "liveness_unknown"))
        self.assertIsNone(p.shortlist_entry(1))

    def test_t34_c105_a_simulated_entry_is_never_verified_or_marked_stale(self):
        p = make(self, network="offline")
        self.assertEqual(p.submit(p.view_card(1), "approve", GOOD).result, "added")
        out = p.verify_entry(1)
        self.assertEqual((out.result, out.reason_code), ("deferred", "liveness_unknown"))
        self.assertIsNone(p.shortlist_entry(1)["last_live_check_at"])
        at(p, datetime.timedelta(days=30))
        self.assertEqual(p.update_staleness(), [])

    def test_section5_a_pause_during_the_live_check_stops_the_addition(self):
        p = make(self)
        card = p.view_card(1)
        board = p.gate.transport

        def pausing_board(url):                            # the system is paused while the check is running
            if PAUSE.state(p.root)[0] == "running":
                PAUSE.pause(APPROVER, "SYNTHETIC: paused during the check", root=p.root)
            return board(url)
        p.gate.transport = pausing_board
        out = p.submit(card, "approve", GOOD)
        self.assertEqual((out.result, out.reason_code), ("refused", "paused"))
        self.assertIsNone(p.shortlist_entry(1))

    def test_t35_missing_and_wrong_tokens(self):
        p = make(self)
        card = p.view_card(1)
        self.assertEqual(p.submit(card, "approve", GOOD, token=None).reason_code, "bad_token")
        self.assertEqual(p.submit(card, "approve", GOOD, token="wrong").reason_code, "bad_token")
        self.assertIsNone(p.shortlist_entry(1))

    def test_t37_a_foreign_host_is_refused_for_get_and_post(self):
        p = make(self)
        card = p.view_card(1)
        out = p.submit(card, "approve", GOOD, host="another.example:8765")
        self.assertEqual((out.result, out.reason_code), ("refused", "bad_host"))
        before = p.files()
        status, _, doc = p.request("GET", f"/api/card?proposal_id={p.proposal_id}&key={p.keys[2]}", host="another.example")
        self.assertEqual((status, doc.get("reason_code")), (403, "bad_host"))
        self.assertEqual(p.files(), before)

    def test_t38_get_or_a_wrong_form_type_on_a_decision_address_writes_nothing(self):
        p = make(self)
        before = p.files()
        for path in ("/decide", "/revoke", "/pause"):
            status, headers, _ = p.request("GET", path)
            self.assertEqual((status, headers.get("Allow")), (405, "POST"))
        status, _, _ = p.request("POST", "/decide", {"decision": "approve"}, content_type="application/json")
        self.assertEqual(status, 415)
        self.assertEqual(p.files(), before)

    def test_t41_a_decision_while_paused_writes_no_decision(self):
        p = make(self)
        card = p.view_card(1)
        p.pause()
        self.assertEqual(p.submit(card, "approve", GOOD).reason_code, "paused")
        self.assertFalse((p.store / "decisions").exists())

    def test_t44_a_saved_card_is_never_overwritten(self):
        p = make(self)
        digest = CARD.card_hash(CARD.build_card(p.store, p.proposal_id, p.keys[1]))
        path = CARD.card_path(p.store, p.proposal_id, digest)
        path.parent.mkdir(parents=True)
        path.write_bytes(b"SYNTHETIC: different bytes under the same name")
        status, _, _ = p.request("GET", f"/api/card?proposal_id={p.proposal_id}&key={p.keys[1]}")
        self.assertEqual(status, 404)
        self.assertEqual(path.read_bytes(), b"SYNTHETIC: different bytes under the same name")

    def test_t44_a_shortlist_version_is_never_overwritten(self):
        p = make(self)
        p.submit(p.view_card(1), "approve", GOOD)
        v1 = (p.store / "shortlist" / "shortlist.v1.json").read_bytes()
        p.gate._versions = lambda: []                        # as if another writer had not been seen yet
        with self.assertRaises(FileExistsError):
            p.gate._write_version({}, [], {"action": "test"}, p.clock())
        self.assertEqual((p.store / "shortlist" / "shortlist.v1.json").read_bytes(), v1)

    def test_t46_needs_advice_then_approve_in_the_same_proposal(self):
        p = make(self)
        card = p.view_card(1)
        self.assertEqual(p.submit(card, "needs_advice", GOOD).result, "recorded")
        out = p.submit(card, "approve", GOOD)
        self.assertEqual((out.result, out.reason_code), ("refused", "needs_advice"))
        self.assertIsNone(p.shortlist_entry(1))

    def test_t47_resuming_needs_an_approver_and_a_20_character_reason(self):
        p = make(self)
        p.pause()
        self.assertEqual(p.resume("x" * 19).reason_code, "reason_too_short")
        out = PAUSE.command(["resume", "--by", "Someone Else", "--reason", GOOD], root=p.root)
        self.assertEqual(out["code"], "approver_not_allowed")
        self.assertEqual(PAUSE.state(p.root)[0], "paused")
        self.assertEqual(p.resume(GOOD).result, "recorded")
        self.assertEqual(PAUSE.state(p.root)[0], "running")

    def _stale(self):
        p = make(self)
        p.submit(p.view_card(1), "approve", GOOD)
        at(p, datetime.timedelta(days=8))
        self.assertEqual(p.update_staleness(), [1])
        return p, p.shortlist_entry(1)

    def test_t48_stale_entry_verified_unchanged_is_restored(self):
        p, before = self._stale()
        out = p.verify_entry(1)
        self.assertEqual((out.result, out.reason_code, p.effect_since(1, before)), ("marked", None, "restored"))

    def test_t48_stale_entry_verified_changed_needs_re_review(self):
        p, before = self._stale()
        p.change_on_board(1, "text", "SYNTHETIC: the board now serves other text.")
        out = p.verify_entry(1)
        self.assertEqual((out.result, out.reason_code, p.effect_since(1, before)),
                         ("marked", "posting_changed", "needs_re_review"))

    def test_t48_stale_entry_confirmed_removed(self):
        p, before = self._stale()
        p.remove_from_board(1)
        out = p.verify_entry(1)
        self.assertEqual((out.result, out.reason_code, p.effect_since(1, before)), ("removed", "liveness_removed", "removed"))

    def test_t48_stale_entry_inconclusive_stays_stale(self):
        p, before = self._stale()
        p.make_board_unreachable()
        out = p.verify_entry(1)
        self.assertEqual((out.result, out.reason_code, p.effect_since(1, before)), ("deferred", "liveness_unknown", "unchanged"))
        self.assertEqual(p.shortlist_entry(1)["status"], "stale")

    def test_gap15_section5_a_delayed_add_checks_every_condition_again(self):
        """CONTRACT section 5: every condition is checked again at the moment of adding.

        Written by Claude Code on 2026-12-19 after the independent audit (finding F10 suggested an injected clock).
        In the real flow, adding runs in the same request right after submit() checks the conditions, so nothing can
        change in between. This test SIMULATES a delay: it moves the gate's clock 25 hours forward just before the real
        _add() runs, so the approval's 24-hour window (C7.1) has closed by the moment of adding. The add-time check
        must refuse it; a version that skips that check (wrong_versions.py WV108, formerly GAP15) adds the entry."""
        p = make(self)
        card = p.view_card(1)
        real_add = p.gate._add

        def add_25_hours_later(decision_rel):
            p.clock.now = p.clock.now + datetime.timedelta(hours=25)
            return real_add(decision_rel)

        p.gate._add = add_25_hours_later
        out = p.submit(card, "approve", GOOD)
        self.assertEqual((out.result, out.reason_code), ("refused", "expired"))
        self.assertIsNone(p.shortlist_entry(1))
        refused = [x for x in p.log_lines() if x.get("event") == "refused"]
        self.assertEqual([(x["stage"], x["reason_code"]) for x in refused], [("add", "expired")])
        self.assertEqual([x["decision"] for x in p.log_lines() if x.get("event") == "decision"], ["approve"])


class Liveness(unittest.TestCase):
    """C10.1-C10.3, C11.5: the liveness check itself, with scripted board answers (no network)."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.store = pathlib.Path(folder.name)

    def check(self, keys, transport):
        return LIVE.check(keys, transport, self.store, "2026-12-17T12:00:00Z", "live")

    def test_t31_each_result(self):
        job = {"id": 7, "title": "SYNTHETIC"}
        cases = [
            ("in the listing", scripted_transport([job]), "live"),
            ("lookup 200", scripted_transport([], {"7": {"status": 200, "body": json.dumps(job).encode()}}), "live"),
            ("lookup 404", scripted_transport([]), "removed"),
            ("lookup 429", scripted_transport([], {"7": {"status": 429, "body": b""}}), "inconclusive"),
            ("lookup 500", scripted_transport([], {"7": {"status": 500, "body": b""}}), "inconclusive"),
            ("lookup 503", scripted_transport([], {"7": {"status": 503, "body": b""}}), "inconclusive"),
            ("timeout", scripted_transport([], {"7": {"status": None, "error": "timeout"}}), "inconclusive"),
            ("redirect", scripted_transport([], {"7": {"status": "redirect", "error": "refused"}}), "inconclusive"),
            ("lookup 200, other posting", scripted_transport([], {"7": {"status": 200, "body": b'{"id": 8}'}}), "inconclusive"),
            ("listing 429, lookup 404", scripted_transport([], listing_status=429), "removed"),
        ]
        for label, transport, expected in cases:
            with self.subTest(label):
                results, _, _ = self.check(["anthropic:7"], transport)
                self.assertEqual(results["anthropic:7"]["status"], expected)

    def test_t31_a_transport_error_is_inconclusive(self):
        def broken(url):
            POLICY.check_request("GET", url)
            raise ConnectionResetError("SYNTHETIC")
        results, _, _ = self.check(["anthropic:7"], broken)
        self.assertEqual(results["anthropic:7"]["status"], "inconclusive")

    def test_t31_an_openai_posting_missing_from_its_listing_is_inconclusive_with_no_lookup(self):
        calls = []
        results, _, _ = self.check(["openai:abc"], scripted_transport(calls=calls))
        self.assertEqual(results["openai:abc"]["status"], "inconclusive")
        self.assertEqual(calls, [LIVE.LISTING_URLS["openai"]])

    def test_t32_at_most_14_requests_and_the_rest_are_inconclusive(self):
        calls = []
        keys = [f"anthropic:{n}" for n in range(1, 21)]
        results, check_file, _ = self.check(keys, scripted_transport(calls=calls))
        self.assertEqual(len(calls), 14)
        statuses = [results[k]["status"] for k in keys]
        self.assertEqual(statuses.count("removed"), 13)
        self.assertEqual(statuses.count("inconclusive"), 7)
        self.assertTrue(all(results[k]["budget_exhausted"] for k in keys if results[k]["status"] == "inconclusive"))
        doc = json.loads((self.store / check_file).read_text(encoding="utf-8"))
        self.assertEqual((doc["requests_used"], doc["max_requests"]), (14, 14))

    def test_t33_every_response_is_saved_with_its_sha256(self):
        job = {"id": 7, "title": "SYNTHETIC"}
        _, check_file, check_sha = self.check(["anthropic:7", "anthropic:8"], scripted_transport([job]))
        data = (self.store / check_file).read_bytes()
        self.assertEqual(hashlib.sha256(data).hexdigest(), check_sha)
        doc = json.loads(data)
        self.assertEqual(len(doc["requests"]), 2)
        for r in doc["requests"]:
            body = (self.store / r["body_file"]).read_bytes()
            self.assertEqual(hashlib.sha256(body).hexdigest(), r["body_sha256"])

    def test_t33_a_shortlist_entry_points_to_its_check(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        p = Project(pathlib.Path(folder.name))
        p.submit(p.view_card(1), "approve", GOOD)
        entry = p.shortlist_entry(1)
        data = (p.store / entry["last_check_file"]).read_bytes()
        self.assertEqual(hashlib.sha256(data).hexdigest(), entry["last_check_sha256"])

    def test_t43_policy_refuses_other_methods_hosts_schemes_ports_users_and_redirects(self):
        url = LIVE.LISTING_URLS["anthropic"]
        for method, bad in [("POST", url), ("GET", url.replace("https://", "http://")),
                            ("GET", "https://another.example/jobs"), ("GET", url.replace(".io/", ".io:8443/")),
                            ("GET", url.replace("https://", "https://user@"))]:
            with self.subTest(method=method, url=bad):
                with self.assertRaises(POLICY.PolicyViolation):
                    POLICY.check_request(method, bad)
        with self.assertRaises(POLICY.PolicyViolation):
            POLICY.RefuseRedirects().redirect_request(None, None, 302, "Found", {}, "https://another.example/")
        with self.assertRaises(POLICY.PolicyViolation):
            LIVE.live_get()("https://another.example/jobs")          # refused before any connection

    def test_t43_the_check_refuses_before_the_transport_sees_an_off_list_url(self):
        calls = []
        rec = LIVE._Recorder(self.store, "2026-12-17T12:00:00Z", "live")
        with self.assertRaises(POLICY.PolicyViolation):
            rec.get(lambda url: calls.append(url) or {"status": 200, "body": b""}, "https://another.example/", "x")
        self.assertEqual(calls, [])


def _project_modules():
    """Every module of the project (not the tests and not wrong_versions.py), including evaluation/ and fixtures/."""
    found = [p for p in PROJECT.glob("*.py") if p.name != "wrong_versions.py"]
    return sorted(found + list((PROJECT / "evaluation").glob("*.py")) + list((PROJECT / "fixtures").glob("*.py")))


def _calls(tree):
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            f = node.func
            yield node, (f.attr if isinstance(f, ast.Attribute) else f.id if isinstance(f, ast.Name) else None)


class StaticChecks(unittest.TestCase):
    """T39, T44, T45: properties of the code itself, checked by reading the source (ast), not by running it."""

    NETWORK_MODULES = {"urllib.request", "http.client", "socket", "ssl", "smtplib", "imaplib", "poplib", "ftplib",
                       "telnetlib", "xmlrpc.client", "asyncio", "webbrowser"}
    NEVER = {"smtplib", "imaplib", "poplib", "ftplib", "telnetlib", "webbrowser", "xmlrpc.client", "anthropic",
             "openai", "requests", "httpx", "aiohttp", "urllib3", "selenium", "playwright"}
    MAY_USE_NETWORK = {"liveness.py": {"urllib.request", "socket"}, "policy.py": {"urllib.request"}}

    def _imports(self, path):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        found = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                found |= {a.name for a in node.names}
            elif isinstance(node, ast.ImportFrom) and node.module:
                found.add(node.module)
        return tree, found

    def test_t45_no_sending_logging_in_or_model_api_and_network_only_in_liveness(self):
        for path in _project_modules():
            with self.subTest(path.name):
                tree, found = self._imports(path)
                self.assertFalse(found & self.NEVER, f"{path.name} imports {sorted(found & self.NEVER)}")
                allowed = self.MAY_USE_NETWORK.get(path.name, set())
                self.assertFalse((found & self.NETWORK_MODULES) - allowed,
                                 f"{path.name} imports {sorted((found & self.NETWORK_MODULES) - allowed)}")
                for node, name in _calls(tree):
                    if name in ("urlopen", "build_opener", "Request"):
                        self.assertEqual(path.name, "liveness.py", f"{path.name}:{node.lineno} calls {name}")

    def test_t39_n5_only_the_review_page_submits_or_revokes(self):
        for path in _project_modules():
            if path.name in ("app.py", "gate.py"):
                continue
            with self.subTest(path.name):
                tree = ast.parse(path.read_text(encoding="utf-8"))
                for node, name in _calls(tree):
                    self.assertNotIn(name, ("submit", "revoke", "_add", "_write_decision"),
                                     f"{path.name}:{node.lineno} calls {name}")

    def test_t44_record_files_are_opened_create_only(self):
        """Cards, decisions, revocations, proposals, liveness evidence and shortlist versions: open(..., "x"/"xb")
        only. The two allowed exceptions are append-only logs (os.open with O_APPEND) and the current.json pointer
        (a temporary file replaced with os.replace, AM13)."""
        for name in ("gate.py", "review_card.py", "proposal.py", "liveness.py", "pause.py", "agent.py", "pages.py"):
            tree = ast.parse((PROJECT / name).read_text(encoding="utf-8"))
            for node, fn in _calls(tree):
                with self.subTest(file=name, line=node.lineno):
                    if fn == "open" and isinstance(node.func, ast.Name):
                        mode = node.args[1] if len(node.args) > 1 else next(
                            (k.value for k in node.keywords if k.arg == "mode"), None)
                        if mode is not None:
                            self.assertIsInstance(mode, ast.Constant)
                            self.assertFalse(set(mode.value) & set("wa+"), f"open(..., {mode.value!r})")
                    owner = node.func.value.id if (isinstance(node.func, ast.Attribute)
                                                   and isinstance(node.func.value, ast.Name)) else None
                    self.assertNotIn(fn, ("write_text", "write_bytes"))
                    self.assertFalse(owner in ("os", "shutil") and fn in ("remove", "rename", "rmtree", "unlink"))
                    if fn == "unlink":
                        self.assertEqual(name, "pause.py")              # the PAUSED file, after a logged resume
                    if owner == "os" and fn in ("replace", "fdopen"):
                        self.assertEqual(name, "gate.py")               # the current.json pointer only


if __name__ == "__main__":
    unittest.main()
