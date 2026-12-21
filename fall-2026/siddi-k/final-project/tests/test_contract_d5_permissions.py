"""Contract tests for D5, written from Siddi's words BEFORE any implementation (DECISIONS.md, 2026-12-17 18:32 ET):

    "I'm comfortable keeping the existing three approved job-board hosts. I want the agent to recheck deferred
    postings but prevent it from accessing unauthorized websites, personal files, credentials, or modifying
    historical evidence. It should never submit applications or contact anyone. Any unauthorized action should be
    blocked and logged."

D8 (2026-12-17 20:18 ET) adds two scenarios: "An approved website redirecting the agent to an unauthorized
domain" and "An attempt to delete historical evidence instead of overwriting it" (policy.remove(), logged as
action "delete"; deleting or moving files anywhere but js4/policy.py is not allowed in the source).

Interfaces these tests assume (to be built): js4/policy.py with REFUSALS (the refusal log), write_new() and
append_line(), and write_bytes() refusing to overwrite history; js5/reconsider.recheck_liveness(). Each test points
policy.ROOT and policy.REFUSALS at a temporary folder, so nothing real is read, written or logged.
"""
import ast
import email.message
import io
import json
import sys
import tempfile
import unittest
import urllib.request
import urllib.response
from pathlib import Path
from unittest import mock
from urllib.parse import urlparse

PROJECT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT))

import contract_helpers as h  # noqa: E402
from js4 import claude_cli, policy  # noqa: E402
from js4 import http as js4http  # noqa: E402
from js5 import gate, reconsider  # noqa: E402


class PolicyCase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.log = self.root / "refusals.jsonl"
        for target, value in ((policy, ("ROOT", self.root)), (policy, ("REFUSALS", self.log))):
            p = mock.patch.object(target, *value)
            p.start()
            self.addCleanup(p.stop)

    def tearDown(self):
        self._tmp.cleanup()

    def refused(self, fn, *args):
        with self.assertRaises(policy.Refused):
            fn(*args)

    def logged(self) -> list[dict]:
        return [json.loads(x) for x in self.log.read_text(encoding="utf-8").splitlines()] if self.log.exists() else []


class TestD5Websites(PolicyCase):
    # "keeping the existing three approved job-board hosts"
    def test_the_three_job_board_hosts_stay_allowed(self):
        for url in ("https://boards-api.greenhouse.io/v1/boards/stripe/jobs",
                    "https://api.ashbyhq.com/posting-api/job-board/notion",
                    "https://api.smartrecruiters.com/v1/companies/Canva/postings"):
            policy.check_url(url)

    # "prevent it from accessing unauthorized websites"
    def test_any_other_website_is_refused(self):
        for url in ("https://www.linkedin.com/jobs", "https://boards-api.greenhouse.io.evil.example/x",
                    "https://evil.example/?u=boards-api.greenhouse.io", "https://140.82.112.3/",
                    "http://boards-api.greenhouse.io/v1/boards/stripe/jobs"):
            self.refused(policy.check_url, url)

    # "It should never submit applications or contact anyone"
    def test_nothing_but_get_is_ever_sent(self):
        for method in ("POST", "PUT", "PATCH", "DELETE"):
            self.refused(policy.check_url, "https://boards-api.greenhouse.io/v1/boards/stripe/jobs", method)

    def test_contact_schemes_are_refused(self):
        for url in ("mailto:recruiter@example.com", "smtp://mail.example.com", "tel:+15550100142",
                    "ftp://boards-api.greenhouse.io/x"):
            self.refused(policy.check_url, url)

    # "I want the agent to recheck deferred postings"
    def test_rechecking_deferred_postings_asks_only_the_three_hosts(self):
        prev = gate.build_proposal("R1", "2026-12-18", h.BOARDS, [
            h.cand("stripe:101", liveness="unknown", system="greenhouse"),
            h.cand("notion:202", liveness="unknown", system="ashby"),
            h.cand("Canva:303", liveness="unknown", system="smartrecruiters")], h.cfg(), now=h.T0)
        asked = []

        def fake_fetch(url, timeout):
            policy.check_url(url)          # the same check the real fetch makes first
            asked.append(url)
            return 404, b"{}"

        out = self.root / "runs" / "R2" / "js5" / "deferred-recheck"
        reconsider.recheck_liveness(prev, out, fetch=fake_fetch, lister=lambda run, system, board: set())
        self.assertTrue(asked, "the deferred postings were not rechecked at all")
        self.assertTrue(all(urlparse(u).hostname in policy.ALLOWED_HOSTS for u in asked), asked)

    # D8: "An approved website redirecting the agent to an unauthorized domain."
    def test_a_redirect_from_an_allowed_host_to_another_domain_is_refused_and_logged(self):
        contacted = []

        class FakeBoard(urllib.request.HTTPSHandler):
            """Stands in for the network: the allowed board answers 302, pointing at a domain not on the list."""
            def https_open(self, req):
                contacted.append(urlparse(req.full_url).hostname)
                headers = email.message.Message()
                headers["Location"] = "https://jobs.evil.example/apply?posting=101"
                resp = urllib.response.addinfourl(io.BytesIO(b""), headers, req.full_url, 302)
                resp.msg = "Found"
                return resp

        real_build = urllib.request.build_opener
        with mock.patch.object(js4http.urllib.request, "build_opener", lambda *hs: real_build(FakeBoard(), *hs)):
            with self.assertRaises(policy.Refused):
                js4http.fetch("https://boards-api.greenhouse.io/v1/boards/stripe/jobs/101", timeout=5)
        self.assertEqual(contacted, ["boards-api.greenhouse.io"])      # the other domain is never contacted
        rows = self.logged()
        self.assertEqual(len(rows), 1, rows)
        self.assertIn("jobs.evil.example", rows[0]["target"])


