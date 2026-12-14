"""Fine Print on Windows (the review's fix 1), written before final-project/.gitattributes existed and
before fineprint/__main__.py set its output to UTF-8.

- Git for Windows checks text files out with CRLF line ends by default (core.autocrlf=true), so a
  saved trace.json or labels file would no longer have the SHA-256 the run and the sample recorded.
  .gitattributes turns that conversion off for every file in this folder.
- A Windows console or a redirected output uses cp1252, which cannot write "→"; the commands print
  posting text, so main() writes its output as UTF-8.

The proposal here is SIMULATED, made for the test from a SIMULATED result."""

import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from fineprint import gate
from fineprint.__main__ import main
from tests.test_fp_gate_cli import entry

ROOT = Path(__file__).resolve().parents[1]
NON_ASCII = "→ — ’"


class CheckoutTest(unittest.TestCase):
    def test_gitattributes_turns_off_line_end_conversion(self):
        path = ROOT / ".gitattributes"
        self.assertTrue(path.is_file(), "final-project/.gitattributes is missing")
        self.assertIn("* -text", path.read_text(encoding="utf-8").splitlines())


class OutputTest(unittest.TestCase):
    def test_non_ascii_output_on_a_cp1252_stream(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name).resolve() / "project"
        found = entry(1)
        found["posting"] = {**found["posting"], "title": f"SIMULATED Engineer {NON_ASCII} Boston"}
        proposal = gate.new_proposal("P1", [found], issued_at="2026-12-15T12:45:00Z")
        (root / "proposals").mkdir(parents=True)
        (root / "proposals" / "P1.json").write_text(json.dumps(proposal, ensure_ascii=False), encoding="utf-8")
        streams = {name: io.TextIOWrapper(io.BytesIO(), encoding="cp1252") for name in ("stdout", "stderr")}
        for stream in streams.values():
            self.addCleanup(stream.close)
        with mock.patch.object(sys, "stdout", streams["stdout"]), mock.patch.object(sys, "stderr", streams["stderr"]):
            code = main(["review", "--proposal", "proposals/P1.json"], root=root)
        self.assertEqual(code, 0)
        streams["stdout"].flush()
        printed = streams["stdout"].buffer.getvalue().decode("utf-8")
        self.assertIn(NON_ASCII, printed)
        self.assertIn(gate.review_page(proposal)[0], printed)


if __name__ == "__main__":
    unittest.main()
