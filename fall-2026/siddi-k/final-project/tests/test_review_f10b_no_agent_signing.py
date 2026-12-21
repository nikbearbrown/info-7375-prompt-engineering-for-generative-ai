"""Review finding 10b, reproduced on 2026-12-20 (evidence 50) and judged genuine by Siddi (D24): "I want each approval to
require deliberate interaction from me. Please implement a test-first fix that prevents signing through an
already-loaded SSH-agent key without requiring me to enter my passphrase. Use temporary keys for testing and leave my
personal key and SSH-agent configuration untouched."

Before this, `signing.sign` ran `ssh-keygen -Y sign` with the caller's environment, so an ssh-agent holding the key
signed with no passphrase typed. The fix points SSH_AUTH_SOCK at a socket that does not exist for that one call, so
no agent can be reached and the key file's passphrase must be entered.

Every key here is a throwaway one made in a temporary folder. The agent test starts its own throwaway Git-for-Windows
ssh-agent on its own socket and stops it by its process; it never uses Windows' ssh-agent service, Siddi's key or
Siddi's agent. Passphrases are given through SSH_ASKPASS with SSH_ASKPASS_REQUIRE=force, so no test ever waits at a
terminal prompt. Written before the fix.  Run: python -m unittest discover -s tests -v"""
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

PROJECT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT))
import contract_helpers as h  # noqa: E402
from js5 import signing  # noqa: E402

GIT_AGENT = (Path(h.KEYGEN).with_name("ssh-agent.exe") if h.KEYGEN else None)
GIT_BUILD = bool(h.KEYGEN) and "system32" not in str(h.KEYGEN).lower() and GIT_AGENT is not None and GIT_AGENT.exists()


class TheSigningCallReachesNoAgent(unittest.TestCase):
    """Any ssh-keygen build: the environment the sign call gets names no reachable agent."""

    def test_ssh_keygen_sign_is_given_a_socket_that_does_not_exist(self):
        seen = {}
        real_run = subprocess.run

        def spy(argv, *a, **k):
            if "-Y" in argv and "sign" in argv:
                seen["env"] = k.get("env")
                raise signing.SigningRefused("stopped by the test before ssh-keygen ran")
            return real_run(argv, *a, **k)
        with tempfile.TemporaryDirectory() as d, \
                mock.patch.dict(os.environ, {"SSH_AUTH_SOCK": str(Path(d) / "an-agent-that-would-sign")}), \
                mock.patch.object(signing, "key_is_encrypted", lambda k: True), \
                mock.patch.object(signing.subprocess, "run", spy):
            with self.assertRaises(signing.SigningRefused):
                signing.sign(b"payload", Path(d) / "throwaway_key")
            env = seen.get("env")
            self.assertIsNotNone(env, "ssh-keygen -Y sign inherited the caller's environment, agent included")
            self.assertIn("SSH_AUTH_SOCK", env)
            self.assertNotEqual(env["SSH_AUTH_SOCK"], str(Path(d) / "an-agent-that-would-sign"))
            self.assertFalse(Path(env["SSH_AUTH_SOCK"]).exists())


@unittest.skipUnless(GIT_BUILD, "needs Git for Windows' ssh-keygen and its ssh-agent (a throwaway agent is started)")
class AKeyHeldByAnAgentStillNeedsItsPassphrase(unittest.TestCase):

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.d = Path(self._tmp.name)
        self.key = h.make_key(self.d, name="throwaway_key", passphrase="throwaway 10b passphrase")
        for name, text in (("right.sh", "throwaway 10b passphrase"), ("wrong.sh", "not the passphrase")):
            f = self.d / name
            f.write_text(f"#!/bin/sh\necho '{text}'\n", encoding="utf-8", newline="\n")
            f.chmod(0o755)
        self.sock = (self.d / "agent.sock").as_posix()
        self.agent = subprocess.Popen([str(GIT_AGENT), "-D", "-a", self.sock], stdout=subprocess.DEVNULL,
                                      stderr=subprocess.DEVNULL)
        self.addCleanup(self._stop_agent)
        base = {k: v for k, v in os.environ.items() if k != "SSH_AUTH_SOCK"}
        self.env = {**base, "SSH_AUTH_SOCK": self.sock, "SSH_ASKPASS_REQUIRE": "force", "DISPLAY": ":0"}
        add = shutil.which("ssh-add", path=str(GIT_AGENT.parent))
        for _ in range(50):
            if Path(self.sock).exists():
                break
            time.sleep(0.1)
        r = subprocess.run([add, str(self.key)], env={**self.env, "SSH_ASKPASS": (self.d / "right.sh").as_posix()},
                           stdin=subprocess.DEVNULL, capture_output=True, timeout=30)
        listed = subprocess.run([add, "-l"], env=self.env, stdin=subprocess.DEVNULL, capture_output=True, timeout=30)
        if r.returncode != 0 or listed.returncode != 0:
            self.skipTest(f"the throwaway agent could not be loaded (ssh-add exit {r.returncode}, -l {listed.returncode})")

    def _stop_agent(self):
        self.agent.terminate()
        try:
            self.agent.wait(timeout=10)
        except subprocess.TimeoutExpired:
            self.agent.kill()

    def sign_with(self, askpass: str):
        with mock.patch.dict(os.environ, {**self.env, "SSH_ASKPASS": (self.d / askpass).as_posix()}, clear=True):
            return signing.sign(b"an approval payload\n", self.key)

    def test_without_the_passphrase_nothing_is_signed(self):
        with self.assertRaises(signing.SigningRefused):
            self.sign_with("wrong.sh")

    def test_with_the_passphrase_it_signs(self):
        self.assertIn("BEGIN SSH SIGNATURE", self.sign_with("right.sh"))


if __name__ == "__main__":
    unittest.main()
