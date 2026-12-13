"""P3 parse and diff, and the P7 status rules (PLAN.md v2 P3, P7; review #9, #16, #17)."""
import unittest

from tests.js4_helpers import RUN, ashby_body, check, gh_body, key, mod, record


def gh(i, board="faire"):
    return key("greenhouse", board, i)


def ash(i):
    return key("ashby", "poshmark", i)


class ParseBoard(unittest.TestCase):
    def test_a_200_with_jobs_is_parsed(self):
        r = mod("diff").parse_board("greenhouse", "faire", 200, gh_body([1, 2]))
        self.assertEqual(r["outcome"], "parsed")
        self.assertEqual(sorted(r["ids"]), [gh(1), gh(2)])

    def test_an_empty_or_failed_board_contributes_no_ids(self):
        cases = [(200, b'{"jobs": [], "meta": {"total": 0}}', "empty"),
                 (404, b'{"status":404,"error":"Job not found"}', "failed"),
                 (200, b"not json", "failed"),
                 (200, b'{"postings": []}', "failed"),
                 (503, b"", "failed")]
        for status, body, outcome in cases:
            with self.subTest(status=status, body=body):
                r = mod("diff").parse_board("greenhouse", "faire", status, body)
                self.assertEqual(r["outcome"], outcome)
                self.assertEqual(r["ids"], [])

    def test_ashby_keys_use_the_ashby_system(self):
        r = mod("diff").parse_board("ashby", "poshmark", 200, ashby_body(["a-1"]))
        self.assertEqual(r["ids"], [ash("a-1")])


class Diff(unittest.TestCase):
    def setUp(self):
        self.snapshot = {"version": 3, "postings": {
            gh(1): record(), gh(2): record(), gh(3): record(status="gone"),
            gh(7, "instacart"): record(board="instacart"),
            ash("a-1"): record(system="ashby", board="poshmark"),
        }}

    def _parse(self, system, board, status, body):
        r = mod("diff").parse_board(system, board, status, body)
        r.update(system=system, board=board)
        return r

    def test_new_reappeared_and_gone_from_list(self):
        boards = [self._parse("greenhouse", "faire", 200, gh_body([1, 3, 4]))]
        d = mod("diff").diff(boards, self.snapshot)
        self.assertEqual(d["new"], [gh(4)])
        self.assertEqual(d["reappeared"], [gh(3)])
        self.assertEqual(d["gone_from_list"], [gh(2)])

    def test_a_reappeared_posting_is_not_new(self):
        boards = [self._parse("greenhouse", "faire", 200, gh_body([1, 2, 3]))]
        d = mod("diff").diff(boards, self.snapshot)
        self.assertNotIn(gh(3), d["new"])

    def test_an_empty_board_puts_none_of_its_postings_in_gone_from_list(self):
        boards = [self._parse("greenhouse", "instacart", 200, b'{"jobs": [], "meta": {"total": 0}}')]
        self.assertEqual(mod("diff").diff(boards, self.snapshot)["gone_from_list"], [])

    def test_a_failed_board_puts_none_of_its_postings_in_gone_from_list(self):
        boards = [self._parse("greenhouse", "instacart", 404, b'{"status":404}')]
        self.assertEqual(mod("diff").diff(boards, self.snapshot)["gone_from_list"], [])

    def test_a_board_not_fetched_this_run_contributes_nothing(self):
        boards = [self._parse("greenhouse", "faire", 200, gh_body([1, 2]))]
        d = mod("diff").diff(boards, self.snapshot)
        self.assertNotIn(gh(7, "instacart"), d["gone_from_list"])
        self.assertNotIn(ash("a-1"), d["gone_from_list"])


class StatusChanges(unittest.TestCase):
    def _status(self, changes, k):
        return next(c["record"]["status"] for c in changes if c["key"] == k)

    def test_ashby_absence_is_only_ever_absent_from_list(self):
        d = {"new": [], "reappeared": [], "gone_from_list": [ash("a-1")]}
        # Even a (bogus) 404 record for an Ashby key must not make it gone.
        changes = mod("revise").status_changes(d, [check(ash("a-1"), 404)], RUN)
        self.assertEqual(self._status(changes, ash("a-1")), "absent_from_list")

    def test_greenhouse_outcomes(self):
        d = {"new": [], "reappeared": [gh(3)], "gone_from_list": [gh(1), gh(2), gh(5)]}
        checks = [check(gh(1), 404), check(gh(2), 200)]
        changes = mod("revise").status_changes(d, checks, RUN)
        self.assertEqual(self._status(changes, gh(1)), "gone")
        self.assertEqual(self._status(changes, gh(2)), "absent_from_list")
        self.assertEqual(self._status(changes, gh(5)), "unconfirmed")   # beyond the 6 checks
        self.assertEqual(self._status(changes, gh(3)), "live")          # reappeared


if __name__ == "__main__":
    unittest.main()
