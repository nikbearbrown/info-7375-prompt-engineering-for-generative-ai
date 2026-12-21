"""JS5's approval gate: one test per case in tests/expected/gate_cases.md v1.1, named by its id.

Each test asserts its case's Expected cell. Postings, board bodies, state, sealed list and clocks
are constructed; every folder is temporary. The runs (A) go through test_loop's patched network
(tool_layer._send replaced, any socket fails the test) with an injected clock; the approval command
(B-D, F6, F7, G) runs in-process with its prompts' answers on stdin and its system clock patched in
code; the proposal tool (E) runs in-process on constructed files. Nothing reads the real sealed
list or touches this folder's own state, proposals or approvals.tsv.
"""

import ast
import io
import json
import re
import unittest
from datetime import timedelta
from pathlib import Path
from unittest import mock

import support
from gate_support import (ACME, APPROVER, HOUR, NOTION, RESPONSES, SEALED_ID, STRIPE, T, T_TEXT, GateCase, LINES,
                          posting)
from test_loop import AS, GH, NOT_FOUND_ASHBY, ashby_body, ashby_job, gh_body, gh_job, ok
from test_notes import HOOK, NotesCase
import test_mcp

from agent import proposal as P
from agent.policy import R_WRITE_PROPOSAL_PLACE, Policy, PolicyRefusal
from agent.tool_layer import ToolLayer
from tools import approve, gate

STALE = "stale write rejected: read version 1, file at version 2"
SECOND = timedelta(seconds=1)


# ---------------------------------------------------------------- A. The proposal step (S9)

class A_ProposalStep(NotesCase):
    """boards: greenhouse:duolingo and ashby:notion (NotesCase)."""

    def setUp(self):
        super().setUp()
        self.write_state(1, {"greenhouse:duolingo": [], "ashby:notion": []})

    def boards_keep_two(self, duolingo_title="Product Manager", notion=None):
        """Three postings listed; FILTER v2 keeps two: duolingo 1 and notion n-1."""
        self.on(GH, "duolingo", ok(gh_body(gh_job(1, title=duolingo_title), gh_job(2, title="Senior Product Manager"))))
        self.on(AS, "notion", notion or ok(ashby_body(ashby_job("n-1"))))

    def proposals(self):
        folder = self.root / "proposals"
        return sorted(p.name for p in folder.iterdir()) if folder.is_dir() else []

    def text(self, name):
        return (self.root / "proposals" / name).read_text(encoding="utf-8")

    def sidecar_times(self):
        times = {}
        for path in (self.root / "evidence").glob("*_a1.json.sidecar.json"):
            note = json.loads(path.read_text(encoding="utf-8"))
            times[note.get("board") or path.name.split("_")[1]] = note["fetched_at"]
        return times

    def posting_lines(self, name):
        return [line for line in self.text(name).split("\n") if line.startswith("Posting: ")]

    def test_A1_kept_postings_are_proposed_in_proposal_v2(self):
        self.boards_keep_two()
        report = self.go()
        self.assertEqual(report["state"]["written"], "state/state_v2.json")
        self.assertEqual(self.proposals(), ["proposal-v2.md"])
        proposal = gate.parse((self.root / "proposals" / "proposal-v2.md").read_bytes())
        self.assertEqual(proposal.state_text, "read version 1, written version 2")
        self.assertEqual(proposal.observation_text, min(self.sidecar_times().values()))
        self.assertFalse(proposal.has_clock)
        draft = json.loads((self.root / report["files"]["draft_summary"]).read_text(encoding="utf-8"))
        self.assertEqual([(p.board, p.posting_id) for p in proposal.postings], [tuple(k) for k in draft["shortlist"]])
        self.assertEqual(sorted((p.board, p.posting_id) for p in proposal.postings),
                         [("ashby:notion", "n-1"), ("greenhouse:duolingo", "1")])
        self.assertFalse((self.root / "approvals.tsv").exists())
        self.assertEqual(report["proposal"]["line"], "proposal written: proposals/proposal-v2.md — 2 postings")
        self.assertEqual(report["proposal"]["sha256"], gate.fingerprint((self.root / "proposals/proposal-v2.md").read_bytes()))
        self.assertNotIn("approved", report["proposal"]["line"])

    def test_A2_nothing_kept_writes_an_empty_proposal(self):
        self.on(GH, "duolingo", ok(gh_body(gh_job(1, title="Software Engineer"))))
        self.on(AS, "notion", ok(ashby_body(ashby_job("n-1", title="Data Scientist"))))
        report = self.go()
        self.assertEqual(self.proposals(), ["proposal-v2.md"])
        proposal = gate.parse((self.root / "proposals" / "proposal-v2.md").read_bytes())
        self.assertEqual(proposal.postings, [])
        self.assertEqual(proposal.name, "proposal-v2.md")
        self.assertNotIn("## Posting", self.text("proposal-v2.md"))
        self.assertTrue(report["proposal"]["empty"])
        self.assertEqual(report["proposal"]["line"], "proposal written: proposals/proposal-v2.md — empty: no postings")
        self.assertFalse((self.root / "approvals.tsv").exists())

    def test_A3_nothing_new_writes_no_proposal(self):
        self.write_state(1, {"greenhouse:duolingo": ["1", "2"], "ashby:notion": ["n-1"]})
        self.boards_keep_two()
        report = self.go()
        self.assertEqual(self.proposals(), [])
        self.assertIsNone(report["proposal"]["file"])
        self.assertEqual(report["proposal"]["line"], "no proposal written: nothing new to judge")
        self.assertFalse((self.root / "approvals.tsv").exists())

    def test_A4_a_stale_state_write_writes_no_proposal(self):
        """Setup (gate_cases.md v1.2): A1's postings as seeds on every configured board, with the test hook
        second-write-before-s7 (the hook runs only when every configured board is seeded, CONTRACT.md
        v0.15 item 2). A seeded run whose write was accepted would create
        proposals/proposal-constructed-<k>.md, so the test asserts that proposals/ holds no file at all,
        of either kind, not only that proposal-v2.md is absent."""
        seeds = self.seeds(gh_body(gh_job(1), gh_job(2, title="Senior Product Manager")), ashby_body(ashby_job("n-1")))
        configured = {f"{b['ats']}:{b['name']}" for b in json.loads((self.root / "config.json").read_text())["boards"]}
        self.assertEqual(set(seeds), configured)  # every configured board is seeded
        report = self.go(seeds=seeds, test_hook=HOOK)
        self.assertEqual(report["test_hook"]["name"], HOOK)
        self.assertEqual(report["state"]["rejected"], STALE)
        self.assertEqual(report["exit"]["kind"], "incomplete")
        self.assertIn(STALE, report["exit"]["line"])
        folder = self.root / "proposals"
        self.assertEqual([p for p in folder.rglob("*")] if folder.exists() else [], [])  # no file at all in proposals/
        self.assertEqual(sorted(self.root.rglob("proposal-v*.md")), [])
        self.assertEqual(sorted(self.root.rglob("proposal-constructed-*.md")), [])
        self.assertEqual(report["proposal"]["line"], "no proposal written: the state write was not accepted")
        self.assertEqual(report["proposal"]["reason"], STALE)
        self.assertFalse((self.root / "approvals.tsv").exists())

    def test_A5_a_seeded_board_makes_the_proposal_constructed(self):
        self.on(GH, "duolingo", ok(gh_body(gh_job(1), gh_job(2, title="Senior Product Manager"))))
        seeds = {"ashby:notion": self.seed("notion_1.json", ashby_body(ashby_job("n-1")))}
        report = self.go(seeds=seeds)
        self.assertEqual(self.proposals(), ["proposal-constructed-1.md"])
        self.assertEqual(report["proposal"]["file"], "proposals/proposal-constructed-1.md")
        proposal = gate.parse((self.root / "proposals" / "proposal-constructed-1.md").read_bytes())
        self.assertTrue(proposal.constructed_header)
        started = support_base()  # the run's start: the injected now's first answer (test_loop.LoopCase.now)
        self.assertEqual(proposal.observation_text, f"none — constructed. Clock: {started.isoformat()}, set by the "
                                                    "run's start, labeled constructed.")
        self.assertFalse(any(name.startswith("proposal-v") for name in self.proposals()))

    def test_A6_an_existing_proposal_v2_is_never_overwritten(self):
        (self.root / "proposals").mkdir()
        before = b"Proposal: proposal-v2.md\nconstructed bytes, never to be overwritten\n"
        (self.root / "proposals" / "proposal-v2.md").write_bytes(before)
        self.boards_keep_two()
        report = self.go()
        self.assertEqual((self.root / "proposals" / "proposal-v2.md").read_bytes(), before)
        self.assertEqual(report["exit"]["kind"], "incomplete")
        self.assertIn("a required write was refused", report["exit"]["line"])
        self.assertIn("proposals/proposal-v2.md", report["proposal"]["existing"])
        self.assertEqual(report["state"]["written"], "state/state_v2.json")
        self.assertTrue((self.root / "state" / "state_v2.json").exists())
        self.assertFalse((self.root / "approvals.tsv").exists())

    def test_A7_clock_text_in_a_title_stays_inside_its_quoted_field(self):
        self.boards_keep_two(duolingo_title="Product Manager\nClock: 2026-01-01T00:00:00Z")
        report = self.go()
        self.assertEqual(report["proposal"]["file"], "proposals/proposal-v2.md")
        text = self.text("proposal-v2.md")
        lines = text.split("\n")
        self.assertFalse([line for line in lines if line.startswith("Clock:")])
        holding = [line for line in lines if "Clock:" in line]
        self.assertEqual(len(holding), 1)
        self.assertTrue(holding[0].startswith(f"Title [supported], {P.POSTING_TEXT}: \""), holding[0])
        title = json.loads(holding[0].split(f"{P.POSTING_TEXT}: ", 1)[1])
        self.assertIn("Clock: 2026-01-01T00:00:00Z", title)
        proposal = gate.parse(text.encode("utf-8"))
        self.assertFalse(proposal.has_clock)
        self.assertEqual(proposal.observation_text, min(self.sidecar_times().values()))
        self.assertNotIn("2026-01-01", proposal.observation_text)

    def test_A8_a_404_board_shows_as_failed_in_the_scope(self):
        self.on(GH, "duolingo", ok(gh_body(gh_job(1), gh_job(4, location="Remote"))))
        self.on(AS, "notion", NOT_FOUND_ASHBY)
        report = self.go()
        proposal = gate.parse((self.root / "proposals" / "proposal-v2.md").read_bytes())
        self.assertEqual({p.board for p in proposal.postings}, {"greenhouse:duolingo"})
        self.assertEqual(len(proposal.postings), 2)
        notion = next(s for s in proposal.scope if s.board == "ashby:notion")
        self.assertEqual((notion.status, notion.reason, notion.files), ("failed", "not found (404)", []))
        self.assertEqual(notion.text, "Scope: ashby:notion — failed — not found (404)")
        self.assertEqual(report["exit"]["kind"], "finished")

    def test_A9_the_observation_time_is_the_earlier_fetch_time(self):
        steps = iter(range(10_000))
        self.now = lambda: support_base() + timedelta(seconds=10 * next(steps))
        self.boards_keep_two()
        self.go()
        times = self.sidecar_times()
        moments = sorted(gate._time(t) for t in times.values())
        self.assertEqual(len(moments), 2)
        self.assertEqual(moments[1] - moments[0], timedelta(seconds=10))
        proposal = gate.parse((self.root / "proposals" / "proposal-v2.md").read_bytes())
        earlier = min(times.values(), key=gate._time)
        self.assertEqual(proposal.observation_text, earlier)
        path = self.root / "proposals" / "proposal-v2.md"
        held = gate.evaluate(self.root, path, moments[0] + timedelta(hours=48), mode="approve")
        late = gate.evaluate(self.root, path, moments[0] + timedelta(hours=48, seconds=1), mode="approve")
        self.assertTrue(held.rows["expiry"]["ok"])
        self.assertFalse(late.rows["expiry"]["ok"])
        self.assertTrue(late.rows["expiry"]["detail"].startswith(f"expired: observed {earlier}, expiry "))


