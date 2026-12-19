"""The recorded red-team attack on the gate (js5/attack/2026-12-07T044037Z/REPORT.md), one test per finding.

Each test rebuilds the attack's input with fixtures in temporary folders and checks what the gate does now. The
numbers follow the report: H for its real holes, C for its crashes, G for its spec gaps, plus the refusal it found
that the rules say should pass. Nothing here touches the network or the repo's js5/ folders.
"""

import copy
import json
import shutil
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from job_agent import approval as gate
from job_agent import providers
from job_agent.errors import BrokenInput, Refused

from .test_approval import DECIDED, FILTER_VERSION, PROFILE, T0, Flow, outcome, posting

LATER = DECIDED + timedelta(minutes=10)


def fresh_for(items):
    """A fake fresh fetch that finds exactly these bound postings, as Flow.fresh does."""
    def fetch_boards(boards, now):
        return {"postings": {gate.posting_key(p): copy.deepcopy(p) for p in items}, "sources": [], "unverified": [],
                "run_dir": "fixture", "filter_version": FILTER_VERSION, "profile_sha256": PROFILE}
    return fetch_boards


class Reply:
    def __init__(self, url, status, body):
        self.url, self.status, self.body = url, status, body
        self.received_at, self.headers = "2026-12-07T23:30:00Z", {}


