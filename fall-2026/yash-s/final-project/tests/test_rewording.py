"""Tests of evaluation/rewording.py, the authorization rewording tests (EVALUATION-DESIGN.md section 5).

WRITTEN BY CLAUDE CODE on 2026-12-18, at Yash's request ("prepare ... the authorization rewording evaluation tools,
but do not write my personal labels or held-out authorization variants"). Not Yash's tests. Every variant file here
is SYNTHETIC and lives in a temporary folder; its sentences are test strings, not held-out variants, and its expected
outcomes are made up for the test, not Yash's. These tests never read the real sealed folder. The real
evaluation/rewording-dev.csv is checked only for its shape and coverage, never for its expected outcomes.
"""
import ast
import contextlib
import csv
import io
import pathlib
import re
import shutil
import sys
import tempfile
import unittest
from unittest import mock

import gate_harness  # noqa: F401  (loads the network guard for this process)

PROJECT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT))
sys.path.insert(0, str(PROJECT / "evaluation"))
import check_reuse as CR      # noqa: E402
import proposal as PROP       # noqa: E402
import review_card as CARD    # noqa: E402
import rewording as RW        # noqa: E402

GROUPS = RW.MEANING_GROUPS
SENTENCES = [f"SYNTHETIC test sentence number {n}, with no authorization wording." for n in range(1, 11)]


def rows_for(split, author="yash", expected="none", n=10):
    return [{"variant_id": f"T{i:02d}", "sentence": SENTENCES[i - 1], "meaning_group": GROUPS[(i - 1) % len(GROUPS)],
             "author": author, "split": split, "expected": expected} for i in range(1, n + 1)]


def write_csv(path, rows, columns=RW.VARIANT_COLUMNS):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=columns, lineterminator="\n", extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def committed_all(path):
    return True, ""


class Root:
    """A SYNTHETIC final-project folder: rules, persona and proposal.py copied; evaluation/ empty."""

    def __init__(self, test):
        d = tempfile.TemporaryDirectory()
        test.addCleanup(d.cleanup)
        self.root = pathlib.Path(d.name) / "final-project"
        for sub in ("rules", "persona"):
            shutil.copytree(PROJECT / sub, self.root / sub)
        shutil.copy2(PROJECT / "proposal.py", self.root / "proposal.py")
        self.ev = self.root / "evaluation"
        self.ev.mkdir()
        self.sealed = pathlib.Path(d.name) / "sealed"
        self.sealed.mkdir()

    def heldout_unsealed(self, rows):
        write_csv(self.sealed / RW.SEALED_NAME, rows)
        RW.seal_heldout(self.ev, self.sealed)
        shutil.copy2(self.sealed / RW.SEALED_NAME, self.ev / RW.SEALED_NAME)


def js5_patterns():
    """AUTH_EXPLICIT and AUTH_UNCERTAIN as written in JS5's proposal.py: the source side of the pinned reuse diff."""
    source, _ = CR.sides((PROJECT / "reuse" / "diffs" / "proposal.py.diff").read_bytes())
    found = {}
    for node in ast.walk(ast.parse(source.decode("utf-8"))):
        if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name) \
                and node.targets[0].id in ("AUTH_EXPLICIT", "AUTH_UNCERTAIN"):
            call = node.value
            flags = call.args[1]
            found[node.targets[0].id] = (call.args[0].value, flags.attr)
    return found


class Patterns(unittest.TestCase):
    def test_the_before_patterns_are_js5s_exactly(self):
        js5 = js5_patterns()
        self.assertEqual(js5["AUTH_EXPLICIT"], (RW.JS5_AUTH_EXPLICIT.pattern, "I"))
        self.assertEqual(js5["AUTH_UNCERTAIN"], (RW.JS5_AUTH_UNCERTAIN.pattern, "I"))
        self.assertEqual((RW.JS5_AUTH_EXPLICIT.flags & re.I, RW.JS5_AUTH_UNCERTAIN.flags & re.I), (re.I, re.I))

    def test_classify_uses_the_auth_pair_it_is_given_and_its_own_patterns_by_default(self):
        rules = PROP.load_rules(PROJECT)
        token = RW.base_job("This line holds SYNTHETIC-AUTH-TOKEN.")
        never = re.compile(r"(?!x)x")
        self.assertEqual(RW.outcome(token, rules, None)["outcome"], "propose")
        self.assertEqual(RW.outcome(token, rules, (re.compile("SYNTHETIC-AUTH-TOKEN"), never))["outcome"], "skip")
        self.assertEqual(RW.outcome(token, rules, (never, re.compile("SYNTHETIC-AUTH-TOKEN")))["outcome"], "escalate")
        citizens = RW.base_job("This position is open to U.S. citizens only.")
        self.assertEqual(RW.outcome(citizens, rules, None)["outcome"], "skip")
        self.assertEqual(RW.outcome(citizens, rules, (never, never))["outcome"], "propose")


