"""PLAN.md section 1: JS4's permission model reuses JS2's. Hosts = JS2's two
board hosts + api.anthropic.com. Writes = JS2's WritePolicy, extended ONLY to
allow JS4's two versioned stores (state/memory.json, state/notes.json) and
their lock files."""
import tempfile
import unittest
from pathlib import Path

from js4 import permissions as p


class Hosts(unittest.TestCase):
    def test_js2_hosts_and_anthropic_allowed(self):
        for u in ["https://boards-api.greenhouse.io/v1/boards/gitlab/jobs?content=true",
                  "https://api.lever.co/v0/postings/palantir?mode=json",
                  "https://api.anthropic.com/v1/messages"]:
            self.assertEqual(p.check_url(u), u)

    def test_everything_js2_refuses_is_still_refused(self):
        for u in ["http://boards-api.greenhouse.io/x", "https://evil.example/x",
                  "https://user@api.lever.co/x", "https://api.lever.co:8443/x",
                  "https://api.anthropic.com.evil.example/x", "file:///etc/passwd"]:
            with self.assertRaises(p.HostNotAllowed, msg=u):
                p.check_url(u)

    def test_host_set_is_exactly_js2_plus_anthropic(self):
        self.assertEqual(p.ALLOWED_HOSTS, p.js2_permissions().ALLOWED_HOSTS | {"api.anthropic.com"})


class Writes(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        for d in ("evidence", "state", "logs"):
            (self.root / d).mkdir()
        self.pol = p.WritePolicy(self.root)

    def tearDown(self):
        self.tmp.cleanup()

    def test_js4_stores_allowed_in_state(self):
        for name in ("memory.json", "notes.json"):
            self.pol.write_bytes(self.root / "state" / name, b"{}")
            self.assertTrue((self.root / "state" / name).exists())
        for name in (".memory.json.lock", ".notes.json.lock"):
            self.pol.check_write(self.root / "state" / name)

    def test_other_state_names_still_refused(self):
        for name in ("memory2.json", "notes.json.bak", "sub/memory.json"):
            with self.assertRaises(p.WriteOutsideAllowedDirs, msg=name):
                self.pol.check_write(self.root / "state" / name)

    def test_js2_rules_unchanged_outside_state(self):
        with self.assertRaises(p.WriteOutsideAllowedDirs):
            self.pol.check_write(self.root / "PLAN.md")
        with self.assertRaises(p.WriteOutsideAllowedDirs):
            self.pol.check_write(self.root / "logs" / ".." / "x.json")
        self.pol.check_write(self.root / "logs" / "x.json")

    def test_new_board_state_still_needs_approval(self):
        with self.assertRaises(p.NewBoardNotApproved):
            self.pol.check_write(self.root / "state" / "gitlab_seen.json")