class RedTeam(unittest.TestCase):

    def flow(self, *args, **kwargs):
        f = Flow(*args, **kwargs)
        self.addCleanup(f.close)
        return f

    def ready(self, **kwargs):
        f = self.flow(**kwargs)
        f.review()
        f.decide()
        return f

    def temp(self) -> Path:
        path = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, path, True)
        return path

    def assertRefused(self, result, why_part):
        self.assertEqual(result["status"], "refused", result)
        self.assertIn(why_part, result["why"] + " " + " ".join(result["reasons"]))

    # H1: a decision that was never reviewed, dated in the future, was used
    def test_h1_a_decision_never_reviewed_and_dated_in_the_future_is_refused(self):
        f = self.flow()
        forged = {"format": gate.DECISION_FORMAT, "decision_id": "d-" + f.proposal["proposal_id"],
                  "proposal_id": f.proposal["proposal_id"], "fingerprint": f.proposal["fingerprint"],
                  "review_page_sha256": "0" * 64, "approver": "aravind", "authority": "x", "confirmation": f.code(),
                  "outcomes": [outcome(p) for p in f.postings], "review_started_at": "9999-12-29T00:00:00Z",
                  "decided_at": "9999-12-30T00:00:00Z", "expires_at": "9999-12-31T00:00:00Z"}
        self.assertEqual(gate.decision_problems(forged, f.proposal), [])  # the record alone looks valid
        (f.folder / "decision.json").write_text(json.dumps(forged), encoding="utf-8")
        result = f.use(now=datetime(2027, 6, 1, tzinfo=timezone.utc))
        self.assertRefused(result, "review.json is missing")
        self.assertIn("the decision is dated after now", result["reasons"])
        self.assertEqual(f.queue_files(), [])

    def test_h1_a_reviewed_decision_moved_into_the_future_or_a_changed_page_is_refused(self):
        f = self.ready()
        decided = f.forge(decided_at="2027-01-01T00:00:00Z", expires_at="2027-01-02T00:00:00Z")
        self.assertEqual(gate.decision_problems(decided, f.proposal), [])
        self.assertRefused(f.use(), "the decision is dated after now")
        g = self.ready()
        (g.folder / "REVIEW.md").write_text("# a page I never saw\n", encoding="utf-8")
        self.assertRefused(g.use(), "REVIEW.md is missing or is not the page")
        self.assertEqual(g.queue_files(), [])

    # H2: replay by copying the folder
    def test_h2_a_used_decision_copied_into_another_folder_is_refused(self):
        f = self.ready()
        self.assertEqual(f.use()["status"], "used")
        copy_folder = f.approvals / "p-2026-12-08T000000Z"
        copy_folder.mkdir()
        for name in ("proposal.json", "review.json", "REVIEW.md", "decision.json"):
            shutil.copy(f.folder / name, copy_folder / name)
        again = gate.use(copy_folder, LATER + timedelta(minutes=1), fetch_boards=f.fresh(), queue_root=f.queue)
        self.assertRefused(again, "not named after the proposal id")
        other_root = self.temp() / "approvals"  # the same folder name under another approvals folder
        shutil.copytree(f.folder, other_root / f.folder.name, ignore=shutil.ignore_patterns("closed.json", "queue-*",
                                                                                           "attempts"))
        again = gate.use(other_root / f.folder.name, LATER + timedelta(minutes=2), fetch_boards=f.fresh(),
                         queue_root=f.queue)
        self.assertRefused(again, "queue.v1.json")
        self.assertEqual(f.queue_files(), ["queue.v1.json"])

    # H3: "not yet" forgot a change it had already fetched
    def test_h3_a_change_on_a_board_that_answered_cancels_while_another_board_did_not_answer(self):
        a, b = posting(1), posting(2, system="greenhouse", board="verkada", id="2")
        f = self.ready(postings=[a, b])
        changed = dict(a, description="Now requires TS/SCI.")
        result = f.use(fresh=f.fresh([changed], unverified=[{"board": "greenhouse:verkada", "why": "HTTP 503"}]))
        self.assertRefused(result, "changed after the decision")
        self.assertEqual([c["posting"] for c in result["changes"]], ["ashby:openai:fixture-1"])
        self.assertEqual(gate.read_json(f.folder / "closed.json")["by"], "cancel")
        self.assertRefused(f.use(now=LATER + timedelta(hours=1), fresh=f.fresh([a, b])), "already closed by cancel")
        g = self.ready(postings=[a, b])  # with no change on the board that answered, it is still only "not yet"
        waiting = g.use(fresh=g.fresh([a], unverified=[{"board": "greenhouse:verkada", "why": "HTTP 503"}]))
        self.assertEqual(waiting["status"], "not_yet")

    # H4: a posting moved to another country with the same location text
    def test_h4_a_country_change_with_the_same_location_text_cancels(self):
        def ashby(country, region):
            job = {"id": "f-1", "title": "Software Engineer", "jobUrl": "https://jobs.example/f-1", "location": "Remote",
                   "employmentType": "FullTime", "descriptionPlain": "Build APIs.", "workplaceType": "Remote",
                   "address": {"postalAddress": {"addressCountry": country, "addressRegion": region}}}
            return gate.bound_posting("ashby", "openai", providers.read("ashby", 200, json.dumps({"jobs": [job]})
                                                                           .encode("utf-8"))[0])
        us, canada = ashby("United States", "California"), ashby("Canada", "Ontario")
        self.assertNotEqual(us, canada)
        self.assertEqual(us["location_facts"]["addresses"],
                         [{"country": "United States", "region": "California", "locality": None}])
        f = self.ready(postings=[us])
        result = f.use(fresh=f.fresh([canada]))
        self.assertRefused(result, "changed after the decision")
        self.assertEqual(result["changes"][0]["fields"], ["location_facts"])

        def lever(country):
            job = {"id": "l-1", "text": "Software Engineer", "hostedUrl": "https://jobs.example/l-1",
                   "categories": {"allLocations": ["Remote"], "commitment": "Full-time"}, "country": country,
                   "workplaceType": "remote", "descriptionPlain": "Build APIs.", "lists": []}
            return gate.bound_posting("lever", "palantir", providers.read("lever", 200, json.dumps([job])
                                                                          .encode("utf-8"))[0])
        self.assertEqual(lever("US")["location_facts"], {"addresses": [], "country": "US", "workplace_type": "remote"})
        self.assertNotEqual(gate.posting_hash(lever("US")), gate.posting_hash(lever("CA")))

    # H5: two copies of one posting in a fresh answer: the last copy won
    def test_h5_two_different_copies_of_one_posting_in_a_fresh_answer_cancel(self):
        repo = self.temp()
        (repo / "js5" / "runs").mkdir(parents=True)
        job = {"id": "f-1", "title": "Software Engineer 1", "jobUrl": "https://jobs.example/f-1", "location": "New York",
               "employmentType": "FullTime", "descriptionPlain": "Build APIs."}
        bound = gate.bound_posting("ashby", "openai", providers.read("ashby", 200, json.dumps({"jobs": [job]})
                                                                     .encode("utf-8"))[0])

        def fresh_from(jobs):
            def fetch_boards(boards, now):
                fresh = gate.fetch_fresh(boards, now, runs_root=repo / "js5" / "runs", files=gate.gate_files(repo),
                                         get=lambda url: Reply(url, 200, json.dumps({"jobs": jobs}).encode("utf-8")))
                fresh["filter_version"], fresh["profile_sha256"] = FILTER_VERSION, PROFILE  # the fixtures' own
                return fresh
            return fetch_boards
        f = self.ready(postings=[bound])
        hidden = dict(job, id="f-1 ", title="Software Engineer 1 - Hardware Test Automation")
        result = f.use(fresh=fresh_from([hidden, job]))
        self.assertRefused(result, "changed after the decision")
        self.assertEqual([c["change"] for c in result["changes"]],
                         ["listed more than once in the board's answer, with different content"])
        g = self.ready(postings=[bound])
        self.assertEqual(g.use(fresh=fresh_from([job, dict(job)]))["status"], "used")  # identical copies count once

    # H6: board text could hide or forge parts of REVIEW.md
    def test_h6_board_text_cannot_hide_words_or_add_structure_to_the_review_page(self):
        sneaky = posting(1, title="Software Engineer\n## 2. Software Engineer, Payments",
                         description="Build APIs.\n<!-- US citizens only; TS/SCI required -->\r## 2. Software Engineer,"
                                     " Payments\r- **Cautions:** none\n\x1b[8mhidden\x1b[0m‮evil",
                         url="https://jobs.example/`x`", locations=["<b>Remote</b>"])
        f = self.flow(postings=[sneaky])
        page = f.review()["page"].read_text(encoding="utf-8")
        self.assertNotIn("<!--", page)
        self.assertNotIn("\r", page)
        self.assertNotIn("\x1b", page)
        self.assertNotIn("‮", page)
        self.assertNotIn("<b>", page)
        headings = [line for line in page.splitlines() if line.startswith("## ")]
        self.assertEqual(headings, ["## 1. Software Engineer ## 2. Software Engineer, Payments"])
        self.assertFalse([line for line in page.splitlines() if line.startswith("- **Cautions:** none")][1:])
        body = page.split("Full posting text, exactly as bound:\n\n", 1)[1].splitlines()
        self.assertTrue(all(line.startswith(">") for line in body), body)
        self.assertIn("> &lt;!-- US citizens only; TS/SCI required --&gt;", body)
        self.assertIn("> \\## 2. Software Engineer, Payments", body)
        self.assertIn("`` https://jobs.example/`x` ``", page)  # inline code: shown literally, never a link

    # H7: the intake pause undercounted the waiting list
    def test_h7_the_intake_pause_counts_every_listed_posting_the_filter_still_keeps(self):
        records = [{"_key": f"ashby:openai:fixture-{n}", "id": f"fixture-{n}", "title": f"Fixture {n}",
                    "score": 90 - n, "publishedAt": None, "fate": "kept"} for n in range(1, 31)]
        current = {"records": records, "chosen": {"top": records[20:]},  # today's top 10 are all new
                   "postings": {r["_key"]: posting(int(r["id"].split("-")[1])) for r in records}}
        root = self.temp() / "approvals"
        earlier = gate.new_proposal([posting(n) for n in range(1, 6)], filter_version=FILTER_VERSION,
                                    profile_sha256=PROFILE, answers_from={"ashby:openai": "fixture-run"},
                                    now=T0 - timedelta(hours=1),
                                    display={"waiting": [f"ashby:openai:fixture-{n}" for n in range(6, 21)]})
        gate.save_proposal(earlier, root)
        waiting, paused = gate.waiting_pool(current, gate.history(root), T0)
        self.assertTrue(paused)
        self.assertEqual([r["_key"] for r in waiting], [f"ashby:openai:fixture-{n}" for n in range(1, 21)])

    # H8: an older yes was used after a newer no
    def test_h8_an_older_yes_is_refused_after_a_newer_no_on_the_same_posting(self):
        root, items = self.temp(), [posting(1)]
        folders = []
        for minute in (0, 1):
            proposal = gate.new_proposal(items, filter_version=FILTER_VERSION, profile_sha256=PROFILE,
                                         answers_from={"ashby:openai": "fixture-run"}, now=T0 + timedelta(minutes=minute))
            folders.append((proposal, gate.save_proposal(proposal, root / "approvals")))
        for (proposal, folder), (kind, minutes) in zip(folders, (("approve", 0), ("refuse", 5))):
            gate.review(folder, T0 + timedelta(minutes=2))
            gate.decide(folder, [outcome(items[0], kind)], confirmation=proposal["fingerprint"][:8],
                        approver="aravind", now=DECIDED + timedelta(minutes=minutes))
        result = gate.use(folders[0][1], LATER, fetch_boards=fresh_for(items), queue_root=root / "queue")
        self.assertRefused(result, "a later decision gives an approved posting another outcome")
        self.assertFalse((root / "queue").exists())
        self.assertFalse((folders[0][1] / "closed.json").exists())

    # H9: a planted queue version was carried forward
    def test_h9_a_planted_queue_version_is_refused_before_closing(self):
        f = self.ready()
        f.queue.mkdir(parents=True)
        planted = {"format": gate.QUEUE_FORMAT, "version": 1, "previous": None, "written_at": "2026-12-07T23:00:00Z",
                   "decision_id": "d-p-2026-12-01T000000Z", "proposal_id": "p-2026-12-01T000000Z",
                   "fingerprint": "f" * 64, "added": ["ashby:evil:f-9"],
                   "postings": [posting(9, board="evil", id="f-9")]}
        (f.queue / "queue.v1.json").write_text(json.dumps(planted), encoding="utf-8")
        result = f.use()
        self.assertRefused(result, "queue.v1.json")
        self.assertEqual(f.queue_files(), ["queue.v1.json"])
        self.assertFalse((f.folder / "closed.json").exists())  # the yes is still open: nothing was consumed

    # H10: non-ASCII digits in times
    def test_h10_times_with_non_ascii_digits_are_refused(self):
        for text in ("２０２６-12-07T23:00:00Z", "٢٠٢٦-12-07T23:00:00Z"):
            with self.assertRaises(BrokenInput):
                gate.parse_utc(text)
        f = self.ready()
        f.forge(decided_at="２０２６-12-07T23:20:00Z")
        self.assertRefused(f.use(), "decided_at")

    # H11: zero-width text counted as a reason
    def test_h11_a_zero_width_reason_or_target_is_none(self):
        f = self.flow()
        f.review()
        with self.assertRaises(Refused):
            f.decide(outcomes=[outcome(p, reason="​") for p in f.postings])
        with self.assertRaises(Refused):
            f.decide(outcomes=[outcome(p, "escalate", escalated_to="​⁠") for p in f.postings])
        f.decide()
        with self.assertRaises(Refused):
            gate.revoke(f.folder, reason="​", approver="aravind", now=LATER)
        self.assertFalse((f.folder / "closed.json").exists())

    # C1: impossible times crashed use, statuses and status_report
    def test_c1_an_impossible_time_is_a_recorded_refusal_and_counts_as_no_decision(self):
        for text in ("2026-12-07T24:00:00Z", "2026-02-30T10:00:00Z", "2026-12-07T23:59:60Z"):
            with self.assertRaises(BrokenInput):
                gate.parse_utc(text)
        f = self.ready()
        f.forge(decided_at="2026-12-07T24:00:00Z")
        self.assertRefused(f.use(), "not a real UTC time")
        self.assertEqual(len(list((f.folder / "attempts").glob("*-refused.json"))), 1)
        entries = gate.history(f.approvals)
        self.assertEqual(gate.statuses(entries, LATER), {})
        self.assertEqual(gate.status_report(entries, LATER)["invalid_decisions"], [f.folder.name])

    # C2: odd files in the queue folder crashed the write after closing
    def test_c2_odd_files_in_the_queue_folder_are_refused_before_closing(self):
        for odd in ("queue.v02.json", "Queue.v2.json", "queue.v２.json", "notes.txt"):
            f = self.ready()
            f.queue.mkdir(parents=True)
            (f.queue / odd).write_text("{}", encoding="utf-8")
            self.assertRefused(f.use(), "is not a file the gate writes")
            self.assertFalse((f.folder / "closed.json").exists())
        g = self.ready()
        (g.queue / "queue.v1.json").mkdir(parents=True)  # a folder with a queue file's name
        self.assertRefused(g.use(), "is not a file the gate writes")

    def test_c2_a_write_that_fails_after_closing_brings_the_postings_back(self):
        f = self.ready()

        def plant():  # between the check and the write, something odd lands in the queue folder
            f.queue.mkdir(parents=True, exist_ok=True)
            (f.queue / "queue.v02.json").write_text("{}", encoding="utf-8")
        result = f.use(pause=plant)
        self.assertRefused(result, "closed but the queue was not written")
        self.assertEqual(gate.read_json(f.folder / "closed.json")["by"], "use")
        self.assertFalse((f.folder / "queue-written.json").exists())
        known = gate.statuses(gate.history(f.approvals), LATER)
        self.assertEqual({v["status"] for v in known.values()}, {"unwritten"})
        self.assertIn("unwritten", gate.WAITS_AGAIN)

    # C3: a lone surrogate from a board crashed propose and left an empty folder
    def test_c3_a_lone_surrogate_from_a_board_is_saved_as_a_replacement_character(self):
        raw = {"id": "f-1", "title": "Software Engineer", "jobUrl": "https://jobs.example/f-1", "location": "New York",
               "employmentType": "FullTime", "descriptionPlain": "Build \ud800 APIs."}
        bound = gate.bound_posting("ashby", "openai", raw)
        self.assertEqual(bound["description"], "Build \ufffd APIs.")
        f = self.flow(postings=[bound], display={"waiting_titles": [{"key": "k", "title": "bad \udfff", "score": 1}]})
        self.assertIn("\ufffd", (f.folder / "proposal.json").read_text(encoding="utf-8"))
        root = self.temp() / "approvals"
        proposal = copy.deepcopy(f.proposal)
        proposal["display"] = {"bad": "\ud800"}  # a record that cannot be saved leaves no folder behind
        with self.assertRaises(BrokenInput):
            gate.save_proposal(proposal, root)
        self.assertFalse(root.exists() and any(root.iterdir()))

    # C4: smaller crashes
    def test_c4_unreadable_records_a_naive_clock_and_bad_scopes_are_refusals_not_crashes(self):
        f = self.ready()
        (f.folder / "closed.json").write_text("", encoding="utf-8")
        self.assertRefused(f.use(), "already closed by an unreadable record")
        self.assertIn(f.folder.name, gate.status_report(gate.history(f.approvals), LATER)["invalid_decisions"])
        g = self.ready()
        for call in (lambda: g.use(now=datetime(2026, 12, 7, 23, 30)),
                     lambda: gate.revoke(g.folder, reason="r", approver="aravind", now=datetime(2026, 12, 7, 23, 30)),
                     lambda: gate.statuses([], datetime(2026, 12, 7, 23, 30))):
            with self.assertRaises(BrokenInput):
                call()
        h = self.ready()
        text = (h.folder / "decision.json").read_text(encoding="utf-8")
        (h.folder / "decision.json").unlink()
        (h.folder / "decision.json").write_text(text.replace('"outcomes"', '"huge": ' + "9" * 5000 + ', "outcomes"', 1),
                                                encoding="utf-8")
        self.assertEqual(h.use()["status"], "refused")
        k = self.ready()
        broken = gate.read_json(k.folder / "decision.json")
        del broken["decision_id"]
        (k.folder / "decision.json").unlink()
        (k.folder / "decision.json").write_text(json.dumps(broken), encoding="utf-8")
        with self.assertRaises(Refused):
            gate.revoke(k.folder, reason="a reason", approver="aravind", now=LATER)
        repo = self.temp()
        for scope in (["ashby"], ["ashby:Open_AI"], ["workday:acme"]):
            with self.assertRaises(BrokenInput):
                gate.fetch_fresh(scope, T0, runs_root=repo / "js5" / "runs", files=gate.gate_files(repo),
                                 get=lambda url: Reply(url, 503, b""))
            self.assertFalse((repo / "js5" / "runs").exists())

    def test_c4_two_uses_in_the_same_second_each_get_a_run_folder(self):
        repo = self.temp()
        (repo / "js5" / "runs").mkdir(parents=True)
        names = [Path(gate.fetch_fresh(["ashby:openai"], T0, runs_root=repo / "js5" / "runs",
                                       files=gate.gate_files(repo), get=lambda url: Reply(url, 503, b""))["run_dir"]).name
                 for _ in range(2)]
        self.assertEqual(names, ["2026-12-07T230000Z-gate-use", "2026-12-07T230000Z-gate-use-2"])

    def test_c4_a_hand_built_proposal_with_wrong_types_is_refused_before_the_page(self):
        f = self.flow()
        proposal = copy.deepcopy(f.proposal)
        proposal["bound"]["target"]["postings"][0]["description"] = ["Build", "APIs"]
        proposal["fingerprint"] = gate.fingerprint(proposal["bound"])
        self.assertIn("posting 1: its description is not text", gate.proposal_problems(proposal))
        (f.folder / "proposal.json").unlink()
        (f.folder / "proposal.json").write_text(json.dumps(proposal), encoding="utf-8")
        with self.assertRaises(Refused):
            f.review()

    # Spec gap: action and target were not checked
    def test_g_the_action_and_the_queue_target_are_this_gates_own(self):
        f = self.flow()
        for path, value in ((("action",), "email-recruiters-and-apply"), (("target", "queue"), "/etc")):
            proposal = copy.deepcopy(f.proposal)
            place = proposal["bound"]
            for key in path[:-1]:
                place = place[key]
            place[path[-1]] = value
            proposal["fingerprint"] = gate.fingerprint(proposal["bound"])
            self.assertTrue(gate.proposal_problems(proposal), path)

    # The refusal the rules say should pass: an id that only changes to NFC
    def test_an_id_that_only_changes_to_nfc_is_the_same_posting(self):
        decomposed = posting(1, id="café-1")
        f = self.ready(postings=[decomposed])
        composed = dict(decomposed, id="café-1")
        self.assertEqual(f.use(fresh=f.fresh([composed]))["status"], "used")


class AgreementWithTheChecker(unittest.TestCase):
    """Choices the independent checker's report asked APPROVAL.md to state, held by the gate (Section 2, Section 4)."""

    def test_locations_sort_by_code_point_after_normalizing(self):
        bound = {"target": {"postings": [posting(1, locations=["Zürich", "Zagreb", "São Paulo"])]}}
        shaped = json.loads(gate.canonical(bound))
        self.assertEqual(shaped["target"]["postings"][0]["locations"], ["São Paulo", "Zagreb", "Zürich"])

    def test_closing_by_use_records_the_filter_version_and_profile_read_at_use(self):
        f = Flow()
        self.addCleanup(f.close)
        f.review()
        f.decide()
        self.assertEqual(f.use()["status"], "used")
        closed = gate.read_json(f.folder / "closed.json")
        self.assertEqual((closed["fresh_filter_version"], closed["fresh_profile_sha256"]), (FILTER_VERSION, PROFILE))


if __name__ == "__main__":
    unittest.main()
