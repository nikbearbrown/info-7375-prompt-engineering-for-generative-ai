"""JS5: the pause switch (REGISTER.md, Owners). If a file named PAUSED exists in the repo, every script that collects, looks
postings up, approves or releases refuses to run. Written before jsagent/pause.py."""
import tempfile
import unittest
from pathlib import Path

from jsagent import pause

ROOT = Path(__file__).resolve().parent.parent
GUARDED = ["js5_propose.py", "js5_gate.py", "js5_approve.py", "js5_fingerprint_demo.py", "js5_recover.py"]


class TestPause(unittest.TestCase):
    def test_paused_file_stops_the_agent(self):
        with tempfile.TemporaryDirectory() as t:
            self.assertIsNone(pause.reason(Path(t)))
            (Path(t) / "PAUSED").write_text("paused by Ethan: reviewing the register\n")
            self.assertIn("reviewing the register", pause.reason(Path(t)))
            with self.assertRaises(SystemExit):
                pause.refuse_if_paused(Path(t))

    def test_every_acting_script_checks_the_switch(self):
        for name in GUARDED:
            self.assertIn("pause.refuse_if_paused(ROOT)", (ROOT / "scripts" / name).read_text(), name)


class TestPauseStopsTheNetworkItself(unittest.TestCase):
    """Review finding D1: every script that uses the network goes through net.LiveFetcher, so the pause check lives there.
    A paused fetcher refuses before any request is made."""

    def test_paused_fetcher_refuses_before_any_request(self):
        from jsagent import net, policy
        with tempfile.TemporaryDirectory() as t:
            (Path(t) / "PAUSED").write_text("paused for the test\n")
            f = net.LiveFetcher(policy.load_allowlist(), 3, on_hop=lambda *x: None, before_wait=lambda s: None, pause_root=Path(t))
            with self.assertRaises(policy.PolicyViolation) as cm:
                f.get("https://api.lever.co/v0/postings/zoox?mode=json", 5)
            self.assertIn("paused", str(cm.exception))


if __name__ == "__main__":
    unittest.main()
