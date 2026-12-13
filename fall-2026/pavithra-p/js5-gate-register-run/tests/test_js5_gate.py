"""The gate (APPROVAL.md sections 3-9). Proposals here are CONSTRUCTED in the test, not agent output.

Tests named test_my_test_<n> come from my own five lines in PREDICTIONS.md section 4, written before any gate code
(commit 9b1993f6). Claude Code turned each line into code; the line is quoted in the test.
Tests named test_wrong_version_* are chapter 13's wrong versions: each shows the wrong version would pass a change
that the real gate refuses.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from agent5 import canon, gate, paths, proposal as prop, release as rel

T0 = datetime(2026, 12, 12, 20, 0, 0, tzinfo=timezone.utc)
APPROVERS = {
    "pavithra-p": {"kind": "person", "may": ["approve", "refuse", "defer", "revoke", "pause"]},
    "claude-code": {"kind": "agent", "may": ["propose"]},
    "rohan-mehta": {"kind": "simulated", "may": []},
}


def item(key, title, location, pay_min):
    return {"key": key, "board": ":".join(key.split(":")[:2]), "title": title, "location": location,
            "published_at": "2026-12-01T00:00:00Z", "url": f"https://example.test/{key}", "score": 5,
            "pay": {"source": [{"currency": "USD", "min": pay_min, "max": pay_min + 50000, "period": "year"}], "claude": None},
            "checks": {"listed": {"check": "C1", "result": "supported", "reason": "constructed"}},
            "claims": {}, "claims_asked_at": None, "list_raw": "evidence/raw/x.json", "list_raw_sha256": "a" * 64,
            "lookup_raw": None, "lookup_raw_sha256": None, "fetched_at": "2026-12-12T19:00:00Z",
            "triage": {"outcome": "review", "rule": "", "evidence": ""}}


def proposal(batch=1, expires="2026-12-14T19:00:00Z", items=None):
    return {"kind": "batch", "action": "release", "reason": "constructed", "effects": "one local file", "rollback": "Trash",
            "evidence": "constructed", "earliest_fetch": "2026-12-12T19:00:00Z", "expires_at": expires, "excluded": [],
            "scope": {"run": "R1", "batch": batch, "batches": 2, "parent": "p" * 64, "attention_budget": 4},
            "target": {"candidate": "rohan-mehta (fictional persona)", "file": f"out/shortlist-R1-b{batch}.md", "environment": "test"},
            "items": items if items is not None else [item("greenhouse:figma:1", "Software Engineer", "San Francisco, CA", 150000),
                                                      item("lever:spotify:abc", "Backend Engineer", "New York, NY (US)", 140000)]}


def all_open(path, keys, root):
    return {"checked_at": "2026-12-12T20:00:01Z", "results": {k: {"outcome": "open", "why": "fake: open"} for k in keys}}


class Base(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        (self.root / "config").mkdir()
        (self.root / "config" / "approvers.json").write_text(json.dumps({"approvers": APPROVERS}))

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def save(self, obj):
        return prop.save(obj, self.root)

    def decide(self, obj, choices=None, approver="pavithra-p", at=T0, scope=None):
        path, fp = self.save(obj)
        d = {"decision_id": f"d-{fp[:12]}-{at.strftime('%H%M%S')}", "fingerprint": fp, "approver": approver,
             "approver_kind": APPROVERS.get(approver, {}).get("kind"), "at": paths.iso(at),
             "expires_at": gate.decision_expiry(at, obj),
             "items": choices if choices is not None else {i["key"]: "approve" for i in obj["items"]},
             "note": "", "scope": scope if scope is not None else obj["scope"], "seconds_on_screen": 1.0,
             "entered_via": "test", "typed_prefix": fp[:12]}
        paths.write_bytes(self.root / "approvals" / "snapshots" / f"{fp}.json", path.read_bytes(), self.root)
        paths.append_jsonl(self.root / "approvals" / "decisions.jsonl", d, self.root)
        return path, fp, d

    def release(self, path, now=T0 + timedelta(hours=1), check=all_open):
        return rel.release(path, now, root=self.root, run_check=check, approvers=APPROVERS)


class MyTests(Base):
    def test_my_test_1_changed_salary_or_location_invalidates_my_decision(self):
        """My test 1: "Changing the salary or location after approval must invalidate my decision." """
        obj = proposal()
        self.decide(obj)
        for field, value in (("location", "Toronto"), ("pay", {"source": [], "claude": "200000"})):
            changed = json.loads(json.dumps(obj))
            changed["items"][0][field] = value
            path, _ = self.save(changed)
            out = self.release(path)
            self.assertEqual(out["outcome"], gate.STALE)
            self.assertTrue(any(p.startswith(f"items[greenhouse:figma:1].{field}") for p in out["changed_paths"]), out)
            self.assertFalse((self.root / "out").exists())

    def test_my_test_2_a_deferred_posting_stays_blocked_until_reviewed_again(self):
        """My test 2: "A deferred posting must remain blocked until I review it again." """
        obj = proposal()
        path, fp, d = self.decide(obj, {"greenhouse:figma:1": "approve", "lever:spotify:abc": "defer"})
        out = self.release(path)
        self.assertEqual(out["outcome"], "RELEASED")
        text = (self.root / obj["target"]["file"]).read_text()
        self.assertIn("greenhouse:figma:1", text)
        self.assertNotIn("lever:spotify:abc", text)
        self.assertEqual(out["approved"], ["greenhouse:figma:1"])
        # the same decision cannot release it later: the decision is used; a new review is needed
        again = self.release(path)
        self.assertEqual(again["outcome"], gate.REFUSED)

    def test_my_test_3_an_unauthorized_approver_is_rejected(self):
        """My test 3: "An approval from an unauthorized person must be rejected." """
        for who in ("claude-code", "rohan-mehta", "someone-else"):
            root_before = list((self.root / "approvals").glob("*")) if (self.root / "approvals").exists() else []
            obj = proposal(batch=1, items=[item(f"greenhouse:figma:{who}", "Software Engineer", "San Francisco, CA", 1)])
            path, fp, d = self.decide(obj, approver=who)
            out = self.release(path)
            self.assertEqual(out["outcome"], gate.REFUSED, who)
            self.assertIn("not listed as a person who may approve", out["reasons"][0])

    def test_my_test_4_if_the_live_check_cannot_confirm_nothing_is_released(self):
        """My test 4: "If the live check cannot confirm a posting's availability, nothing should be released." """
        obj = proposal()
        path, fp, d = self.decide(obj)

        def one_uncertain(p, keys, root):
            r = {k: {"outcome": "open", "why": "fake"} for k in keys}
            r["lever:spotify:abc"] = {"outcome": "uncertain", "why": "fake: timeout"}
            return {"checked_at": "x", "results": r}
        out = self.release(path, check=one_uncertain)
        self.assertEqual(out["outcome"], gate.BLOCKED)
        self.assertFalse((self.root / "out").exists(), "nothing at all may be written")
        self.assertFalse(gate.used(d["decision_id"], self.root), "a blocked release does not use up the decision")

    def test_my_test_5_changing_the_proposal_expiry_does_not_extend_an_approval(self):
        """My test 5: "Changing the proposal's expiry must not extend an existing approval." """
        obj = proposal(expires="2026-12-13T02:00:00Z")
        path, fp, d = self.decide(obj)
        self.assertEqual(d["expires_at"], "2026-12-13T02:00:00Z", "the yes never outlives the proposal")
        later = json.loads(json.dumps(obj))
        later["expires_at"] = "2026-12-20T00:00:00Z"
        path2, fp2 = self.save(later)
        out = self.release(path2, now=T0 + timedelta(hours=10))
        self.assertEqual(out["outcome"], gate.STALE)
        self.assertIn("expires_at", out["changed_paths"])
        self.assertEqual(self.release(path, now=T0 + timedelta(hours=10))["outcome"], gate.EXPIRED)


class Predicate(Base):
    def test_expiry_is_exact_to_the_second(self):
        obj = proposal()
        path, fp, d = self.decide(obj)
        end = paths.parse_iso(d["expires_at"])
        data = path.read_bytes()
        self.assertEqual(gate.check(data, d, end - timedelta(seconds=1), APPROVERS)[0], gate.APPROVED)
        self.assertEqual(gate.check(data, d, end, APPROVERS)[0], gate.EXPIRED)
        self.assertEqual(gate.check(data, d, end + timedelta(seconds=1), APPROVERS)[0], gate.EXPIRED)

    def test_batch_two_cannot_ride_on_batch_ones_yes(self):
        b1, b2 = proposal(batch=1), proposal(batch=2, items=[item("greenhouse:figma:9", "Software Engineer II", "New York, NY", 1)])
        self.decide(b1)
        path2, _ = self.save(b2)
        self.assertEqual(self.release(path2)["outcome"], gate.NO_DECISION)

    def test_scope_revocation_canonical_form_and_pause(self):
        obj = proposal()
        path, fp, d = self.decide(obj, scope={**obj["scope"], "run": "R2"})
        self.assertEqual(self.release(path)["outcome"], gate.REFUSED)
        obj2 = proposal(items=[item("greenhouse:figma:2", "Software Engineer", "Boston, MA", 1)])
        path2, fp2, d2 = self.decide(obj2)
        paths.append_jsonl(self.root / "approvals" / "revocations.jsonl", {"decision_id": d2["decision_id"]}, self.root)
        self.assertEqual(self.release(path2)["outcome"], gate.REFUSED)
        pretty = json.dumps(obj2, indent=1).encode()
        self.assertEqual(gate.check(pretty, {**d2, "fingerprint": canon.sha256_bytes(pretty)}, T0, APPROVERS)[0], gate.REFUSED)
        (self.root / "config" / "PAUSE").write_text("paused")
        self.assertEqual(self.release(path2)["outcome"], gate.PAUSED)

    def test_wrong_version_truthy_approved(self):
        """Chapter 13: a truthy check lets the string "no" approve. Only the exact string "approve" counts."""
        obj = proposal()
        for bad in ("no", "yes", True, 1, "Approve", "approve "):
            path, fp, d = self.decide(obj, {i["key"]: bad for i in obj["items"]}, at=T0 + timedelta(seconds=len(str(bad))))
            self.assertEqual(gate.check(path.read_bytes(), d, T0 + timedelta(hours=1), APPROVERS)[0], gate.REFUSED, bad)
            wrong = [k for k, c in d["items"].items() if c]          # the wrong version
            self.assertTrue(wrong, "the truthy version would have approved these")

    def test_wrong_version_hashing_only_the_six_fields(self):
        """Chapter 13: hashing only action, target, reason, effects, evidence, rollback lets a changed posting through."""
        obj = proposal()
        changed = json.loads(json.dumps(obj))
        changed["items"][0]["location"] = "Toronto"
        six = lambda o: canon.fingerprint({k: o[k] for k in ("action", "target", "reason", "effects", "evidence", "rollback")})
        self.assertEqual(six(obj), six(changed), "the wrong version cannot see the change")
        self.assertNotEqual(canon.fingerprint(obj), canon.fingerprint(changed), "the real fingerprint does")

    def test_wrong_version_check_then_use_race(self):
        """Chapter 13: checking 'not used' and marking it used in two steps lets two releases through.
        Here two threads release the same decision at once: exactly one may write."""
        obj = proposal()
        path, fp, d = self.decide(obj)
        barrier = threading.Barrier(2)

        def slow_check(p, keys, root):
            barrier.wait(timeout=5)   # both have passed the predicate before either marks the decision used
            return all_open(p, keys, root)
        outs = []
        threads = [threading.Thread(target=lambda: outs.append(self.release(path, check=slow_check))) for _ in range(2)]
        [t.start() for t in threads]
        [t.join() for t in threads]
        self.assertEqual(sorted(o["outcome"] for o in outs), [gate.REFUSED, "RELEASED"])

    def test_used_survives_a_restart(self):
        obj = proposal()
        path, fp, d = self.decide(obj)
        self.assertEqual(self.release(path)["outcome"], "RELEASED")
        code = (f"import sys; sys.path.insert(0, {str(paths.ROOT)!r}); from agent5 import gate; "
                f"print(gate.used({d['decision_id']!r}, {str(self.root)!r}))")
        out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, cwd=str(paths.ROOT))
        self.assertEqual(out.stdout.strip(), "True")
        self.assertEqual(self.release(path)["outcome"], gate.REFUSED)

    def test_release_writes_from_the_approved_json_and_reads_it_back(self):
        obj = proposal()
        path, fp, d = self.decide(obj)
        out = self.release(path)
        text = (self.root / obj["target"]["file"]).read_text()
        self.assertIn(fp, text)
        self.assertEqual(out["out_sha256"], canon.sha256_bytes(text.encode()))
        log = paths.read_jsonl(self.root / "approvals" / "releases.jsonl")
        self.assertEqual(log[-1]["outcome"], "RELEASED")

    def test_every_value_is_on_the_review_screen(self):
        """Chapter 13: bind to what is displayed. Every value in the fingerprinted JSON appears on the screen."""
        obj = proposal()
        obj["excluded"] = [dict(item("greenhouse:pinterest:7", "ML Engineer", "Remote, US", 1),
                                triage={"outcome": "escalate", "rule": "office", "evidence": "1-2 times/quarter"})]
        screen = prop.view(obj, canon.fingerprint(obj))
        for path, value in canon.leaves(obj).items():
            self.assertIn(str(value), screen, path)

    def test_the_proposal_file_reproduces_its_name(self):
        """MANUAL-01 in code: shasum -a 256 on the file gives the name."""
        path, fp = self.save(proposal())
        self.assertEqual(canon.sha256_bytes(path.read_bytes()), fp)
        self.assertEqual(path.stem, fp)


if __name__ == "__main__":
    unittest.main()