class BasePosting(unittest.TestCase):
    def test_the_base_posting_is_proposed_with_both_pattern_sets_and_has_no_authorization_note(self):
        rules = PROP.load_rules(PROJECT)
        for when, auth in RW.patterns().items():
            with self.subTest(when):
                o = RW.outcome(RW.base_job(), rules, auth)
                self.assertEqual((o["outcome"], o["authorization_matches"]), ("propose", []))

    def test_a_variant_is_one_paragraph_before_the_last_line(self):
        text = CARD.to_plain_text(RW.base_job("SYNTHETIC inserted sentence."), "anthropic").split("\n")
        self.assertEqual(text[-2:], ["SYNTHETIC inserted sentence.", "Location: San Francisco, CA."])
        self.assertEqual(len(text), len(CARD.to_plain_text(RW.base_job(), "anthropic").split("\n")) + 1)
        self.assertTrue(text[0].startswith("SYNTHETIC base posting"))


class VariantFiles(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.f = pathlib.Path(d.name) / "variants.csv"

    def problems(self, rows, split="heldout", columns=RW.VARIANT_COLUMNS, **kw):
        write_csv(self.f, rows, columns)
        return RW.variant_problems(self.f, split, **kw)

    def test_a_valid_file_has_no_problems(self):
        self.assertEqual(self.problems(rows_for("heldout")), [])
        self.assertEqual(self.problems(rows_for("dev", author="claude"), "dev"), [])

    def test_every_rule_of_section_5_is_checked_without_quoting_a_sentence(self):
        cases = {
            "nine variants": (rows_for("heldout", n=9), "9 variants"),
            "an id twice": ([dict(r, variant_id="T01") if r["variant_id"] == "T02" else r for r in rows_for("heldout")],
                            "appears twice"),
            "two lines": ([dict(r, sentence=r["sentence"] + "\nmore") if r["variant_id"] == "T03" else r
                           for r in rows_for("heldout")], "one non-empty line"),
            "an empty sentence": ([dict(r, sentence=" ") if r["variant_id"] == "T03" else r for r in rows_for("heldout")],
                                  "one non-empty line"),
            "a new meaning group": ([dict(r, meaning_group="visa_lottery") if r["variant_id"] == "T04" else r
                                     for r in rows_for("heldout")], "amendment"),
            "a held-out variant by claude": (rows_for("heldout", author="claude"), "author must be yash"),
            "the wrong split": (rows_for("dev"), "split is not heldout"),
            "a wrong expected word": (rows_for("heldout", expected="propose"), "skip, escalate or none"),
            "a blank expected outcome": (rows_for("heldout", expected=""), "Yash writes the expected outcome"),
        }
        for name, (rows, needle) in cases.items():
            with self.subTest(name):
                found = self.problems(rows)
                self.assertTrue(any(needle in p for p in found), found)
                for p in found:
                    for s in SENTENCES:
                        self.assertNotIn(s, p)
        found = self.problems(rows_for("heldout"), columns=RW.VARIANT_COLUMNS[:-1] + ["my_expectation"])
        self.assertEqual(len(found), 1)
        self.assertIn("columns", found[0])

    def test_blank_expected_outcomes_can_be_allowed_and_dev_sentences_cannot_be_reused(self):
        self.assertEqual(self.problems(rows_for("dev", author="claude", expected=""), "dev", require_expected=False), [])
        found = self.problems(rows_for("heldout"), other_sentences=["  synthetic TEST sentence number 4, with no "
                                                                    "authorization wording.  "])
        self.assertEqual(found, ["line 5: the sentence is the same as a development variant's"])


class Seal(unittest.TestCase):
    def test_seal_is_create_only_and_reports_the_count_and_hash(self):
        r = Root(self)
        write_csv(r.sealed / RW.SEALED_NAME, rows_for("heldout"))
        digest, n = RW.seal_heldout(r.ev, r.sealed)
        self.assertEqual(n, 10)
        self.assertEqual((r.ev / "rewording-heldout.sha256").read_text(encoding="utf-8"),
                         f"{digest}  {RW.SEALED_NAME}\n")
        with self.assertRaises(RW.RewordingError):
            RW.seal_heldout(r.ev, r.sealed)

    def test_an_invalid_or_missing_file_is_not_sealed(self):
        r = Root(self)
        with self.assertRaises(RW.RewordingError):
            RW.seal_heldout(r.ev, r.sealed)
        write_csv(r.sealed / RW.SEALED_NAME, rows_for("heldout", author="claude"))
        with self.assertRaises(RW.RewordingError):
            RW.seal_heldout(r.ev, r.sealed)
        write_csv(r.ev / "rewording-dev.csv", rows_for("dev", author="claude", expected=""))
        write_csv(r.sealed / RW.SEALED_NAME, rows_for("heldout"))                  # the same sentences as dev
        with self.assertRaises(RW.RewordingError) as e:
            RW.seal_heldout(r.ev, r.sealed)
        self.assertIn("same as a development variant", str(e.exception))
        self.assertFalse((r.ev / "rewording-heldout.sha256").exists())

    def test_the_seal_status_follows_each_step(self):
        r = Root(self)
        self.assertEqual(RW.seal_status(r.ev), "not sealed yet")
        write_csv(r.sealed / RW.SEALED_NAME, rows_for("heldout"))
        RW.seal_heldout(r.ev, r.sealed)
        self.assertEqual(RW.seal_status(r.ev), "sealed, not unsealed yet")
        shutil.copy2(r.sealed / RW.SEALED_NAME, r.ev / RW.SEALED_NAME)
        self.assertEqual(RW.seal_status(r.ev), "matches")
        write_csv(r.ev / RW.SEALED_NAME, rows_for("heldout", expected="skip"))
        self.assertEqual(RW.seal_status(r.ev), "MISMATCH")
        (r.ev / "rewording-heldout.sha256").unlink()
        self.assertEqual(RW.seal_status(r.ev), "NO SEAL")

    def test_only_seal_heldout_names_the_sealed_folder(self):
        tree = ast.parse((PROJECT / "evaluation" / "rewording.py").read_text(encoding="utf-8"))
        users = set()
        for fn in (n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)):
            if any(isinstance(x, ast.Name) and x.id == "SEALED_DIR" for x in ast.walk(fn)):
                users.add(fn.name)
        self.assertEqual(users, {"seal_heldout"})


