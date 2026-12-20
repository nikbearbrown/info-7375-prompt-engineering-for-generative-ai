"""The claims checker's cases (tests/expected/claims_cases.md v1, K1-K19; CONTRACT.md v0.24 items 1-7).

One test per case. Every test runs in its own temporary folder holding a constructed CLAIMS.md,
README.md, packet/ documents and review/ records; nothing here reads this folder's own CLAIMS.md,
README.md or packet/. Opening a socket fails every test, so no test touches the network. K19 reads
the source tree, which is its subject.
"""

import ast
import io
import socket
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import support
from test_gate_cases import module_imports, reach

from tools import check_claims as K

PROJECT = support.JS1
EVIDENCE = "packet/evidence.md"
RESULTS = "review/results.txt"
LOOKUPS = "review/lookups.txt"
EVIDENCE_TEXT = ("# Evidence\n\nThe harness skipped 8 of 13 entries, a skip rate of about 62%.\n\n"
                 "Every lookup it made is listed in its report.\n")
GOOD = ["C1", EVIDENCE, "The harness skipped 8 of 13 entries", RESULTS, "skip rate: 8/13", "supported", ""]
REMOVED_ROW = ["C4", EVIDENCE, "every shortlisted job is live", LOOKUPS, "8393939: found", "removed",
               "the orphan: E03 came back found"]