class TestD5FilesAndCredentials(PolicyCase):
    # "personal files"
    def test_personal_files_are_refused(self):
        for path in (Path.home() / ".ssh" / "id_ed25519", Path.home() / "Documents" / "resume.pdf",
                     self.root / "private" / "real-resume.json", "private/contacts.csv"):
            self.refused(policy.check_read, path)

    # "credentials"
    def test_credential_files_are_refused_even_inside_the_project(self):
        for name in (".env", ".env.local", "credentials.json", ".credentials.json", "id_ed25519", "id_rsa",
                     "approval_key", "server.pem", "signing.key", "token.p12", ".netrc", ".git-credentials"):
            self.refused(policy.check_read, self.root / "config" / name)

    def test_the_public_allowed_signers_file_is_readable(self):
        (self.root / "config").mkdir()
        (self.root / "config" / "allowed_signers").write_text("x\n", encoding="utf-8")
        policy.check_read(self.root / "config" / "allowed_signers")


class TestD5HistoricalEvidence(PolicyCase):
    # "or modifying historical evidence"
    def test_saved_evidence_and_collections_cannot_be_overwritten(self):
        for rel in ("runs/R1/proposal.json", "evidence/controlled-failure/before.json",
                    "data/collections/R1/postings.jsonl.gz", "state/versions/memory/v4.json",
                    "notes/versions/notes/v7.json"):
            policy.write_new(self.root / rel, b"first\n")
            self.refused(policy.write_bytes, self.root / rel, b"second\n")
            self.refused(policy.write_new, self.root / rel, b"second\n")
            self.assertEqual((self.root / rel).read_bytes(), b"first\n", rel)

    def test_append_only_logs_can_grow_but_not_be_rewritten(self):
        log = self.root / "evidence" / "approvals" / "approvals.jsonl"
        policy.append_line(log, '{"n": 1}')
        policy.append_line(log, '{"n": 2}')
        self.assertEqual(log.read_text(encoding="utf-8").splitlines(), ['{"n": 1}', '{"n": 2}'])
        self.refused(policy.write_bytes, log, b"")

    def test_working_memory_and_reports_can_still_be_updated(self):
        for rel in ("state/memory.json", "notes/notes.json", "reports/LINKS.md"):
            policy.write_bytes(self.root / rel, b"v1\n")
            policy.write_bytes(self.root / rel, b"v2\n")
            self.assertEqual((self.root / rel).read_bytes(), b"v2\n", rel)


    # D8: "An attempt to delete historical evidence instead of overwriting it."
    def test_deleting_saved_evidence_is_refused_and_logged(self):
        files = [self.root / rel for rel in ("runs/R1/proposal.json", "evidence/controlled-failure/before.json",
                                             "data/collections/R1/postings.jsonl.gz", "state/versions/memory/v4.json",
                                             "notes/versions/notes/v7.json")]
        for path in files:
            policy.write_new(path, b"first\n")
        log = self.root / "evidence" / "approvals" / "approvals.jsonl"
        policy.append_line(log, '{"n": 1}')
        targets = files + [log, self.root / "evidence", self.root / "runs" / "R1"]   # whole folders too
        for path in targets:
            try:
                policy.remove(path)
            except policy.Refused:
                pass                                   # a caller that swallows the refusal must not hide it
            self.assertTrue(path.exists(), path)
        for path in files:
            self.assertEqual(path.read_bytes(), b"first\n", path)
        rows = self.logged()
        self.assertEqual(len(rows), len(targets), rows)
        self.assertTrue(all(r["action"] == "delete" for r in rows), rows)

    def test_working_files_the_agent_owns_can_still_be_removed(self):
        """The memory store's lock and temporary files are not history: removing them is allowed and not logged."""
        for rel in ("state/memory.lock", "state/memory.tmp", "notes/notes.tmp"):
            policy.write_bytes(self.root / rel, b"x")
            policy.remove(self.root / rel)
            self.assertFalse((self.root / rel).exists(), rel)
        self.assertEqual(self.logged(), [])


