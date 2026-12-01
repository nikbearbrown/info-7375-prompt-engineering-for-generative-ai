# Added by Claude Code (Opus 5.5) on 2026-11-28, after implementation: http.client.HTTPException (e.g. IncompleteRead) is a network failure result under implementation choice 3, not a raised error (see README).
"""Policy fetch with HTTP protocol errors: PLAN.md section 8; README implementation choice 3."""

import http.client
import unittest

from _support import JS4_ROOT, block_network, unblock_network
from agent import policy

setUpModule = block_network
tearDownModule = unblock_network

BUDGET = {"boards-api.greenhouse.io": 8, "api.ashbyhq.com": 0, "total": 8}
TERMS = {"greenhouse": {"decision": "conditional go", "source": "s", "date": "2026-11-27", "note": "n"}}
GH = "https://boards-api.greenhouse.io/v1/boards/example-board-a/jobs"


class HttpErrorTests(unittest.TestCase):
    def test_incomplete_read_is_returned_as_failure_not_raised_or_retried(self):
        calls = []

        def transport(url, timeout):
            calls.append(url)
            raise http.client.IncompleteRead(b'{"jobs": [', 1000)

        p = policy.Policy("live", JS4_ROOT, dict(BUDGET), TERMS)
        self.assertEqual(p.fetch(GH, transport), (None, None))
        self.assertEqual(len(calls), 1)  # not a transient error, so not retried
        self.assertEqual(p.requests_made()["total"], 1)
        self.assertEqual(p.retry_notes(), [])


if __name__ == "__main__":
    unittest.main()
