"""S5's liveness lookup (agent/lookup.py; CONTRACT.md v0.13 items 1-3; GATE.md v0.4 §2).

Offline: the tool layer's _send is replaced by a scripted fake and any socket fails the test,
as in test_loop.py. Every board body, id and sealed list here is constructed; none comes from
a saved board response or from vault/.
"""

import hashlib
import io
import json
import socket
import tempfile
import unittest
import urllib.error
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

import support  # noqa: F401  (puts the project folder on sys.path)

from agent import tool_layer
from agent.config import Board
from agent.errors import Refusal
from agent.lookup import (CONTROL_FAILED, DISPUTED, FAKE_ID, FOUND, LIST_ONLY, MAX_LOOKUPS, NO_ANSWER, NOT_FOUND,
                          SUPPORTED, UNCHECKED, Lookups, check_liveness, classify_lookup, lookup_url, parse_sealed)
from agent.policy import Policy
from agent.tool_layer import FetchResult, ToolLayer

BASE = datetime(2026, 11, 27, 12, 0, 0, tzinfo=timezone.utc)
STRIPE, DUOLINGO = Board("greenhouse", "stripe"), Board("greenhouse", "duolingo")
NOTION = Board("ashby", "notion")
BOARDS = (STRIPE, NOTION, DUOLINGO)  # config order: the first Greenhouse board is stripe
USER_AGENT = "js2-loop-tools-diff/0.7 (INFO 7375 course project)"


def job_body(posting_id):
    """A constructed single-posting body: the only field the lookup reads is id."""
    return json.dumps({"id": int(posting_id), "title": "Constructed posting"}).encode()


class _Response:
    def __init__(self, code, body, headers):
        self.status, self._body, self.headers = code, body, headers

    def read(self):
        return self._body

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


