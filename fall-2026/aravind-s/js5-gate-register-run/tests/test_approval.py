"""JS5's gate cases G1 to G24 (APPROVAL.md, Section 7). Their expected outcomes were fixed in APPROVAL.md v1.0
(committed bde9649) before this code existed.

Every posting here is a made-up fixture, every time is a fixed test clock, and every folder is temporary: no network,
no repo state. Run from the repo root:  python3 -m unittest tests.test_approval -v
"""

import copy
import gzip
import json
import multiprocessing
import tempfile
import threading
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from job_agent import approval as gate
from job_agent import gate as run_gate
from job_agent import providers
from job_agent.errors import BrokenInput, Refused

T0 = datetime(2026, 12, 7, 23, 0, 0, tzinfo=timezone.utc)
DECIDED = T0 + timedelta(minutes=20)
FILTER_VERSION = "1.1"
PROFILE = "a" * 64


def posting(n, **changes):
    item = {"system": "ashby", "board": "openai", "id": f"fixture-{n}", "url": f"https://jobs.example/fixture-{n}",
            "title": f"Software Engineer, Fixture {n}", "locations": ["San Francisco", "New York"],
            "employment_type": "FullTime", "description": f"FIXTURE posting {n}.\nBuild backend services in Python.",
            "location_facts": {"addresses": [], "country": None, "workplace_type": None}}
    item.update(changes)
    return item


def outcome(item, kind="approve", reason="fixture reason", **extra):
    return {"system": item["system"], "board": item["board"], "id": item["id"], "outcome": kind, "reason": reason,
            **extra}


def _use_in_another_process(folder, queue, fresh_file, now_text, barrier, result_file):
    """G12's worker: one whole process that uses the decision and waits at the barrier just before closing it."""
    items = json.loads(Path(fresh_file).read_text(encoding="utf-8"))

    def fetch_boards(boards, now):
        return {"postings": {gate.posting_key(p): p for p in items}, "sources": [], "unverified": [],
                "run_dir": "fixture", "filter_version": FILTER_VERSION, "profile_sha256": PROFILE}
    try:
        said = gate.use(Path(folder), gate.parse_utc(now_text), fetch_boards=fetch_boards, queue_root=Path(queue),
                        pause_before_close=barrier.wait)
        status = f"{said['status']}: {said['why']}"  # the reason too: the queue's replay guard also refuses a loser
    except threading.BrokenBarrierError:
        status = "the other process never reached the barrier"
    except Exception as exc:  # a use that crashes is reported, so the test fails on what happened, not on a lost file
        status = f"crashed: {type(exc).__name__}: {exc}"
    Path(result_file).write_text(status, encoding="utf-8")


class Flow:
    """One proposal in temporary folders, moved through review, decide and use with a fixed clock."""

    def __init__(self, postings=None, now=T0, display=None):
        self._tmp = tempfile.TemporaryDirectory()
        root = Path(self._tmp.name)
        self.approvals, self.queue = root / "approvals", root / "queue"
        self.postings = postings if postings is not None else [posting(i) for i in (1, 2, 3)]
        self.proposal = gate.new_proposal(self.postings, filter_version=FILTER_VERSION, profile_sha256=PROFILE,
                                          answers_from={"ashby:openai": "fixture-run"}, now=now, display=display)
        self.folder = gate.save_proposal(self.proposal, self.approvals)

    def review(self, now=T0):
        return gate.review(self.folder, now)

    def decide(self, outcomes=None, now=DECIDED, code=None, approver="aravind"):
        outcomes = outcomes if outcomes is not None else [outcome(p) for p in self.postings]
        return gate.decide(self.folder, outcomes, confirmation=code if code is not None else self.code(),
                           approver=approver, now=now)

    def code(self):
        return self.proposal["fingerprint"][:8]

    def fresh(self, postings=None, filter_version=FILTER_VERSION, profile=PROFILE, unverified=()):
        items = self.postings if postings is None else postings

        def fetch_boards(boards, now):
            return {"postings": {gate.posting_key(p): copy.deepcopy(p) for p in items}, "sources": [],
                    "unverified": list(unverified), "run_dir": "fixture", "filter_version": filter_version,
                    "profile_sha256": profile}
        return fetch_boards

    def use(self, now=DECIDED + timedelta(minutes=10), fresh=None, pause=None):
        return gate.use(self.folder, now, fetch_boards=fresh or self.fresh(), queue_root=self.queue,
                        pause_before_close=pause)

    def forge(self, **changes):
        """Replace the recorded decision with an edited copy, as a hand-edited or forged record would be."""
        path = self.folder / "decision.json"
        decision = gate.read_json(path)
        for key, value in changes.items():
            if value is KeyError:
                decision.pop(key, None)
            else:
                decision[key] = value
        path.unlink()
        path.write_text(json.dumps(decision), encoding="utf-8")
        return decision

    def queue_files(self):
        return sorted(p.name for p in self.queue.glob("queue.v*.json")) if self.queue.exists() else []

    def close(self):
        self._tmp.cleanup()


