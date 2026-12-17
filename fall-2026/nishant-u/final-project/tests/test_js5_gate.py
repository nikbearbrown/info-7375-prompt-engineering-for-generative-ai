"""APPROVAL.md: the fingerprint, the seven predicate conditions, single use, change after approval,
approved/ only, and REGISTER.md's PAUSE file. CONSTRUCTED fixtures and SIMULATED decisions throughout."""
import threading
import unittest
from datetime import timedelta

from tests.js5_helpers import (APPROVER, BEFORE_EXPIRY, BOARDS, CREATED, EXPIRES, changed, decision, entry, gate,
                               memory, mod, proposal, run_info, tmp)


# --- Fingerprint: the whole proposal, not a subset ---------------------------------------------
class Fingerprint(unittest.TestCase):
    def test_is_64_lowercase_hex(self):
        fp = gate().fingerprint(proposal())
        self.assertEqual(len(fp), 64)
        self.assertEqual(fp, fp.lower())
        int(fp, 16)

    def test_reordering_keys_does_not_change_it(self):
        p = proposal()
        reordered = {k: p[k] for k in reversed(list(p))}
        reordered["entries"] = [{k: e[k] for k in reversed(list(e))} for e in p["entries"]]
        self.assertEqual(gate().fingerprint(p), gate().fingerprint(reordered))

    def test_changing_one_entrys_body_hash_changes_it(self):
        p = proposal()
        q = changed(p, lambda x: x["entries"][1].update(body_sha256="f" * 64))
        self.assertNotEqual(gate().fingerprint(p), gate().fingerprint(q))

    def test_changing_one_claim_changes_it(self):
        p = proposal()
        q = changed(p, lambda x: x["entries"][2]["claims"][1].update(verdict="contradicted"))
        self.assertNotEqual(gate().fingerprint(p), gate().fingerprint(q))

    def test_changing_one_status_changes_it(self):
        p = proposal()
        q = changed(p, lambda x: x["entries"][0].update(status="unconfirmed"))
        self.assertNotEqual(gate().fingerprint(p), gate().fingerprint(q))

    def test_scope_run_id_and_times_are_covered(self):
        p = proposal()
        fp = gate().fingerprint(p)
        for name, fn in [
            ("scope", lambda x: x["scope"]["boards"].pop()),
            ("run_id", lambda x: x.update(run_id="2099-01-02-other")),
            ("created_at", lambda x: x.update(created_at=(CREATED + timedelta(minutes=1)).isoformat())),
            ("expires_at", lambda x: x.update(expires_at=(EXPIRES + timedelta(days=30)).isoformat())),
        ]:
            with self.subTest(field=name):
                self.assertNotEqual(fp, gate().fingerprint(changed(p, fn)))

    def test_a_field_outside_the_named_ones_is_covered(self):
        p = proposal()
        q = changed(p, lambda x: x["entries"][0].update(environment="production"))
        self.assertNotEqual(gate().fingerprint(p), gate().fingerprint(q))