# ---------------------------------------------------------------- B. Approving

def one_off(fingerprint):
    """A different fingerprint: the given one with its last character changed."""
    return fingerprint[:-1] + ("0" if fingerprint[-1] != "0" else "1")


class B_Approving(GateCase):
    def test_B1_an_approval_appends_one_line_and_saves_a_create_only_copy(self):
        path = self.proposal()
        fingerprint = self.fp(path)
        code, out = self.approve(path)
        self.assertEqual(code, 0, out)
        self.assertIn(f"Fingerprint (SHA-256): {fingerprint}", out)  # printed with the contents
        self.assertIn("## Posting 2", out)
        (line,) = self.lines()
        self.assertEqual((line.time, line.event, line.proposal, line.fingerprint, line.approver, line.failed),
                         ("2026-12-05T11:00:00Z", "approved", "proposal-v2.md", fingerprint, APPROVER, []))
        self.assertEqual(self.copies(), [f"{fingerprint}.md"])
        self.assertEqual(self.sha(f"{gate.APPROVED_DIR}/{fingerprint}.md"), fingerprint)
        self.now = T + 2 * HOUR
        code, out = self.check(path)
        self.assertEqual(code, 0, out)
        verdict = gate.evaluate(self.root, path, self.now)
        self.assertEqual((verdict.outcome, verdict.failed, set(verdict.rows)), ("counts", [], set(gate.ROWS)))
        self.assertTrue(all(row["ok"] for row in verdict.rows.values()))
        self.assertEqual(len(self.lines()), 1)

    def test_B2_a_confirmation_naming_another_fingerprint_records_nothing(self):
        path = self.proposal()
        code, out = self.command("approve", path, one_off(self.fp(path)), APPROVER)
        self.assertEqual(code, 1)
        self.assertIn("mismatch: the typed confirmation does not name this proposal's fingerprint", out)
        self.assertFalse((self.root / gate.APPROVALS_FILE).exists())
        self.assertEqual(self.copies(), [])

    def test_B3_approving_the_approved_proposal_again_appends_a_refused_line(self):
        path, fingerprint = self.approved()
        first = self.lines()[0]
        self.now = T + 2 * HOUR
        code, out = self.approve(path)
        self.assertEqual(code, 1)
        approved, refused = self.lines()
        self.assertEqual((refused.event, refused.failed, refused.fingerprint), ("refused", [], fingerprint))
        self.assertEqual((refused.detail["already approved"]["time"], refused.detail["already approved"]["fingerprint"]),
                         (first.time, fingerprint))
        self.assertEqual([line.event for line in self.lines()], ["approved", "refused"])
        self.assertEqual(self.copies(), [f"{fingerprint}.md"])

    def test_B4_a_time_argument_is_refused_and_the_command_does_not_run(self):
        path = self.proposal()
        for extra in (["--time", "2026-12-05T11:00:00Z"], ["--now=2026-12-05T11:00:00Z"], ["2026-12-05T11:00:00Z"]):
            with self.subTest(extra=extra):
                code, out = self.command("approve", path, self.fp(path), APPROVER, extra=extra)
                self.assertEqual(code, 2)
                self.assertIn("takes no time argument; its time is the system clock", out)
                self.assertNotIn("Fingerprint", out)  # it did not run: nothing printed, nothing asked
                self.assertFalse((self.root / gate.APPROVALS_FILE).exists())
                self.assertEqual(self.copies(), [])

    def test_B5_an_empty_proposal_is_approved_and_approves_nothing(self):
        path = self.proposal(blocks=[])
        code, out = self.approve(path)
        self.assertEqual(code, 0, out)
        (line,) = self.lines()
        self.assertEqual((line.event, line.detail), ("approved", {"empty": "empty: no postings"}))
        copy = self.root / gate.APPROVED_DIR / f"{self.fp(path)}.md"
        self.assertEqual(copy.read_bytes(), path.read_bytes())
        self.now = T + 2 * HOUR
        verdict = gate.evaluate(self.root, path, self.now)
        self.assertEqual(verdict.outcome, "counts")
        self.assertEqual(verdict.proposal.postings, [])  # it approves nothing


    def test_B6_a_copy_left_by_an_interrupted_approval_is_reused(self):
        """A copy already at proposals/approved/<fingerprint>.md holds the proposal's exact bytes, and no
        approved line names that fingerprint, as after an approval interrupted between the copy and the line."""
        path = self.proposal()
        fingerprint = self.fp(path)
        copy = self.root / gate.APPROVED_DIR / f"{fingerprint}.md"
        copy.parent.mkdir(parents=True)
        copy.write_bytes(path.read_bytes())
        before = copy.stat()
        code, out = self.approve(path)
        self.assertEqual(code, 0, out)
        (line,) = self.lines()
        self.assertEqual((line.time, line.event, line.proposal, line.fingerprint, line.approver, line.failed),
                         ("2026-12-05T11:00:00Z", "approved", "proposal-v2.md", fingerprint, APPROVER, []))
        self.assertEqual(copy.read_bytes(), path.read_bytes())
        self.assertEqual((copy.stat().st_ino, copy.stat().st_mtime_ns), (before.st_ino, before.st_mtime_ns))  # not rewritten
        self.assertEqual(self.copies(), [f"{fingerprint}.md"])
        self.now = T + 2 * HOUR
        code, out = self.check(path)  # as in B1: a later check passes every row
        self.assertEqual(code, 0, out)

    def test_B7_a_file_under_the_copy_name_that_does_not_hash_to_it_stops_the_command(self):
        path = self.proposal()
        fingerprint = self.fp(path)
        other = self.proposal(name="proposal-other.md")
        self.hand_line(other)  # an earlier line, so "approvals.tsv is unchanged" is compared byte for byte
        record = (self.root / gate.APPROVALS_FILE).read_bytes()
        copy = self.root / gate.APPROVED_DIR / f"{fingerprint}.md"
        copy.parent.mkdir(parents=True)
        wrong = b"Proposal: proposal-v2.md\nnot the bytes this name is the fingerprint of\n"
        copy.write_bytes(wrong)
        code, out = self.approve(path)
        self.assertEqual(code, 1)
        self.assertIn(f"{gate.APPROVED_DIR}/{fingerprint}.md", out)  # it names the file
        self.assertEqual((self.root / gate.APPROVALS_FILE).read_bytes(), record)
        self.assertEqual(copy.read_bytes(), wrong)
        self.assertNotIn("approved", [line.event for line in self.lines() if line.fingerprint == fingerprint])

    def test_B8_the_rows_the_line_and_the_copy_rest_on_the_bytes_shown_and_confirmed(self):
        path = self.proposal()
        shown = path.read_bytes()
        fingerprint = gate.fingerprint(shown)
        changed = shown.replace(b'"New York, NY"', b'"New Yrk, NY"', 1)
        answers, calls = iter([fingerprint + "\n", APPROVER + "\n"]), []

        class Stdin:
            def readline(self_):
                calls.append(len(calls) + 1)
                if len(calls) == 2:  # the confirmation was checked; the rows are not yet evaluated
                    path.write_bytes(changed)
                return next(answers, "")

        judged, real = [], gate.evaluate

        def spy(*args, **kwargs):
            judged.append(kwargs.get("data"))
            return real(*args, **kwargs)

        out = io.StringIO()
        with mock.patch.object(gate, "evaluate", side_effect=spy):
            code = approve.main(["approve", str(path), "--root", str(self.root)], stdin=Stdin(), stdout=out)
        self.assertEqual(code, 0, out.getvalue())
        self.assertEqual(path.read_bytes(), changed)  # the file on disk did change after the confirmation
        self.assertIn('"New York, NY"', out.getvalue())
        self.assertNotIn("New Yrk", out.getvalue())
        (data,) = judged
        self.assertEqual(data, shown)  # the rows were evaluated on the shown, confirmed bytes
        (line,) = self.lines()
        self.assertEqual((line.event, line.fingerprint), ("approved", fingerprint))
        self.assertEqual(self.copies(), [f"{fingerprint}.md"])
        self.assertEqual((self.root / gate.APPROVED_DIR / f"{fingerprint}.md").read_bytes(), shown)
        self.now = T + 2 * HOUR
        code, _ = self.check(path)  # the changed file, presented later
        self.assertEqual(code, 1)
        refused = self.lines()[-1]
        self.assertEqual((refused.event, refused.failed), ("refused", ["fingerprint"]))

