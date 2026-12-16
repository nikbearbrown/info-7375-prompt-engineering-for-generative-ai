"""Tests for scripts/claimcheck.py.

Every test builds its own tree in a temporary directory, so none of them reads
or writes the project's real documents.  That matters more here than usual:
claimcheck's whole job is to report on this repository, and a test that read
the repository would pass or fail depending on what another workstream had
saved thirty seconds earlier.

Offline, deterministic, no clock, no network, standard library only
(CONTRACT.md 0.5).
"""

from __future__ import annotations

import importlib.util
import io
import os
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(HERE)
CLAIMCHECK_PATH = os.path.join(PROJECT_ROOT, "scripts", "claimcheck.py")


def _load():
    """Import scripts/claimcheck.py by path: scripts/ is not a package."""
    spec = importlib.util.spec_from_file_location("claimcheck_under_test",
                                                  CLAIMCHECK_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


cc = _load()


class TreeCase(unittest.TestCase):
    """Base class: build a throwaway tree and run claimcheck against it."""

    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="claimcheck-test-")
        self.addCleanup(shutil.rmtree, self.root, True)

    def write(self, rel, text):
        path = os.path.join(self.root, rel.replace("/", os.sep))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(text)
        return path

    def mkdir(self, rel):
        path = os.path.join(self.root, rel.replace("/", os.sep))
        os.makedirs(path, exist_ok=True)
        return path

    def run_main(self, *argv):
        """Run main() against the temp tree; returns (exit_code, stdout)."""
        saved = sys.stdout
        sys.stdout = io.StringIO()
        try:
            code = cc.main(["--root", self.root] + list(argv))
            return code, sys.stdout.getvalue()
        finally:
            sys.stdout = saved

    def report(self):
        return cc.build_report(self.root)


# ---------------------------------------------------------------------------
# Slugs and anchors
# ---------------------------------------------------------------------------

class SlugifyTests(unittest.TestCase):
    def test_plain_heading(self):
        self.assertEqual(cc.slugify("What it is"), "what-it-is")

    def test_punctuation_is_dropped_not_replaced(self):
        # "Where 2.6 and OpenTelemetry disagree" must land on the slug the
        # document's own table of contents links to.
        self.assertEqual(cc.slugify("Where §2.6 and OpenTelemetry disagree"),
                         "where-26-and-opentelemetry-disagree")

    def test_numbered_heading(self):
        self.assertEqual(cc.slugify("1. Directory layout"), "1-directory-layout")

    def test_code_and_emphasis_markers_are_removed(self):
        self.assertEqual(cc.slugify("The `read_logs` *tool*"), "the-read_logs-tool")

    def test_link_in_a_heading_keeps_only_its_text(self):
        self.assertEqual(cc.slugify("See [the gate](gate.md)"), "see-the-gate")

    def test_underscores_survive(self):
        self.assertEqual(cc.slugify("read_logs"), "read_logs")


class AnchorTests(unittest.TestCase):
    def test_atx_and_setext(self):
        text = "# Top\n\nBody\n\nSecond heading\n--------------\n"
        self.assertEqual(cc.heading_anchors(text), ["top", "second-heading"])

    def test_duplicate_headings_get_github_suffixes(self):
        text = "## Faults\n\n## Faults\n\n## Faults\n"
        self.assertEqual(cc.heading_anchors(text), ["faults", "faults-1", "faults-2"])

    def test_headings_inside_a_code_fence_are_not_anchors(self):
        text = "# Real\n\n```\n# Not a heading\n```\n"
        self.assertEqual(cc.heading_anchors(text), ["real"])

    def test_explicit_html_anchor(self):
        text = '<a id="hand-written"></a>\n\n# Top\n'
        self.assertEqual(cc.heading_anchors(text), ["hand-written", "top"])

    def test_a_horizontal_rule_after_a_blank_line_is_not_a_heading(self):
        text = "# Top\n\nparagraph\n\n---\n\n## Next\n"
        self.assertEqual(cc.heading_anchors(text), ["top", "next"])


# ---------------------------------------------------------------------------
# Link extraction
# ---------------------------------------------------------------------------

