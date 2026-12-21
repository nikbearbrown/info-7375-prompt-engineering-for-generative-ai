"""Exits (PLAN.md v2 "Stop conditions and refusal paths"; review #6, #18, #19)."""
import json
import unittest

from tests.js4_helpers import CONFIG, RUN, FakeClient, mod, read_json, record, tmp, write_memory

OK = {"outcome": "parsed", "count": 5}


class ExitStatus(unittest.TestCase):
    def _exit(self, boards, **kw):
        args = dict(p4_within_budget=True, p10_passed=True)
        args.update(kw)
        return mod("run").exit_status(boards, **args)

    def test_complete_needs_every_board_parsed_with_at_least_one_posting(self):
        self.assertEqual(self._exit([OK, OK, OK]), "complete")

    def test_an_empty_or_failed_board_is_not_complete(self):
        for bad in ({"outcome": "parsed", "count": 0}, {"outcome": "empty", "count": 0},
                    {"outcome": "failed", "count": None}):
            with self.subTest(board=bad):
                self.assertEqual(self._exit([OK, bad, OK]), "incomplete")

    def test_a_run_that_fetched_nothing_is_not_complete(self):
        failed = {"outcome": "failed", "count": None}
        self.assertEqual(self._exit([failed, failed, failed]), "incomplete")

    def test_p4_over_budget_or_deferred_is_incomplete(self):
        self.assertEqual(self._exit([OK, OK, OK], p4_within_budget=False), "incomplete")
        self.assertEqual(self._exit([OK, OK, OK], deferred=True), "incomplete")

    def test_a_halt_wins(self):
        self.assertEqual(self._exit([OK, OK, OK], halted_edge="P7->P8"), "halted")


class HaltWritesReport(unittest.TestCase):
    def test_bad_memory_halts_before_p2_and_still_writes_report_json(self):
        root = tmp(self)
        rec = record()
        del rec["status"]
        write_memory(root, 3, {"greenhouse:faire:1": rec})
        client = FakeClient({})
        mod("run").run(root, RUN, client=client, clock=lambda: 0.0, config=CONFIG)
        self.assertEqual(client.calls, [])                  # P2 never started
        report = read_json(root / "runs" / RUN / "report.json")
        self.assertEqual(report["exit"], "halted")
        self.assertEqual(report["failed_edge"], "P1->P3")
        self.assertEqual(report["step_reached"], "P1")
        self.assertEqual(read_json(root / "memory" / "memory.json")["version"], 3)


if __name__ == "__main__":
    unittest.main()
