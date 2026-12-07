"""PLAN.md v1.1 §10.1 (the counterexample): per-posting API URLs must be allowed, nothing else new; S5 classification.
Written BEFORE any js4 code (see logs/00)."""
import unittest
from js4.policy import Policy, Blocked
from js4 import liveness
from js4.fetch import Response


class TestPolicy(unittest.TestCase):
    def setUp(self): self.p = Policy(".")

    def test_per_posting_urls_allowed(self):   # the S5 counterexample from the review
        self.p.check_request("GET", "https://boards-api.greenhouse.io/v1/boards/stripe/jobs/8189909")
        self.p.check_request("GET", "https://api.lever.co/v0/postings/palantir/0a1b2c3d-1234-4abc-9def-001122334455")

    def test_board_lists_still_allowed(self):
        self.p.check_request("GET", "https://boards-api.greenhouse.io/v1/boards/stripe/jobs?content=true")
        self.p.check_request("GET", "https://api.lever.co/v0/postings/palantir?mode=json")

    def test_refusals_unchanged(self):
        for m, u in [("POST", "https://boards-api.greenhouse.io/v1/boards/stripe/jobs/1"),
                     ("GET", "https://boards.greenhouse.io/stripe/jobs/1"),                      # HTML page host
                     ("GET", "https://boards-api.greenhouse.io/v1/boards/stripe/jobs/1/applications"),
                     ("GET", "https://evil.example.com/v1/boards/stripe/jobs/1"),
                     ("GET", "http://boards-api.greenhouse.io/v1/boards/stripe/jobs/1"),
                     ("GET", "https://api.lever.co/v0/postings/palantir/abc/apply")]:
            with self.assertRaises(Blocked, msg=(m, u)): self.p.check_request(m, u)

    def test_write_dirs(self):
        self.p.check_write("state/seen.json"); self.p.check_write("logs/x.txt")
        with self.assertRaises(Blocked): self.p.check_write("budgets.json")
        with self.assertRaises(Blocked): self.p.check_write("js4/policy.py")


class TestLiveness(unittest.TestCase):
    def test_posting_url_templates(self):
        self.assertEqual(liveness.posting_url("greenhouse:stripe:8189909"),
                         "https://boards-api.greenhouse.io/v1/boards/stripe/jobs/8189909")
        self.assertEqual(liveness.posting_url("lever:palantir:abc-1"), "https://api.lever.co/v0/postings/palantir/abc-1")

    def test_preflight_passes_with_js4_policy(self):
        ok, reason = liveness.preflight(Policy("."), ["greenhouse:stripe:1", "lever:palantir:x"])
        self.assertTrue(ok, reason)

    def test_classify(self):
        c = liveness.classify
        self.assertEqual(c("greenhouse:stripe:7", Response(200, b'{"id": 7, "title": "x"}'))[0], "live")
        self.assertEqual(c("greenhouse:stripe:7", Response(404, b'{"status":404}'))[0], "gone")
        self.assertEqual(c("greenhouse:stripe:7", Response(200, b'{"id": 8}'))[0], "gone")         # a 200 for a different id
        self.assertEqual(c("lever:palantir:ab", Response(200, b'{"id": "ab"}'))[0], "live")
        self.assertEqual(c("greenhouse:stripe:7", Response(302, b''))[0], "unknown")               # redirects are not followed
        self.assertEqual(c("greenhouse:stripe:7", Response(500, b''))[0], "unknown")
        self.assertEqual(c("greenhouse:stripe:7", IOError("network error"))[0], "unknown")
        self.assertEqual(c("greenhouse:stripe:7", Response(200, b'<html>'))[0], "unknown")         # not JSON

    def test_select_round_robin_oldest_first(self):
        mem = {f"greenhouse:a:{i}": {"status": "live", "last_seen": f"2026-11-{10 + i}"} for i in range(5)}
        mem.update({f"lever:b:{i}": {"status": "unknown", "last_seen": f"2026-11-{10 + i}"} for i in range(5)})
        mem["greenhouse:a:gone"] = {"status": "gone", "last_seen": "2026-11-01"}
        picked = liveness.select(mem, list(mem), budget=4)
        self.assertEqual(len(picked), 4)
        self.assertNotIn("greenhouse:a:gone", picked)                       # only live or unknown
        self.assertEqual(sorted(p.split(":")[1] for p in picked), ["a", "a", "b", "b"])   # shared across boards
        self.assertIn("greenhouse:a:0", picked); self.assertIn("lever:b:0", picked)       # oldest first


if __name__ == "__main__": unittest.main()