class ExtractLinkTests(unittest.TestCase):
    def targets(self, text):
        return [link["target"] for link in cc.extract_links(text)]

    def test_inline_link(self):
        self.assertEqual(self.targets("see [the plan](packet/plan.md) now"),
                         ["packet/plan.md"])

    def test_image_link_is_a_link(self):
        links = cc.extract_links("![a diagram](docs/x.png)")
        self.assertEqual(links[0]["target"], "docs/x.png")
        self.assertTrue(links[0]["image"])

    def test_reference_definition(self):
        self.assertEqual(self.targets("[plan]: packet/plan.md\n"), ["packet/plan.md"])

    def test_title_is_stripped_from_the_destination(self):
        self.assertEqual(self.targets('[a](packet/plan.md "The plan")'),
                         ["packet/plan.md"])

    def test_angle_bracket_destination(self):
        self.assertEqual(self.targets("[a](<packet/the plan.md>)"),
                         ["packet/the plan.md"])

    def test_link_text_may_wrap_across_lines(self):
        # service/README.md contains exactly this shape. A line-at-a-time
        # reader drops it silently, which is the one failure this tool may not
        # have.
        self.assertEqual(self.targets("see [the admin\nendpoint](#the-admin-endpoint)"),
                         ["#the-admin-endpoint"])

    def test_a_link_inside_a_code_span_is_not_a_link(self):
        self.assertEqual(self.targets("write `[text](target.md)` like this"), [])

    def test_a_link_inside_a_fenced_block_is_not_a_link(self):
        self.assertEqual(self.targets("```\n[text](target.md)\n```\n"), [])

    def test_one_stray_backtick_does_not_blank_the_rest_of_the_file(self):
        text = "a ` stray tick\n\n[real](real.md)\n"
        self.assertEqual(self.targets(text), ["real.md"])

    def test_line_numbers_are_one_based(self):
        links = cc.extract_links("intro\n\n[a](a.md)\n")
        self.assertEqual(links[0]["line"], 3)


class ClassifyTests(unittest.TestCase):
    def test_classes(self):
        self.assertEqual(cc.classify("https://example.com"), "external")
        self.assertEqual(cc.classify("mailto:a@b.c"), "external")
        self.assertEqual(cc.classify("//cdn.example.com/x"), "external")
        self.assertEqual(cc.classify("#section"), "anchor")
        self.assertEqual(cc.classify("packet/plan.md"), "relative")
        self.assertEqual(cc.classify("/packet/plan.md"), "absolute")
        self.assertEqual(cc.classify(""), "empty")


# ---------------------------------------------------------------------------
# Link checking against a real tree
# ---------------------------------------------------------------------------