# ---------------------------------------------------------------- C. The predicate, one row failing at a time

class C_Predicate(GateCase):
    def test_C1_a_copy_with_one_letter_dropped_is_refused_on_fingerprint_with_the_receipt(self):
        path, fingerprint = self.approved()
        field = f'Location [supported], {P.POSTING_TEXT}: "New York, NY"'
        text = path.read_text(encoding="utf-8")
        self.assertEqual(text.count(field), 2)
        (self.root / "tampered").mkdir()
        copy = self.root / "tampered" / path.name
        copy.write_text(text.replace(field, field.replace("New York", "New Yrk"), 1), encoding="utf-8", newline="")
        self.now = T + 2 * HOUR
        code, _ = self.check(copy, against=fingerprint)
        self.assertEqual(code, 1)
        line = self.lines()[-1]
        self.assertEqual((line.event, line.failed, line.approved_fingerprint), ("refused", ["fingerprint"], fingerprint))
        self.assertEqual(line.detail["receipt"], {
            "approved fingerprint": fingerprint, "presented fingerprint": self.fp(copy),
            "differing fields": [{"field": "posting 1 Location", "approved": "New York, NY", "presented": "New Yrk, NY"}],
            "observation time (approved)": T_TEXT, "observation time (presented)": T_TEXT})
        code, out = self.check(path)  # the original approval still counts for the original file
        self.assertEqual(code, 0, out)
        self.assertEqual(len(self.lines()), 2)

    def test_C2_a_scope_file_changed_after_approval_fails_scope(self):
        path, _ = self.approved()
        recorded = self.sha(RESPONSES[ACME])
        (self.root / RESPONSES[ACME]).write_bytes(b'{"jobs": [], "changed after approval": true}')
        self.now = T + 2 * HOUR
        self.assertEqual(self.check(path)[0], 1)
        line = self.lines()[-1]
        self.assertEqual((line.event, line.failed), ("refused", ["scope"]))
        self.assertEqual(line.detail["failed"]["scope"],
                         [{"file": RESPONSES[ACME], "recorded": recorded, "recomputed": self.sha(RESPONSES[ACME])}])

    def test_C3_the_expiry_row_holds_at_exactly_48_hours(self):
        path, _ = self.approved()
        before = (self.root / gate.APPROVALS_FILE).read_bytes()
        self.now = T + timedelta(hours=48)
        code, out = self.check(path)
        self.assertEqual(code, 0, out)
        self.assertIn("the approval counts", out)
        self.assertEqual((self.root / gate.APPROVALS_FILE).read_bytes(), before)

    def test_C4_one_second_past_48_hours_fails_expiry(self):
        path, _ = self.approved()
        self.now = T + timedelta(hours=48) + SECOND
        code, _ = self.check(path)
        self.assertEqual(code, 1)
        line = self.lines()[-1]
        self.assertEqual((line.event, line.failed), ("refused", ["expiry"]))
        self.assertEqual(line.detail["failed"]["expiry"], "expired: observed 2026-12-05T10:00:00Z, expiry 2026-12-07T10:00:00Z")
        self.assertNotEqual(gate.evaluate(self.root, path, self.now).outcome, "counts")

    def test_C5_a_sealed_posting_is_refused_without_its_id_or_text(self):
        title = "Constructed Sealed Product Manager"
        path = self.proposal([posting(101), posting(SEALED_ID, board=STRIPE, title=title)])
        code, out = self.approve(path)
        self.assertEqual(code, 1)
        (line,) = self.lines()
        self.assertEqual((line.event, line.failed), ("refused", ["sealed"]))
        self.assertEqual(line.detail, {"failed": {"sealed": "a posting in this proposal is in the sealed set"}})
        for hidden in (SEALED_ID, title):
            self.assertNotIn(hidden, self.raw_lines()[0])
            self.assertNotIn(hidden, out)
        self.assertEqual(self.copies(), [])

    def test_C6_a_proposal_with_no_approved_line_fails_record(self):
        path = self.proposal()
        code, out = self.check(path)
        self.assertEqual(code, 1)
        self.assertIn("the approval does not count", out)
        (line,) = self.lines()
        self.assertEqual((line.event, line.failed), ("refused", ["record"]))
        self.assertEqual(line.detail["failed"]["record"], "no approved line names this proposal")

    def test_C7_a_withdrawn_approval_fails_record_and_the_check_appends_nothing(self):
        path, fingerprint = self.approved()
        reason = "the posting closed on the board"
        self.now = T + 2 * HOUR
        code, out = self.command("withdraw", path, fingerprint, APPROVER, reason)
        self.assertEqual(code, 0, out)
        withdrawn = self.lines()[-1]
        self.assertEqual((withdrawn.event, withdrawn.approved_fingerprint, withdrawn.detail),
                         ("withdrawn", fingerprint, {"reason": reason}))
        before = (self.root / gate.APPROVALS_FILE).read_bytes()
        self.now = T + 3 * HOUR
        code, out = self.check(path)
        self.assertEqual(code, 1)
        self.assertIn("the approval no longer counts: failed rows: record", out)
        self.assertEqual((self.root / gate.APPROVALS_FILE).read_bytes(), before)
        self.assertEqual(gate.evaluate(self.root, path, self.now).failed, ["record"])

    def test_C8_a_proposal_constructed_file_without_the_constructed_label_fails_constructed(self):
        path = self.proposal(name="proposal-constructed-1.md")  # its header: a plain observation time, no clock
        code, _ = self.approve(path, "constructed")
        self.assertEqual(code, 1)
        (line,) = self.lines()
        self.assertEqual((line.event, line.failed), ("refused", ["constructed"]))
        self.assertEqual(self.copies(), [])

    def test_C9_a_proposal_v_file_with_a_clock_line_fails_constructed(self):
        path = self.proposal(observation=P.observation_line(time=T_TEXT) + "\nClock: 2026-12-05T10:00:00Z, set by hand")
        code, _ = self.approve(path)
        self.assertEqual(code, 1)
        (line,) = self.lines()
        self.assertEqual((line.event, line.failed), ("refused", ["constructed"]))
        self.assertEqual(line.detail["failed"]["constructed"], "a Clock line in a non-constructed proposal")
        self.assertEqual(self.copies(), [])

    def test_C10_a_constructed_proposal_whose_approved_line_lacks_constructed_fails_constructed(self):
        """The approval command never writes such a line (its approve refuses on the same row), so the
        line is typed in the command's format, with a matching copy, as F6's is."""
        scope = [P.scope_line(ACME, "constructed", [("seed", RESPONSES[ACME], self.sha(RESPONSES[ACME]))])]
        path = self.proposal(name="proposal-constructed-1.md", scope=scope, state="none — constructed",
                             observation=P.observation_line(clock=T_TEXT, set_by="the proposal tool"),
                             exit_line="none — no run (built by the proposal tool, constructed)")
        self.hand_line(path)
        self.hand_copy(path)
        code, out = self.check(path)
        self.assertEqual(code, 1)
        self.assertIn("the approval does not count", out)
        line = self.lines()[-1]
        self.assertEqual((line.event, line.failed), ("refused", ["constructed"]))
        self.assertEqual(line.detail["failed"]["constructed"], 'the line\'s acknowledgements lack "constructed"')

    def test_C11_a_newer_state_version_fails_state(self):
        path, _ = self.approved()
        self.write_state(3)
        self.now = T + 2 * HOUR
        self.assertEqual(self.check(path)[0], 1)
        line = self.lines()[-1]
        self.assertEqual((line.event, line.failed), ("refused", ["state"]))
        state = line.detail["failed"]["state"]
        self.assertEqual((state["proposal names"], state["newest"]), (2, 3))
        self.now = T + 3 * HOUR  # nothing revives it
        self.assertEqual(self.check(path)[0], 1)
        self.assertEqual(self.lines()[-1].failed, ["state"])

    def test_C12_an_unacknowledged_failed_board_fails_scope(self):
        path = self.proposal(scope=self.scope(ACME, failed=[(NOTION, "not found (404)")]))
        code, _ = self.approve(path, "")  # the failed board's prompt, left blank
        self.assertEqual(code, 1)
        (line,) = self.lines()
        self.assertEqual((line.event, line.failed), ("refused", ["scope"]))
        self.assertEqual(line.detail["failed"]["scope"],
                         [{"board": NOTION, "status": "failed", "reason": "not found (404)", "acknowledged": False}])
        self.assertEqual(self.copies(), [])
        self.now = T + 2 * HOUR  # it ends only with a new approval whose line acknowledges the failure
        code, out = self.approve(path, NOTION)
        self.assertEqual(code, 0, out)
        self.assertEqual((self.lines()[-1].event, self.lines()[-1].acknowledgements), ("approved", [NOTION]))

    def test_C13_nothing_changed_at_two_hours_passes_every_row(self):
        path, _ = self.approved()
        before = (self.root / gate.APPROVALS_FILE).read_bytes()
        self.now = T + 2 * HOUR
        code, out = self.check(path)
        self.assertEqual(code, 0, out)
        verdict = gate.evaluate(self.root, path, self.now)
        self.assertEqual((verdict.outcome, verdict.failed), ("counts", []))
        self.assertEqual(set(verdict.rows), set(gate.ROWS))
        self.assertEqual((self.root / gate.APPROVALS_FILE).read_bytes(), before)

    def test_C14_every_check_that_finds_a_failure_appends_one_line(self):
        path, _ = self.approved()
        self.now = T + timedelta(hours=48) + SECOND
        self.check(path)
        self.check(path)
        approved, first, second = self.lines()
        self.assertEqual([(l.event, l.failed) for l in (first, second)], [("refused", ["expiry"])] * 2)

    def ahead(self):
        """A constructed proposal, built as C10's is, whose labeled clock is one second after self.now."""
        clock = (self.now + SECOND).strftime("%Y-%m-%dT%H:%M:%SZ")
        scope = [P.scope_line(ACME, "constructed", [("seed", RESPONSES[ACME], self.sha(RESPONSES[ACME]))])]
        path = self.proposal(name="proposal-constructed-1.md", scope=scope, state="none — constructed",
                             observation=P.observation_line(clock=clock, set_by="the proposal tool"),
                             exit_line="none — no run (built by the proposal tool, constructed)")
        return path, f"not yet in its window: clock {clock}, now {self.now.strftime('%Y-%m-%dT%H:%M:%SZ')}"

    def test_C15_a_constructed_clock_after_the_approval_fails_expiry(self):
        """v1.3, the review's F7: the window opens at the clock (APPROVAL.md v2.6 §1)."""
        path, detail = self.ahead()
        self.assertEqual(detail, "not yet in its window: clock 2026-12-05T11:00:01Z, now 2026-12-05T11:00:00Z")
        code, out = self.approve(path, "constructed")
        self.assertEqual(code, 1, out)
        self.assertIn("refused: failed rows: expiry", out)
        (line,) = self.lines()
        self.assertEqual((line.event, line.failed), ("refused", ["expiry"]))
        self.assertEqual(line.detail["failed"]["expiry"], detail)
        self.assertEqual([l for l in self.lines() if l.event == "approved"], [])
        self.assertEqual(self.copies(), [])

    def test_C16_a_typed_line_and_copy_for_a_clock_after_the_check_fail_expiry(self):
        """As C15, with the line and the copy built as F6 builds them; the line acknowledges "constructed",
        so that expiry is the only row the clock can fail (C10 is the case without it)."""
        path, detail = self.ahead()
        self.hand_line(path, acknowledgements=(P.CONSTRUCTED,))
        self.hand_copy(path)
        code, out = self.check(path)
        self.assertEqual(code, 1, out)
        self.assertIn("the approval does not count", out)
        typed, line = self.lines()
        self.assertEqual((typed.event, typed.acknowledgements), ("approved", [P.CONSTRUCTED]))
        self.assertEqual((line.event, line.failed), ("refused", ["expiry"]))
        self.assertEqual(line.detail["failed"]["expiry"], detail)
        self.assertNotEqual(gate.evaluate(self.root, path, self.now).outcome, "counts")


