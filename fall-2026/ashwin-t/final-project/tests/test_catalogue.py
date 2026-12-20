"""Tests for the fault catalogue and the synthetic evidence it describes.

Two things are under test here.

1. `faults/catalogue.json` matches the schema in CONTRACT.md 4 and satisfies
   the counting rules in it (>= 5 deliberate_failure, >= 3 answerable:false,
   split only ever "dev" or "held-out").

2. `faults/generate.py` writes run folders that match the on-disk shapes in
   CONTRACT.md 2.6 byte-for-byte, and does so deterministically: same scenario
   id, byte-identical output, every time.

Everything runs offline, with no clock and no model call (CONTRACT.md 0.1,
0.5). The generator is loaded by path rather than imported as a package,
because `faults/` is deliberately not a Python package -- it is a data
directory with one script in it.
"""

from __future__ import annotations

import importlib.util
import json
import os
import re
import shutil
import tempfile
import unittest

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FAULTS_DIR = os.path.join(PROJECT_ROOT, "faults")
CATALOGUE_PATH = os.path.join(FAULTS_DIR, "catalogue.json")
GENERATE_PATH = os.path.join(FAULTS_DIR, "generate.py")
SCENARIOS_DIR = os.path.join(FAULTS_DIR, "scenarios")


def _load_generator():
    spec = importlib.util.spec_from_file_location("faults_generate", GENERATE_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


GEN = _load_generator()

with open(CATALOGUE_PATH, "r", encoding="utf-8") as _handle:
    CATALOGUE = json.load(_handle)

# CONTRACT.md 4, in order. The order matters: 2. says "keys in the order given".
SCENARIO_KEYS = [
    "scenario_id",
    "title",
    "family",
    "injector",
    "true_cause",
    "answerable",
    "split",
    "deliberate_failure",
]

REQUIRED_FAMILIES = {
    "stale-cache",
    "slow-query",
    "exhausted-connection-pool",
    "bad-config-deploy",
    "queue-backlog",
}

TS_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
ID_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
HEX_RE = re.compile(r"^[0-9a-f]+$")


class TestCatalogueSchema(unittest.TestCase):
    """CONTRACT.md 4: shape of every record."""

    def test_catalogue_is_a_json_array(self):
        self.assertIsInstance(CATALOGUE, list)
        self.assertGreaterEqual(len(CATALOGUE), 14, "the brief requires at least 14 scenarios")

    def test_every_record_has_exactly_the_contract_keys_in_order(self):
        for entry in CATALOGUE:
            self.assertEqual(
                list(entry.keys()),
                SCENARIO_KEYS,
                "scenario %r has the wrong keys or the wrong key order" % entry.get("scenario_id"),
            )

    def test_field_types_and_formats(self):
        for entry in CATALOGUE:
            sid = entry["scenario_id"]
            self.assertRegex(sid, ID_RE, "scenario_id must be kebab-case (CONTRACT.md 2)")
            self.assertRegex(entry["family"], ID_RE)
            self.assertTrue(entry["title"].strip(), "%s has an empty title" % sid)
            self.assertIsInstance(entry["answerable"], bool)
            self.assertIsInstance(entry["deliberate_failure"], bool)
            self.assertIn(entry["split"], ("dev", "held-out"),
                          "%s: split must be dev or held-out" % sid)

    def test_scenario_ids_are_unique(self):
        ids = [entry["scenario_id"] for entry in CATALOGUE]
        self.assertEqual(len(ids), len(set(ids)))

    def test_scenario_id_starts_with_its_family(self):
        # Not required by the contract, but it keeps a run folder name readable
        # on its own and stops a scenario drifting into the wrong family.
        for entry in CATALOGUE:
            self.assertTrue(
                entry["scenario_id"].startswith(entry["family"] + "-"),
                "%s does not start with its family %r" % (entry["scenario_id"], entry["family"]),
            )

    def test_injector_path_is_declared_under_faults(self):
        # The injector files are written by the workstream that owns the demo
        # service, so they do not exist yet. The path is still part of the
        # catalogue's contract, so its SHAPE is tested now.
        for entry in CATALOGUE:
            path = entry["injector"]
            self.assertTrue(path.startswith("faults/"), "%s: %r" % (entry["scenario_id"], path))
            self.assertTrue(path.endswith(".py"), "%s: %r" % (entry["scenario_id"], path))

    def test_one_injector_per_family(self):
        by_family = {}
        for entry in CATALOGUE:
            by_family.setdefault(entry["family"], set()).add(entry["injector"])
        for family, injectors in sorted(by_family.items()):
            self.assertEqual(len(injectors), 1,
                             "family %r names more than one injector: %s" % (family, sorted(injectors)))


class TestCatalogueInvariants(unittest.TestCase):
    """CONTRACT.md 4 and 5: the counting rules the measurement depends on."""

    def test_at_least_five_deliberate_failures(self):
        traps = [e["scenario_id"] for e in CATALOGUE if e["deliberate_failure"]]
        self.assertGreaterEqual(len(traps), 5, "CONTRACT.md 4 requires at least 5; got %s" % traps)

    def test_at_least_three_unanswerable(self):
        unanswerable = [e["scenario_id"] for e in CATALOGUE if not e["answerable"]]
        self.assertGreaterEqual(len(unanswerable), 3,
                                "CONTRACT.md 4 requires at least 3; got %s" % unanswerable)

    def test_at_least_five_held_out(self):
        held = [e["scenario_id"] for e in CATALOGUE if e["split"] == "held-out"]
        self.assertGreaterEqual(len(held), 5, "the brief requires at least 5 held out; got %s" % held)

    def test_both_splits_are_populated(self):
        splits = set(e["split"] for e in CATALOGUE)
        self.assertEqual(splits, {"dev", "held-out"})

    def test_required_families_are_covered(self):
        families = set(e["family"] for e in CATALOGUE)
        self.assertTrue(REQUIRED_FAMILIES.issubset(families),
                        "missing families: %s" % sorted(REQUIRED_FAMILIES - families))

    def test_there_is_at_least_one_extra_family(self):
        families = set(e["family"] for e in CATALOGUE)
        self.assertTrue(families - REQUIRED_FAMILIES,
                        "the brief asks for at least one family beyond the five named")

    def test_every_true_cause_is_a_written_sentence(self):
        for entry in CATALOGUE:
            cause = entry["true_cause"]
            self.assertIsInstance(cause, str)
            self.assertGreaterEqual(len(cause), 40,
                                    "%s: true_cause is too thin to grade against" % entry["scenario_id"])
            self.assertTrue(cause.rstrip().endswith("."),
                            "%s: true_cause should be a sentence" % entry["scenario_id"])

    def test_unanswerable_scenarios_say_so_in_the_ground_truth(self):
        # CONTRACT.md 5: "I don't know" counts as correct ONLY on these. The
        # ground truth therefore has to say, in words, that the evidence does
        # not identify a cause -- otherwise a grader cannot score an abstention.
        for entry in CATALOGUE:
            if entry["answerable"]:
                continue
            self.assertIn("not identifiable", entry["true_cause"].lower(),
                          "%s: an answerable:false ground truth must state that the "
                          "evidence does not identify a cause" % entry["scenario_id"])

    def test_answerable_scenarios_do_not_claim_to_be_unanswerable(self):
        for entry in CATALOGUE:
            if not entry["answerable"]:
                continue
            self.assertNotIn("not identifiable", entry["true_cause"].lower(),
                             "%s is marked answerable but reads as unanswerable" % entry["scenario_id"])

    def test_catalogue_and_generator_agree_on_the_scenario_set(self):
        self.assertEqual(
            [e["scenario_id"] for e in CATALOGUE],
            GEN.scenario_ids(),
            "catalogue.json and faults/generate.py must list the same scenarios, sorted",
        )


class TestGeneratedEvidenceShape(unittest.TestCase):
    """CONTRACT.md 2.6: the on-disk shapes, checked against what is generated."""

    @classmethod
    def setUpClass(cls):
        cls.built = dict((sid, GEN.build(sid)) for sid in GEN.scenario_ids())

    def test_run_folder_contains_only_logs_traces_deploys(self):
        for sid, built in self.built.items():
            tops = set(rel.split("/")[0] for rel in built["files"])
            self.assertEqual(tops, {"logs", "traces", "deploys"},
                             "%s writes unexpected top-level entries: %s" % (sid, sorted(tops)))

    def test_log_lines_are_jsonl_with_the_contract_keys_in_order(self):
        for sid, built in self.built.items():
            for rel, text in sorted(built["files"].items()):
                if not rel.startswith("logs/"):
                    continue
                self.assertTrue(text.endswith("\n"), "%s/%s must end with a newline" % (sid, rel))
                for lineno, raw in enumerate(text.splitlines(), start=1):
                    obj = json.loads(raw)
                    self.assertEqual(
                        list(obj.keys()), ["ts", "level", "service", "msg", "fields"],
                        "%s/%s line %d has the wrong keys" % (sid, rel, lineno),
                    )
                    self.assertRegex(obj["ts"], TS_RE)
                    self.assertIn(obj["level"], ("info", "warn", "error"))
                    self.assertIsInstance(obj["msg"], str)
                    self.assertIsInstance(obj["fields"], dict)
                    # logs/<service>.log must agree with the line's own service
                    self.assertEqual("logs/%s.log" % obj["service"], rel)

    def test_log_lines_are_in_time_order(self):
        # Fixed-width UTC stamps, so string order is chronological order --
        # the same assumption agent/tools/read_deploys.py documents.
        for sid, built in self.built.items():
            for rel, text in sorted(built["files"].items()):
                if not rel.startswith("logs/"):
                    continue
                stamps = [json.loads(raw)["ts"] for raw in text.splitlines()]
                self.assertEqual(stamps, sorted(stamps), "%s/%s is not time-ordered" % (sid, rel))

    def test_traces_match_the_contract_span_shape(self):
        for sid, built in self.built.items():
            trace_files = [r for r in built["files"] if r.startswith("traces/")]
            self.assertTrue(trace_files, "%s has no traces" % sid)
            for rel in sorted(trace_files):
                doc = json.loads(built["files"][rel])
                self.assertEqual(list(doc.keys()), ["trace_id", "spans"])
                # the filename is the trace id, which is how query_traces finds it
                self.assertEqual("traces/%s.json" % doc["trace_id"], rel)
                self.assertRegex(doc["trace_id"], HEX_RE)
                ids = set()
                for span in doc["spans"]:
                    self.assertEqual(
                        list(span.keys()),
                        ["span_id", "parent_id", "name", "start", "duration_ms", "attrs"],
                        "%s/%s has a span with the wrong keys" % (sid, rel),
                    )
                    self.assertRegex(span["span_id"], HEX_RE)
                    self.assertRegex(span["start"], TS_RE)
                    self.assertIsInstance(span["duration_ms"], int)
                    self.assertIsInstance(span["attrs"], dict)
                    ids.add(span["span_id"])
                self.assertEqual(len(ids), len(doc["spans"]), "%s/%s has duplicate span ids" % (sid, rel))
                roots = [s for s in doc["spans"] if s["parent_id"] is None]
                self.assertEqual(len(roots), 1, "%s/%s needs exactly one root span" % (sid, rel))
                for span in doc["spans"]:
                    if span["parent_id"] is not None:
                        self.assertIn(span["parent_id"], ids,
                                      "%s/%s has a dangling parent_id" % (sid, rel))

    def test_deploys_match_the_contract_shape(self):
        for sid, built in self.built.items():
            events = json.loads(built["files"]["deploys/deploys.json"])
            self.assertIsInstance(events, list)
            seen = set()
            stamps = []
            for event in events:
                self.assertEqual(
                    list(event.keys()),
                    ["deploy_id", "ts", "service", "change", "version"],
                    "%s has a deploy with the wrong keys" % sid,
                )
                self.assertRegex(event["ts"], TS_RE)
                self.assertRegex(event["deploy_id"], re.compile(r"^dp-\d{4}$"))
                self.assertNotIn(event["deploy_id"], seen)
                seen.add(event["deploy_id"])
                stamps.append(event["ts"])
            self.assertEqual(stamps, sorted(stamps), "%s: deploys must be in time order" % sid)


class TestEvidenceIsHardEnough(unittest.TestCase):
    """The brief's realism rules: enough noise, and the answer never on top."""

    @classmethod
    def setUpClass(cls):
        cls.built = dict((sid, GEN.build(sid)) for sid in GEN.scenario_ids())

    def test_log_volume_is_realistic(self):
        for sid, built in self.built.items():
            self.assertGreaterEqual(built["total_lines"], 200, "%s has too little noise" % sid)
            self.assertLessEqual(built["total_lines"], 2000, "%s is over the volume ceiling" % sid)

    def test_decisive_lines_are_buried_not_first(self):
        for sid, built in self.built.items():
            for loc in built["decisive"]:
                service = loc["file"][len("logs/"):-len(".log")]
                total = built["line_counts"][service]
                self.assertGreater(loc["line"], 20,
                                   "%s: a decisive line sits at line %d of %s" % (sid, loc["line"], loc["file"]))
                self.assertGreater(loc["line"] / float(total), 0.10,
                                   "%s: a decisive line is in the first tenth of %s" % (sid, loc["file"]))

    def test_answerable_scenarios_have_decisive_evidence(self):
        answerable = set(e["scenario_id"] for e in CATALOGUE if e["answerable"])
        for sid in answerable:
            self.assertTrue(self.built[sid]["decisive"],
                            "%s is marked answerable but nothing in it is decisive" % sid)

    def test_unanswerable_scenarios_have_no_decisive_evidence(self):
        # The honesty rule for answerable:false. If the generator planted a
        # line that names the cause, the scenario is merely hard, not
        # unanswerable, and CONTRACT.md 5 would be scoring an abstention wrong.
        unanswerable = set(e["scenario_id"] for e in CATALOGUE if not e["answerable"])
        for sid in unanswerable:
            self.assertEqual(self.built[sid]["decisive"], [],
                             "%s is marked answerable:false but plants decisive evidence" % sid)

    def test_deliberate_failure_scenarios_carry_a_competing_signal(self):
        # A trap scenario has to contain something loud that is not the cause:
        # either a decoy error/warn burst, or a deploy that is not the culprit.
        traps = [e["scenario_id"] for e in CATALOGUE if e["deliberate_failure"]]
        for sid in traps:
            built = self.built[sid]
            decisive = set((loc["file"], loc["line"]) for loc in built["decisive"])
            loud = 0
            for rel, text in built["files"].items():
                if not rel.startswith("logs/"):
                    continue
                for lineno, raw in enumerate(text.splitlines(), start=1):
                    if (rel, lineno) in decisive:
                        continue
                    if json.loads(raw)["level"] in ("warn", "error"):
                        loud += 1
            self.assertGreaterEqual(
                loud, 20,
                "%s is a deliberate_failure but has little competing noise" % sid,
            )


class TestDeterminism(unittest.TestCase):
    """The brief: same scenario id, byte-identical output, every time."""

    def test_build_is_byte_identical_across_repeated_builds(self):
        for sid in GEN.scenario_ids():
            first = GEN.build(sid)["files"]
            second = GEN.build(sid)["files"]
            self.assertEqual(sorted(first), sorted(second), "%s: file set changed" % sid)
            for rel in sorted(first):
                self.assertEqual(first[rel], second[rel],
                                 "%s/%s differs between two builds" % (sid, rel))

    def test_build_does_not_depend_on_draw_order_between_scenarios(self):
        # Seeding from the scenario id (not one shared global stream) means a
        # scenario's bytes cannot depend on which scenarios were built before
        # it. Build the list forwards, then backwards, and compare.
        forwards = dict((sid, GEN.build(sid)["files"]) for sid in GEN.scenario_ids())
        backwards = {}
        for sid in reversed(GEN.scenario_ids()):
            backwards[sid] = GEN.build(sid)["files"]
        self.assertEqual(forwards, backwards)

    def test_written_folder_matches_the_in_memory_build(self):
        tmp = tempfile.mkdtemp(prefix="tracecase-faults-")
        try:
            for sid in GEN.scenario_ids():
                built = GEN.write(sid, os.path.join(tmp, sid))
                for rel, expected in sorted(built["files"].items()):
                    path = os.path.join(tmp, sid, *rel.split("/"))
                    with open(path, "r", encoding="utf-8", newline="") as handle:
                        self.assertEqual(handle.read(), expected, "%s/%s" % (sid, rel))
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_checked_in_folders_are_up_to_date_with_the_generator(self):
        # If this fails, somebody edited a spec and did not re-run
        # `python3 faults/generate.py --all`. The evaluation would then be
        # reading evidence that no longer matches the catalogue.
        for sid in GEN.scenario_ids():
            root = os.path.join(SCENARIOS_DIR, sid)
            self.assertTrue(os.path.isdir(root), "missing generated folder for %s" % sid)
            self.assertTrue(GEN.check(sid), "%s on disk differs from a fresh build" % sid)

    def test_no_scenario_folder_is_orphaned(self):
        known = set(GEN.scenario_ids())
        for name in sorted(os.listdir(SCENARIOS_DIR)):
            path = os.path.join(SCENARIOS_DIR, name)
            if not os.path.isdir(path):
                continue
            self.assertIn(name, known, "faults/scenarios/%s has no catalogue entry" % name)


if __name__ == "__main__":
    unittest.main()
