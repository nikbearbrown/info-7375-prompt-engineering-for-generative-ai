"""S2: the four sets (PLAN.md section 1, review criticism C3), and the partition test on the S2 edge.

  new          today, never remembered
  still_listed today, remembered live
  reappeared   today, remembered not live (gone or absent_from_list)
  disappeared  remembered live, not today
"""


class EdgeTestFailed(Exception):
    pass


def four_sets(board: str, today_ids: set, entries: dict) -> dict:
    mine = {pid: e for pid, e in entries.items() if e["board"] == board}
    live = {pid for pid, e in mine.items() if e["status"] == "live"}
    not_live = set(mine) - live
    return {"new": sorted(today_ids - set(mine)),
            "still_listed": sorted(today_ids & live),
            "reappeared": sorted(today_ids & not_live),
            "disappeared": sorted(live - today_ids)}


def partition_test(board: str, today_ids: set, entries: dict, sets: dict) -> None:
    """The S2 -> S4/S3 edge test. Raises EdgeTestFailed with the two values that disagree."""
    live = {pid for pid, e in entries.items() if e["board"] == board and e["status"] == "live"}
    n, s, r, d = (set(sets[k]) for k in ("new", "still_listed", "reappeared", "disappeared"))
    checks = [("new|still_listed|reappeared == today", n | s | r, today_ids),
              ("new, still_listed, reappeared pairwise disjoint", len(n) + len(s) + len(r), len(n | s | r)),
              ("still_listed|disappeared == remembered live", s | d, live),
              ("still_listed, disappeared disjoint", len(s & d), 0)]
    for name, got, want in checks:
        if got != want:
            raise EdgeTestFailed(f"S2 edge, {board}: {name} failed: "
                                 f"{sorted(got)[:5] if isinstance(got, set) else got} vs "
                                 f"{sorted(want)[:5] if isinstance(want, set) else want}")