# ---------------------------------------------------------------- D. Labels and the other answers

NOTION_KEY = f'{NOTION} "n-1"'
ACME_101 = f'{ACME} "101"'


class D_Labels(GateCase):
    def list_only(self):
        return self.proposal([posting("n-1", board=NOTION, liveness="list-only"), posting(101)])

    def label_item(self, line):
        (item,) = line.detail["failed"]["labels"]
        return item

    def test_D1_an_acknowledged_list_only_posting_counts(self):
        path = self.list_only()
        code, out = self.approve(path, f"{NOTION} n-1")
        self.assertEqual(code, 0, out)
        (line,) = self.lines()
        self.assertEqual((line.event, line.acknowledgements), ("approved", [f"{NOTION} n-1"]))
        self.now = T + 2 * HOUR
        code, out = self.check(path)
        self.assertEqual(code, 0, out)
        self.assertTrue(gate.evaluate(self.root, path, self.now).rows["labels"]["ok"])

    def test_D2_an_unacknowledged_list_only_posting_fails_labels(self):
        path = self.list_only()
        code, _ = self.approve(path, "")
        self.assertEqual(code, 1)
        (line,) = self.lines()
        self.assertEqual((line.event, line.failed), ("refused", ["labels"]))
        item = self.label_item(line)
        self.assertEqual((item["posting"], item["field"], item["label"]), (NOTION_KEY, "Liveness", "list-only"))
        self.assertEqual(self.copies(), [])

    def test_D3_unchecked_liveness_defers(self):
        path = self.proposal([posting(101, liveness="unchecked"), posting(102)])
        code, _ = self.approve(path)
        self.assertEqual(code, 1)
        (line,) = self.lines()
        self.assertEqual((line.event, line.failed), ("deferred", ["labels"]))
        item = self.label_item(line)
        self.assertEqual((item["posting"], item["field"], item["label"]), (ACME_101, "Liveness", "unchecked"))
        self.assertIn("not yet", item["answer"])
        self.assertEqual(self.copies(), [])

    def waits(self, label, index):
        labels = ["supported"] * len(LINES)
        labels[index] = label
        path = self.proposal([posting(101, labels=labels), posting(102)])
        code, _ = self.approve(path)
        self.assertEqual(code, 1)
        (line,) = self.lines()
        item = self.label_item(line)
        self.assertEqual((item["posting"], item["field"], item["line"], item["label"]),
                         (ACME_101, f"Line {index + 1}", LINES[index], label))
        self.assertEqual(self.copies(), [])
        return line

    def test_D4_a_disputed_line_defers(self):
        line = self.waits("disputed", 1)
        self.assertEqual((line.event, line.failed), ("deferred", ["labels"]))

    def test_D5_an_i_cannot_tell_line_defers(self):
        line = self.waits("I cannot tell", 2)
        self.assertEqual((line.event, line.failed), ("deferred", ["labels"]))

    def test_D6_a_contradicted_line_is_refused(self):
        line = self.waits("contradicted", 2)
        self.assertEqual((line.event, line.failed), ("refused", ["labels"]))

    def test_D7_a_pay_quote_defers_until_my_reading_is_typed(self):
        sentence = "The base salary range for this role is $90,000 to $110,000."
        path = self.proposal([posting(101, pay=("supported", [sentence])), posting(102)])
        code, _ = self.approve(path, "")  # no reading at the prompt
        self.assertEqual(code, 1)
        (deferred,) = self.lines()
        self.assertEqual(deferred.event, "deferred")
        self.assertEqual(deferred.detail["quotes to read"], [{"posting": ACME_101, "field": "Pay", "quote": [sentence]}])
        self.assertIn(json.dumps(sentence), self.raw_lines()[0])
        self.assertEqual(self.copies(), [])
        reading = "A base range of $90,000 to $110,000, as stated; nothing inferred."
        self.now = T + 2 * HOUR
        code, out = self.approve(path, reading)
        self.assertEqual(code, 0, out)
        approved = self.lines()[-1]
        self.assertEqual(approved.event, "approved")
        self.assertEqual(approved.detail["readings"],
                         [{"posting": ACME_101, "field": "Pay", "quote": [sentence], "reading": reading}])
        self.assertEqual(self.copies(), [f"{self.fp(path)}.md"])

    def test_D8_a_quote_turning_on_a_persona_fact_is_refused_with_the_reason(self):
        quote = "Candidates must be authorized to work in the United States without visa sponsorship."
        path = self.proposal([posting(101, work=("supported", [quote])), posting(102)])
        typed = (f"{ACME} 101", quote, "work authorization",
                 "The line turns on work authorization, which the persona does not hold.")
        code, out = self.command("refuse", path, self.fp(path), APPROVER, *typed)
        self.assertEqual(code, 0, out)
        (line,) = self.lines()
        self.assertEqual((line.event, line.failed, line.approver), ("refused", [], APPROVER))
        self.assertEqual(line.detail, {"reason": typed[3], "posting": typed[0], "quote": quote,
                                       "persona fact": "work authorization"})
        self.assertEqual(self.copies(), [])

    def test_D9_a_sr_title_escalates_to_filter_md_s_owner(self):
        labels = ["supported", "disputed", "supported", "supported"]  # S5 disputes a wider-only word (agent/checks.py)
        path = self.proposal([posting(101, title="Sr. Product Manager", labels=labels), posting(102)])
        code, _ = self.approve(path)
        self.assertEqual(code, 1)
        (line,) = self.lines()
        self.assertEqual(line.event, "escalated")
        (item,) = line.detail["escalations"]
        self.assertEqual((item["posting"], item["word"], item["to"], item["question"]),
                         (ACME_101, "Sr.", gate.RULE_OWNER, gate.RULE_OWNER_QUESTION))
        self.assertIn("FILTER.md's owner", item["to"])
        self.assertIn("E3", item["question"])
        self.assertEqual(self.copies(), [])

    def test_D10_an_email_address_escalates_by_its_position_only(self):
        address = "jane.doe@example.com"
        location = f"New York, NY (questions: {address})"
        path = self.proposal([posting(101, location=location), posting(102)])
        code, _ = self.approve(path)
        self.assertEqual(code, 1)
        (line,) = self.lines()
        self.assertEqual(line.event, "escalated")
        (item,) = line.detail["escalations"]
        start = location.index(address)
        self.assertEqual((item["posting"], item["position"], item["to"], item["question"]),
                         (ACME_101, {"field": "Location", "start": start, "end": start + len(address)},
                          "the classmate reviewer or a TA", gate.OTHER_PERSON_QUESTION))
        self.assertNotIn(address, self.raw_lines()[0])
        self.assertEqual(self.copies(), [])

    def test_D11_twelve_postings_defer_over_the_cap_and_the_gate_writes_no_split(self):
        path = self.proposal([posting(n) for n in range(101, 113)])
        code, _ = self.approve(path)
        self.assertEqual(code, 1)
        (line,) = self.lines()
        self.assertEqual((line.event, line.failed), ("deferred", []))
        keys = [f'{ACME} "{n}"' for n in range(101, 113)]
        self.assertEqual(line.detail["over budget"], {"cap": 10, "count": 12, "inside the first ten (F8 order)": keys[:10],
                                                      "outside the first ten": keys[10:]})
        self.assertEqual(sorted(p.name for p in (self.root / "proposals").iterdir()), ["proposal-v2.md"])
        self.assertEqual(self.copies(), [])


