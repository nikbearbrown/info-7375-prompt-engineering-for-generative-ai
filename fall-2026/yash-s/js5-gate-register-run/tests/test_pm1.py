"""PM1's demonstration (pm1_demo.py) and its independent check (independent_check.py), on a SYNTHETIC project in a
temporary folder: a SYNTHETIC proposal, saved listings and an approval recorded at a fixed SYNTHETIC time. The real
proposals/, approvals/ and shortlist/ are never written here, and no request is made (tests/helpers.py's guard)."""
import ast
import contextlib
import datetime
import io
import json
import types
import unittest
from unittest import mock

import helpers as H
import approve as A
import gate as G
import independent_check as IC
import pause as PAUSE
import pm1_demo as D

PID = "prop-r"
APPROVED = ("anthropic:101", "openai:o0")
TARGET = "anthropic:101"                     # the first batch-1 item approved, in review order (anthropic:100 is refused)


def project(decisions=None):
    tmp, root, prop = H.make_root(n_anthropic=8, n_openai=4)
    for board, ids, ats in (("anthropic", [100 + i for i in range(8)], "greenhouse"), ("openai", [f"o{i}" for i in range(4)], "ashby")):
        raw = H.listing(ids, ats)
        f = root / "runs" / "r" / board / "raw.json"
        f.parent.mkdir(parents=True)
        f.write_bytes(raw)
        prop["sources"][board]["raw_sha256"] = D.sha256(raw)
    (root / "proposals" / f"{PID}.json").write_bytes(D.serialize(prop))
    fp = A.FP.proposal_fingerprint(prop)
    decisions = decisions or {"anthropic:100": "refuse", "anthropic:101": "approve", "anthropic:102": "refuse", "openai:o0": "approve"}
    A.record_decisions(PID, H.APPROVER, fp[:12], decisions, root=root, now=H.at(1))
    return tmp, root, prop