class CheckLinkTests(TreeCase):
    def test_a_resolving_link_is_not_broken(self):
        self.write("packet/plan.md", "# Plan\n")
        self.write("README.md", "see [the plan](packet/plan.md)\n")
        report = self.report()
        self.assertEqual(report["broken_links"], [])
        self.assertEqual(report["links_checked"], 1)

    def test_a_missing_target_is_reported_with_file_and_line(self):
        self.write("README.md", "intro\n\nsee [the plan](packet/plan.md)\n")
        broken = self.report()["broken_links"]
        self.assertEqual(len(broken), 1)
        self.assertEqual(broken[0]["source"], "README.md")
        self.assertEqual(broken[0]["line"], 3)
        self.assertIn("packet/plan.md", broken[0]["reason"])

    def test_external_links_are_skipped_not_checked(self):
        self.write("README.md", "[x](https://example.com/nope)\n")
        report = self.report()
        self.assertEqual(report["links_checked"], 0)
        self.assertEqual(report["links_external"], 1)
        self.assertEqual(report["broken_links"], [])

    def test_a_link_to_a_directory_resolves(self):
        self.mkdir("evidence/runs")
        self.write("README.md", "[runs](evidence/runs)\n")
        self.assertEqual(self.report()["broken_links"], [])

    def test_relative_links_resolve_against_the_source_file(self):
        self.write("packet/a.md", "[b](b.md)\n")
        self.write("packet/b.md", "# B\n")
        self.assertEqual(self.report()["broken_links"], [])

    def test_a_parent_relative_link_resolves(self):
        self.write("packet/a.md", "[contract](../contracts/CONTRACT.md)\n")
        self.write("contracts/CONTRACT.md", "# C\n")
        self.assertEqual(self.report()["broken_links"], [])

    def test_a_link_escaping_the_project_is_broken(self):
        self.write("README.md", "[x](../../outside.md)\n")
        broken = self.report()["broken_links"]
        self.assertEqual(len(broken), 1)
        self.assertIn("outside the project", broken[0]["reason"])

    def test_percent_encoded_paths_are_decoded(self):
        self.write("docs/a b.md", "# A B\n")
        self.write("README.md", "[x](docs/a%20b.md)\n")
        self.assertEqual(self.report()["broken_links"], [])

    def test_an_empty_destination_is_broken(self):
        self.write("README.md", "[x]()\n")
        broken = self.report()["broken_links"]
        self.assertEqual(len(broken), 1)
        self.assertIn("empty", broken[0]["reason"])

    def test_an_absolute_link_resolves_from_the_project_root(self):
        self.write("packet/plan.md", "# Plan\n")
        self.write("packet/a.md", "[plan](/packet/plan.md)\n")
        self.assertEqual(self.report()["broken_links"], [])

    def test_sandbox_is_not_scanned(self):
        self.write("sandbox/scratch.md", "[nope](does-not-exist.md)\n")
        report = self.report()
        self.assertEqual(report["markdown_files"], [])
        self.assertEqual(report["broken_links"], [])

    def test_a_link_into_sandbox_still_resolves_if_the_file_is_there(self):
        # Not scanning sandbox/ is not the same as pretending it is empty.
        self.write("sandbox/notes.md", "# Notes\n")
        self.write("README.md", "[notes](sandbox/notes.md)\n")
        self.assertEqual(self.report()["broken_links"], [])


class AnchorCheckTests(TreeCase):
    def test_a_same_file_anchor_resolves(self):
        self.write("README.md", "[go](#what-it-is)\n\n## What it is\n")
        self.assertEqual(self.report()["broken_links"], [])

    def test_a_same_file_anchor_that_does_not_exist_is_broken(self):
        self.write("README.md", "[go](#what-it-was)\n\n## What it is\n")
        broken = self.report()["broken_links"]
        self.assertEqual(len(broken), 1)
        self.assertIn("no heading '#what-it-was'", broken[0]["reason"])

    def test_an_anchor_in_another_document_is_checked(self):
        self.write("packet/gates.md", "# Gates\n\n## The window\n")
        self.write("README.md", "[w](packet/gates.md#the-window)\n")
        self.assertEqual(self.report()["broken_links"], [])

    def test_a_real_file_at_a_renamed_section_is_still_a_broken_claim(self):
        self.write("packet/gates.md", "# Gates\n\n## The thirty-minute window\n")
        self.write("README.md", "[w](packet/gates.md#the-window)\n")
        broken = self.report()["broken_links"]
        self.assertEqual(len(broken), 1)
        self.assertEqual(broken[0]["resolved"], "packet/gates.md")

    def test_a_numbered_heading_gets_its_real_anchor_suggested(self):
        # "## 2. Toolchain" is #2-toolchain, not #toolchain. This is the
        # mistake a hand-written table of contents actually makes, so the
        # report names the heading that is there.
        self.write("a.md", "[t](#toolchain)\n\n## 2. Toolchain\n")
        broken = self.report()["broken_links"]
        self.assertEqual(broken[0]["suggestion"], "2-toolchain")
        self.assertIn("nearest heading is '#2-toolchain'", broken[0]["reason"])

    def test_no_suggestion_when_nothing_is_close(self):
        self.write("a.md", "[t](#zzzz)\n\n## Something else entirely\n")
        self.assertNotIn("suggestion", self.report()["broken_links"][0])

    def test_an_anchor_on_a_non_markdown_target_is_not_judged(self):
        self.write("agent/gate.py", "# code\n")
        self.write("README.md", "[g](agent/gate.py#L10)\n")
        self.assertEqual(self.report()["broken_links"], [])

    def test_a_missing_file_is_reported_once_not_twice(self):
        self.write("README.md", "[g](packet/gone.md#somewhere)\n")
        self.assertEqual(len(self.report()["broken_links"]), 1)


