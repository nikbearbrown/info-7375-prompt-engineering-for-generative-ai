"""Liveness re-checked immediately before release (reviewer finding 1; Siddi's decision ~21:35 ET on 2026-12-13).
No network: the board list and the per-posting check are replaced by fakes.  Run: python -m unittest discover -s tests -v"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from js5 import gate, recheck  # noqa: E402


def rec(key, verdict, reason=None):
    return {"key": key, "verdict": verdict, "reason": reason, "at": "2026-12-14T02:40:00+00:00"}


class Blockers(unittest.TestCase):
    def test_all_live_releases(self):
        self.assertEqual(gate.release_blockers([rec("stripe:1", "live"), rec("stripe:2", "live")]), [])

    def test_gone_unknown_or_conflicting_blocks(self):
        """Siddi: 'If a posting is gone, its liveness cannot be confirmed ... I would block the release'."""
        for v in ("gone", "unknown", "conflicting"):
            with self.subTest(v=v):
                b = gate.release_blockers([rec("stripe:1", "live"), rec("stripe:2", v, "why")])
                self.assertEqual(len(b), 1)
                self.assertIn("stripe:2", b[0])


class Wiring(unittest.TestCase):
    PROP = {"boards": ["stripe:greenhouse", "notion:ashby", "Canva:smartrecruiters"], "shortlist": ["stripe:1", "stripe:2"],
            "items": [{"key": "stripe:1", "title": "A"}, {"key": "stripe:2", "title": "B"}, {"key": "stripe:3", "title": "C"}]}

    def run_recheck(self, lister):
        seen = {}

        def fake_check(postings, on_list, out_dir, budget, fetch=None):
            seen["postings"], seen["on_list"] = postings, on_list
            return [rec(f"{p['board']}:{p['id']}", "live" if on_list[f"{p['board']}:{p['id']}"] else "gone") for p in postings]
        recs, errors = recheck.recheck(self.PROP, Path("unused"), lister=lister, check=fake_check)
        return recs, errors, seen

    def test_only_shortlisted_postings_are_rechecked_against_the_current_list(self):
        recs, errors, seen = self.run_recheck(lambda run, system, board: {"1"})
        self.assertEqual([p["id"] for p in seen["postings"]], ["1", "2"])            # stripe:3 is not shortlisted
        self.assertEqual(seen["on_list"], {"stripe:1": True, "stripe:2": False})
        self.assertEqual(gate.release_blockers(recs), [gate.release_blockers([recs[1]])[0]])

    def test_a_failed_board_list_means_on_list_is_unknown(self):
        def broken(run, system, board):
            raise TimeoutError("list timed out")
        _, errors, seen = self.run_recheck(broken)
        self.assertEqual(seen["on_list"], {"stripe:1": None, "stripe:2": None})
        self.assertIn("stripe", errors)


if __name__ == "__main__":
    unittest.main()