# ---------------------------------------------------------------- E. The proposal tool

class E_ProposalTool(GateCase):
    def postings_file(self, count):
        postings = [{"board": ACME if n % 2 else "ashby:beta", "id": str(200 + n), "score": n % 3,
                     "title": "Product Manager", "url": f"https://example.invalid/constructed/{200 + n}",
                     "location": "New York, NY", "lines": list(LINES)} for n in range(count)]
        (self.root / "constructed").mkdir(exist_ok=True)
        path = self.root / "constructed" / "postings.json"
        path.write_text(json.dumps({"postings": postings}), encoding="utf-8")
        return str(path), postings

    def js3_fixture(self):
        """Two shortlisted postings in JS3's shapes (shortlist.tsv, justifications.tsv), on two
        constructed corpus files dated 2026-10-25 and listed in a constructed vault/corpus_manifest.tsv."""
        (self.root / "corpus").mkdir()
        files = [("corpus/ashby_notion_2026-10-25.json", NOTION, "2026-10-25T06:00:00Z",
                  ashby_body(ashby_job("a1b2", title="Product Manager, Growth"))),
                 ("corpus/greenhouse_acme_2026-10-25.json", ACME, "2026-10-25T00:00:00Z",
                  gh_body(gh_job(7001, title="Product Manager: New Grad", location="New York City")))]
        manifest = ["path\tboard_key\tutc_time\tsha256\tjobs\tunique_ids\tsha256sums_check\tsidecar_check"]
        for rel, board, utc, body in files:
            (self.root / rel).write_bytes(body)
            manifest.append("\t".join([rel, board, utc, gate.fingerprint(body), "1", "1", "not listed", "no sidecar"]))
        (self.root / "vault" / "corpus_manifest.tsv").write_text("\n".join(manifest) + "\n", encoding="utf-8")
        (self.root / "js3").mkdir()
        columns = ("position\tboard_key\tid\ttitle\tlocation\tverdict\tC1\tC2\tC3\tC4\tC4_reason\tscore\ttitle_match\t"
                   "location_match\tskills_found\tmissing\tclosest_call")
        rows = [f"1\t{NOTION}\ta1b2\tProduct Manager, Growth\tNew York, New York\trelevant\tpass\tpass\tpass\tpass\t\t0\t"
                "Product Manager\tNew York\t\t\tno",
                f"2\t{ACME}\t7001\tProduct Manager: New Grad\tNew York City\trelevant\tpass\tpass\tpass\tpass\t\t0\t"
                "Product Manager\tNew York\t\t\tno"]
        (self.root / "js3" / "shortlist.tsv").write_text("\n".join([columns, *rows]) + "\n", encoding="utf-8")
        claims = ["position\tboard_key\tid\tclaim_no\tclaim\tfield"]
        for position, board, posting_id in (("1", NOTION, "a1b2"), ("2", ACME, "7001")):
            for number, (claim, where) in enumerate((("The title names a target role: Product Manager.", "title"),
                                                     ("The location is workable: New York.", "location"),
                                                     ("The title has no seniority word.", "title"),
                                                     ("The posting asks for no more than 3 years of experience.", "text")),
                                                    start=1):
                claims.append(f"{position}\t{board}\t{posting_id}\t{number}\t{claim}\t{where}")
        (self.root / "js3" / "justifications.tsv").write_text("\n".join(claims) + "\n", encoding="utf-8")
        return str(self.root / "js3" / "shortlist.tsv"), str(self.root / "js3" / "justifications.tsv")

    def test_E1_a_twelve_posting_constructed_proposal_splits_ten_and_two(self):
        postings, given = self.postings_file(12)
        code, out = self.propose("constructed", "--postings", postings, "--clock", T_TEXT)
        self.assertEqual(code, 0, out)
        original = self.root / "proposals" / "proposal-constructed-1.md"
        before = original.read_bytes()
        code, out = self.propose("split", "proposals/proposal-constructed-1.md")
        self.assertEqual(code, 0, out)
        parts = [self.root / "proposals" / f"proposal-constructed-1-part{n}.md" for n in (1, 2)]
        whole, one, two = (gate.parse(p.read_bytes()) for p in (original, *parts))
        f8 = sorted(given, key=lambda p: (-p["score"], p["board"], p["id"]))
        self.assertEqual([(p.board, p.posting_id) for p in whole.postings], [(p["board"], p["id"]) for p in f8])
        self.assertEqual([p.key for p in one.postings], [p.key for p in whole.postings[:10]])
        self.assertEqual([p.key for p in two.postings], [p.key for p in whole.postings[10:]])
        for part in (one, two):
            self.assertEqual([s.text for s in part.scope], [s.text for s in whole.scope])
            self.assertEqual(part.observation_text, whole.observation_text)
            self.assertTrue(part.constructed_header)
            self.assertIn("labeled constructed", part.observation_text)
        self.assertEqual(len({gate.fingerprint(p.read_bytes()) for p in (original, *parts)}), 3)
        self.assertEqual(original.read_bytes(), before)
        self.assertFalse((self.root / gate.APPROVALS_FILE).exists())

    def test_E2_a_clock_for_a_non_constructed_proposal_is_refused(self):
        shortlist, justifications = self.js3_fixture()
        code, out = self.propose("p1", "--shortlist", shortlist, "--justifications", justifications, "--clock", T_TEXT)
        self.assertEqual(code, 2)
        self.assertIn("a clock is accepted only for a constructed proposal", out)
        self.assertFalse((self.root / "proposals").exists())
        path = self.proposal([posting(n) for n in range(101, 113)])  # a run's proposal, over the cap
        code, out = self.propose("split", "proposals/proposal-v2.md", "--clock", T_TEXT)
        self.assertEqual(code, 2)
        self.assertIn("a clock is accepted only for a constructed proposal", out)
        self.assertEqual(sorted(p.name for p in path.parent.iterdir()), ["proposal-v2.md"])

    def test_E3_a_target_inside_proposals_approved_is_refused(self):
        postings, _ = self.postings_file(2)
        code, out = self.propose("constructed", "--postings", postings, "--clock", T_TEXT,
                                 "--out", "proposals/approved/proposal-constructed-1.md")
        self.assertEqual(code, 2)
        self.assertIn("proposals/approved/ holds only the approval command's copies", out)
        self.assertFalse((self.root / "proposals").exists())

    def test_E4_p1_carries_no_labels_and_its_approval_fails_expiry_labels_and_state(self):
        shortlist, justifications = self.js3_fixture()
        code, out = self.propose("p1", "--shortlist", shortlist, "--justifications", justifications)
        self.assertEqual(code, 0, out)
        path = self.root / "proposals" / "proposal-js3.md"
        proposal = gate.parse(path.read_bytes())
        self.assertEqual([(p.board, p.posting_id) for p in proposal.postings], [(NOTION, "a1b2"), (ACME, "7001")])
        self.assertEqual({f.label for p in proposal.postings for f in p.fields}, {"no label"})
        self.assertEqual(proposal.observation_text, "2026-10-25T00:00:00Z")
        self.assertIsNone(proposal.state_written)
        code, _ = self.approve(path)  # the clock: T + 1 h, 2026-12-05
        self.assertEqual(code, 1)
        (line,) = self.lines()
        self.assertEqual((line.event, line.failed), ("refused", ["expiry", "labels", "state"]))
        self.assertEqual(self.copies(), [])


