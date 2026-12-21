"""FINDINGS.md F9: on Python 3.12, http_transport raised OSError after reading a whole body.

Found by the clean-clone run on Python 3.12.14 (STRANGER-RUN.md). Once http.client has read the whole Content-Length it
closes the response, and on 3.12 that closes the socket too, so the next `sock.settimeout(left)` raised
"OSError: [Errno 9] Bad file descriptor" outside any try. On 3.9.6, the version today's live fetch ran on, the socket
stays open and the loop ends normally, so the bug did not show there.

This test makes 3.9 behave like 3.12: the socket it hands to http_transport refuses settimeout once the whole body
has been read (3.12 closes the response at that moment; 3.9 one read later). Written before the fix and expected to
fail before it (OSError instead of the body).
"""

import errno
import unittest
from unittest import mock

from agent import tools
from agent.tools import http_transport
from tests.test_transport_deadline import Quick, serve_once


class SocketClosedWithTheResponse:
    """A socket that, like Python 3.12's, cannot be used once the response that owns it is closed."""

    def __init__(self, response, real):
        self.response, self.real = response, real

    def settimeout(self, seconds):
        # Python 3.12's HTTPResponse.read1 closes the response (and its socket) as soon as length reaches 0;
        # 3.9's waits for one more read. Either way, once the body is whole the socket is gone.
        if self.response.isclosed() or self.response.length == 0:
            raise OSError(errno.EBADF, "Bad file descriptor")
        self.real.settimeout(seconds)


def socket_closed_with_the_response(response):
    raw, real = REAL_SOCKET_OF(response)
    return raw, (SocketClosedWithTheResponse(raw, real) if real is not None else None)


REAL_SOCKET_OF = tools._socket_of


class ClosedSocketAfterTheBody(unittest.TestCase):
    def test_a_whole_body_is_returned_when_the_socket_closes_with_the_response(self):
        server, url = serve_once(Quick)
        self.addCleanup(server.server_close)
        with mock.patch.object(tools, "_socket_of", socket_closed_with_the_response):
            response = http_transport(url, 5.0, 20000000)
        self.assertEqual(response.status, 200)
        self.assertEqual(response.body, Quick.sent)

    def test_the_real_socket_is_still_given_the_deadline_while_the_body_is_read(self):
        server, url = serve_once(Quick)
        self.addCleanup(server.server_close)
        seen = []

        def recording(response):
            raw, real = REAL_SOCKET_OF(response)

            class Recording:
                def settimeout(self, seconds):
                    seen.append(seconds)
                    real.settimeout(seconds)

            return raw, Recording()

        with mock.patch.object(tools, "_socket_of", recording):
            http_transport(url, 5.0, 20000000)
        self.assertTrue(seen, "the per-read deadline was never set: the W12 fix of JS2 would be lost")
        self.assertTrue(all(0 < s <= 5.0 for s in seen))


if __name__ == "__main__":
    unittest.main()