class LineRangeClaimTests(TreeCase):
    """`[agent/policy.py:28-47](../agent/policy.py)` claims three things: the
    file exists, the link points at that file, and the file is that long."""

    def test_the_pattern_is_recognised(self):
        self.assertEqual(cc._line_range_claim("agent/policy.py:28-47"),
                         ("agent/policy.py", 28, 47))
        self.assertEqual(cc._line_range_claim("read_logs.py:20"),
                         ("read_logs.py", 20, 20))
        self.assertIsNone(cc._line_range_claim("the allow-list"))
        self.assertIsNone(cc._line_range_claim("CONTRACT.md"))

    def test_a_claim_that_fits_the_file_holds(self):
        self.write("agent/policy.py", "\n".join("line %d" % n for n in range(1, 101)))
        self.write("packet/a.md", "[agent/policy.py:28-47](../agent/policy.py)\n")
        claims = self.report()["line_claims"]
        self.assertEqual(len(claims), 1)
        self.assertEqual(claims[0]["problems"], [])

    def test_a_line_past_the_end_of_the_file_does_not_hold(self):
        self.write("agent/policy.py", "one\ntwo\nthree\n")
        self.write("packet/a.md", "[agent/policy.py:28-47](../agent/policy.py)\n")
        problems = self.report()["line_claims"][0]["problems"]
        self.assertEqual(len(problems), 1)
        self.assertIn("past the end", problems[0])

    def test_text_naming_a_different_file_does_not_hold(self):
        self.write("agent/policy.py", "a\nb\nc\n")
        self.write("agent/gate.py", "a\nb\nc\n")
        self.write("packet/a.md", "[agent/policy.py:2](../agent/gate.py)\n")
        problems = self.report()["line_claims"][0]["problems"]
        self.assertIn("the text names agent/policy.py", problems[0])

    def test_a_failing_range_is_advisory_by_default(self):
        self.write("agent/policy.py", "one\n")
        self.write("packet/a.md", "[agent/policy.py:900](../agent/policy.py)\n")
        code, out = self.run_main()
        self.assertEqual(code, 0)
        self.assertIn("DOES NOT HOLD", out)

    def test_strict_makes_a_failing_range_fail(self):
        self.write("agent/policy.py", "one\n")
        self.write("packet/a.md", "[agent/policy.py:900](../agent/policy.py)\n")
        code, _ = self.run_main("--strict")
        self.assertEqual(code, 1)

    def test_a_range_on_a_missing_file_is_a_broken_link_not_a_range_claim(self):
        self.write("packet/a.md", "[agent/gone.py:1-5](../agent/gone.py)\n")
        report = self.report()
        self.assertEqual(len(report["broken_links"]), 1)
        self.assertEqual(report["line_claims"], [])


# ---------------------------------------------------------------------------
# CONTRACT section 1
# ---------------------------------------------------------------------------

LAYOUT_DOC = """# A contract

## 1. Directory layout

```
final-project/
  agent/            the investigating agent
    tools/          one module per allowed tool
  packet/           the ten documents
  NOTES.txt         a file, not a directory
```

## 2. Something else
"""