class ClaimsCase(unittest.TestCase):
    """A temporary folder with one supported claim, a README linking to the packet, and no network."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.write(EVIDENCE, EVIDENCE_TEXT)
        self.write("packet/plan.md", "# Plan\n\nThe plan.\n")
        self.write(RESULTS, "eval_2026-12-06T120000Z\nskip rate: 8/13\n")
        self.write(LOOKUPS, "8393939: found (200 with the same id)\n")
        self.write("README.md", "# README\n\nThe packet's [evidence](packet/evidence.md).\n")
        self.claims([GOOD])
        no_network = mock.Mock(side_effect=AssertionError("a socket would have been opened"))
        for patcher in (mock.patch.object(socket, "socket", no_network),
                        mock.patch.object(socket, "create_connection", no_network)):
            patcher.start()
            self.addCleanup(patcher.stop)

    def write(self, rel, text):
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def claims(self, rows, before="", after="\n## Changelog\n- v1, constructed for a test.\n"):
        table = ["| Claim | Stated in | Stated as | Record | Record says | Status | Note |",
                 "|---|---|---|---|---|---|---|"] + ["| " + " | ".join(row) + " |" for row in rows]
        self.write("CLAIMS.md", "# Claims\n\n" + before + "## Claims\n\n" + "\n".join(table) + "\n" + after)

    def run_checker(self):
        out = io.StringIO()
        code = K.main(["--root", str(self.root)], out=out)
        return code, out.getvalue().splitlines()

    def line(self, lines, start):
        found = [line for line in lines if line.startswith(start)]
        self.assertEqual(len(found), 1, "\n".join(lines))
        return found[0]

    def files(self):
        return {str(p.relative_to(self.root)): (p.read_bytes(), p.stat().st_mtime_ns)
                for p in sorted(self.root.rglob("*")) if p.is_file()}


class ClaimsCases(ClaimsCase):
    def test_K1_a_supported_row_is_reported_supported_and_passes(self):
        code, lines = self.run_checker()
        self.assertEqual(code, 0, lines)
        self.assertEqual(self.line(lines, "C1:"), 'C1: supported, written supported: ok: stated in packet/evidence.md; '
                                                  'review/results.txt holds the Record says text "skip rate: 8/13"')

    def test_K2_a_record_lacking_the_text_makes_it_unsupported_and_fails(self):
        self.claims([GOOD[:4] + ["skip rate: 9/13"] + GOOD[5:]])
        code, lines = self.run_checker()
        self.assertEqual(code, 1, lines)
        self.assertEqual(self.line(lines, "C1:"), 'C1: unsupported, written supported: FAIL: review/results.txt does not '
                                                  'hold the Record says text "skip rate: 9/13"')

    def test_K3_an_unsupported_row_with_no_record_matches_and_passes(self):
        self.claims([["C3", EVIDENCE, "Every lookup it made is listed in its report.", "—", "", "unsupported",
                      "no record yet"]])
        code, lines = self.run_checker()
        self.assertEqual(code, 0, lines)
        self.assertEqual(self.line(lines, "C3:"), "C3: unsupported, written unsupported: ok: stated in "
                                                  "packet/evidence.md; no record (—)")

    def test_K4_a_removed_row_absent_and_refuted_by_its_record_passes(self):
        self.claims([GOOD, REMOVED_ROW])
        code, lines = self.run_checker()
        self.assertEqual(code, 0, lines)
        self.assertEqual(self.line(lines, "C4:"), 'C4: removed, written removed: ok: absent from packet/evidence.md; '
                                                  'review/lookups.txt holds the Record says text "8393939: found"')

    def test_K5_a_removed_claim_still_stated_fails(self):
        self.write(EVIDENCE, EVIDENCE_TEXT + "\nAnd every shortlisted job is live.\n")
        self.claims([GOOD, REMOVED_ROW])
        code, lines = self.run_checker()
        self.assertEqual(code, 1, lines)
        self.assertEqual(self.line(lines, "C4:"), "C4: supported, written removed: FAIL: a removed claim is still "
                                                  "stated in packet/evidence.md")

    def test_K6_a_supported_claim_not_in_its_file_as_written_fails(self):
        self.claims([["C6"] + GOOD[1:2] + ["The harness skipped 9 of 13 entries"] + GOOD[3:]])
        code, lines = self.run_checker()
        self.assertEqual(code, 1, lines)
        self.assertEqual(self.line(lines, "C6:"), "C6: removed, written supported: FAIL: the claim is not in "
                                                  "packet/evidence.md as written")

    def test_K7_a_missing_record_file_makes_it_unsupported_naming_the_file(self):
        self.claims([["C7"] + GOOD[1:3] + ["review/missing.txt"] + GOOD[4:]])
        code, lines = self.run_checker()
        self.assertEqual(code, 1, lines)
        self.assertEqual(self.line(lines, "C7:"), "C7: unsupported, written supported: FAIL: the record file "
                                                  "review/missing.txt does not exist")

    def test_K8_whitespace_is_collapsed_on_both_sides_and_case_is_not_folded(self):
        self.write(EVIDENCE, "# Evidence\n\nThe harness skipped 8\n   of 13   entries,\tas predicted.\n")
        self.write(RESULTS, "skip rate:\n    8/13\n")
        self.claims([["C8", EVIDENCE, "skipped 8  of 13 entries, as   predicted.", RESULTS, "skip rate: 8/13",
                      "supported", ""],
                     ["C9", EVIDENCE, "The Harness Skipped 8 of 13 entries", RESULTS, "skip rate: 8/13", "supported",
                      "differs only in letter case"]])
        code, lines = self.run_checker()
        self.assertEqual(code, 1, lines)
        self.assertTrue(self.line(lines, "C8:").startswith("C8: supported, written supported: ok"))
        self.assertEqual(self.line(lines, "C9:"), "C9: removed, written supported: FAIL: the claim is not in "
                                                  "packet/evidence.md as written")

    def test_K9_an_escaped_pipe_is_read_and_matched_as_a_pipe(self):
        self.write(EVIDENCE, EVIDENCE_TEXT + "\n| E03 | skip |\n")
        self.claims([["C9", EVIDENCE, "\\| E03 \\| skip \\|", RESULTS, "skip rate: 8/13", "supported", "a \\| b"]])
        claim = K.read_claims(self.root)[0]
        self.assertEqual((claim["Stated as"], claim["Note"]), ("| E03 | skip |", "a | b"))
        code, lines = self.run_checker()
        self.assertEqual(code, 0, lines)
        self.assertTrue(self.line(lines, "C9:").startswith("C9: supported, written supported: ok"))

    def test_K10_a_relative_link_to_a_file_that_exists_is_ok(self):
        self.write("packet/brief.md", "# Brief\n\nSee [the plan](plan.md) and [the readme](../README.md).\n")
        code, lines = self.run_checker()
        self.assertEqual(code, 0, lines)
        self.assertEqual(self.line(lines, "packet/brief.md:3: [the plan]"), "packet/brief.md:3: [the plan](plan.md): ok")
        self.assertEqual(self.line(lines, "packet/brief.md:3: [the readme]"),
                         "packet/brief.md:3: [the readme](../README.md): ok")
        self.assertEqual(self.line(lines, "README.md:3:"), "README.md:3: [evidence](packet/evidence.md): ok")

    def test_K11_a_relative_link_to_a_missing_file_fails_naming_it(self):
        self.write("packet/brief.md", "# Brief\n\nSee [the premortem](premortem.md).\n\nAnd [the plan](PLAN.md).\n")
        code, lines = self.run_checker()
        self.assertEqual(code, 1, lines)
        self.assertEqual(self.line(lines, "packet/brief.md:3:"),
                         "packet/brief.md:3: [the premortem](premortem.md): FAIL: the target premortem.md does not exist")
        # packet/plan.md exists; PLAN.md does not on GitHub, whatever this disk's case rule
        self.assertEqual(self.line(lines, "packet/brief.md:5:"),
                         "packet/brief.md:5: [the plan](PLAN.md): FAIL: the target PLAN.md does not exist as spelled "
                         "(another case of its name exists; GitHub's paths are case-sensitive)")

    def test_K12_a_section_slugged_as_github_slugs_it_is_ok(self):
        self.write("packet/gates.md", "# Gates\n\n## §5 — The gate: approval before anything is approved\n\n"
                                      "## Changelog\n\n- v1\n\n## Changelog\n\n- v2\n")
        self.write("packet/brief.md", "# Brief\n\n[the gate](gates.md#5--the-gate-approval-before-anything-is-approved)"
                                      ", [the second changelog](gates.md#changelog-1), [the first](gates.md#changelog)"
                                      " and [the top](#brief).\n")
        code, lines = self.run_checker()
        self.assertEqual(code, 0, lines)
        brief = [line for line in lines if line.startswith("packet/brief.md:3:")]
        self.assertEqual(len(brief), 4, lines)
        self.assertTrue(all(line.endswith(": ok") for line in brief), brief)

    def test_K13_a_section_no_heading_slugs_to_fails_naming_it(self):
        self.write("packet/gates.md", "# Gates\n\n## Changelog\n")
        self.write("packet/brief.md", "# Brief\n\n[the gate](gates.md#the-gate)\n\n[here](#nowhere)\n")
        code, lines = self.run_checker()
        self.assertEqual(code, 1, lines)
        self.assertEqual(self.line(lines, "packet/brief.md:3:"),
                         "packet/brief.md:3: [the gate](gates.md#the-gate): FAIL: no heading in gates.md slugs to the "
                         "section #the-gate")
        self.assertEqual(self.line(lines, "packet/brief.md:5:"),
                         "packet/brief.md:5: [here](#nowhere): FAIL: no heading in this file slugs to the section #nowhere")

    def test_K14_external_links_are_listed_and_never_fetched(self):
        self.write("packet/brief.md", "# Brief\n\n[a](http://example.invalid/a)\n[b](https://example.invalid/b)\n"
                                      "[c](mailto:someone@example.invalid)\n")
        code, lines = self.run_checker()
        self.assertEqual(code, 0, lines)
        for number, link in ((3, "[a](http://example.invalid/a)"), (4, "[b](https://example.invalid/b)"),
                             (5, "[c](mailto:someone@example.invalid)")):
            self.assertEqual(self.line(lines, f"packet/brief.md:{number}:"),
                             f"packet/brief.md:{number}: {link}: external, not fetched")
        socket.socket.assert_not_called()
        socket.create_connection.assert_not_called()

    def test_K15_a_link_in_fenced_code_is_ignored(self):
        self.write("packet/brief.md", "# Brief\n\n```markdown\n[inside](nowhere.md)\n```\n\n~~~\n[also](gone.md)\n~~~\n\n"
                                      "[after](plan.md)\n")
        code, lines = self.run_checker()
        self.assertEqual(code, 0, lines)
        self.assertFalse(any("nowhere.md" in line or "gone.md" in line for line in lines), lines)
        self.assertEqual(self.line(lines, "packet/brief.md:"), "packet/brief.md:11: [after](plan.md): ok")

    def test_K16_a_row_with_a_missing_column_stops_it_with_status_2(self):
        self.claims([GOOD, ["C2", EVIDENCE, "The harness skipped 8 of 13 entries", RESULTS, "supported", ""]])
        number = (self.root / "CLAIMS.md").read_text(encoding="utf-8").split("\n").index(
            "| C2 | packet/evidence.md | The harness skipped 8 of 13 entries | review/results.txt | supported |  |") + 1
        code, lines = self.run_checker()
        self.assertEqual(code, 2, lines)
        self.assertEqual(lines, [f"stopped before any check: CLAIMS.md line {number}, row C2: 6 columns, expected 7"])

    def test_K17_a_run_creates_and_changes_nothing_and_opens_no_socket(self):
        self.claims([GOOD, REMOVED_ROW])
        self.write("packet/brief.md", "# Brief\n\n[the plan](plan.md#plan), [gone](gone.md), [x](https://example.invalid/)\n")
        before, paths = self.files(), set(self.root.rglob("*"))
        code, lines = self.run_checker()
        self.assertEqual(code, 1, lines)  # gone.md fails; the run still writes nothing
        self.assertEqual(self.files(), before, "no file changed, by content or by time")
        self.assertEqual(set(self.root.rglob("*")), paths, "no file or folder created")
        socket.socket.assert_not_called()
        socket.create_connection.assert_not_called()
        imported = set()
        for node in ast.walk(ast.parse((PROJECT / "tools" / "check_claims.py").read_text(encoding="utf-8"))):
            if isinstance(node, ast.Import):
                imported |= {alias.name for alias in node.names}
            elif isinstance(node, ast.ImportFrom):
                imported.add(node.module)
        self.assertFalse(imported & {"socket", "ssl", "http", "http.client", "urllib.request", "urllib"}, imported)

    def test_K18_exit_status_0_when_everything_matches_then_1_on_one_mismatch(self):
        self.claims([GOOD, REMOVED_ROW])
        self.write("packet/brief.md", "# Brief\n\n[the plan](plan.md#plan)\n")
        code, lines = self.run_checker()
        self.assertEqual(code, 0, lines)
        self.assertEqual(lines[-1], "summary: 2 claims, 0 failed; 2 links, 0 failed, 0 external and not fetched: ok")
        self.claims([GOOD, REMOVED_ROW[:5] + ["supported"] + REMOVED_ROW[6:]])
        code, lines = self.run_checker()
        self.assertEqual(code, 1, lines)
        self.assertEqual(lines[-1], "summary: 2 claims, 1 failed; 2 links, 0 failed, 0 external and not fetched: FAIL")

    def test_K19_the_checker_imports_nothing_from_agent_or_tools_and_the_agent_never_imports_it(self):
        graph = module_imports()
        checker = "tools.check_claims"
        self.assertIn(checker, graph)
        self.assertEqual(graph[checker], set())
        for module in (m for m in graph if m == "agent" or m.startswith("agent.")):
            self.assertNotIn(checker, reach(graph, module), module)
        source = ast.parse((PROJECT / "tools" / "check_claims.py").read_text(encoding="utf-8"))
        roots = {alias.name.split(".")[0] for node in ast.walk(source) if isinstance(node, ast.Import)
                 for alias in node.names}
        roots |= {(node.module or "").split(".")[0] for node in ast.walk(source)
                  if isinstance(node, ast.ImportFrom) and not node.level}
        self.assertFalse(roots & {"agent", "tools"}, roots)
        self.assertFalse(any(isinstance(node, ast.ImportFrom) and node.level for node in ast.walk(source)))


if __name__ == "__main__":
    unittest.main()
