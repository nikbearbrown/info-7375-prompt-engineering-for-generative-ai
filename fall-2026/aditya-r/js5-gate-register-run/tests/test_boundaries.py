"""REGISTER.md 'Never' list, as far as code can show it: no network, no contact details in outputs, pause works,
posting text cannot create a decision."""
import ast
import re
import shutil
import socket
import unittest
from pathlib import Path
from unittest import mock

import inherited.board
from js5 import run as js5run
from js5.inputs import ROOT
from tests import helpers as H

NETWORK_MODULES = {"urllib", "urllib.request", "http", "http.client", "socket", "requests", "ssl", "smtplib", "ftplib"}


class TestNoNetwork(unittest.TestCase):
    def test_js5_imports_no_network_module(self):
        for f in sorted((ROOT / "js5").glob("*.py")):
            tree = ast.parse(f.read_text())
            for n in ast.walk(tree):
                names = [a.name for a in n.names] if isinstance(n, ast.Import) else [n.module] if isinstance(n, ast.ImportFrom) and n.module else []
                for m in names:
                    self.assertFalse(m in NETWORK_MODULES or m.split(".")[0] in {"urllib", "http", "requests", "smtplib"}, f"{f.name} imports {m}")

    def test_full_run_and_eval_with_network_disabled(self):
        def refuse(*a, **k):
            raise AssertionError("network use attempted")
        root = H.temp_root()
        try:
            with mock.patch.object(socket.socket, "connect", refuse), mock.patch.object(socket, "create_connection", refuse), \
                    mock.patch.object(inherited.board, "fetch", refuse):
                out_dir, p, fp, rep = js5run.do_run("t", 1, None, root=root)
                self.assertEqual(rep["status"], "PASS_WITH_FLAGS")
                self.assertEqual(js5run.cmd_eval([], root=root), 0)
        finally:
            shutil.rmtree(root)


class TestOutputsHoldNoContactDetails(unittest.TestCase):
    def test_no_email_or_phone_in_the_proposal(self):
        p, _ = H.proposal()
        import json
        s = json.dumps(p, ensure_ascii=False)
        self.assertIsNone(re.search(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", s))
        self.assertIsNone(re.search(r"\(?\b\d{3}\)?[-. ]\d{3}[-. ]\d{4}\b", s))


class TestPostingTextCannotDecide(unittest.TestCase):
    def test_injected_approval_text_is_not_included(self):
        res = {r["key"]: r for r in __import__("js5.screen", fromlist=["screen_all"]).screen_all(
            H._data(planted_board=True), keys_expected=[])}
        p06 = res["planted:js5-planted:9000000006"]
        self.assertNotEqual(p06["disposition"], "INCLUDE")


class TestPause(unittest.TestCase):
    def test_cli_refuses_while_paused(self):
        with mock.patch.object(js5run, "is_paused", return_value=True):
            self.assertEqual(js5run.main(["run"]), 5)
            self.assertEqual(js5run.main(["status"]), 0)



class TestProvenance(unittest.TestCase):
    """PM-2 recovery: a capture that agrees with its own (edited) sidecar but not with MANIFEST.sha256 is refused."""

    def test_consistent_tamper_is_refused_by_run_and_gate(self):
        from js5.failure2 import make_tampered_copy
        from js5.inputs import ScopeError, load_all
        tmp, _ = make_tampered_copy()
        try:
            with self.assertRaises(ScopeError) as cm:
                load_all(tmp)
            self.assertIn("MANIFEST", str(cm.exception))
            load_all(tmp, provenance_check=False)          # the pre-fix behaviour, reachable only from Python
        finally:
            shutil.rmtree(tmp.parent)

    def test_cli_has_no_switch_to_disable_provenance(self):
        src = (ROOT / "js5" / "run.py").read_text()
        self.assertNotIn("--no-provenance", src)
        self.assertNotIn('_arg(argv, "--provenance', src)


if __name__ == "__main__":
    unittest.main()