class ContractLayoutTests(TreeCase):
    def test_the_tree_is_parsed_with_its_nesting(self):
        entries = cc.parse_contract_layout(LAYOUT_DOC)
        self.assertEqual(entries, [
            ("NOTES.txt", False),
            ("agent", True),
            ("agent/tools", True),
            ("packet", True),
        ])

    def test_no_section_one_means_nothing_is_claimed(self):
        self.assertEqual(cc.parse_contract_layout("# Doc\n\nno layout here\n"), [])

    def test_every_path_present_means_nothing_missing(self):
        self.write("contracts/CONTRACT.md", LAYOUT_DOC)
        self.mkdir("agent/tools")
        self.mkdir("packet")
        self.write("NOTES.txt", "hi\n")
        expected, missing, found = cc.check_contract_paths(self.root)
        self.assertTrue(found)
        self.assertEqual(len(expected), 4)
        self.assertEqual(missing, [])

    def test_a_missing_directory_is_reported(self):
        self.write("contracts/CONTRACT.md", LAYOUT_DOC)
        self.mkdir("agent/tools")
        self.write("NOTES.txt", "hi\n")
        _, missing, _ = cc.check_contract_paths(self.root)
        self.assertEqual([m["path"] for m in missing], ["packet/"])

    def test_a_directory_standing_in_for_a_file_is_still_missing(self):
        self.write("contracts/CONTRACT.md", LAYOUT_DOC)
        self.mkdir("agent/tools")
        self.mkdir("packet")
        self.mkdir("NOTES.txt")
        _, missing, _ = cc.check_contract_paths(self.root)
        self.assertEqual([m["path"] for m in missing], ["NOTES.txt"])

    def test_no_contract_at_all_is_reported_not_crashed(self):
        expected, missing, found = cc.check_contract_paths(self.root)
        self.assertFalse(found)
        self.assertEqual((expected, missing), ([], []))


# ---------------------------------------------------------------------------
# Numbers claimed in prose
# ---------------------------------------------------------------------------

class TestClaimTests(TreeCase):
    def test_it_collects_both_spellings(self):
        self.write("a.md", "The suite has 363 tests.\n")
        self.write("b.md", "Ran 17 tests in 0.1s\n")
        claims = self.report()["test_claims"]
        self.assertEqual([(c["number"], c["ran"]) for c in claims],
                         [(17, True), (363, False)])

    def test_a_single_test_is_counted(self):
        self.write("a.md", "1 test passed\n")
        self.assertEqual(self.report()["test_claims"][0]["number"], 1)

    def test_a_number_inside_a_code_block_is_collected_and_marked(self):
        self.write("a.md", "```\nRan 363 tests in 1.2s\n```\n")
        claim = self.report()["test_claims"][0]
        self.assertEqual(claim["number"], 363)
        self.assertTrue(claim["in_code_block"])

    def test_source_and_line_travel_with_the_number(self):
        self.write("docs/a.md", "line one\nthere are 42 tests here\n")
        claim = self.report()["test_claims"][0]
        self.assertEqual((claim["source"], claim["line"]), ("docs/a.md", 2))

    def test_disagreeing_numbers_are_both_shown_in_the_output(self):
        self.write("a.md", "72 tests\n")
        self.write("b.md", "363 tests\n")
        _, out = self.run_main()
        self.assertIn("2 distinct numbers claimed across 2 files: 72, 363", out)
        self.assertIn("a.md", out)
        self.assertIn("b.md", out)

    def test_the_default_output_groups_and_verbose_shows_every_line(self):
        self.write("a.md", "72 tests\nand again 72 tests\n")
        _, grouped = self.run_main()
        _, detailed = self.run_main("--verbose")
        self.assertNotIn("a.md:2", grouped)
        self.assertIn("a.md:2", detailed)
        self.assertIn("one number claimed everywhere: 72", grouped)

    def test_numbers_never_move_the_exit_code(self):
        self.write("a.md", "72 tests\n")
        self.write("b.md", "363 tests\n")
        self.write("contracts/CONTRACT.md", "# c\n")
        code, _ = self.run_main()
        self.assertEqual(code, 0)

    def test_strict_makes_a_disagreement_fail(self):
        self.write("a.md", "72 tests\n")
        self.write("b.md", "363 tests\n")
        code, _ = self.run_main("--strict")
        self.assertEqual(code, 1)


# ---------------------------------------------------------------------------
# Command blocks
# ---------------------------------------------------------------------------