class LookupCase(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        (self.root / "evidence").mkdir()
        self.script, self.sent = {}, []
        for patcher in (mock.patch.object(tool_layer, "_send", self.fake_send),
                        mock.patch.object(socket, "create_connection",
                                          mock.Mock(side_effect=AssertionError("a socket would have been opened")))):
            patcher.start()
            self.addCleanup(patcher.stop)
        self.calls = 0
        self.t, self.advance = 0.0, 0.0  # the run's clock, in seconds since the run started

    def clock(self):
        return self.t

    def now(self):
        moment = BASE + timedelta(seconds=self.calls)
        self.calls += 1
        return moment

    def fake_send(self, request, timeout):
        self.sent.append((request.full_url, request.get_header("User-agent"), timeout))
        self.t += self.advance
        steps = self.script.get(request.full_url)
        if not steps:
            raise AssertionError(f"unscripted request {request.full_url}")
        kind, *rest = steps.pop(0)
        if kind == "timeout":
            raise TimeoutError("timed out")
        if kind == "connection":
            raise urllib.error.URLError(ConnectionRefusedError(61, "Connection refused"))
        status, body = rest[0], rest[1] if len(rest) > 1 else b""
        headers = {"Content-Type": "application/json", **(rest[2] if len(rest) > 2 else {})}
        if 200 <= status < 300:
            return _Response(status, body, headers)
        raise urllib.error.HTTPError(request.full_url, status, "constructed", headers, io.BytesIO(body))

    def on(self, board, posting_id, *steps):
        self.script.setdefault(lookup_url(board.name, posting_id), []).extend(steps)

    def found(self, board, posting_id):
        self.on(board, posting_id, ("http", 200, job_body(posting_id)))

    def gone(self, board, posting_id):
        self.on(board, posting_id, ("http", 404, b'{"status": 404, "error": "Job not found"}'))

    def controls_pass(self, known="1000001"):
        self.gone(STRIPE, FAKE_ID)
        self.found(STRIPE, known)

    def lookups(self, sealed=(), budget=MAX_LOOKUPS):
        tools = ToolLayer(Policy(self.root, [(b.host, b.name) for b in BOARDS]))
        return Lookups(tools, "evidence", sealed, self.now, budget=budget, clock=self.clock, started=0.0)

    def urls_sent(self):
        return [url for url, _, _ in self.sent]


LISTS = {"greenhouse:stripe": ["1000001", "1000002", "1000003"], "greenhouse:duolingo": ["2000001"],
         "ashby:notion": ["00000000-0000-4000-8000-000000000001"]}


class LabelTests(LookupCase):
    def test_list_live_and_lookup_found_is_supported_with_evidence_saved(self):
        self.controls_pass()
        self.found(STRIPE, "1000002")
        lookups = self.lookups()
        controls, [result] = check_liveness(lookups, BOARDS, LISTS, [
            {"board": "greenhouse:stripe", "id": "1000002", "list_says": "live", "source": "constructed.json"}])
        self.assertTrue(controls.passed)
        self.assertEqual((result.label, result.lookup), (SUPPORTED, FOUND))
        sidecar = result.evidence[1]["lookup"]
        note = json.loads((self.root / "evidence" / sidecar).read_text())
        body = (self.root / "evidence" / note["file"]).read_bytes()
        self.assertEqual(note["sha256"], hashlib.sha256(body).hexdigest())
        self.assertEqual((note["status"], note["answer"], note["posting_id"]), (200, FOUND, "1000002"))
        self.assertEqual(result.evidence[0], {"list": "constructed.json"})

    def test_list_live_and_lookup_not_found_is_disputed_with_both_sides(self):
        self.controls_pass()
        self.gone(STRIPE, "1000002")
        _, [result] = check_liveness(self.lookups(), BOARDS, LISTS,
                                     [{"board": "greenhouse:stripe", "id": "1000002", "list_says": "live"}])
        self.assertEqual((result.label, result.lookup), (DISPUTED, NOT_FOUND))
        self.assertIn("the list says live, the lookup says not found", result.detail)

    def test_list_gone_and_lookup_found_is_disputed(self):
        self.controls_pass()
        self.found(DUOLINGO, "2000099")
        _, [result] = check_liveness(self.lookups(), BOARDS, LISTS,
                                     [{"board": "greenhouse:duolingo", "id": "2000099", "list_says": "gone"}])
        self.assertEqual((result.label, result.lookup), (DISPUTED, FOUND))

    def test_list_gone_and_lookup_not_found_is_supported(self):
        self.controls_pass()
        self.gone(DUOLINGO, "2000099")
        _, [result] = check_liveness(self.lookups(), BOARDS, LISTS,
                                     [{"board": "greenhouse:duolingo", "id": "2000099", "list_says": "gone"}])
        self.assertEqual(result.label, SUPPORTED)

    def test_no_answer_is_unchecked_and_never_retried(self):
        cases = {
            "1000002": [("http", 500, b"constructed")],
            "1000003": [("timeout",)],
            "1000004": [("http", 200, job_body("1000005"))],  # a 200 with a different id
            "1000006": [("http", 301, b"", {"Location": "https://example.com/elsewhere"})],
            "1000007": [("http", 200, b"<html>constructed</html>")],
            "1000008": [("connection",)],
        }
        self.controls_pass()
        for posting_id, steps in cases.items():
            self.on(STRIPE, posting_id, *steps)
        claims = [{"board": "greenhouse:stripe", "id": i, "list_says": "live"} for i in cases]
        _, results = check_liveness(self.lookups(), BOARDS, LISTS, claims)
        for result in results:
            with self.subTest(posting_id=result.posting_id):
                self.assertEqual((result.label, result.lookup), (UNCHECKED, NO_ANSWER))
                self.assertEqual(self.urls_sent().count(lookup_url("stripe", result.posting_id)), 1)
        self.assertNotIn("https://example.com/elsewhere", self.urls_sent())

    def test_a_timeout_gets_a_sidecar_and_no_body_file(self):
        self.controls_pass()
        self.on(STRIPE, "1000002", ("timeout",))
        _, [result] = check_liveness(self.lookups(), BOARDS, LISTS,
                                     [{"board": "greenhouse:stripe", "id": "1000002", "list_says": "live"}])
        note = json.loads((self.root / "evidence" / result.evidence[0]["lookup"]).read_text())
        self.assertEqual((note["file"], note["error_kind"], note["answer"]), (None, "timeout", NO_ANSWER))

    def test_ashby_is_list_only_and_sends_nothing(self):
        _, [result] = check_liveness(self.lookups(), BOARDS, LISTS, [
            {"board": "ashby:notion", "id": "00000000-0000-4000-8000-000000000001", "list_says": "live"}])
        self.assertEqual(result.label, LIST_ONLY)
        self.assertEqual(self.sent, [])

    def test_ashby_lookup_is_refused_even_when_asked_directly(self):
        with self.assertRaises(Refusal):
            self.lookups().lookup(NOTION, "00000000-0000-4000-8000-000000000001")
        self.assertEqual(self.sent, [])


class ControlTests(LookupCase):
    def test_controls_run_first_fake_then_known_live(self):
        self.controls_pass()
        self.found(DUOLINGO, "2000001")
        check_liveness(self.lookups(), BOARDS, LISTS,
                       [{"board": "greenhouse:duolingo", "id": "2000001", "list_says": "live"}])
        self.assertEqual(self.urls_sent(), [lookup_url("stripe", FAKE_ID), lookup_url("stripe", "1000001"),
                                            lookup_url("duolingo", "2000001")])

    def test_fake_id_found_fails_the_controls_and_every_greenhouse_claim_is_list_only(self):
        self.found(STRIPE, FAKE_ID)
        controls, results = check_liveness(self.lookups(), BOARDS, LISTS, [
            {"board": "greenhouse:stripe", "id": "1000002", "list_says": "live"},
            {"board": "greenhouse:duolingo", "id": "2000001", "list_says": "live"}])
        self.assertFalse(controls.passed)
        self.assertEqual([r.label for r in results], [LIST_ONLY, LIST_ONLY])
        self.assertIn(CONTROL_FAILED, results[0].detail)
        self.assertIn("fake id", results[0].detail)
        self.assertEqual(self.urls_sent(), [lookup_url("stripe", FAKE_ID)])  # the control is not re-run

    def test_known_live_not_found_fails_the_controls(self):
        self.gone(STRIPE, FAKE_ID)
        self.gone(STRIPE, "1000001")
        controls, [result] = check_liveness(self.lookups(), BOARDS, LISTS,
                                            [{"board": "greenhouse:stripe", "id": "1000002", "list_says": "live"}])
        self.assertFalse(controls.passed)
        self.assertEqual(result.label, LIST_ONLY)
        self.assertIn("known-live id", result.detail)

    def test_a_control_with_no_answer_is_a_failed_control(self):
        self.on(STRIPE, FAKE_ID, ("timeout",))
        controls, [result] = check_liveness(self.lookups(), BOARDS, LISTS,
                                            [{"board": "greenhouse:stripe", "id": "1000002", "list_says": "live"}])
        self.assertFalse(controls.passed)
        self.assertEqual(result.label, LIST_ONLY)

    def test_fake_id_in_the_list_means_the_controls_cannot_run(self):
        lists = {**LISTS, "greenhouse:stripe": ["1000001", FAKE_ID]}
        controls, [result] = check_liveness(self.lookups(), BOARDS, lists,
                                            [{"board": "greenhouse:stripe", "id": "1000001", "list_says": "live"}])
        self.assertFalse(controls.passed)
        self.assertEqual(result.label, LIST_ONLY)
        self.assertEqual(self.sent, [])

    def test_known_live_skips_sealed_ids_and_boards_without_a_list(self):
        sealed = parse_sealed("board_key\tid\tgroup\trank\n"
                              "greenhouse:duolingo\t2000001\tproduct\tconstructed\n")  # a constructed sealed list
        lists = {"greenhouse:duolingo": ["2000001", "2000002"]}  # stripe failed this run: no list
        self.gone(DUOLINGO, FAKE_ID)
        self.found(DUOLINGO, "2000002")
        controls, _ = check_liveness(self.lookups(sealed=sealed), BOARDS, lists,
                                     [{"board": "greenhouse:duolingo", "id": "2000002", "list_says": "live"}])
        self.assertTrue(controls.passed)
        self.assertEqual((controls.board, controls.known_live.posting_id), ("greenhouse:duolingo", "2000002"))
        self.assertNotIn(lookup_url("duolingo", "2000001"), self.urls_sent())

    def test_no_greenhouse_claim_runs_no_controls(self):
        controls, _ = check_liveness(self.lookups(), BOARDS, LISTS, [])
        self.assertIsNone(controls)
        self.assertEqual(self.sent, [])


class BudgetAndToolTests(LookupCase):
    def test_budget_of_twelve_counts_the_controls(self):
        self.controls_pass()
        ids = [str(1000100 + n) for n in range(11)]
        for posting_id in ids[:10]:
            self.found(STRIPE, posting_id)
        lookups = self.lookups()
        _, results = check_liveness(lookups, BOARDS, LISTS,
                                    [{"board": "greenhouse:stripe", "id": i, "list_says": "live"} for i in ids])
        self.assertEqual(len(self.sent), MAX_LOOKUPS)
        self.assertEqual(lookups.used, 12)
        self.assertEqual([r.label for r in results[:10]], [SUPPORTED] * 10)
        self.assertEqual(results[10].label, UNCHECKED)
        self.assertIn("lookup budget spent", results[10].detail)

    def test_the_same_lookup_twice_is_not_re_run(self):
        self.controls_pass()
        lookups = self.lookups()
        _, results = check_liveness(lookups, BOARDS, LISTS,
                                    [{"board": "greenhouse:stripe", "id": "1000001", "list_says": "live"}] * 2)
        self.assertEqual(self.urls_sent().count(lookup_url("stripe", "1000001")), 1)
        self.assertEqual(lookups.used, 2)
        self.assertEqual([r.label for r in results], [SUPPORTED, SUPPORTED])

    def test_honest_user_agent_ten_second_timeout_no_query(self):
        self.controls_pass()
        check_liveness(self.lookups(), BOARDS, LISTS, [])  # no claim: nothing sent
        self.assertEqual(self.sent, [])
        self.found(STRIPE, "1000002")
        check_liveness(self.lookups(), BOARDS, LISTS,
                       [{"board": "greenhouse:stripe", "id": "1000002", "list_says": "live"}])
        for url, agent, timeout in self.sent:
            self.assertEqual((agent, timeout), (USER_AGENT, 10))
            self.assertNotIn("?", url)

    def test_a_sealed_claim_is_refused_before_anything_is_sent(self):
        sealed = parse_sealed("board_key\tid\tgroup\trank\ngreenhouse:stripe\t1000002\tother\tconstructed\n")
        with self.assertRaises(Refusal):
            check_liveness(self.lookups(sealed=sealed), BOARDS, LISTS,
                           [{"board": "greenhouse:stripe", "id": "1000002", "list_says": "live"}])
        self.assertEqual(self.sent, [])

    def test_a_non_digit_greenhouse_id_is_refused_by_the_policy_and_spends_nothing(self):
        self.controls_pass()
        lookups = self.lookups()
        _, [result] = check_liveness(lookups, BOARDS, LISTS,
                                     [{"board": "greenhouse:stripe", "id": "12a", "list_says": "live"}])
        self.assertEqual(result.label, UNCHECKED)
        self.assertIn("lookup refused", result.detail)
        self.assertEqual(lookups.used, 2)

    def test_lookups_do_not_touch_the_request_budget(self):
        """The lookup counter is its own (GATE.md v0.4 §2): agent/lookup.py never imports the loop
        or names its request budget."""
        source = (support.JS1 / "agent" / "lookup.py").read_text()
        for name in ("MAX_REQUESTS", "from .run", "from . import run", "self.requests"):
            self.assertNotIn(name, source)


class SecondsBudgetTests(LookupCase):
    """GATE.md §2's 60 seconds are per run and cover lookups: a lookup starts only with at least
    10 seconds left, and a claim whose lookup cannot start is unchecked (Prasad, 2026-11-27)."""

    def test_with_fewer_than_10_seconds_left_nothing_starts_and_claims_are_unchecked(self):
        self.t = 50.5
        controls, [result] = check_liveness(self.lookups(), BOARDS, LISTS,
                                            [{"board": "greenhouse:stripe", "id": "1000002", "list_says": "live"}])
        self.assertEqual(self.sent, [])
        self.assertEqual(controls.stopped, "seconds")
        self.assertFalse(controls.passed)
        self.assertEqual(result.label, UNCHECKED)  # not list-only: no control ran, so none failed
        self.assertIn("seconds remain", result.detail)
        self.assertIn("exit does not change", result.detail)

    def test_exactly_10_seconds_left_still_starts_one(self):
        self.t, self.advance = 50.0, 1.0  # the fake-id control starts at 50 s; at 51 s the next cannot
        self.gone(STRIPE, FAKE_ID)
        check_liveness(self.lookups(), BOARDS, LISTS,
                       [{"board": "greenhouse:stripe", "id": "1000002", "list_says": "live"}])
        self.assertEqual(self.urls_sent(), [lookup_url("stripe", FAKE_ID)])

    def test_lookups_stop_when_the_run_nears_60_seconds(self):
        self.advance = 6.0  # each lookup takes 6 s: they start at 0, 6, ..., 48; at 54 none starts
        self.controls_pass()
        ids = [str(1000100 + n) for n in range(10)]
        for posting_id in ids:
            self.found(STRIPE, posting_id)
        lookups = self.lookups()
        _, results = check_liveness(lookups, BOARDS, LISTS,
                                    [{"board": "greenhouse:stripe", "id": i, "list_says": "live"} for i in ids])
        self.assertEqual(len(self.sent), 9)
        self.assertEqual([r.label for r in results], [SUPPORTED] * 7 + [UNCHECKED] * 3)
        self.assertIn("seconds remain", results[7].detail)
        self.assertLessEqual(self.t, 60)


class ClassifyTests(unittest.TestCase):
    def result(self, status, body=b"", location=""):
        return FetchResult("u", status, "application/json", location, body)

    def test_the_three_answers(self):
        self.assertEqual(classify_lookup("7", self.result(200, b'{"id": 7}'))[0], FOUND)
        self.assertEqual(classify_lookup("7", self.result(200, b'{"id": "7"}'))[0], FOUND)
        self.assertEqual(classify_lookup("7", self.result(404))[0], NOT_FOUND)
        for result in (self.result(200, b'{"id": 8}'), self.result(200, b'{"id": true}'), self.result(200, b"[]"),
                       self.result(410), self.result(302, location="https://example.com"), self.result(503)):
            with self.subTest(status=result.status, body=result.body):
                self.assertEqual(classify_lookup("7", result)[0], NO_ANSWER)

    def test_parse_sealed_rejects_a_wrong_header(self):
        with self.assertRaises(ValueError):
            parse_sealed("id\tboard_key\n1\tgreenhouse:stripe\n")


if __name__ == "__main__":
    unittest.main()
