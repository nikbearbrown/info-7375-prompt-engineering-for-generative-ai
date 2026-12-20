"""JS5, FAILURE.md section 5: a timeout must be recorded as "timeout". Written before the fix to jsagent/net.py.

The second controlled failure found that on Python 3.9 (/usr/bin/python3) a socket timeout is a socket.timeout, which is not a
TimeoutError, so the fetcher labeled real timeouts "connection". Both ways a timeout can reach the fetcher are tested: raised
directly (a read that times out) and wrapped in a URLError (a connection that times out).
"""
import socket
import sys
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from jsagent import net, policy  # noqa: E402

URL = "https://boards-api.greenhouse.io/v1/boards/samsara/jobs/7922530"


def fetch_raising(exc):
    class Opener:
        def open(self, req, timeout=None):
            raise exc

    with tempfile.TemporaryDirectory() as d, mock.patch("urllib.request.build_opener", return_value=Opener()):
        f = net.LiveFetcher(policy.load_allowlist(), 3, on_hop=lambda *x: None, before_wait=lambda s: None,
                            sleep=lambda s: None, pause_root=Path(d))
        return f.get(URL, 0.001)


class TestTimeoutIsLabeledTimeout(unittest.TestCase):
    def test_a_read_timeout_is_labeled_timeout(self):
        self.assertEqual(fetch_raising(socket.timeout("timed out")).kind, "timeout")

    def test_a_connect_timeout_wrapped_in_urlerror_is_labeled_timeout(self):
        self.assertEqual(fetch_raising(urllib.error.URLError(socket.timeout("timed out"))).kind, "timeout")

    def test_a_refused_connection_is_still_labeled_connection(self):
        self.assertEqual(fetch_raising(urllib.error.URLError(ConnectionRefusedError(61, "refused"))).kind, "connection")


if __name__ == "__main__":
    unittest.main()