class CommandBlockTests(TreeCase):
    def test_only_command_tagged_blocks_are_collected(self):
        self.write("a.md", "```bash\nls\n```\n\n```json\n{}\n```\n\n```console\npwd\n```\n")
        langs = sorted(b["lang"] for b in self.report()["command_blocks"])
        self.assertEqual(langs, ["bash", "console"])

    def test_a_script_that_exists_resolves(self):
        self.write("scripts/claimcheck.py", "print(1)\n")
        self.write("a.md", "```bash\npython3 scripts/claimcheck.py\n```\n")
        invocations = self.report()["command_invocations"]
        self.assertEqual(len(invocations), 1)
        self.assertTrue(invocations[0]["exists"])

    def test_a_script_that_does_not_exist_is_reported(self):
        self.write("a.md", "```bash\npython3 scripts/gone.py\n```\n")
        invocation = self.report()["command_invocations"][0]
        self.assertFalse(invocation["exists"])
        self.assertEqual(invocation["ref"], "scripts/gone.py")

    def test_a_module_is_resolved_to_a_package_or_file(self):
        self.write("agent/__init__.py", "")
        self.write("a.md", "```bash\npython3 -m agent run --run-dir x\n```\n")
        self.assertTrue(self.report()["command_invocations"][0]["exists"])

    def test_a_dotted_test_module_is_resolved_to_its_file(self):
        self.write("tests/test_gate.py", "")
        self.write("a.md", "```bash\npython3 -m unittest tests.test_gate -q\n```\n")
        invocations = self.report()["command_invocations"]
        self.assertEqual([i["ref"] for i in invocations], ["tests.test_gate"])
        self.assertTrue(invocations[0]["exists"])

    def test_a_module_that_does_not_exist_is_reported(self):
        self.write("a.md", "```bash\npython3 -m tracecase show run-1\n```\n")
        invocation = self.report()["command_invocations"][0]
        self.assertEqual(invocation["ref"], "tracecase")
        self.assertFalse(invocation["exists"])

    def test_an_executable_resolves_next_to_the_document(self):
        # `./mvnw` in service/README.md means service/mvnw.
        self.write("service/mvnw", "#!/bin/sh\n")
        self.write("service/README.md", "```bash\n./mvnw -q package\n```\n")
        self.assertTrue(self.report()["command_invocations"][0]["exists"])

    def test_an_executable_resolves_from_the_project_root_too(self):
        self.write("scripts/service-up.sh", "#!/bin/sh\n")
        self.write("service/README.md", "```bash\n./scripts/service-up.sh\n```\n")
        self.assertTrue(self.report()["command_invocations"][0]["exists"])

    def test_commented_lines_and_prompts_are_handled(self):
        self.write("scripts/x.py", "")
        self.write("a.md", "```bash\n# python3 scripts/gone.py\n$ python3 scripts/x.py\n```\n")
        invocations = self.report()["command_invocations"]
        self.assertEqual([i["ref"] for i in invocations], ["scripts/x.py"])

    def test_segments_after_and_and_are_checked(self):
        self.write("service/pom.xml", "")
        self.write("a.md", "```bash\ncd service && python3 scripts/gone.py\n```\n")
        self.assertEqual([i["ref"] for i in self.report()["command_invocations"]],
                         ["scripts/gone.py"])

    def test_stdlib_modules_are_not_reported_as_missing(self):
        self.write("a.md", "```bash\npython3 -m unittest\n```\n")
        self.assertEqual(self.report()["command_invocations"], [])

    def test_an_unresolved_command_does_not_move_the_exit_code(self):
        self.write("a.md", "```bash\npython3 scripts/gone.py\n```\n")
        code, out = self.run_main()
        self.assertEqual(code, 0)
        self.assertIn("UNRESOLVED", out)

    def test_strict_makes_an_unresolved_command_fail(self):
        self.write("a.md", "```bash\npython3 scripts/gone.py\n```\n")
        code, _ = self.run_main("--strict")
        self.assertEqual(code, 1)

    def test_an_unbalanced_quote_does_not_crash_the_run(self):
        self.write("a.md", "```bash\ncurl -d '{\"a\": 1} http://x\n```\n")
        code, _ = self.run_main()
        self.assertEqual(code, 0)


# ---------------------------------------------------------------------------
# The command-line contract
# ---------------------------------------------------------------------------