class PM1(unittest.TestCase):
    def setUp(self):
        self.tmp, self.root, self.prop = project()
        self.genuine = D.genuine_records(self.root)
        self.d = D.demo_dir(self.root)

    def tearDown(self):
        self.tmp.cleanup()

    def test_the_mutated_copy_fails_p2_and_adds_nothing(self):
        r = D.trigger(self.root, PID)
        m = r["mutated"]
        for k in APPROVED:
            state, why = m["batch1_states"][k]
            self.assertEqual(state, "refused")
            self.assertIn("P2: fingerprint mismatch", why)
            self.assertNotIn("P4", why)                                   # not expiry: the time is inside the window
        self.assertEqual(m["requests"], [])                               # nothing got past P1-P6
        self.assertEqual(m["shortlist_version"], 0)
        self.assertFalse([f for f in m["files_written"] if f.startswith("shortlist/approved")])

    def test_the_control_adds_the_approved_items_at_the_same_fixed_time(self):
        r = D.trigger(self.root, PID)
        c, m = r["control"], r["mutated"]
        for k in APPROVED:
            self.assertEqual(c["batch1_states"][k][0], "added")
        self.assertEqual(sorted(c["requests"]), sorted(G.LISTING_URLS.values()))   # SYNTHETIC answers only
        self.assertEqual(c["evaluated_at"], m["evaluated_at"])
        self.assertEqual(c["evaluated_at"], G.iso(H.at(1) + datetime.timedelta(hours=1)))
        entries = json.loads((self.d / "control" / "shortlist" / "approved.v1.json").read_text())["entries"]
        self.assertEqual(sorted(e["key"] for e in entries), sorted(APPROVED))
        self.assertTrue(all(e["category"] == "review" for e in entries if e["key"] != "anthropic:100"))

    def test_exactly_one_value_changes_and_the_independent_check_confirms_it(self):
        r = D.trigger(self.root, PID)
        for when in ("independent_check_before", "independent_check_after"):
            self.assertEqual(r[when]["exit"], 0, r[when]["lines"])
        s = r["independent_check_before"]["summary"]
        self.assertEqual(s["differences"], [{"path": "items[1].quoted_untrusted.location", "control": "San Francisco, CA", "mutated": "London, UK"}])
        self.assertEqual(s["items_changed"], [TARGET])
        self.assertEqual(r["change"]["key"], TARGET)
        a = (self.d / "control" / "proposals" / f"{PID}.json").read_bytes()
        b = (self.d / "mutated" / "proposals" / f"{PID}.json").read_bytes()
        i = next(n for n in range(min(len(a), len(b))) if a[n] != b[n])
        j = next(n for n in range(1, min(len(a), len(b))) if a[-n] != b[-n]) - 1
        self.assertEqual((a[i:len(a) - j], b[i:len(b) - j]), (b"San Francisco, CA", b"London, UK"))   # every other byte equal

    def test_the_genuine_records_are_unchanged(self):
        r = D.trigger(self.root, PID)
        self.assertTrue(r["genuine_records_unchanged"])
        self.assertEqual(D.genuine_records(self.root), self.genuine)
        self.assertFalse((self.root / "shortlist" / "approved.json").exists())

    def test_the_independent_checker_imports_no_project_module(self):
        tree = ast.parse((H.ROOT / "independent_check.py").read_text(encoding="utf-8"))
        names = {a.name.split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
        names |= {n.module.split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
        self.assertLessEqual(names, {"argparse", "hashlib", "json", "re", "sys", "pathlib"})
        self.assertFalse(names & {p.stem for p in H.ROOT.glob("*.py")})

    def test_the_independent_checker_catches_a_second_change(self):
        D.trigger(self.root, PID)
        f = self.d / "mutated" / "proposals" / f"{PID}.json"
        prop = json.loads(f.read_text())
        prop["items"][1]["quoted_untrusted"]["title"] += " (edited)"
        f.write_bytes(D.serialize(prop))
        ok, lines, s = IC.check(self.root, self.d / "control", self.d / "mutated", PID)
        self.assertFalse(ok)
        self.assertEqual(len(s["differences"]), 2)

    def test_the_independent_checker_catches_an_edited_approval_record(self):
        D.trigger(self.root, PID)
        f = self.d / "mutated" / "approvals" / f"{PID}.1.json"
        f.write_text(f.read_text().replace('"refuse"', '"approve"', 1))
        ok, lines, s = IC.check(self.root, self.d / "control", self.d / "mutated", PID)
        self.assertFalse(ok)

    def test_the_demonstration_runs_once(self):
        D.trigger(self.root, PID)
        result = (self.d / "result.json").read_bytes()
        with self.assertRaises(D.DemoError):
            D.trigger(self.root, PID)
        self.assertEqual((self.d / "result.json").read_bytes(), result)

    def test_a_fixed_time_outside_the_window_stops_it_before_anything_is_written(self):
        with mock.patch.object(D, "OFFSET", datetime.timedelta(hours=25)):
            with self.assertRaises(D.DemoError):
                D.trigger(self.root, PID)
        self.assertFalse(self.d.exists())

    def test_it_refuses_while_paused(self):
        PAUSE.pause(H.APPROVER, "SYNTHETIC test", self.root, now=G.iso(H.at(1.5)))
        with self.assertRaises(PAUSE.Paused):
            D.trigger(self.root, PID)
        self.assertFalse(self.d.exists())

    def test_recovery_needs_my_fresh_decision_and_the_gate_acts_on_it_alone(self):
        D.trigger(self.root, PID)
        with self.assertRaises(D.DemoError):
            D.recover(self.root, PID, now=H.at(3))                         # no fresh decision yet: nothing is re-approved
        m = self.d / "mutated"
        fp2 = A.FP.proposal_fingerprint(json.loads((m / "proposals" / f"{PID}.json").read_text()))
        A.record_decisions(PID, H.APPROVER, fp2[:12], {TARGET: "refuse", "openai:o0": "approve"}, root=m, now=H.at(3))
        rec = D.recover(self.root, PID, now=H.at(3.5))
        st = rec["mutated"]["batch1_states"]
        self.assertEqual(st[TARGET], ["refused", "my decision in approval 2: refuse"])
        self.assertEqual(st["openai:o0"][0], "added")
        log = [json.loads(x) for x in (m / "shortlist" / "log.jsonl").read_text().splitlines()]
        self.assertTrue(any(e["event"] == "refused" and "P2" in e.get("reason", "") for e in log))   # the old refusal stands
        self.assertTrue(rec["genuine_records_unchanged"])
        self.assertEqual(D.genuine_records(self.root), self.genuine)


class NoApprovedItem(unittest.TestCase):
    def test_pm1_cannot_run_as_written_and_nothing_is_written(self):
        tmp, root, _ = project({"anthropic:100": "refuse", "anthropic:101": "refuse"})
        try:
            with self.assertRaises(D.DemoError):
                D.trigger(root, PID)
            self.assertFalse(D.demo_dir(root).exists())
        finally:
            tmp.cleanup()


class RootOptions(unittest.TestCase):
    def setUp(self):
        self.tmp, self.root, self.prop = project()

    def tearDown(self):
        self.tmp.cleanup()

    def test_approve_root_writes_only_into_that_folder(self):
        here = sorted(p.name for p in (H.ROOT / "approvals").glob("*")) if (H.ROOT / "approvals").exists() else []
        fp = A.FP.proposal_fingerprint(self.prop)
        with mock.patch.object(A, "now_dt", return_value=H.at(1.2)), contextlib.redirect_stdout(io.StringIO()):
            code = A.main(["--root", str(self.root), "--proposal", PID, "--approver", H.APPROVER, "--confirm", fp[:12],
                           "--decide", "anthropic:103=refuse"])
        self.assertEqual(code, 0)
        self.assertTrue((self.root / "approvals" / f"{PID}.2.json").is_file())
        self.assertEqual(sorted(p.name for p in (H.ROOT / "approvals").glob("*")) if (H.ROOT / "approvals").exists() else [], here)

    def test_gate_apply_refuses_another_root_before_any_request(self):
        calls = []
        fake = types.SimpleNamespace(live_get=lambda policy: (lambda url, timeout: calls.append(url) or {"status": None}))
        with mock.patch("reuse.js4", return_value={"watcher": fake, "policy": None}), contextlib.redirect_stderr(io.StringIO()) as err:
            code = G.main(["apply", "--root", str(self.root), "--proposal", PID, "--live"])
        self.assertEqual(code, 2)
        self.assertEqual(calls, [])
        self.assertIn("REFUSED", err.getvalue())

    def test_gate_status_reads_a_copy(self):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            code = G.main(["status", "--root", str(self.root), "--proposal", PID])
        self.assertEqual(code, 0)
        self.assertRegex(out.getvalue(), r"anthropic:101\s+batch 1\s+(approved|refused)")


if __name__ == "__main__":
    unittest.main()
