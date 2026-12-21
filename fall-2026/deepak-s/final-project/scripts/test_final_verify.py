"""Tests for make final-verify (scripts/final_verify.py), the course packet validator copy, the
link checker and make eval's exit rule. Run: python3 -m unittest -v scripts/test_final_verify.py"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import ModuleType
from unittest import mock

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))

import check_links  # noqa: E402
import final_verify  # noqa: E402
import redact  # noqa: E402

UPSTREAM_BLOB = "7a1759e571b9e5baaeba7ab7b800fa3fc14df845"
MARKER = b"# --- upstream main.py, unchanged ---\n"


def load_eval_run() -> ModuleType:
    spec = importlib.util.spec_from_file_location("eval_run", ROOT / "eval" / "run.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class ValidatorCopy(unittest.TestCase):
    def test_the_body_is_the_upstream_file_byte_for_byte(self) -> None:
        text = (HERE / "course_packet_validator.py").read_bytes()
        self.assertIn(MARKER, text)
        body = text.split(MARKER, 1)[1]
        blob = hashlib.sha1(b"blob %d\0" % len(body) + body).hexdigest()
        self.assertEqual(blob, UPSTREAM_BLOB)

    def test_it_reports_each_missing_document(self) -> None:
        sys.path.insert(0, str(HERE))
        import course_packet_validator as v  # noqa: PLC0415

        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "brief.md").write_text("x" * 40, encoding="utf-8")
            (Path(tmp) / "plan.md").write_text("short", encoding="utf-8")
            r = v.validate_packet(tmp)
        self.assertFalse(r["structurally_complete"])
        self.assertNotIn("brief: missing", r["issues"])
        self.assertIn("plan: insufficient content", r["issues"])
        self.assertIn("pre-mortem: missing", r["issues"])
        self.assertEqual(len(r["issues"]), 9)


class Links(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "packet" / "evidence" / "raw").mkdir(parents=True)
        (self.root / "docs").mkdir()
        (self.root / "docs" / "a.md").write_text("# Title\n\n## Two words\n\n## Two words\n", "utf-8")

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def write(self, rel: str, text: str) -> None:
        (self.root / rel).write_text(text, encoding="utf-8")

    def test_broken_files_and_anchors_are_reported_and_good_ones_are_not(self) -> None:
        self.write(
            "README.md",
            "[ok](docs/a.md) [anchor](docs/a.md#two-words) [repeat](docs/a.md#two-words-1)\n"
            "[gone](docs/missing.md) [bad anchor](docs/a.md#nope) [web](https://example.org)\n"
            "`[code](docs/missing.md)`\n```\n[fenced](docs/missing.md)\n```\n",
        )
        self.write("packet/plan.md", "# Plan\n\n[self](#plan) [up](../docs/a.md) [no](#nothing)\n")
        self.write("packet/evidence/raw/log.md", "[ignored](missing.md)\n")
        broken, external = check_links.check(self.root)
        self.assertEqual(
            broken,
            [
                "README.md:2: docs/missing.md: no such file",
                "README.md:2: docs/a.md#nope: no heading with this anchor",
                "packet/plan.md:3: #nothing: no heading with this anchor",
            ],
        )
        self.assertEqual(external, ["README.md:2: https://example.org"])

    def test_a_link_out_of_the_repository_is_broken(self) -> None:
        self.write("README.md", "[out](../outside.md)\n")
        (self.root.parent / "outside.md").write_text("x", encoding="utf-8")
        try:
            broken, _ = check_links.check(self.root)
        finally:
            (self.root.parent / "outside.md").unlink()
        self.assertEqual(broken, ["README.md:1: ../outside.md: outside the repository"])


class FinalVerify(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.out = self.root / "raw"

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def step(self, slug: str, code: str, needs_chrome: bool = False) -> final_verify.Step:
        return final_verify.Step(slug, slug, (sys.executable, "-c", code), needs_chrome)

    def test_every_step_runs_a_failure_fails_the_run_and_a_skip_does_not(self) -> None:
        home = str(Path.home())
        hosts = redact.machine().hosts
        lan = f"{hosts[0]}.local " if hosts else ""
        todo = [
            self.step("one", f"print({home!r} + '/x'); print({lan!r} + 'https://10.0.0.23:5173/')"),
            self.step("two", "import sys; print('bad'); sys.exit(3)"),
            self.step("three", "print('after the failure')"),
            self.step("e2e", "print('never')", needs_chrome=True),
        ]
        done = final_verify.run(todo, self.root, self.out, "2026-12-17", "abc1234", None)
        self.assertEqual([o.result for o in done], ["pass", "FAIL", "pass", "skipped"])
        log = (self.out / "2026-12-17-abc1234-final-verify-one.txt").read_text("utf-8")
        self.assertTrue(log.startswith(
            "Raw output; local home path replaced with ~, host name with <host name> and LAN addresses"
            " with <LAN address> on 2026-12-17.\n"))
        self.assertIn("~/x", log)
        self.assertNotIn(home + "/", log)
        self.assertIn("https://<LAN address>:5173/", log)
        self.assertNotIn("10.0.0.23", log)
        if hosts:
            self.assertIn("<host name>.local https://", log)
            self.assertNotIn(hosts[0], log)
        self.assertIn("Exit status: 3.", (self.out / "2026-12-17-abc1234-final-verify-two.txt").read_text("utf-8"))
        self.assertFalse((self.out / "2026-12-17-abc1234-final-verify-e2e.txt").exists())
        summary = final_verify.table(done, self.root, "2026-12-17", "abc1234")
        self.assertIn("| two | FAIL |", summary)
        self.assertIn("| e2e | skipped | 0 | Google Chrome not found |", summary)
        self.assertIn("Failed: two.", summary)

    def test_with_chrome_the_e2e_steps_run(self) -> None:
        todo = [self.step("e2e", "print('ran')", needs_chrome=True)]
        done = final_verify.run(todo, self.root, self.out, "2026-12-17", "abc1234", "/chrome")
        self.assertEqual(done[0].result, "pass")

    def test_live_is_unset_and_uv_is_offline(self) -> None:
        with mock.patch.dict("os.environ", {"LIVE": "1"}):
            env = final_verify.environment()
        self.assertNotIn("LIVE", env)
        self.assertEqual(env["UV_OFFLINE"], "1")

    def test_the_steps_are_the_spec_in_order(self) -> None:
        names = [s.name for s in final_verify.steps()]
        self.assertEqual(
            names,
            ["make check", "make eval", "make heldout", "plan_e2e", "fix_e2e", "ask_e2e",
             "explore_e2e", "course packet validator", "draft guard", "link checker"],
        )

    def test_a_dirty_tree_is_marked(self) -> None:
        subprocess.run(["git", "init", "-q", str(self.root)], check=True)
        git = ["git", "-C", str(self.root), "-c", "user.name=t", "-c", "user.email=t@t"]
        (self.root / "f").write_text("1", encoding="utf-8")
        subprocess.run([*git, "add", "f"], check=True)
        subprocess.run([*git, "commit", "-qm", "c"], check=True)
        rev = final_verify.revision(self.root)
        self.assertNotIn("dirty", rev)
        (self.root / "f").write_text("2", encoding="utf-8")
        self.assertEqual(final_verify.revision(self.root), rev + "-dirty")


class Redact(unittest.TestCase):
    MAC = redact.Machine("/Users/me", ("Mac-Pro", "Me\u2019s Mac Pro"), ("10.0.0.23", "2600:abcd::1"))

    def test_home_host_names_and_addresses_are_replaced(self) -> None:
        text = (
            "OK    phone certificate: for 10.0.0.23, Mac-Pro.local\n"
            "/Users/me/talking-tactile on MAC-PRO.local, Me\u2019s Mac Pro\n"
            "Network: https://10.0.0.7:5173/ https://172.20.1.2:5173/ https://[2600:abcd::1]:5173/\n"
        )
        self.assertEqual(
            redact.redact(text, self.MAC),
            "OK    phone certificate: for <LAN address>, <host name>.local\n"
            "~/talking-tactile on <host name>.local, <host name>\n"
            "Network: https://<LAN address>:5173/ https://<LAN address>:5173/ https://[<LAN address>]:5173/\n",
        )

    def test_loopback_versions_and_longer_words_stay(self) -> None:
        text = ("http://127.0.0.1:8000 localhost ::1 Python 3.11.14 v1.10.0.1 172.32.0.1 192.168.1.100 "
                "Mac-Pros macOS 10.0.0.256.1")
        kept = redact.redact(text, self.MAC)
        self.assertIn("http://127.0.0.1:8000 localhost ::1 Python 3.11.14 v1.10.0.1 172.32.0.1", kept)
        self.assertIn("<LAN address> Mac-Pros macOS", kept)  # 192.168.1.100 is private, so replaced
        self.assertIn("10.0.0.256.1", kept)

    def test_this_machine_has_no_loopback_or_localhost(self) -> None:
        m = redact.machine()
        self.assertFalse({"localhost", ""} & {h.lower() for h in m.hosts})
        self.assertFalse({"127.0.0.1", "::1"} & set(m.addresses))
        self.assertFalse([h for h in m.hosts if h.endswith(".local")])


class DraftGuard(unittest.TestCase):
    def test_each_packet_document_that_starts_with_the_draft_line_is_named(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            packet = Path(tmp)
            (packet / "brief.md").write_text("DRAFT, not final. Prepared by ...\n\n# Brief\n", "utf-8")
            (packet / "plan.md").write_text("DRAFT, not final\n\n# Plan\n", "utf-8")
            (packet / "gates.md").write_text("# Gates\n\nDRAFT, not final, said later.\n", "utf-8")
            (packet / "evidence.md").write_text("", encoding="utf-8")
            (packet / "notes.md").write_text("DRAFT, not final\n", encoding="utf-8")
            self.assertEqual(final_verify.drafts(packet), ["brief.md", "plan.md"])

    def test_no_draft_passes_and_a_draft_fails_naming_it(self) -> None:
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(final_verify, "ROOT", Path(tmp)):
            (Path(tmp) / "packet").mkdir()
            (Path(tmp) / "packet" / "artifact.md").write_text("# Artifact\n", encoding="utf-8")
            self.assertEqual(final_verify.drafts_main(), 0)
            (Path(tmp) / "packet" / "artifact.md").write_text("DRAFT, not final\n", "utf-8")
            with mock.patch("builtins.print") as said:
                self.assertEqual(final_verify.drafts_main(), 1)
            self.assertIn(mock.call("  packet/artifact.md"), said.call_args_list)


class MakeEval(unittest.TestCase):
    def test_a_suite_that_did_not_run_or_changed_fails(self) -> None:
        run = load_eval_run()
        ok = [("a", "f", "reproduced exactly"), ("v", "f", "live only; not rerun here")]
        self.assertFalse(run.failed(ok))
        self.assertTrue(run.failed([*ok, ("q", "f", "did not run: x")]))
        self.assertTrue(run.failed([*ok, ("q", "f", "CHANGED: the replay scores differ")]))

    def test_missing_sheets_run_demo_sheets_once_then_the_eval(self) -> None:
        run = load_eval_run()
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "scores.json").write_text(json.dumps({"summary": 1}), encoding="utf-8")
            run.QA = Path(tmp)
            first = subprocess.CompletedProcess([], 1, "", "No published version. Run make demo-sheets.\n")
            second = subprocess.CompletedProcess([], 0, "", "")
            made = subprocess.CompletedProcess([], 0, "", "")
            with mock.patch.object(run, "_api", side_effect=[first, second]) as api, \
                 mock.patch.object(run, "_demo_sheets", return_value=made) as sheets:  # fmt: skip
                self.assertEqual(run.questions(), "reproduced (apart from timings)")
            self.assertEqual(api.call_count, 2)
            self.assertEqual(sheets.call_count, 1)

    def test_when_demo_sheets_fails_the_eval_says_to_run_it(self) -> None:
        run = load_eval_run()
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "scores.json").write_text("{}", encoding="utf-8")
            run.QA = Path(tmp)
            first = subprocess.CompletedProcess([], 1, "", "Run make demo-sheets.\n")
            made = subprocess.CompletedProcess([], 1, "", "Not made: heart\n")
            with mock.patch.object(run, "_api", return_value=first), \
                 mock.patch.object(run, "_demo_sheets", return_value=made):  # fmt: skip
                status = run.questions()
        self.assertTrue(status.startswith("did not run: make demo-sheets failed (Not made: heart)"))
        self.assertTrue(status.endswith("Run make demo-sheets."))


if __name__ == "__main__":
    unittest.main()
