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



class TestProvenanceAfterReview(unittest.TestCase):
    """PM-2 technical review (review/PM2_REVIEW_2026-12-10.md): variants that got past the first fix."""

    def _scope(self, tmp, **kv):
        import json as _j
        p = tmp / "config/scope.json"
        sc = _j.loads(p.read_text())
        sc.update(kv)
        p.write_text(_j.dumps(sc, indent=1))

    def _expect_refused(self, tmp):
        from js5.inputs import ScopeError, load_all
        with self.assertRaises(ScopeError):
            load_all(tmp)

    def test_t1_tampered_capture_moved_outside_raw_is_refused(self):
        from js5.failure2 import NOTION, make_tampered_copy
        tmp, _ = make_tampered_copy()
        try:
            (tmp / "captures").mkdir()
            shutil.copy(tmp / NOTION, tmp / "captures/n.json.gz")
            shutil.copy(tmp / (NOTION + ".meta.json"), tmp / "captures/n.json.gz.meta.json")
            import json as _j
            sc = _j.loads((tmp / "config/scope.json").read_text())
            sc["boards"][2]["file"] = "captures/n.json.gz"
            self._scope(tmp, boards=sc["boards"])
            self._expect_refused(tmp)
        finally:
            shutil.rmtree(tmp.parent)

    def test_t1_dot_slash_path_is_refused(self):
        from js5.failure2 import NOTION, make_tampered_copy
        tmp, _ = make_tampered_copy()
        try:
            import json as _j
            sc = _j.loads((tmp / "config/scope.json").read_text())
            sc["boards"][2]["file"] = "./" + NOTION
            self._scope(tmp, boards=sc["boards"])
            self._expect_refused(tmp)
        finally:
            shutil.rmtree(tmp.parent)

    def test_t2_listed_inputs_outside_raw_are_enforced(self):
        from js5.failure2 import make_tampered_copy
        for rel in ("config/watchlist.json", "filters/v1.1.json", "resume/priya-nair.resume.example.json"):
            tmp, _ = make_tampered_copy()
            try:
                import json as _j
                sc = _j.loads((tmp / "config/scope.json").read_text())
                sc["boards"][2]["file"] = sc["boards"][2]["file"]       # leave the Notion tamper aside: restore it
                shutil.copy(ROOT / "raw/live/20261206T205449Z_live_W-AB_ashby_notion.json.gz", tmp / "raw/live/20261206T205449Z_live_W-AB_ashby_notion.json.gz")
                shutil.copy(ROOT / "raw/live/20261206T205449Z_live_W-AB_ashby_notion.json.gz.meta.json", tmp / "raw/live/20261206T205449Z_live_W-AB_ashby_notion.json.gz.meta.json")
                (tmp / rel).write_text((tmp / rel).read_text() + " ")
                self._expect_refused(tmp)
            finally:
                shutil.rmtree(tmp.parent)

    def test_t8_gate_rechecks_per_job_captures(self):
        import gzip as _g, hashlib as _h, json as _j
        from js5.gate import gate
        from js5.inputs import allow_list
        root = H.temp_root()
        try:
            rel = "raw/live/per_job/20261206T205652Z_live_perjob_databricks_6865698002.json.gz"
            body = _g.decompress((root / rel).read_bytes()) + b" "
            (root / rel).write_bytes(_g.compress(body, mtime=0))
            meta = _j.loads((root / (rel + ".meta.json")).read_text())
            meta["body_sha256"] = _h.sha256(body).hexdigest()
            (root / (rel + ".meta.json")).write_text(_j.dumps(meta))
            p, _ = H.proposal()
            d = H.decision(p, outcome="defer")
            r = gate(p, d, H.BEFORE_EXPIRY, registry=H.SYNTHETIC_REGISTRY, allow_list=allow_list(root), root=root, production=False)
            self.assertEqual(r["status"], "SCOPE_INVALID", r["failed"])
        finally:
            shutil.rmtree(root)

    def test_t8_cli_run_refuses_unknown_options(self):
        self.assertEqual(js5run.main(["run", "--provenance-check", "False"]), 2)


if __name__ == "__main__":
    unittest.main()