class GateCases(unittest.TestCase):

    def flow(self, *args, **kwargs):
        f = Flow(*args, **kwargs)
        self.addCleanup(f.close)
        return f

    def ready(self, **kwargs):
        f = self.flow(**kwargs)
        f.review()
        f.decide()
        return f

    def assertRefused(self, result, why_part=None):
        self.assertEqual(result["status"], "refused", result)
        if why_part:
            self.assertIn(why_part, result["why"] + " " + " ".join(result["reasons"]))

    def assertNothingWritten(self, f):
        self.assertEqual(f.queue_files(), [])
        self.assertFalse((f.folder / "closed.json").exists())

    def assertCancelled(self, f):
        """Rule 3: no queue is written and the yes stops counting for good (the decision is closed by cancel)."""
        self.assertEqual(f.queue_files(), [])
        self.assertTrue((f.folder / "closed.json").exists(), "the decision was not closed by cancel")
        self.assertEqual(gate.read_json(f.folder / "closed.json")["by"], "cancel")

    # G1
    def test_g1_the_exact_proposal_and_a_valid_decision_used_once_write_the_queue(self):
        f = self.ready()
        result = f.use()
        self.assertEqual(result["status"], "used")
        self.assertEqual(f.queue_files(), ["queue.v1.json"])
        queue = gate.read_json(f.queue / "queue.v1.json")
        self.assertEqual([gate.posting_key(p) for p in queue["postings"]], [gate.posting_key(p) for p in f.postings])
        self.assertEqual(queue["fingerprint"], f.proposal["fingerprint"])
        self.assertEqual(gate.read_json(f.folder / "closed.json")["by"], "use")

    # G2
    def test_g2_the_same_proposal_with_keys_in_another_order_has_the_same_fingerprint(self):
        bound = self.flow().proposal["bound"]

        def reverse(value):
            if isinstance(value, dict):
                return {k: reverse(value[k]) for k in reversed(list(value))}
            return value
        reordered = reverse(copy.deepcopy(bound))
        reordered["target"]["postings"].reverse()
        for item in reordered["target"]["postings"]:
            item["locations"].reverse()
        self.assertEqual(gate.fingerprint(bound), gate.fingerprint(reordered))

    # G3
    def test_g3_a_description_changed_after_the_decision_refuses_and_names_the_posting_and_field(self):
        f = self.ready()
        changed = copy.deepcopy(f.postings)
        changed[1]["description"] += " Now also on call every weekend."
        result = f.use(fresh=f.fresh(changed))
        self.assertRefused(result, "changed after the decision")
        self.assertEqual(result["changes"], [{"posting": "ashby:openai:fixture-2", "board": "ashby:openai",
                                              "change": "changed", "fields": ["description"]}])
        self.assertCancelled(f)
        self.assertEqual(len(list((f.folder / "attempts").glob("*-refused.json"))), 1)
        self.assertRefused(f.use(fresh=f.fresh()), "already closed by cancel")  # the text changing back is no help

    # G4
    def test_g4_a_posting_gone_from_the_fresh_answer_refuses_and_names_it(self):
        f = self.ready()
        result = f.use(fresh=f.fresh(f.postings[:1] + f.postings[2:]))
        self.assertRefused(result)
        self.assertEqual([c["posting"] for c in result["changes"]], ["ashby:openai:fixture-2"])
        self.assertIn("gone", result["changes"][0]["change"])
        self.assertCancelled(f)

    # G5
    def test_g5_a_posting_reposted_under_a_new_id_refuses(self):
        f = self.ready()
        reposted = copy.deepcopy(f.postings)
        reposted[1]["id"] = "fixture-2-reposted"
        result = f.use(fresh=f.fresh(reposted))
        self.assertRefused(result)
        self.assertIn("gone", result["changes"][0]["change"])
        self.assertCancelled(f)

    # G6
    def test_g6_an_extra_key_inside_bound_changes_the_fingerprint_and_use_is_refused(self):
        f = self.ready()
        bound = copy.deepcopy(f.proposal["bound"])
        bound["environment"] = "production"
        self.assertNotEqual(gate.fingerprint(bound), f.proposal["fingerprint"])
        edited = gate.read_json(f.folder / "proposal.json")
        edited["bound"]["environment"] = "production"
        (f.folder / "proposal.json").unlink()
        (f.folder / "proposal.json").write_text(json.dumps(edited), encoding="utf-8")
        self.assertRefused(f.use(), "stored fingerprint does not match")
        self.assertNothingWritten(f)

    # G7
    def test_g7_an_outcome_that_is_not_exactly_one_of_the_four_words_makes_the_record_invalid(self):
        for bad in ("yes", "Approve", "approved", True, "", "APPROVE", " approve"):
            with self.subTest(outcome=bad):
                f = self.flow()
                f.review()
                with self.assertRaises(Refused):  # decide never records it
                    f.decide([outcome(p, kind=bad) for p in f.postings])
                f.decide()
                good = gate.read_json(f.folder / "decision.json")
                forged = copy.deepcopy(good["outcomes"])
                forged[0]["outcome"] = bad
                f.forge(outcomes=forged)
                self.assertRefused(f.use(), "is not one of")
                self.assertNothingWritten(f)

    # G8
    def test_g8_an_approver_other_than_aravind_blank_or_missing_is_refused(self):
        for bad in ("jane", "", "Aravind", None, KeyError):
            with self.subTest(approver=bad):
                f = self.flow()
                f.review()
                if isinstance(bad, str):
                    with self.assertRaises(Refused):
                        f.decide(approver=bad)
                f.decide()
                f.forge(approver=bad)
                self.assertRefused(f.use())
                self.assertNothingWritten(f)

    # G9
    def test_g9_a_wrong_confirmation_code_is_refused(self):
        f = self.flow()
        f.review()
        wrong = "00000000" if f.code() != "00000000" else "11111111"
        with self.assertRaises(Refused):
            f.decide(code=wrong)
        f.decide()
        f.forge(confirmation=wrong)
        self.assertRefused(f.use(), "confirmation code")
        self.assertNothingWritten(f)

    # G10
    def test_g10_use_at_exactly_expires_at_is_refused_and_one_second_before_is_allowed(self):
        expires = DECIDED + timedelta(hours=24)
        late = self.ready()
        self.assertRefused(late.use(now=expires), "expired")
        self.assertNothingWritten(late)
        in_time = self.ready()
        self.assertEqual(in_time.use(now=expires - timedelta(seconds=1))["status"], "used")

    # G11
    def test_g11_a_second_use_of_the_same_decision_is_refused(self):
        f = self.ready()
        self.assertEqual(f.use()["status"], "used")
        self.assertRefused(f.use(now=DECIDED + timedelta(minutes=40)), "already closed")
        self.assertEqual(f.queue_files(), ["queue.v1.json"])

    # G12
    def test_g12_two_uses_at_the_same_moment_from_two_processes_write_the_queue_once(self):
        f = self.ready()
        work = Path(f._tmp.name)
        (work / "fresh.json").write_text(json.dumps(f.postings), encoding="utf-8")
        spawn = multiprocessing.get_context("spawn")
        both_checked = spawn.Barrier(2, timeout=60)  # both have passed every check and wait just before closing
        results = [work / "result-1.txt", work / "result-2.txt"]
        workers = [spawn.Process(target=_use_in_another_process,
                                 args=(str(f.folder), str(f.queue), str(work / "fresh.json"),
                                       gate.utc_text(DECIDED + timedelta(minutes=10)), both_checked, str(result)))
                   for result in results]
        for worker in workers:
            worker.start()
        for worker in workers:
            worker.join(timeout=120)
        said = sorted(r.read_text(encoding="utf-8") if r.exists() else "no result" for r in results)
        self.assertEqual((said, f.queue_files()),
                         (["refused: the decision was closed by another use or a revocation at the same moment",
                           "used: every check held"], ["queue.v1.json"]))
        self.assertEqual(gate.read_json(f.folder / "closed.json")["by"], "use")

    # G13
    def test_g13_revoked_before_use_refuses_the_use_and_revoked_after_use_refuses_the_revocation(self):
        before = self.ready()
        gate.revoke(before.folder, reason="FIXTURE: changed my mind", approver="aravind",
                    now=DECIDED + timedelta(minutes=5))
        self.assertRefused(before.use(), "closed by revoke")
        self.assertEqual(before.queue_files(), [])
        self.assertEqual(gate.read_json(before.folder / "closed.json")["by"], "revoke")
        after = self.ready()
        self.assertEqual(after.use()["status"], "used")
        with self.assertRaises(Refused):
            gate.revoke(after.folder, reason="FIXTURE: too late", approver="aravind",
                        now=DECIDED + timedelta(minutes=50))
        with self.assertRaises(Refused):  # rule 2: only I may revoke
            gate.revoke(self.ready().folder, reason="FIXTURE", approver="jane", now=DECIDED)

    # G14
    def test_g14_a_proposal_of_six_postings_is_refused_and_five_is_allowed(self):
        with self.assertRaises(Refused):
            gate.new_proposal([posting(i) for i in range(1, 7)], filter_version=FILTER_VERSION,
                              profile_sha256=PROFILE, answers_from={}, now=T0)
        five = gate.new_proposal([posting(i) for i in range(1, 6)], filter_version=FILTER_VERSION,
                                 profile_sha256=PROFILE, answers_from={}, now=T0)
        self.assertEqual(len(five["bound"]["target"]["postings"]), 5)

    def test_g14_from_version_1_3_four_postings_are_refused_and_three_allowed(self):
        start = gate.parse_utc(gate.BUDGET_FROM)
        with self.assertRaises(Refused):
            gate.new_proposal([posting(i) for i in range(1, 5)], filter_version=FILTER_VERSION,
                              profile_sha256=PROFILE, answers_from={}, now=start)
        three = gate.new_proposal([posting(i) for i in range(1, 4)], filter_version=FILTER_VERSION,
                                  profile_sha256=PROFILE, answers_from={}, now=start)
        self.assertIn("within the top 3 postings", three["bound"]["reason"])
        self.assertEqual(gate.budget_at(start - timedelta(seconds=1)), 5)  # made under 1.2, held to its 5
        old = gate.new_proposal([posting(i) for i in range(1, 6)], filter_version=FILTER_VERSION,
                                profile_sha256=PROFILE, answers_from={}, now=start - timedelta(seconds=1))
        self.assertEqual(gate.proposal_problems(old), [])  # still valid when read back later

    # G15
    def test_g15_a_proposal_missing_rollback_or_with_an_empty_field_is_refused_before_review(self):
        for field, value in (("rollback", KeyError), ("reason", ""), ("effects", "   "), ("evidence", {})):
            with self.subTest(field=field):
                f = self.flow()
                edited = gate.read_json(f.folder / "proposal.json")
                if value is KeyError:
                    del edited["bound"][field]
                else:
                    edited["bound"][field] = value
                edited["fingerprint"] = gate.fingerprint(edited["bound"])
                self.assertIn(f"the {field} field is missing or empty", gate.proposal_problems(edited))
                (f.folder / "proposal.json").unlink()
                (f.folder / "proposal.json").write_text(json.dumps(edited), encoding="utf-8")
                with self.assertRaises(Refused):
                    f.review()

    # G16
    def test_g16_a_cannot_tell_flag_passes_the_structure_check_shows_on_the_page_and_never_approves_itself(self):
        flagged = posting(1, locations=["Remote"])
        display = {"postings": [{"key": gate.posting_key(flagged), "rank": 1, "score": 50,
                                 "flags": [{"rule": "R2", "why": "the location is missing or unclear", "penalty": -10}]}]}
        f = self.flow(postings=[flagged], display=display)
        self.assertEqual(gate.proposal_problems(f.proposal), [])
        page = f.review()["page"].read_text(encoding="utf-8")
        self.assertIn("R2: the location is missing or unclear", page)
        self.assertFalse((f.folder / "decision.json").exists())  # nothing is decided until I decide
        f.decide([outcome(flagged, kind="defer", reason="FIXTURE: check US-remote eligibility first")])
        result = f.use()
        self.assertEqual((result["status"], result["approved"]), ("used", 0))
        self.assertEqual(f.queue_files(), [])

    # G17
    def test_g17_a_new_filter_version_between_decision_and_use_refuses(self):
        f = self.ready()
        result = f.use(fresh=f.fresh(filter_version="1.2"))
        self.assertRefused(result)
        self.assertIn("FILTER.md's version changed", [c["change"] for c in result["changes"]])
        self.assertCancelled(f)

    # G18
    def test_g18_a_changed_profile_between_decision_and_use_refuses(self):
        f = self.ready()
        result = f.use(fresh=f.fresh(profile="b" * 64))
        self.assertRefused(result)
        self.assertIn("Jane's profile changed", [c["change"] for c in result["changes"]])
        self.assertCancelled(f)

    # G19
    def test_g19_only_scores_ranks_or_order_changing_does_not_cancel(self):
        items = [posting(i) for i in (1, 2, 3)]
        first = gate.new_proposal(items, filter_version=FILTER_VERSION, profile_sha256=PROFILE, answers_from={},
                                  now=T0, display={"postings": [{"key": gate.posting_key(p), "rank": i, "score": 70}
                                                                for i, p in enumerate(items, 1)]})
        second = gate.new_proposal(list(reversed(items)), filter_version=FILTER_VERSION, profile_sha256=PROFILE,
                                   answers_from={}, now=T0 + timedelta(hours=1),
                                   display={"postings": [{"key": gate.posting_key(p), "rank": 4 - i, "score": 55}
                                                         for i, p in enumerate(items, 1)]})
        self.assertEqual(first["fingerprint"], second["fingerprint"])
        f = self.ready()
        self.assertEqual(f.use(fresh=f.fresh(list(reversed(f.postings))))["status"], "used")

    # G20
    def test_g20_formatting_only_changes_and_location_order_do_not_cancel(self):
        f = self.ready()
        reformatted = copy.deepcopy(f.postings)
        reformatted[0]["description"] = "  FIXTURE posting 1.\n\n\tBuild   backend services in Python.  "
        reformatted[0]["title"] = "Software  Engineer,\nFixture 1"
        reformatted[1]["locations"] = list(reversed(reformatted[1]["locations"]))
        self.assertEqual(f.use(fresh=f.fresh(reformatted))["status"], "used")

    def test_g20_greenhouse_tags_and_line_breaks_alone_do_not_change_a_posting(self):
        def answer(content, updated):
            job = {"id": 4242, "title": "Backend Engineer - FIXTURE", "absolute_url": "https://jobs.example/4242",
                   "location": {"name": "San Mateo, CA"}, "content": content, "updated_at": updated,
                   "first_published": "2026-11-01T00:00:00-07:00",
                   "metadata": [{"name": "Employment Type", "value": "Full-time"}]}
            raw = providers.read("greenhouse", 200, json.dumps({"jobs": [job]}).encode("utf-8"))[0]
            return gate.bound_posting("greenhouse", "verkada", raw)
        plain = answer("&lt;p&gt;Build backend services.&lt;/p&gt;&lt;p&gt;Python.&lt;/p&gt;", "2026-12-01T10:00:00Z")
        styled = answer("&lt;div&gt;Build &lt;strong&gt;backend&lt;/strong&gt; services.&lt;/div&gt;&lt;br/&gt;"
                        "&lt;ul&gt;&lt;li&gt;Python.&lt;/li&gt;&lt;/ul&gt;", "2026-12-01T10:00:00Z")
        self.assertEqual(gate.posting_hash(plain), gate.posting_hash(styled))
        self.assertEqual(plain["employment_type"], "FullTime")

    # G21
    def test_g21_only_the_boards_updated_time_changing_does_not_change_a_posting(self):
        def answer(updated):
            job = {"id": 4242, "title": "Backend Engineer - FIXTURE", "absolute_url": "https://jobs.example/4242",
                   "location": {"name": "San Mateo, CA"}, "content": "&lt;p&gt;Build backend services.&lt;/p&gt;",
                   "updated_at": updated, "metadata": []}
            raw = providers.read("greenhouse", 200, json.dumps({"jobs": [job]}).encode("utf-8"))[0]
            return gate.bound_posting("greenhouse", "verkada", raw)
        self.assertEqual(gate.posting_hash(answer("2026-12-01T10:00:00Z")),
                         gate.posting_hash(answer("2026-12-08T09:30:00Z")))

    # G22
    def test_g22_a_board_that_cannot_be_verified_at_use_means_not_yet_and_the_decision_stays_open(self):
        f = self.ready()
        result = f.use(fresh=f.fresh(unverified=[{"board": "ashby:openai", "why": "FIXTURE: HTTP 503 twice"}]))
        self.assertEqual(result["status"], "not_yet")
        self.assertNothingWritten(f)
        self.assertEqual(f.use(now=DECIDED + timedelta(hours=2))["status"], "used")

    # G23
    def test_g23_a_time_in_the_record_without_a_zone_makes_it_invalid(self):
        f = self.ready()
        decided = gate.read_json(f.folder / "decision.json")["decided_at"]
        f.forge(decided_at=decided.rstrip("Z"))
        self.assertRefused(f.use(), "decided_at")
        self.assertNothingWritten(f)
        with self.assertRaises(BrokenInput):
            gate.utc_text(datetime(2026, 12, 7, 23, 0, 0))  # a naive time is never written

    # G24
    def test_g24_more_than_fifteen_waiting_pauses_intake_and_nothing_new_joins(self):
        records = [{"_key": f"ashby:openai:fixture-{n}", "id": f"fixture-{n}", "title": f"Fixture {n}",
                    "score": 90 - n, "publishedAt": None, "fate": "kept"} for n in range(1, 19)]
        current = {"records": records, "chosen": {"top": records},
                   "postings": {r["_key"]: posting(int(r["id"].split("-")[1])) for r in records}}

        def earlier(listed):  # an undecided earlier proposal, saved: the first 5 proposed, the rest listed as waiting
            tmp = tempfile.TemporaryDirectory()
            self.addCleanup(tmp.cleanup)
            root = Path(tmp.name)
            proposal = gate.new_proposal([posting(n) for n in listed[:5]], filter_version=FILTER_VERSION,
                                         profile_sha256=PROFILE, answers_from={"ashby:openai": "2026-12-07T000000Z"},
                                         now=T0 - timedelta(hours=1),
                                         display={"waiting": [f"ashby:openai:fixture-{n}" for n in listed[5:]]})
            gate.save_proposal(proposal, root)
            return gate.history(root)
        waiting, paused = gate.waiting_pool(current, earlier(range(1, 17)), T0)  # 16 on the waiting list
        self.assertTrue(paused)
        self.assertEqual([r["_key"] for r in waiting], [f"ashby:openai:fixture-{n}" for n in range(1, 17)])
        open_pool, open_paused = gate.waiting_pool(current, earlier(range(1, 16)), T0)  # 15 on the list
        self.assertFalse(open_paused)
        self.assertEqual(len(open_pool), 18)  # postings 16 to 18 join the list


