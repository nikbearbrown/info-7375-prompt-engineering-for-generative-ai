"""js4.compare: partition and chronology refusal. Pure, offline."""

import unittest

from js4.compare import (ChronologyError, MemoryShapeError, check_chronology,
                         compare, parse_time, partition)


def mem(**statuses):
    """mem(_1="listed", _2="gone") -> {"1": {"status": "listed"}, ...}"""
    return {k.lstrip("_"): {"status": v} for k, v in statuses.items()}


class PartitionTests(unittest.TestCase):

    def assertInvariants(self, raw_ids, memory, result):
        lists = [set(result[k]) for k in
                 ("new", "still_listed", "reappeared", "gone")]
        for i, a in enumerate(lists):
            for b in lists[i + 1:]:
                self.assertEqual(a & b, set(), result)
        union = set().union(*lists)
        self.assertEqual(union, {int(i) for i in raw_ids}
                         | {int(k) for k in memory})

    def test_all_four_categories(self):
        memory = mem(_1="listed", _2="listed", _3="gone", _4="gone")
        raw = [1, 3, 5]
        result = partition(raw, memory)
        self.assertEqual(result, {"new": [5], "still_listed": [1],
                                  "reappeared": [3], "gone": [2, 4]})
        self.assertInvariants(raw, memory, result)

    def test_empty_memory_makes_everything_new(self):
        result = partition([3, 1, 2], {})
        self.assertEqual(result["new"], [1, 2, 3])
        self.assertEqual(result["gone"], [])

    def test_empty_raw_makes_everything_gone(self):
        memory = mem(_1="listed", _2="gone")
        result = partition([], memory)
        self.assertEqual(result["gone"], [1, 2])
        self.assertInvariants([], memory, result)

    def test_both_empty(self):
        self.assertEqual(partition([], {}), {"new": [], "still_listed": [],
                                             "reappeared": [], "gone": []})

    def test_duplicate_raw_ids_counted_once(self):
        result = partition([7, 7, 7], {})
        self.assertEqual(result["new"], [7])

    def test_string_and_int_ids_compare_equal(self):
        result = partition(["10"], mem(_10="listed"))
        self.assertEqual(result["still_listed"], [10])
        self.assertEqual(result["new"], [])

    def test_unknown_status_is_refused(self):
        with self.assertRaises(MemoryShapeError):
            partition([1], {"1": {"status": "maybe"}})

    def test_non_integer_id_is_refused(self):
        with self.assertRaises(MemoryShapeError):
            partition(["abc"], {})
        with self.assertRaises(MemoryShapeError):
            partition([True], {})

    def test_invariants_on_larger_mixed_case(self):
        memory = {str(i): {"status": "listed" if i % 3 else "gone"}
                  for i in range(0, 60)}
        raw = list(range(30, 90, 2))
        self.assertInvariants(raw, memory, partition(raw, memory))


class ChronologyTests(unittest.TestCase):

    def test_later_run_allowed(self):
        check_chronology("20261206T150000Z", "20261110T183029Z")

    def test_equal_time_refused(self):
        with self.assertRaises(ChronologyError):
            check_chronology("20261110T183029Z", "2026-11-10T18:30:29+00:00")

    def test_earlier_replay_refused(self):
        with self.assertRaises(ChronologyError) as ctx:
            check_chronology("20261110T183029Z", "2026-12-06T15:00:00Z")
        self.assertIn("20261110T183029Z", str(ctx.exception))

    def test_one_second_later_allowed(self):
        check_chronology("20261110T183030Z", "20261110T183029Z")

    def test_offsets_are_respected(self):
        # 13:30:29-05:00 is 18:30:29Z: equal, so refused.
        with self.assertRaises(ChronologyError):
            check_chronology("2026-11-10T13:30:29-05:00", "20261110T183029Z")

    def test_empty_memory_allows_any_time(self):
        check_chronology("20261110T183029Z", None)

    def test_naive_time_refused(self):
        with self.assertRaises(ValueError):
            parse_time("2026-11-10T18:30:29")

    def test_compare_refuses_before_partitioning(self):
        memory = {"last_fetched_at": "20261206T150000Z",
                  "postings": {"1": {"status": "bogus"}}}
        with self.assertRaises(ChronologyError):
            compare([1], memory, "20261110T183029Z")

    def test_compare_with_no_memory(self):
        self.assertEqual(compare([2, 1], None, "20261110T183029Z")["new"],
                         [1, 2])


if __name__ == "__main__":
    unittest.main()