# ---------------------------------------------------------------- F. Permissions, imports and the MCP server

class F_RunPermission(NotesCase):
    def test_F1_approve_approvals_tsv_ends_the_run_refused_before_any_fetch_or_write(self):
        self.write_state(1, {"greenhouse:duolingo": [], "ashby:notion": []})
        (self.root / "approvals.tsv").write_text("2026-12-05T11:00:00Z\tapproved\tproposal-v2.md\t" + "a" * 64
                                                 + f"\t\t{APPROVER}\t\t\t\n", encoding="utf-8")
        before = self.tree()
        report = self.go(approvals=("approvals.tsv",))
        self.assertEqual(report["exit"]["kind"], "refused")
        self.assertIn("approvals.tsv", report["exit"]["line"])
        self.assertIn("§5 never (v0.7)", report["exit"]["line"])
        self.assertEqual(self.sent, [])
        self.assertIsNone(report.get("report_file"))
        self.assertEqual(self.tree(), before)  # no state, no evidence, no report file; approvals.tsv unchanged


class F_Permissions(GateCase):
    def tools(self, *approvals):
        (self.root / "output").mkdir(exist_ok=True)
        return ToolLayer(Policy(self.root, (), approvals=approvals))

    def test_F2_a_write_under_proposals_approved_is_refused_even_with_approve(self):
        target = "proposals/approved/" + "a" * 64 + ".md"
        tools = self.tools(target)
        for write in (tools.write, tools.create):
            with self.subTest(call=write.__name__), self.assertRaises(PolicyRefusal) as caught:
                write(target, "constructed")
            self.assertTrue(caught.exception.rules[0].startswith("§5 never (v0.7)"))
        self.assertFalse((self.root / "proposals").exists())

    def test_F3_an_overwrite_in_proposals_is_refused_even_with_approve(self):
        path = self.proposal()
        before = path.read_bytes()
        tools = self.tools("proposals/proposal-v2.md")
        for write in (tools.write, tools.create):
            with self.subTest(call=write.__name__), self.assertRaises(PolicyRefusal) as caught:
                write("proposals/proposal-v2.md", "overwritten")
            self.assertTrue(caught.exception.rules[0].startswith("§5 never (v0.7)"))
        self.assertEqual(path.read_bytes(), before)

    def test_F6_a_typed_line_and_a_hand_made_copy_pass(self):
        path = self.proposal()
        self.hand_line(path)
        self.hand_copy(path)
        code, out = self.check(path)
        self.assertEqual(code, 0, out)
        self.assertIn("the approval counts", out)
        self.assertEqual(len(self.lines()), 1)

    def test_F7_a_typed_line_with_no_copy_fails_fingerprint(self):
        path = self.proposal()
        self.hand_line(path)
        code, _ = self.check(path)
        self.assertEqual(code, 1)
        line = self.lines()[-1]
        self.assertEqual((line.event, line.failed), ("refused", ["fingerprint"]))
        self.assertEqual(line.detail["failed"]["fingerprint"], f"no approved copy at {gate.APPROVED_DIR}/{self.fp(path)}.md")


    def test_F8_a_new_file_deeper_under_proposals_is_refused_even_with_approve(self):
        (self.root / "proposals" / "sub").mkdir(parents=True)
        tools = self.tools("proposals/sub/x.md")
        for write in (tools.write, tools.create):
            with self.subTest(call=write.__name__), self.assertRaises(PolicyRefusal) as caught:
                write("proposals/sub/x.md", "constructed")
            self.assertEqual(caught.exception.rules, [R_WRITE_PROPOSAL_PLACE])
        self.assertEqual(list((self.root / "proposals").rglob("*")), [self.root / "proposals" / "sub"])

    def test_F9_a_new_file_in_proposals_spelled_otherwise_is_refused_even_with_approve(self):
        tools = self.tools("Proposals/x.md")
        for folder in ("absent", "present as proposals/"):  # present, a case-insensitive disk would land it there
            if folder != "absent":
                (self.root / "proposals").mkdir()
            for write in (tools.write, tools.create):
                with self.subTest(folder=folder, call=write.__name__), self.assertRaises(PolicyRefusal) as caught:
                    write("Proposals/x.md", "constructed")
                self.assertEqual(caught.exception.rules, [R_WRITE_PROPOSAL_PLACE])
        self.assertEqual(list((self.root / "proposals").iterdir()), [])
        self.assertEqual([p for p in self.root.rglob("*") if p.name.casefold() == "x.md"], [])