class ProposeAndWait(unittest.TestCase):
    """Rule 5 end to end on fixtures: at most 5 proposed, the rest wait in rank order; a deferral comes back."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name) / "approvals"
        self.records = [{"_key": f"ashby:openai:fixture-{n}", "id": f"fixture-{n}", "title": f"Fixture {n}",
                         "score": 80 - n, "publishedAt": None, "fate": "kept", "score_terms": [], "cautions": [],
                         "flags": []} for n in range(1, 9)]
        self.current = {"records": self.records, "chosen": {"top": self.records},
                        "postings": {r["_key"]: posting(int(r["id"].split("-")[1])) for r in self.records},
                        "filter_version": FILTER_VERSION, "profile_sha256": PROFILE,
                        "sources": [{"system": "ashby", "name": "openai", "run": "fixture-run", "file": None,
                                     "sha256": None}]}

    def test_five_are_proposed_in_rank_order_and_three_wait(self):
        made = gate.propose(T0, current=self.current, approvals_root=self.root)
        keys = [gate.posting_key(p) for p in made["proposal"]["bound"]["target"]["postings"]]
        self.assertEqual(sorted(keys), [f"ashby:openai:fixture-{n}" for n in range(1, 6)])
        self.assertEqual(made["proposal"]["display"]["waiting"], [f"ashby:openai:fixture-{n}" for n in (6, 7, 8)])
        self.assertFalse(made["intake_paused"])

    def test_a_deferred_posting_waits_again_and_refused_or_queued_ones_do_not_come_back(self):
        made = gate.propose(T0, current=self.current, approvals_root=self.root)
        folder = made["folder"]
        gate.review(folder, T0)
        items = made["proposal"]["bound"]["target"]["postings"]
        kinds = {"fixture-1": "approve", "fixture-2": "refuse", "fixture-3": "defer", "fixture-4": "escalate",
                 "fixture-5": "approve"}
        outcomes = [outcome(p, kind=kinds[p["id"]], **({"escalated_to": "FIXTURE: the employer's recruiting team"}
                                                      if kinds[p["id"]] == "escalate" else {})) for p in items]
        gate.decide(folder, outcomes, confirmation=made["proposal"]["fingerprint"][:8], approver="aravind",
                    now=DECIDED)
        queue = Path(self._tmp.name) / "queue"
        used = gate.use(folder, DECIDED + timedelta(minutes=5), queue_root=queue,
                        fetch_boards=lambda boards, now: {"postings": {gate.posting_key(p): p for p in items},
                                                          "unverified": [], "sources": [], "run_dir": "fixture",
                                                          "filter_version": FILTER_VERSION,
                                                          "profile_sha256": PROFILE})
        self.assertEqual(used["approved"], 2)
        later = gate.propose(DECIDED + timedelta(hours=1), current=self.current, approvals_root=self.root)
        keys = sorted(gate.posting_key(p) for p in later["proposal"]["bound"]["target"]["postings"])
        self.assertEqual(keys, sorted(f"ashby:openai:fixture-{n}" for n in (3, 6, 7, 8)))
        report = gate.status_report(gate.history(self.root), DECIDED + timedelta(hours=1))
        self.assertEqual(report["outcomes"], {"approve": 2, "refuse": 1, "defer": 1, "escalate": 1})
        self.assertEqual(report["held_escalations"], [{"posting": "ashby:openai:fixture-4",
                                                       "waits_for": "FIXTURE: the employer's recruiting team"}])

    def _fetch(self, postings):
        return lambda boards, now: {"postings": {gate.posting_key(p): copy.deepcopy(p) for p in postings},
                                    "unverified": [], "sources": [], "run_dir": "fixture",
                                    "filter_version": FILTER_VERSION, "profile_sha256": PROFILE}

    def _decide_mixed(self):
        """Propose fixtures 1 to 5 and decide them: approve, refuse, defer, escalate, approve."""
        made = gate.propose(T0, current=self.current, approvals_root=self.root)
        gate.review(made["folder"], T0)
        items = made["proposal"]["bound"]["target"]["postings"]
        kinds = {"fixture-1": "approve", "fixture-2": "refuse", "fixture-3": "defer", "fixture-4": "escalate",
                 "fixture-5": "approve"}
        outcomes = [outcome(p, kind=kinds[p["id"]], **({"escalated_to": "FIXTURE: the employer's recruiting team"}
                                                      if kinds[p["id"]] == "escalate" else {})) for p in items]
        gate.decide(made["folder"], outcomes, confirmation=made["proposal"]["fingerprint"][:8], approver="aravind",
                    now=DECIDED)
        return made, items

    def _proposed(self, now, current=None):
        later = gate.propose(now, current=current or self.current, approvals_root=self.root)
        return later, sorted(gate.posting_key(p) for p in later["proposal"]["bound"]["target"]["postings"])

    def test_a_cancelled_decision_comes_back_whole_and_the_page_marks_what_changed(self):
        made, items = self._decide_mixed()
        changed = copy.deepcopy(self.current)
        changed["postings"]["ashby:openai:fixture-1"]["description"] += " FIXTURE: the text changed."
        result = gate.use(made["folder"], DECIDED + timedelta(minutes=5), queue_root=Path(self._tmp.name) / "queue",
                          fetch_boards=self._fetch([changed["postings"][gate.posting_key(p)] for p in items]))
        self.assertEqual(result["status"], "refused")
        later, keys = self._proposed(DECIDED + timedelta(hours=1), current=changed)
        self.assertEqual(keys, [f"ashby:openai:fixture-{n}" for n in range(1, 6)])  # the refusal and escalation too
        page = gate.review(later["folder"], DECIDED + timedelta(hours=1))["page"].read_text(encoding="utf-8")
        self.assertEqual(page.count("**Since your last review:** changed: description"), 1)
        self.assertEqual(page.count("**Since your last review:** unchanged"), 4)

    def test_a_revoked_decision_comes_back_whole(self):
        made, _ = self._decide_mixed()
        gate.revoke(made["folder"], reason="FIXTURE: I approved the wrong posting", approver="aravind",
                    now=DECIDED + timedelta(minutes=1))
        _, keys = self._proposed(DECIDED + timedelta(hours=1))
        self.assertEqual(keys, [f"ashby:openai:fixture-{n}" for n in range(1, 6)])

    def test_an_open_yes_is_not_proposed_twice_and_an_unused_one_waits_again_once_it_expires(self):
        made = gate.propose(T0, current=self.current, approvals_root=self.root)
        gate.review(made["folder"], T0)
        gate.decide(made["folder"], [outcome(p) for p in made["proposal"]["bound"]["target"]["postings"]],
                    confirmation=made["proposal"]["fingerprint"][:8], approver="aravind", now=DECIDED)
        _, open_keys = self._proposed(DECIDED + timedelta(hours=1))
        self.assertEqual(open_keys, [f"ashby:openai:fixture-{n}" for n in (6, 7, 8)])
        _, after_keys = self._proposed(DECIDED + timedelta(hours=24))
        self.assertEqual(after_keys, [f"ashby:openai:fixture-{n}" for n in range(1, 6)])
        report = gate.status_report(gate.history(self.root), DECIDED + timedelta(hours=24))
        self.assertEqual(sorted(report["postings_by_status"]["expired"]),
                         [f"ashby:openai:fixture-{n}" for n in range(1, 6)])

    def test_the_review_page_marks_a_posting_changed_since_my_last_review(self):
        first = gate.propose(T0, current=self.current, approvals_root=self.root)
        gate.review(first["folder"], T0)
        items = first["proposal"]["bound"]["target"]["postings"]
        gate.decide(first["folder"], [outcome(p, kind="defer") for p in items],
                    confirmation=first["proposal"]["fingerprint"][:8], approver="aravind", now=DECIDED)
        changed = copy.deepcopy(self.current)
        changed["postings"]["ashby:openai:fixture-1"]["description"] += " FIXTURE: the text changed."
        second = gate.propose(DECIDED + timedelta(hours=1), current=changed, approvals_root=self.root)
        page = gate.review(second["folder"], DECIDED + timedelta(hours=1))["page"].read_text(encoding="utf-8")
        self.assertIn("**Since your last review:** changed: description", page)
        self.assertIn("**Since your last review:** unchanged", page)


class DecisionRecord(unittest.TestCase):

    def test_decide_refuses_when_the_review_page_changed_after_it_was_shown(self):
        f = Flow()
        self.addCleanup(f.close)
        f.review()
        with open(f.folder / "REVIEW.md", "a", encoding="utf-8") as page:
            page.write("\nFIXTURE: an edit after the page was shown\n")
        with self.assertRaises(Refused):
            f.decide()

    def test_a_decision_is_written_once_and_records_the_measured_review_time(self):
        f = Flow()
        self.addCleanup(f.close)
        f.review(now=T0)
        made = f.decide(now=T0 + timedelta(minutes=27, seconds=30))
        self.assertEqual(made["review_seconds"], 27 * 60 + 30)
        self.assertEqual(made["decision"]["expires_at"], "2026-12-08T23:27:30Z")
        with self.assertRaises(Refused):
            f.decide(now=T0 + timedelta(minutes=40))

    def test_the_review_page_starts_with_action_target_effects_and_rollback_and_selects_nothing(self):
        f = Flow()
        self.addCleanup(f.close)
        page = f.review()["page"].read_text(encoding="utf-8")
        head = page.split("## 1.")[0]
        for label in ("**Action:**", "**Target:**", "**Effects:**", "**Rollback limit:**", "**Confirmation code:**"):
            self.assertIn(label, head)
        self.assertIn(f.code(), head)
        self.assertNotIn("[x]", page.lower())
        for word in ("urgent", "hurry", "act now", "expires soon"):
            self.assertNotIn(word, page.lower())

    def test_an_expires_at_that_is_not_exactly_24_hours_after_the_decision_is_invalid(self):
        f = Flow()
        self.addCleanup(f.close)
        f.review()
        f.decide()
        f.forge(expires_at="2026-12-09T23:20:00Z")  # 48 hours
        result = f.use(now=DECIDED + timedelta(hours=30))
        self.assertEqual(result["status"], "refused")
        self.assertIn("exactly 24 hours", " ".join(result["reasons"]))
        self.assertEqual(f.queue_files(), [])

    def test_an_extra_key_in_the_decision_record_makes_it_invalid(self):
        f = Flow()
        self.addCleanup(f.close)
        f.review()
        f.decide()
        f.forge(note="FIXTURE: an extra key")
        result = f.use()
        self.assertEqual(result["status"], "refused")
        self.assertIn("extra ['note']", " ".join(result["reasons"]))

    def test_a_decision_that_leaves_out_a_posting_names_one_twice_or_escalates_to_no_one_is_not_recorded(self):
        f = Flow()
        self.addCleanup(f.close)
        f.review()
        for bad in ([outcome(p) for p in f.postings[:2]],
                    [outcome(p) for p in f.postings] + [outcome(f.postings[0])],
                    [outcome(p) for p in f.postings[:2]] + [outcome(posting(9))],
                    [outcome(p, kind="escalate") for p in f.postings],
                    [outcome(p, kind="escalate", escalated_to="  ") for p in f.postings],
                    [outcome(p, reason=" ") for p in f.postings]):
            with self.subTest(outcomes=[o["outcome"] + ":" + o["id"] for o in bad]), self.assertRaises(Refused):
                f.decide(bad)
        self.assertFalse((f.folder / "decision.json").exists())

    def test_the_review_page_links_each_piece_of_evidence_to_its_file(self):
        display = {"sources": [{"board": "ashby:openai", "run": "2026-12-07T230000Z", "sha256": "c" * 64,
                                "file": "runs/2026-12-07T230000Z/boards/ashby-openai/attempt-1.json.gz"}]}
        f = Flow(display=display)
        self.addCleanup(f.close)
        page = f.review()["page"].read_text(encoding="utf-8")
        for link in ("[FILTER.md](", "[persona/jane-doe.json](",
                     "[runs/2026-12-07T230000Z/boards/ashby-openai/attempt-1.json.gz]("):
            self.assertIn(link, page)
        self.assertIn("c" * 64, page)

    def test_a_proposal_file_with_a_duplicate_key_is_refused_when_read(self):
        f = Flow()
        self.addCleanup(f.close)
        text = (f.folder / "proposal.json").read_text(encoding="utf-8")
        (f.folder / "proposal.json").unlink()
        (f.folder / "proposal.json").write_text(text.replace('"format":', '"format": "x", "format":', 1),
                                                encoding="utf-8")
        with self.assertRaises(BrokenInput):
            gate.read_json(f.folder / "proposal.json")

    def test_a_float_inside_bound_is_refused(self):
        f = Flow()
        self.addCleanup(f.close)
        bound = copy.deepcopy(f.proposal["bound"])
        bound["evidence"]["score"] = 70.5
        with self.assertRaises(BrokenInput):
            gate.fingerprint(bound)


class QueueVersions(unittest.TestCase):

    def test_a_second_decision_writes_a_new_version_that_keeps_the_first_and_adds_no_duplicate(self):
        f = Flow(postings=[posting(1), posting(2)])
        self.addCleanup(f.close)
        f.review()
        f.decide()
        self.assertEqual(f.use()["status"], "used")
        later = T0 + timedelta(hours=1)
        second = gate.new_proposal([posting(2), posting(3)], filter_version=FILTER_VERSION, profile_sha256=PROFILE,
                                   answers_from={}, now=later)
        folder = gate.save_proposal(second, f.approvals)
        gate.review(folder, later)
        gate.decide(folder, [outcome(posting(2)), outcome(posting(3))], confirmation=second["fingerprint"][:8],
                    approver="aravind", now=later + timedelta(minutes=10))
        result = gate.use(folder, later + timedelta(minutes=20), queue_root=f.queue,
                          fetch_boards=f.fresh([posting(2), posting(3)]))
        self.assertEqual(result["status"], "used")
        self.assertEqual(f.queue_files(), ["queue.v1.json", "queue.v2.json"])
        v2 = gate.read_json(f.queue / "queue.v2.json")
        self.assertEqual((v2["previous"], v2["added"]), ("queue.v1.json", ["ashby:openai:fixture-3"]))
        self.assertEqual([gate.posting_key(p) for p in v2["postings"]],
                         ["ashby:openai:fixture-1", "ashby:openai:fixture-2", "ashby:openai:fixture-3"])


class Revocation(unittest.TestCase):

    def test_a_revocation_needs_a_reason_and_is_written_down_with_the_time(self):
        f = Flow()
        self.addCleanup(f.close)
        f.review()
        f.decide()
        for blank in ("", "   ", None):
            with self.subTest(reason=blank), self.assertRaises(Refused):
                gate.revoke(f.folder, reason=blank, approver="aravind", now=DECIDED)
        record = gate.revoke(f.folder, reason="FIXTURE: wrong posting", approver="aravind",
                             now=DECIDED + timedelta(minutes=3))
        self.assertEqual((record["by"], record["revoked_by"], record["revoked_at"]),
                         ("revoke", "aravind", "2026-12-07T23:23:00Z"))


class FreshFetch(unittest.TestCase):
    """fetch_fresh with a fake board: the answer is saved like every run's, and a 503 makes the board unverified."""

    def test_the_fresh_answer_is_saved_and_rebuilt_and_an_error_answer_is_unverified(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        repo = Path(tmp.name)
        (repo / "js5" / "runs").mkdir(parents=True)
        job = {"id": "fixture-1", "title": "Software Engineer, Fixture 1", "jobUrl": "https://jobs.example/1",
               "location": "San Francisco", "employmentType": "FullTime", "descriptionPlain": "FIXTURE text."}

        class Reply:
            def __init__(self, url, status, body):
                self.url, self.status, self.body = url, status, body
                self.received_at, self.headers = "2026-12-07T23:30:00Z", {}

        def get(url):
            if "ashbyhq" in url:
                return Reply(url, 200, json.dumps({"jobs": [job]}).encode("utf-8"))
            return Reply(url, 503, b"")
        files = gate.gate_files(repo)
        from job_agent import filter as flt
        with self.assertRaises(Refused):  # the gate never writes into runs/, where JS3 and JS4 read
            gate.fetch_fresh(["ashby:openai"], T0, runs_root=repo / "runs", get=get, files=files)
        limits = run_gate.Budgets()
        too_many = [f"ashby:fixture{n}" for n in range(min(limits.boards, limits.requests) + 1)]
        with self.assertRaises(Refused):  # GATE.md's budgets hold at use too
            gate.fetch_fresh(too_many, T0, runs_root=repo / "js5" / "runs", get=get, files=files)
        self.assertEqual(list((repo / "js5" / "runs").iterdir()), [])  # refused before any request or folder
        fresh = gate.fetch_fresh(["ashby:openai", "greenhouse:verkada"], T0, runs_root=repo / "js5" / "runs",
                                 get=get, files=files, rules_path=flt.FILTER_MD, profile_path=flt.JANE)
        self.assertEqual(list(fresh["postings"]), ["ashby:openai:fixture-1"])
        self.assertEqual([u["board"] for u in fresh["unverified"]], ["greenhouse:verkada"])
        saved = list((repo / "js5" / "runs").glob("*-gate-use/boards/ashby-openai/attempt-1.json.gz"))
        self.assertEqual(len(saved), 1)
        self.assertEqual(json.loads(gzip.decompress(saved[0].read_bytes()))["jobs"][0]["id"], "fixture-1")


if __name__ == "__main__":
    unittest.main()
