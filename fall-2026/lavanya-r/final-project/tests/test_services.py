"""Local package index on an internal Docker network (Claude wrote these tests before
checker/services.py). This is what lets the professor's A/B test run without the internet:
(A) the index is down during a valid README's install step; (B) a wrong config path.
"""
import unittest

from checker.sandbox import Sandbox
from checker.services import LocalIndex
from tests.test_sandbox import IMAGE, docker_up

INSTALL = "pip install --disable-pip-version-check greetlib"


@unittest.skipUnless(docker_up(), "Docker is not running: service tests SKIPPED, not passed")
class IndexService(unittest.TestCase):

    def test_index_up_install_works_and_internet_stays_off(self):
        with LocalIndex(IMAGE, up=True) as idx:
            with Sandbox(IMAGE, network=idx.network, env=idx.pip_env) as box:
                r = box.run(INSTALL, timeout_s=60)
                r2 = box.run("python -c \"import greetlib; print(greetlib.greet('A'))\"")
                r3 = box.run("python -c \"import urllib.request;"
                             "urllib.request.urlopen('http://example.com', timeout=5)\"")
        self.assertEqual(r.exit_code, 0, r.stdout + r.stderr)
        self.assertIn("Hello, A!", r2.stdout)
        self.assertNotEqual(r3.exit_code, 0, "the internal network must not reach the internet")

    def test_index_down_install_fails(self):
        with LocalIndex(IMAGE, up=False) as idx:
            with Sandbox(IMAGE, network=idx.network, env=idx.pip_env) as box:
                r = box.run(INSTALL, timeout_s=60)
        self.assertNotEqual(r.exit_code, 0)
        print("\n--- pip output with the index down (for the signal lists) ---\n" + r.stdout + r.stderr)

    def test_network_removed_afterwards(self):
        with LocalIndex(IMAGE, up=True) as idx:
            name = idx.network
        import subprocess
        out = subprocess.run(["docker", "network", "ls", "--format", "{{.Name}}"],
                             capture_output=True, text=True).stdout.split()
        self.assertNotIn(name, out)


if __name__ == "__main__":
    unittest.main()