class ExitCodeTests(TreeCase):
    def test_a_clean_tree_exits_zero(self):
        self.write("packet/plan.md", "# Plan\n")
        self.write("README.md", "[plan](packet/plan.md)\n")
        code, out = self.run_main()
        self.assertEqual(code, 0)
        self.assertIn("links: 1 checked, 0 broken; files: 0 expected, 0 missing", out)

    def test_a_broken_link_exits_one(self):
        self.write("README.md", "[plan](packet/plan.md)\n")
        code, out = self.run_main()
        self.assertEqual(code, 1)
        self.assertIn("links: 1 checked, 1 broken", out)

    def test_a_missing_contract_path_exits_one(self):
        self.write("contracts/CONTRACT.md", LAYOUT_DOC)
        code, out = self.run_main()
        self.assertEqual(code, 1)
        self.assertIn("files: 4 expected, 4 missing", out)

    def test_the_summary_line_is_the_last_line(self):
        self.write("README.md", "# hi\n")
        _, out = self.run_main()
        last = [line for line in out.strip().split("\n") if line.strip()][-1]
        self.assertRegex(
            last,
            r"^links: \d+ checked, \d+ broken; files: \d+ expected, \d+ missing$")

    def test_broken_links_are_printed_with_source_and_line(self):
        self.write("README.md", "one\ntwo\n[plan](packet/plan.md)\n")
        _, out = self.run_main()
        self.assertIn("README.md:3", out)

    def test_an_empty_tree_is_clean(self):
        code, out = self.run_main()
        self.assertEqual(code, 0)
        self.assertIn("links: 0 checked, 0 broken; files: 0 expected, 0 missing", out)

    def test_a_missing_root_exits_one_without_a_traceback(self):
        saved = sys.stderr
        sys.stderr = io.StringIO()
        try:
            code = cc.main(["--root", os.path.join(self.root, "nope")])
        finally:
            sys.stderr = saved
        self.assertEqual(code, 1)

    def test_json_output_parses_and_carries_the_counts(self):
        import json
        self.write("README.md", "[plan](packet/plan.md)\n")
        code, out = self.run_main("--json")
        payload = json.loads(out)
        self.assertEqual(code, 1)
        self.assertEqual(payload["links_checked"], 1)
        self.assertEqual(len(payload["broken_links"]), 1)

    def test_output_is_deterministic(self):
        self.write("packet/plan.md", "# Plan\n")
        self.write("packet/gates.md", "[plan](plan.md)\n[gone](nope.md)\n")
        self.write("README.md", "[plan](packet/plan.md)\n[gone](also-nope.md)\n")
        first = self.run_main()
        second = self.run_main()
        self.assertEqual(first, second)


class ScannedFileTests(TreeCase):
    def test_markdown_anywhere_in_the_tree_is_scanned(self):
        self.write("README.md", "# a\n")
        self.write("eval/labels/_HOW-TO-SCORE.md", "# b\n")
        self.write("faults/scenarios/README.md", "# c\n")
        self.assertEqual(self.report()["markdown_files"],
                         ["README.md", "eval/labels/_HOW-TO-SCORE.md",
                          "faults/scenarios/README.md"])

    def test_build_output_and_dot_directories_are_skipped(self):
        self.write("service/target/notes.md", "[x](gone.md)\n")
        self.write(".github/notes.md", "[x](gone.md)\n")
        self.write("docs/__pycache__/notes.md", "[x](gone.md)\n")
        self.assertEqual(self.report()["markdown_files"], [])

    def test_non_markdown_files_are_not_scanned(self):
        self.write("notes.txt", "[x](gone.md)\n")
        self.assertEqual(self.report()["markdown_files"], [])


class ThisProjectTests(unittest.TestCase):
    """The one place the real tree is touched -- and only for shape, never
    for a verdict.  Asserting that this repository's links all resolve would
    make this test file fail whenever another workstream is mid-write."""

    def test_the_checker_runs_on_the_real_project_without_raising(self):
        report = cc.build_report(PROJECT_ROOT)
        self.assertIn("contracts/CONTRACT.md", report["markdown_files"])
        self.assertTrue(report["contract_found"])
        self.assertIn(1 if report["broken_links"] else 0, (0, 1))

    def test_the_contract_layout_is_read_from_the_real_contract(self):
        expected, _, found = cc.check_contract_paths(PROJECT_ROOT)
        self.assertTrue(found)
        self.assertIn(("packet", True), expected)
        self.assertIn(("agent/tools", True), expected)


if __name__ == "__main__":
    unittest.main()