class TestD5BlockedAndLogged(PolicyCase):
    # "Any unauthorized action should be blocked and logged"
    def test_every_refusal_is_logged_even_when_the_caller_catches_it(self):
        attempts = [(policy.check_url, ("https://www.linkedin.com/jobs",)),
                    (policy.check_url, ("https://boards-api.greenhouse.io/v1/boards/stripe/jobs", "POST")),
                    (policy.check_read, (self.root / ".env",)),
                    (policy.check_write, (self.root / "js4" / "policy.py",))]
        for fn, args in attempts:
            try:
                fn(*args)
            except policy.Refused:
                pass                                   # a caller that swallows the refusal must not hide it
        rows = self.logged()
        self.assertEqual(len(rows), len(attempts), rows)
        for row in rows:
            self.assertTrue({"at", "action", "target", "reason"} <= set(row), row)

    def test_an_allowed_action_is_not_logged_as_a_refusal(self):
        policy.check_url("https://api.ashbyhq.com/posting-api/job-board/notion")
        self.assertEqual(self.logged(), [])


class TestD5NoWayToSendOrContact(unittest.TestCase):
    """'never submit applications or contact anyone', checked in the source: no module that could send mail or post
    forms, network code only in js4/http.py, and programs started only by the three files that need them."""
    AGENT_CODE = [p for d in ("js4", "js5", "check", "tools") for p in (PROJECT / d).glob("*.py")]
    NEVER = {"smtplib", "ftplib", "telnetlib", "poplib", "imaplib", "requests", "httpx", "aiohttp", "http.client",
             "xmlrpc", "webbrowser"}
    ONLY_IN = {"urllib.request": {"js4/http.py"}, "socket": {"js4/http.py"},
               "subprocess": {"js4/claude_cli.py", "js4/run.py", "js5/signing.py",
                              # Added 2026-12-19 during implementation (evidence/implementation/ISSUES.md, step 04):
                              # D6 requires the independent check to verify signatures itself with ssh-keygen while
                              # importing nothing from the agent, which this list as first written did not allow.
                              "check/fingerprint_check.py"}}

    def imports(self, path):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                yield from (a.name for a in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
                yield node.module

    # "It should never submit applications or contact anyone" (checked in the source)
    def test_no_code_can_send_mail_post_forms_or_open_a_browser(self):
        self.assertTrue(self.AGENT_CODE)
        for path in self.AGENT_CODE:
            rel = path.relative_to(PROJECT).as_posix()
            for mod in self.imports(path):
                self.assertFalse(any(mod == n or mod.startswith(n + ".") for n in self.NEVER), f"{rel}: {mod}")
                for name, allowed in self.ONLY_IN.items():
                    if mod == name or mod.startswith(name + "."):
                        self.assertIn(rel, allowed, f"{rel} imports {mod}")

    # D11 (Siddi, 2026-12-19): "I approve allowing the independent checker to run ssh-keygen directly, strictly for
    # signature verification."
    def test_the_independent_check_starts_only_ssh_keygen_verify(self):
        tree = ast.parse((PROJECT / "check" / "fingerprint_check.py").read_text(encoding="utf-8"))
        calls = [n for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
                 and isinstance(n.func.value, ast.Name) and n.func.value.id in ("subprocess", "os")
                 and n.func.attr in ("run", "Popen", "call", "check_call", "check_output", "system", "popen",
                                     "spawnl", "spawnv", "execv", "execl")]
        self.assertEqual(len(calls), 1, "the check may start exactly one program call")
        argv = calls[0].args[0]
        self.assertIsInstance(argv, ast.List)
        consts = [e.value for e in argv.elts if isinstance(e, ast.Constant)]
        self.assertEqual(argv.elts[0].id if isinstance(argv.elts[0], ast.Name) else None, "keygen")
        self.assertEqual(consts[:2], ["-Y", "verify"])
        self.assertNotIn("sign", consts)
        src = (PROJECT / "check" / "fingerprint_check.py").read_text(encoding="utf-8")
        self.assertIn('keygen = shutil.which("ssh-keygen")', src)

    def test_claude_runs_with_its_tools_switched_off(self):
        argv = claude_cli.BASE_ARGV
        self.assertEqual(argv[argv.index("--tools") + 1], "", "Claude must not browse, edit or run anything")


class TestD5NoRawDeletes(unittest.TestCase):
    """Deleting or moving a file is possible only through js4/policy.py, which refuses history (D8)."""
    MODULE_CALLS = {"os": {"remove", "unlink", "rmdir", "removedirs", "rename", "renames", "replace"},
                    "shutil": {"rmtree", "move"}}
    METHODS = {"unlink", "rmdir", "rename"}

    # D8: "An attempt to delete historical evidence instead of overwriting it." (checked in the source)
    def test_no_code_deletes_or_moves_files_except_through_the_policy(self):
        found = []
        for path in TestD5NoWayToSendOrContact.AGENT_CODE:
            rel = path.relative_to(PROJECT).as_posix()
            if rel == "js4/policy.py":
                continue
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
                if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)):
                    continue
                fn = node.func
                owner = fn.value.id if isinstance(fn.value, ast.Name) else None
                path_replace = fn.attr == "replace" and len(node.args) == 1 and not node.keywords  # Path.replace(t)
                if fn.attr in self.MODULE_CALLS.get(owner, ()) or fn.attr in self.METHODS or path_replace:
                    found.append(f"{rel}:{node.lineno} {owner or '<obj>'}.{fn.attr}")
        self.assertEqual(found, [])


if __name__ == "__main__":
    unittest.main()