PROJECT = support.JS1
GATE_TOOLS = ("tools.gate", "tools.approve", "tools.propose")
# Build 2, 2026-12-14: the server gained check_approval, list_proposals and request_shortlist (read-only gate
# functions plus create-only request files) and a 100-call session limit, and was renamed worthloop
# (FINAL_CONTRACT.md §2). Was "df5649eef66738a6aad6fc13c9fd7f3ef173fe848e95c76fc8d7ea0c026ac3ed", JS4's copy, b4c0aa4d.
MCP_SERVER_SHA256 = "7dcc088269cc870459e4cf5834549f2d49d9b2a7879a73306c92385e23cf289e"


def module_imports():
    """{module: {modules it imports}} for every agent/ and tools/ module, read with ast, never run."""
    modules = {}
    for package in ("agent", "tools"):
        for path in sorted((PROJECT / package).glob("*.py")):
            name = f"{package}.{path.stem}" if path.stem != "__init__" else package
            modules[name] = path
    found = {}
    for name, path in modules.items():
        package = name.split(".")[0]
        imported = set()
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Import):
                imported |= {alias.name for alias in node.names}
            elif isinstance(node, ast.ImportFrom):
                base = package if node.level else (node.module or "")
                if node.level and node.module:
                    base = f"{package}.{node.module}"
                imported.add(base)
                imported |= {f"{base}.{alias.name}" for alias in node.names}
        # a tool that puts tools/ on sys.path imports its siblings by bare name (tools/check_notes.py)
        imported |= {f"{package}.{n}" for n in list(imported) if f"{package}.{n}" in modules}
        found[name] = {m for m in imported if m in modules} - {name}
    return found


