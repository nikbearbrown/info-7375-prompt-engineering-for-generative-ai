"""The gate commands (plan Task 12): liveness, propose, review and gate-decide, written before they
existed.

Every result, open status and board response here is SIMULATED or CONSTRUCTED; every approval and
verdict is a fixture, not a decision by the student."""

import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from fineprint import gate
from fineprint.__main__ import main
from tests.fakes import FakeClock, FakeTransport, gh_job
from tests.fakes import Reply as BoardReply

APPROVER = "Suketh Reddy Produtoor"
CHECKED = "2026-12-15T12:30:00Z"
GH = "https://boards-api.greenhouse.io/v1/boards/simulated/jobs/{key}"


def entry(n, outcome="worth a look"):
    """One SIMULATED posting result, shaped like run_split's."""
    key = str(100 + n)
    return {"label_id": f"L{n:02d}", "board": "greenhouse/simulated", "key": key, "split": "held-out",
            "stratum": "keep", "status": "read", "read_in": "H1",
            "posting": {"board": "greenhouse/simulated", "key": key, "title": f"SIMULATED Engineer {n}",
                        "location": "Boston, MA", "captured_at": "2026-12-13T16:00:00Z", "text_sha256": "b" * 64},
            "approval": {"run_id": "H1", "lookups": 0}, "budget": {"calls": 4, "actions_per_call": 20, "lookups": 1},
            "calls": 1, "exit": "resolved", "decision": {"outcome": outcome, "reasons": [], "flags": []},
            "resolved": {}, "unresolved": [], "refusals": [], "turns": 1, "trace": [], "reason": "SIMULATED"}


class GateCommandsTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve() / "project"
        self.root.mkdir()
        self.clock = FakeClock()
        self.now = "2026-12-15T13:00:00Z"

    def write(self, rel, data):
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data, indent=2), encoding="utf-8")

    def results(self, entries, run="runs/H1"):
        self.write(f"{run}/results.json", {"schema": "fineprint-run/1", "run_id": "H1", "split": "held-out",
                                           "exit": "finished", "results": entries})

    def open_status(self, entries, run="runs/O1"):
        self.write(f"{run}/open-status.json", {
            "schema": "fineprint-open-status/1", "run_id": "O1", "exit": "finished",
            "postings": [{"label_id": e["label_id"], "board": e["board"], "key": e["key"], "state": "open",
                          "checked_at": CHECKED, "source": "own-address", "http": 200, "reason": "SIMULATED",
                          "evidence": {"path": f"runs/O1/raw/greenhouse-simulated-{e['key']}.body.gz",
                                       "sha256": "c" * 64}} for e in entries]})

    def run_main(self, *argv, get=None):
        printed = io.StringIO()
        with contextlib.redirect_stdout(printed), contextlib.redirect_stderr(printed):
            code = main(list(argv), root=self.root, get=get, clock=self.clock, sleep=self.clock.advance,
                        wall=lambda: self.now)
        return code, printed.getvalue()

    def test_liveness_checks_only_the_results_that_need_a_verdict(self):
        entries = [entry(1), entry(2, "ruled out"), entry(3, "needs a person")]
        self.results(entries)
        get = FakeTransport(self.clock, {GH.format(key=key): BoardReply(body=json.dumps(gh_job(int(key))).encode())
                                         for key in ("101", "103")})
        code, printed = self.run_main("liveness", "--run-id", "O1", "--approve", "O1:5", "--results", "runs/H1",
                                      get=get)
        self.assertEqual(code, 0, printed)
        self.assertEqual(get.urls(), [GH.format(key="101"), GH.format(key="103")])
        saved = json.loads((self.root / "runs" / "O1" / "open-status.json").read_text(encoding="utf-8"))
        self.assertEqual([(e["label_id"], e["state"]) for e in saved["postings"]], [("L01", "open"), ("L03", "open")])
        self.assertIn("runs/O1/open-status.json", printed)

    def test_propose_makes_batches_of_eight(self):
        entries = [entry(n, "ruled out" if n % 5 == 0 else "worth a look") for n in range(19, 0, -1)]
        self.results(entries)
        self.open_status(entries)
        code, printed = self.run_main("propose", "--results", "runs/H1", "--open-status", "runs/O1",
                                      "--issued-at", "2026-12-15T12:45:00Z")
        self.assertEqual(code, 0, printed)
        sizes, order = [], []
        for n in (1, 2, 3):
            proposal = json.loads((self.root / "proposals" / f"O1-p{n}.json").read_text(encoding="utf-8"))
            sizes.append(len(proposal["postings"]))
            order += [p["result"]["label_id"] for p in proposal["postings"]]
            page, fingerprint = gate.review_page(proposal)
            self.assertEqual((self.root / "proposals" / f"O1-p{n}.md").read_text(encoding="utf-8"), page)
            self.assertIn(f"proposals/O1-p{n}.md", printed)
            self.assertIn(fingerprint, printed)
            self.assertEqual(proposal["issued_at"], "2026-12-15T12:45:00Z")
            self.assertTrue(all(p["result"]["open_status"]["checked_at"] == CHECKED for p in proposal["postings"]))
        self.assertEqual(sizes, [8, 8, 3])
        self.assertEqual(order, [f"L{n:02d}" for n in range(1, 20)])
        self.assertFalse((self.root / "proposals" / "O1-p4.json").exists())
        code, printed = self.run_main("propose", "--results", "runs/H1", "--open-status", "runs/O1")
        self.assertEqual(code, 1, printed)                                         # never replaced
        self.assertIn("already exists", printed)

    def test_review_prints_the_page_and_its_hash(self):
        proposal = gate.new_proposal("P1", [entry(1)], issued_at="2026-12-15T12:45:00Z")
        self.write("proposals/P1.json", proposal)
        page, fingerprint = gate.review_page(proposal)
        code, printed = self.run_main("review", "--proposal", "proposals/P1.json")
        self.assertEqual(code, 0, printed)
        self.assertIn(page, printed)
        self.assertIn(f"SHA-256 of this page: {fingerprint}", printed)

    def test_gate_decide_uses_the_wall_clock_and_prints_the_outcome(self):
        found = {**entry(1), "open_status": {"state": "open", "checked_at": CHECKED, "source": "own-address",
                                             "evidence": {"path": "runs/O1/raw/x.body.gz", "sha256": "c" * 64}}}
        proposal = gate.new_proposal("P1", [found, entry(2, "ruled out")], issued_at="2026-12-15T12:45:00Z")
        self.write("proposals/P1.json", proposal)
        _page, fingerprint = gate.review_page(proposal)
        self.now = "2026-12-16T12:45:01Z"                                     # 24 h + 1 s after issue
        code, printed = self.run_main("gate-decide", "--proposal", "proposals/P1.json", "--fingerprint", fingerprint,
                                      "--verdict", "greenhouse/simulated 101=approve", "--approver", APPROVER)
        self.assertEqual(code, 1, printed)
        self.assertIn("proposal expired", printed)
        self.now = "2026-12-15T13:00:00Z"
        code, printed = self.run_main("gate-decide", "--proposal", "proposals/P1.json", "--fingerprint", fingerprint,
                                      "--verdict", "greenhouse/simulated 101=approve", "--approver", APPROVER)
        self.assertEqual(code, 0, printed)
        self.assertIn("accepted", printed)
        self.assertIn("shortlisted: greenhouse/simulated 101", printed)
        self.assertIn("ruled out (no verdict needed): greenhouse/simulated 102", printed)
        shortlist = json.loads((self.root / "shortlist" / "shortlist.json").read_text(encoding="utf-8"))
        self.assertEqual([(e["key"], e["decided_at"]) for e in shortlist["entries"]], [("101", self.now)])
        log = [json.loads(line) for line in
               (self.root / "proposals" / "decisions.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assertEqual([(e["now"], e["accepted"]) for e in log],
                         [("2026-12-16T12:45:01Z", False), ("2026-12-15T13:00:00Z", True)])

    def test_gate_decide_usage(self):
        proposal = gate.new_proposal("P1", [entry(1)], issued_at="2026-12-15T12:45:00Z")
        self.write("proposals/P1.json", proposal)
        for argv in (("--verdict", "greenhouse/simulated 101"),
                     ("--verdict", "greenhouse/simulated 101=approve", "--verdict", "greenhouse/simulated 101=refuse")):
            with self.subTest(argv=argv):
                code, printed = self.run_main("gate-decide", "--proposal", "proposals/P1.json", "--fingerprint",
                                              "0" * 64, *argv, "--approver", APPROVER)
                self.assertEqual(code, 2, printed)
        self.assertFalse((self.root / "proposals" / "decisions.jsonl").exists())


if __name__ == "__main__":
    unittest.main()
