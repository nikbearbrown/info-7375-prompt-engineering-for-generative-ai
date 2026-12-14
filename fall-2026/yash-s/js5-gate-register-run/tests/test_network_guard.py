"""The tests themselves cannot reach the network (tests/netguard). Only 127.0.0.1 is ever targeted
here, so even a broken guard would not send anything off this machine."""
import os
import socket
import subprocess
import sys
import unittest

import helpers as H

GUARD = H.ROOT / "tests" / "netguard"


class NetworkGuard(unittest.TestCase):
    def test_this_test_process_cannot_connect(self):
        with self.assertRaises(OSError) as e:
            socket.create_connection(("127.0.0.1", 9), timeout=1)
        self.assertIn(H.NETGUARD.MESSAGE, str(e.exception))

    def test_a_raw_socket_cannot_connect_or_resolve(self):
        s = socket.socket()
        try:
            with self.assertRaises(OSError) as e:
                s.connect(("127.0.0.1", 9))
            self.assertIn(H.NETGUARD.MESSAGE, str(e.exception))
        finally:
            s.close()
        with self.assertRaises(OSError):
            socket.getaddrinfo("127.0.0.1", 9)

    def test_a_child_python_process_inherits_the_guard(self):
        code = ("import socket\ntry:\n    socket.create_connection(('127.0.0.1', 9), timeout=1)\n"
                "except OSError as e:\n    print(e)\n")
        env = dict(os.environ, PYTHONPATH=str(GUARD), PYTHONDONTWRITEBYTECODE="1")
        out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, env=env).stdout
        self.assertIn(H.NETGUARD.MESSAGE, out)


if __name__ == "__main__":
    unittest.main()