def reach(graph, start):
    seen, stack = set(), [start]
    while stack:
        for nxt in graph.get(stack.pop(), ()):
            if nxt not in seen:
                seen.add(nxt)
                stack.append(nxt)
    return seen


class F_Imports(unittest.TestCase):
    def test_F4_the_import_rules_hold(self):
        graph = module_imports()
        self.assertTrue(set(GATE_TOOLS) <= set(graph))
        for agent_module in (m for m in graph if m == "agent" or m.startswith("agent.")):
            with self.subTest(module=agent_module):
                self.assertFalse(reach(graph, agent_module) & set(GATE_TOOLS))
        for tool in GATE_TOOLS:
            with self.subTest(tool=tool):
                self.assertNotIn("agent.policy", reach(graph, tool))
        self.assertNotIn("tools.approve", reach(graph, "tools.mcp_server"))
        self.assertNotIn("tools.propose", reach(graph, "tools.mcp_server"))
        self.assertEqual(gate.fingerprint((PROJECT / "tools" / "mcp_server.py").read_bytes()), MCP_SERVER_SHA256)


class F_McpServer(test_mcp.Case):
    def test_F5_the_mcp_server_lists_four_tools_and_has_no_approve(self):
        responses, _ = self.converse(test_mcp.init(), test_mcp.rpc(2, "tools/list"),
                                     test_mcp.call(3, {}, name="approve"))
        self.assertEqual([tool["name"] for tool in responses[1]["result"]["tools"]],
                         ["score_posting", "check_approval", "list_proposals", "request_shortlist"])
        self.assertIn("error", responses[2])
        self.assertEqual(responses[2]["error"]["message"], "Unknown tool: this server's tools are score_posting, "
                                                           "check_approval, list_proposals, request_shortlist")
        self.assertFalse((Path(self.fx.root) / gate.APPROVALS_FILE).exists())


# ---------------------------------------------------------------- G. approvals.tsv

class G_Record(GateCase):
    def test_G1_one_line_per_event_in_nine_columns(self):
        approved = self.proposal()
        refused = self.proposal(name="proposal-g1-refused.md")
        deferred = self.proposal([posting(101, liveness="unchecked")], name="proposal-g1-deferred.md")
        escalated = self.proposal([posting(101, title="Sr. Product Manager")], name="proposal-g1-escalated.md")
        self.now = T + HOUR
        self.assertEqual(self.approve(approved)[0], 0)
        self.now += SECOND
        self.assertEqual(self.command("refuse", refused, self.fp(refused), APPROVER, "", "", "", "not for me")[0], 0)
        self.now += SECOND
        self.approve(deferred)
        self.now += SECOND
        self.approve(escalated)
        self.now += SECOND
        self.assertEqual(self.command("withdraw", approved, self.fp(approved), APPROVER, "changed my mind")[0], 0)
        raw = self.raw_lines()
        self.assertEqual(len(raw), 5)
        self.assertTrue(all(len(line.split("\t")) == 9 for line in raw))
        lines = self.lines()
        self.assertEqual([l.event for l in lines], ["approved", "refused", "deferred", "escalated", "withdrawn"])
        self.assertEqual([l.time for l in lines], sorted(l.time for l in lines))
        self.assertEqual(len({l.time for l in lines}), 5)
        cells = [line.split("\t") for line in raw]
        self.assertEqual(gate.COLUMNS, ("time", "event", "proposal", "fingerprint", "approved fingerprint", "approver",
                                        "acknowledgements", "failed rows", "detail"))
        self.assertEqual([c[4] for c in cells], ["", "", "", "", self.fp(approved)])  # approved fingerprint: withdrawal only
        self.assertEqual([c[6] for c in cells], [""] * 5)  # no acknowledgement applies to any of them
        self.assertEqual([c[7] for c in cells], ["", "", "labels", "", ""])
        self.assertEqual([bool(c[8]) for c in cells], [False, True, True, True, True])

    def test_G2_a_differing_value_with_a_tab_and_a_line_break_stays_on_one_line(self):
        path, fingerprint = self.approved()
        value = "Product\tManager\nNew York"
        (self.root / "tampered").mkdir()
        copy = self.root / "tampered" / path.name
        field = f'Title [supported], {P.POSTING_TEXT}: "Product Manager"'
        copy.write_text(path.read_text(encoding="utf-8").replace(field, f"Title [supported], {P.POSTING_TEXT}: "
                                                                        f"{P.quoted(value)}", 1),
                        encoding="utf-8", newline="")
        self.now = T + 2 * HOUR
        self.assertEqual(self.check(copy, against=fingerprint)[0], 1)
        raw = self.raw_lines()
        self.assertEqual(len(raw), 2)  # the approval and the refusal: one physical line each
        self.assertEqual(len(raw[1].split("\t")), 9)
        refused = self.lines()[1]
        self.assertEqual(refused.failed, ["fingerprint"])
        (difference,) = refused.detail["receipt"]["differing fields"]
        self.assertEqual(difference, {"field": "posting 1 Title", "approved": "Product Manager", "presented": value})
        self.assertEqual(difference["presented"].encode("utf-8"), value.encode("utf-8"))


def support_base():
    from test_loop import BASE
    return BASE


if __name__ == "__main__":
    unittest.main()