# --- The predicate: each of the seven conditions fails on its own ------------------------------
class PredicateConditions(unittest.TestCase):
    def setUp(self):
        self.root = tmp(self)
        self.p = proposal()

    def reasons(self, d, now=BEFORE_EXPIRY, p=None):
        return gate().check(p or self.p, d, now, self.root)

    def test_a_correct_simulated_decision_counts(self):
        self.assertEqual(self.reasons(decision(self.p)), [])

    def test_1_approved_must_be_the_boolean_true(self):
        for value in ("yes", 1, None, "no", "True", 1.0):
            with self.subTest(approved=value):
                self.assertEqual(self.reasons(decision(self.p, approved=value)), ["approved"])

    def test_1_a_missing_approved_field_does_not_count(self):
        d = decision(self.p)
        del d["approved"]
        self.assertEqual(self.reasons(d), ["approved"])

    def test_2_only_nishant_u_may_approve(self):
        for who in ("Claude", "Claude Code", "automation", "nishant u", "Nishant U ", " Nishant U", "", None):
            with self.subTest(approver=who):
                self.assertEqual(self.reasons(decision(self.p, approver=who)), ["approver"])

    def test_3_the_typed_prefix_must_match_the_shown_fingerprint(self):
        fp = gate().fingerprint(self.p)
        wrong = ("0" * 12 if fp[:12] != "0" * 12 else "1" * 12)
        for typed in (wrong, fp[:11], fp[:13], "", None):
            with self.subTest(typed=typed):
                self.assertEqual(self.reasons(decision(self.p, typed_prefix=typed)), ["prefix"])

    def test_4_the_fingerprint_is_recomputed_at_the_effect_boundary(self):
        # The decision was recorded for another proposal; its own prefix is consistent with what was shown.
        other = changed(self.p, lambda x: x["entries"][0].update(title="Edited after review"))
        d = decision(other)
        self.assertEqual(self.reasons(d), ["fingerprint"])

    def test_5_expired_by_the_passed_in_time(self):
        self.assertEqual(self.reasons(decision(self.p), now=EXPIRES), ["expired"])
        self.assertEqual(self.reasons(decision(self.p), now=EXPIRES + timedelta(days=1)), ["expired"])

    def test_5_one_second_before_expiry_still_counts(self):
        self.assertEqual(self.reasons(decision(self.p), now=BEFORE_EXPIRY), [])

    def test_6_revoked(self):
        d = decision(self.p)
        gate().revoke(self.root, d["decision_id"], by=APPROVER, reason="changed my mind", now=CREATED)
        self.assertEqual(self.reasons(d), ["revoked"])

    def test_6_revoking_one_decision_leaves_another_alone(self):
        gate().revoke(self.root, "d-other", by=APPROVER, reason="test", now=CREATED)
        self.assertEqual(self.reasons(decision(self.p)), [])

    def test_7_used_twice(self):
        d = decision(self.p)
        gate().write_approved(self.root, self.p, d, BEFORE_EXPIRY)
        self.assertEqual(self.reasons(d), ["used"])
        with self.assertRaises(gate().GateRefused) as cm:
            gate().write_approved(self.root, self.p, d, BEFORE_EXPIRY)
        self.assertIn("used", cm.exception.reasons)


# --- Single use is atomic -----------------------------------------------------------------------
class SingleUseIsAtomic(unittest.TestCase):
    def test_two_concurrent_attempts_produce_exactly_one_write(self):
        root, p = tmp(self), proposal()
        d = decision(p)
        barrier, results, lock = threading.Barrier(2), [], threading.Lock()

        def attempt():
            barrier.wait()
            try:
                out = ("written", gate().write_approved(root, p, d, BEFORE_EXPIRY))
            except gate().GateRefused as e:
                out = ("refused", list(e.reasons))
            with lock:
                results.append(out)

        threads = [threading.Thread(target=attempt) for _ in range(2)]
        for t in threads:
            t.start()
        for t in threads:
            t.join(10)
        kinds = sorted(r[0] for r in results)
        self.assertEqual(kinds, ["refused", "written"], results)
        self.assertIn("used", [r for r in results if r[0] == "refused"][0][1])
        self.assertEqual(len(list((root / "approved").glob("*.md"))), 1)