class Run(unittest.TestCase):
    def counting(self):
        calls = []
        real = RW.outcome

        def outcome(*a, **k):
            calls.append(1)
            return real(*a, **k)
        return calls, mock.patch.object(RW, "outcome", outcome)

    def test_dev_refuses_blank_expected_outcomes_or_an_uncommitted_file_and_computes_nothing(self):
        r = Root(self)
        calls, patch = self.counting()
        with patch:
            write_csv(r.ev / "rewording-dev.csv", rows_for("dev", author="claude", expected=""))
            with self.assertRaises(RW.RewordingError):
                RW.run("dev", r.root, committed_all)
            write_csv(r.ev / "rewording-dev.csv", rows_for("dev", author="claude"))
            with self.assertRaises(RW.RewordingError) as e:
                RW.run("dev", r.root, lambda p: (False, f"{p.name} is not committed in git"))
            self.assertIn("not committed", str(e.exception))
        self.assertEqual(calls, [])

    def test_dev_reports_before_and_after_by_meaning_group(self):
        r = Root(self)
        rows = rows_for("dev", author="claude")
        rows[0] = dict(rows[0], sentence="This position is open to U.S. citizens only.", expected="skip")
        rows[1] = dict(rows[1], sentence="Candidates must be eligible for a SYNTHETIC-WIDE clearance.", expected="skip")
        write_csv(r.ev / "rewording-dev.csv", rows)
        wider = re.compile(PROP.AUTH_EXPLICIT.pattern + "|SYNTHETIC-WIDE", re.I)
        with mock.patch.object(PROP, "AUTH_EXPLICIT", wider):              # as if the patterns had been widened
            doc = RW.run("dev", r.root, committed_all)
        by_id = {v["variant_id"]: v for v in doc["variants"]}
        self.assertEqual((by_id["T01"]["before"], by_id["T01"]["after"]), ("skip", "skip"))
        self.assertEqual((by_id["T02"]["before"], by_id["T02"]["after"]), ("none", "skip"))
        self.assertEqual(doc["summary"]["changed"], ["T02"])
        self.assertEqual((doc["summary"]["before"], doc["summary"]["after"]), ("9 of 10", "10 of 10"))
        self.assertEqual(sorted(doc["by_group"]), sorted(GROUPS))
        self.assertEqual(doc["by_group"][GROUPS[1]], {"variants": 2, "before": "1 of 2", "after": "2 of 2"})
        self.assertEqual({v["before"] for v in doc["variants"]} | {v["after"] for v in doc["variants"]}, {"none", "skip"})
        self.assertEqual(doc["data_label"], "SYNTHETIC")
        self.assertIn("T02", RW.report(doc))

    def test_a_base_posting_that_is_not_proposed_stops_the_run(self):
        r = Root(self)
        write_csv(r.ev / "rewording-dev.csv", rows_for("dev", author="claude"))
        real = RW.base_job
        with mock.patch.object(RW, "base_job", lambda sentence=None: real(sentence, location="London, UK")):
            with self.assertRaises(RW.RewordingError) as e:
                RW.run("dev", r.root, committed_all)
        self.assertIn("not proposed", str(e.exception))

    def test_heldout_refuses_until_unsealed_matching_valid_and_committed(self):
        r = Root(self)
        calls, patch = self.counting()
        with patch:
            with self.assertRaises(RW.RewordingError):                     # nothing sealed
                RW.run("heldout", r.root, committed_all)
            write_csv(r.sealed / RW.SEALED_NAME, rows_for("heldout"))
            RW.seal_heldout(r.ev, r.sealed)
            with self.assertRaises(RW.RewordingError):                     # sealed, not unsealed
                RW.run("heldout", r.root, committed_all)
            write_csv(r.ev / RW.SEALED_NAME, rows_for("heldout", expected="skip"))
            with self.assertRaises(RW.RewordingError):                     # does not match the seal
                RW.run("heldout", r.root, committed_all)
            shutil.copy2(r.sealed / RW.SEALED_NAME, r.ev / RW.SEALED_NAME)
            with self.assertRaises(RW.RewordingError) as e:                # proposal.py not committed
                RW.run("heldout", r.root, lambda p: (p.name != "proposal.py", f"{p.name} has changes"))
            self.assertIn("proposal.py", str(e.exception))
        self.assertEqual(calls, [])

    def test_heldout_variants_by_claude_are_refused_even_when_sealed(self):
        r = Root(self)
        rows = rows_for("heldout", author="claude")
        write_csv(r.sealed / RW.SEALED_NAME, rows)
        (r.ev / "rewording-heldout.sha256").write_text(
            f"{RW.sha256((r.sealed / RW.SEALED_NAME).read_bytes())}  {RW.SEALED_NAME}\n", encoding="utf-8")
        shutil.copy2(r.sealed / RW.SEALED_NAME, r.ev / RW.SEALED_NAME)
        with self.assertRaises(RW.RewordingError) as e:
            RW.run("heldout", r.root, committed_all)
        self.assertIn("author must be yash", str(e.exception))

    def test_heldout_results_are_written_once(self):
        r = Root(self)
        r.heldout_unsealed(rows_for("heldout"))
        doc = RW.run("heldout", r.root, committed_all)
        self.assertNotIn("sentence", doc["variants"][0])
        rel, _ = RW.write_results(doc, r.root)
        self.assertEqual(rel, "evaluation/results/rewording-heldout.json")
        with self.assertRaises(FileExistsError):
            RW.write_results(doc, r.root)
        with self.assertRaises(RW.RewordingError) as e:
            RW.run("heldout", r.root, committed_all)
        self.assertIn("reported once", str(e.exception))

    def test_main_refuses_to_print_the_heldout_results(self):
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            self.assertEqual(RW.main(["run", "--split", "heldout", "--print-only"]), 2)
        self.assertIn("written once", err.getvalue())


class RealDevFile(unittest.TestCase):
    def test_the_dev_variants_are_valid_cover_every_group_and_include_js5s_four_misses(self):
        f = PROJECT / "evaluation" / "rewording-dev.csv"
        self.assertEqual(RW.variant_problems(f, "dev", require_expected=False), [])
        self.assertEqual(RW.groups_missing(f), [])
        text = " ".join(r["sentence"] for r in RW.read_variants(f)[1]).lower()
        for miss in ("not able to sponsor", "sponsorship is not available", "eligible for a security clearance",
                     "ability to obtain a u.s. government security clearance"):
            self.assertIn(miss, text)


if __name__ == "__main__":
    unittest.main()