# --- The approval stops counting after one posting changes --------------------------------------
class ChangeAfterApproval(unittest.TestCase):
    def test_build_takes_only_live_accepted_v2_postings_sorted(self):
        p = mod("proposal").build(memory(), run_info(), CREATED)
        keys = [e["key"] for e in p["entries"]]
        self.assertEqual(keys, sorted(keys))
        self.assertEqual(len(keys), 2)

    def test_build_sets_scope_run_and_48_hour_expiry(self):
        p = mod("proposal").build(memory(), run_info(), CREATED)
        self.assertEqual(p["run_id"], "2099-01-01-constructed")
        self.assertEqual(p["scope"]["boards"], BOARDS)
        self.assertEqual(p["expires_at"], EXPIRES.isoformat())

    def test_build_entries_carry_every_listed_field(self):
        e = mod("proposal").build(memory(), run_info(), CREATED)["entries"][0]
        for field in ("key", "title", "location", "body_sha256", "filter_verdict", "filter_version",
                      "claims", "status", "last_seen"):
            with self.subTest(field=field):
                self.assertIn(field, e)
        self.assertEqual(e["body_sha256"], "a" * 64)

    def test_a_changed_posting_in_memory_voids_the_old_approval(self):
        root = tmp(self)
        m = memory()
        p1 = mod("proposal").build(m, run_info(), CREATED)
        d = decision(p1)
        self.assertEqual(gate().check(p1, d, BEFORE_EXPIRY, root), [])
        posting = m["postings"][p1["entries"][0]["key"]]
        posting["last_seen"] = "2099-01-01T12:30:00+00:00"   # a later run touched one posting
        p2 = mod("proposal").build(m, run_info(), CREATED)
        with self.assertRaises(gate().GateRefused) as cm:
            gate().write_approved(root, p2, d, BEFORE_EXPIRY)
        self.assertIn("fingerprint", cm.exception.reasons)
        self.assertFalse((root / "approved" / f"{d['decision_id']}.md").exists())

    def test_one_edited_entry_voids_the_approval(self):
        root, p = tmp(self), proposal()
        d = decision(p)
        q = changed(p, lambda x: x["entries"][1]["claims"][0].update(value="Toronto, ON"))
        with self.assertRaises(gate().GateRefused) as cm:
            gate().write_approved(root, q, d, BEFORE_EXPIRY)
        self.assertEqual(cm.exception.reasons, ["fingerprint"])


# --- The approved file is written only inside approved/ ------------------------------------------
class OnlyInsideApproved(unittest.TestCase):
    def test_the_file_is_approved_decision_id_md(self):
        root, p = tmp(self), proposal()
        path = gate().write_approved(root, p, decision(p), BEFORE_EXPIRY)
        self.assertEqual(path.resolve(), (root / "approved" / "d-0001.md").resolve())
        self.assertTrue(path.is_file())

    def test_unsafe_decision_ids_are_refused_and_nothing_is_written(self):
        for bad in ("../escape", "a/b", "a\\b", "..", "", "/abs", "C:evil", None):
            with self.subTest(decision_id=bad):
                root, p = tmp(self), proposal()
                before = set(root.rglob("*"))
                with self.assertRaises(gate().GateRefused) as cm:
                    gate().write_approved(root, p, decision(p, decision_id=bad), BEFORE_EXPIRY)
                self.assertIn("decision_id", cm.exception.reasons)
                written = [x for x in set(root.rglob("*")) - before if x.is_file() and x.suffix == ".md"]
                self.assertEqual(written, [])
                self.assertFalse((root.parent / "escape.md").exists())


# --- REGISTER.md: a PAUSE file makes runs and approvals refuse ---------------------------------
class Pause(unittest.TestCase):
    def test_paused_reflects_the_file(self):
        root = tmp(self)
        self.assertFalse(gate().paused(root))
        (root / "PAUSE").write_text("paused by Nishant U", encoding="utf-8")
        self.assertTrue(gate().paused(root))

    def test_an_approval_refuses_while_paused(self):
        root, p = tmp(self), proposal()
        (root / "PAUSE").write_text("", encoding="utf-8")
        with self.assertRaises(gate().GateRefused) as cm:
            gate().write_approved(root, p, decision(p), BEFORE_EXPIRY)
        self.assertIn("paused", cm.exception.reasons)
        self.assertFalse((root / "approved" / "d-0001.md").exists())

    def test_removing_the_file_lets_the_same_approval_count(self):
        root, p = tmp(self), proposal()
        (root / "PAUSE").write_text("", encoding="utf-8")
        self.assertIn("paused", gate().check(p, decision(p), BEFORE_EXPIRY, root))
        (root / "PAUSE").unlink()
        self.assertEqual(gate().check(p, decision(p), BEFORE_EXPIRY, root), [])

    def test_a_run_refuses_before_any_request_while_paused(self):
        root = tmp(self)
        (root / "PAUSE").write_text("", encoding="utf-8")
        calls = []

        def client(url, timeout):
            calls.append(url)
            raise AssertionError("no request may be made while paused")

        with self.assertRaises(gate().Paused):
            mod("run").run(root, "2099-01-01-paused", client, lambda: CREATED)
        self.assertEqual(calls, [])


if __name__ == "__main__":
    unittest.main()
