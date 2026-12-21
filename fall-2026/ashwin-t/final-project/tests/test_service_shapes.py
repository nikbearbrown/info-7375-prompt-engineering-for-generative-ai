"""The demo service's on-disk output matches CONTRACT.md 2.6.

This is the integration test for the one thing that would break TraceCase
silently: the agent reads `logs/<service>.log`, `traces/<trace_id>.json` and
`deploys/deploys.json` and nothing else, so if the service writes a different
shape there is no error anywhere -- the agent simply finds no evidence.

**What it runs against.** Every run folder under `service/samples/` -- a folder
is one if it has a `logs/` directory. Two are committed today and both are real
output captured from this service, in different conditions:

  run-selfcheck   the three emitters driven directly by EvidenceSelfCheck, with
                  no Postgres, no Redis and no Docker
  run-live-api    the actual Spring Boot API process, started against a real
                  PostgreSQL, serving real HTTP requests with Redis absent

Neither is hand-written, and `service/samples/README.md` says exactly how each
was produced and what each does NOT prove. Checking the folder rather than a
fixed list means a third capture is tested the moment somebody drops it in.

Checking shapes rather than values is what lets this run in the same offline
suite as everything else (CONTRACT.md 0.1, 0.5): a regeneration changes every
timestamp, trace id and duration in these folders, and must still pass.

Point it somewhere else with $TRACECASE_SAMPLE_DIR, which is how to check a
live run folder straight out of a demo.

Standard library only (CONTRACT.md 0.2). Deterministic: it reads committed
files and never looks at the clock, the network or a model (CONTRACT.md 0.5).
"""

import json
import os
import re
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(HERE)
SAMPLES = os.path.join(PROJECT, "service", "samples")

REGENERATE = (
    "  cd service && ./mvnw -q -DskipTests package\n"
    "  cd service && ./mvnw -q exec:java -Dexec.args=samples/run-selfcheck"
)


def run_folders():
    """Every committed run folder, or the one $TRACECASE_SAMPLE_DIR names.

    The env var exists so that the same assertions can be pointed at a run
    folder a demo just produced -- the fastest way to find out whether a live
    service is still emitting what the agent can read.
    """
    override = os.environ.get("TRACECASE_SAMPLE_DIR")
    if override:
        return [override]
    if not os.path.isdir(SAMPLES):
        return []
    return [
        os.path.join(SAMPLES, name)
        for name in sorted(os.listdir(SAMPLES))
        if os.path.isdir(os.path.join(SAMPLES, name, "logs"))
    ]

# CONTRACT.md 2: "UTC ISO-8601 with Z (2026-12-14T18:30:00Z)". Fixed width, no
# fractional seconds, no offset. read_deploys.py compares these as strings, so
# the width is load-bearing and not a style preference.
TS = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")

HEX = re.compile(r"^[0-9a-f]+$")           # CONTRACT.md 2: ids are lowercase hex
KEBAB = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")

LOG_KEYS = ["ts", "level", "service", "msg", "fields"]
SPAN_KEYS = ["span_id", "parent_id", "name", "start", "duration_ms", "attrs"]
DEPLOY_KEYS = ["deploy_id", "ts", "service", "change", "version"]

LEVELS = {"debug", "info", "warn", "error"}


def read_bytes(path):
    with open(path, "rb") as handle:
        return handle.read()


def read_text(path):
    with open(path, "r", encoding="utf-8") as handle:
        return handle.read()


def read_json(path):
    with open(path, "r", encoding="utf-8") as handle:
        return json.load(handle)


def log_lines(path):
    """The file's lines, without the terminator, 0-indexed.

    Line N of a log locator is `log_lines(path)[N - 1]` -- that off-by-one is
    the whole reason this helper exists in one place.
    """
    text = read_text(path)
    lines = text.split("\n")
    assert lines[-1] == "", "a log file must end with exactly one newline"
    return lines[:-1]




class RunFolderCase(unittest.TestCase):
    """Base class: every assertion runs against every committed run folder.

    subTest rather than a loop that stops at the first failure -- when a change
    to the emitters breaks two of the three file kinds, seeing both is worth
    more than seeing whichever came first alphabetically.
    """

    def folders(self):
        folders = run_folders()
        self.assertTrue(
            folders,
            "no run folder to check under %s\nRegenerate one with:\n%s" % (SAMPLES, REGENERATE),
        )
        return folders

    def log_files(self, folder):
        logs = os.path.join(folder, "logs")
        names = sorted(n for n in os.listdir(logs) if not n.startswith("."))
        self.assertTrue(names, "%s has no log files" % folder)
        return [(n, os.path.join(logs, n)) for n in names]

    def trace_files(self, folder):
        traces = os.path.join(folder, "traces")
        if not os.path.isdir(traces):
            return []
        names = sorted(n for n in os.listdir(traces) if not n.startswith("."))
        return [(n, os.path.join(traces, n)) for n in names]

    def records(self, path):
        for line in log_lines(path):
            if line.strip():
                yield json.loads(line)


class SampleProvenance(RunFolderCase):
    """The committed output says where it came from, and holds nothing else."""

    def test_at_least_one_run_folder_is_committed(self):
        self.assertTrue(
            os.path.isdir(os.path.join(SAMPLES, "run-selfcheck")),
            "missing service/samples/run-selfcheck. Regenerate with:\n%s" % REGENERATE,
        )

    def test_every_sample_declares_its_provenance(self):
        # An honesty guard, not a formality. Committed sample output is exactly
        # the kind of artifact that quietly becomes hand-written over time, and
        # CONTRACT.md 0.3 forbids that. The note has to name the thing that
        # produced each folder, so "where did this come from" always has an
        # answer in the repository.
        note = os.path.join(SAMPLES, "README.md")
        self.assertTrue(os.path.isfile(note), "sample output must say how it was produced")
        text = read_text(note)
        self.assertIn("EvidenceSelfCheck", text)
        if os.environ.get("TRACECASE_SAMPLE_DIR"):
            return
        for folder in self.folders():
            name = os.path.basename(folder)
            with self.subTest(sample=name):
                self.assertIn(name, text, "%s is committed but undocumented" % name)

    def test_a_run_folder_holds_only_the_three_contract_folders(self):
        # CONTRACT.md 2.6: "A run folder the agent reads contains exactly".
        for folder in self.folders():
            with self.subTest(sample=os.path.basename(folder)):
                entries = sorted(
                    name for name in os.listdir(folder) if not name.startswith(".")
                )
                self.assertTrue(set(entries) <= {"deploys", "logs", "traces"}, entries)
                self.assertIn("logs", entries)


class LogShape(RunFolderCase):
    """logs/<service>.log -- JSONL, {"ts","level","service","msg","fields"}."""

    def test_every_log_file_is_named_after_its_service(self):
        for folder in self.folders():
            for name, path in self.log_files(folder):
                with self.subTest(sample=os.path.basename(folder), file=name):
                    self.assertTrue(name.endswith(".log"), "%s is not a .log file" % name)
                    service = name[: -len(".log")]
                    for record in self.records(path):
                        self.assertEqual(
                            service,
                            record["service"],
                            "%s holds a line from service %r" % (name, record["service"]),
                        )

    def test_bytes_are_utf8_lf_terminated_jsonl(self):
        for folder in self.folders():
            for name, path in self.log_files(folder):
                with self.subTest(sample=os.path.basename(folder), file=name):
                    raw = read_bytes(path)
                    self.assertTrue(raw, "%s is empty" % name)
                    raw.decode("utf-8")  # raises if it is not UTF-8
                    self.assertNotIn(b"\r", raw, "%s has CRLF endings" % name)
                    self.assertTrue(
                        raw.endswith(b"\n"), "%s does not end with a newline" % name
                    )
                    # A blank line would shift every line number after it, and a
                    # log locator is {"file": ..., "line": N}. Citations already
                    # made would resolve to the wrong bytes, with nothing to warn
                    # anybody that they had moved.
                    self.assertNotIn(b"\n\n", raw, "%s contains a blank line" % name)

    def test_each_line_is_one_object_with_the_contract_keys_in_order(self):
        for folder in self.folders():
            for name, path in self.log_files(folder):
                for lineno, line in enumerate(log_lines(path), start=1):
                    with self.subTest(sample=os.path.basename(folder), file=name, line=lineno):
                        self.assertNotEqual("", line.strip(), "line is blank")
                        record = json.loads(line)
                        self.assertIsInstance(record, dict, "line is not an object")
                        # CONTRACT.md 2: "keys in the order given".
                        self.assertEqual(LOG_KEYS, list(record.keys()), "key order")

    def test_field_types_and_timestamp_format(self):
        for folder in self.folders():
            for name, path in self.log_files(folder):
                for lineno, record in enumerate(self.records(path), start=1):
                    with self.subTest(sample=os.path.basename(folder), file=name, line=lineno):
                        self.assertRegex(record["ts"], TS)
                        self.assertIn(record["level"], LEVELS)
                        self.assertIsInstance(record["service"], str)
                        self.assertTrue(record["service"], "service is empty")
                        self.assertIsInstance(record["msg"], str)
                        self.assertTrue(record["msg"], "msg is empty")
                        self.assertIsInstance(record["fields"], dict)

    def test_a_1_based_line_locator_resolves(self):
        # CONTRACT.md 2.6: 'A log line's locator is {"file":"logs/api.log",
        # "line":N} with N 1-based.' This is the lookup agent/checker.py does
        # when it re-hashes a citation, performed here by hand so that a change
        # to the log writer cannot quietly break every citation in the project.
        for folder in self.folders():
            for name, path in self.log_files(folder):
                lines = log_lines(path)
                with self.subTest(sample=os.path.basename(folder), file=name):
                    self.assertTrue(lines, "%s has no lines" % name)
                    for n in range(1, len(lines) + 1):
                        record = json.loads(lines[n - 1])
                        self.assertEqual(LOG_KEYS, list(record.keys()))

    def test_timestamps_do_not_go_backwards(self):
        # Not spelled out in the contract, but an append-only log whose stamps
        # go backwards would make the agent's timeline reasoning wrong, and
        # string comparison is only chronological because the format is fixed.
        for folder in self.folders():
            for name, path in self.log_files(folder):
                with self.subTest(sample=os.path.basename(folder), file=name):
                    stamps = [record["ts"] for record in self.records(path)]
                    self.assertEqual(sorted(stamps), stamps, "timestamps are out of order")


class TraceShape(RunFolderCase):
    """traces/<trace_id>.json -- {"trace_id", "spans":[...]}."""

    def test_at_least_one_trace_exists_somewhere(self):
        self.assertTrue(
            any(self.trace_files(folder) for folder in self.folders()),
            "no trace file in any run folder; the exporter may not be wired up",
        )

    def test_filename_is_the_trace_id(self):
        for folder in self.folders():
            for name, path in self.trace_files(folder):
                with self.subTest(sample=os.path.basename(folder), file=name):
                    self.assertTrue(name.endswith(".json"), "not a .json file")
                    trace_id = name[: -len(".json")]
                    self.assertEqual(
                        trace_id, read_json(path)["trace_id"], "disagrees with its filename"
                    )
                    # CONTRACT.md 2: "All ids are lowercase hex or kebab-case."
                    self.assertRegex(trace_id, HEX)

    def test_document_has_exactly_the_contract_keys_in_order(self):
        for folder in self.folders():
            for name, path in self.trace_files(folder):
                with self.subTest(sample=os.path.basename(folder), file=name):
                    doc = read_json(path)
                    self.assertEqual(["trace_id", "spans"], list(doc.keys()), "key order")
                    self.assertIsInstance(doc["spans"], list)
                    self.assertTrue(doc["spans"], "trace has no spans")

    def test_each_span_has_the_contract_keys_in_order_and_right_types(self):
        for folder in self.folders():
            for name, path in self.trace_files(folder):
                for span in read_json(path)["spans"]:
                    with self.subTest(
                        sample=os.path.basename(folder), file=name, span=span.get("span_id")
                    ):
                        self.assertEqual(SPAN_KEYS, list(span.keys()), "key order")
                        self.assertRegex(span["span_id"], HEX)
                        self.assertIsInstance(span["name"], str)
                        self.assertTrue(span["name"], "name is empty")
                        self.assertRegex(span["start"], TS)
                        # bool is an int in Python; duration_ms must not be one.
                        self.assertNotIsInstance(span["duration_ms"], bool)
                        self.assertIsInstance(span["duration_ms"], int)
                        self.assertGreaterEqual(span["duration_ms"], 0)
                        self.assertIsInstance(span["attrs"], dict)

    def test_span_ids_are_unique_and_parents_resolve_inside_the_trace(self):
        for folder in self.folders():
            for name, path in self.trace_files(folder):
                with self.subTest(sample=os.path.basename(folder), file=name):
                    spans = read_json(path)["spans"]
                    ids = [span["span_id"] for span in spans]
                    # A span's locator is {"trace_id", "span_id"}, so a repeated
                    # id puts two different sets of bytes under one locator and
                    # the checker has no way to tell which was cited.
                    self.assertEqual(len(ids), len(set(ids)), "a span_id is repeated")
                    roots = [span for span in spans if span["parent_id"] is None]
                    self.assertEqual(1, len(roots), "expected exactly one root span")
                    for span in spans:
                        parent = span["parent_id"]
                        if parent is not None:
                            self.assertIn(parent, ids, "parent is outside this trace")
                            self.assertNotEqual(parent, span["span_id"], "span parents itself")

    def test_every_span_names_the_service_that_emitted_it(self):
        # agent/tools/query_traces.py reads attrs["service"] to build the
        # evidence record's `source`. Without it the record points at a trace
        # file instead of a component, which is useless inside a claim.
        for folder in self.folders():
            for name, path in self.trace_files(folder):
                for span in read_json(path)["spans"]:
                    with self.subTest(
                        sample=os.path.basename(folder), file=name, span=span["span_id"]
                    ):
                        self.assertIn("service", span["attrs"], "span has no service attribute")

    def test_a_child_never_outlasts_its_parent_by_more_than_rounding(self):
        # Durations are whole milliseconds, so a child can read 1 ms longer than
        # its parent from rounding alone. Anything past that means the spans are
        # not really nested, and a reader would draw the wrong causal arrow.
        for folder in self.folders():
            for name, path in self.trace_files(folder):
                spans = {span["span_id"]: span for span in read_json(path)["spans"]}
                for span in spans.values():
                    parent = spans.get(span["parent_id"])
                    if parent is None:
                        continue
                    with self.subTest(
                        sample=os.path.basename(folder), file=name, span=span["span_id"]
                    ):
                        self.assertLessEqual(
                            span["duration_ms"],
                            parent["duration_ms"] + 1,
                            "child outlasts its parent",
                        )


class DeployShape(RunFolderCase):
    """deploys/deploys.json -- one array of deploy events."""

    def deploy_files(self):
        found = []
        for folder in self.folders():
            path = os.path.join(folder, "deploys", "deploys.json")
            if os.path.isfile(path):
                found.append((os.path.basename(folder), path))
        self.assertTrue(found, "no run folder has a deploys.json")
        return found

    def test_file_is_a_json_array(self):
        for sample, path in self.deploy_files():
            with self.subTest(sample=sample):
                self.assertIsInstance(read_json(path), list)

    def test_each_event_has_the_contract_keys_in_order_and_right_types(self):
        for sample, path in self.deploy_files():
            for event in read_json(path):
                with self.subTest(sample=sample, deploy=event.get("deploy_id")):
                    self.assertEqual(DEPLOY_KEYS, list(event.keys()), "key order")
                    self.assertRegex(event["deploy_id"], KEBAB)
                    self.assertRegex(event["ts"], TS)
                    for key in ("service", "change", "version"):
                        self.assertIsInstance(event[key], str)
                        self.assertTrue(event[key], "%s is empty" % key)

    def test_deploy_ids_are_unique(self):
        for sample, path in self.deploy_files():
            with self.subTest(sample=sample):
                ids = [event["deploy_id"] for event in read_json(path)]
                self.assertEqual(len(ids), len(set(ids)), "a deploy_id is repeated")

    def test_events_are_in_chronological_order(self):
        # read_deploys.py filters `since` and `until` by string comparison,
        # which is only chronological for this exact timestamp format. Checking
        # the file is ordered keeps that assumption honest.
        for sample, path in self.deploy_files():
            with self.subTest(sample=sample):
                stamps = [event["ts"] for event in read_json(path)]
                self.assertEqual(sorted(stamps), stamps, "deploys.json is out of order")


class AgentCanReadIt(RunFolderCase):
    """The agent's own tools, pointed at the service's real output.

    Every assertion above is this file's reading of CONTRACT.md 2.6. This one
    is the reading that decides whether the project works: the three tools the
    agent actually uses, running over the bytes the service actually wrote.

    Skipped rather than failed when the agent is not importable. A missing or
    half-built agent package is the other workstream's test to fail, and this
    file should report on the service.
    """

    @classmethod
    def setUpClass(cls):
        try:
            from agent.tools import dispatch
        except ImportError as exc:  # pragma: no cover - depends on checkout state
            raise unittest.SkipTest("agent package not importable: %s" % exc)
        cls.dispatch = staticmethod(dispatch)

    def test_read_logs_returns_records_whose_locators_resolve(self):
        for folder in self.folders():
            for name, path in self.log_files(folder):
                service = name[: -len(".log")]
                with self.subTest(sample=os.path.basename(folder), service=service):
                    records = self.dispatch(
                        "read_logs",
                        run_dir=folder,
                        service=service,
                        limit=200,
                        observed_at="2026-12-14T00:00:00Z",
                    )
                    self.assertTrue(records, "read_logs found nothing in %s" % name)
                    lines = log_lines(path)
                    for record in records:
                        self.assertEqual("log_line", record["kind"])
                        locator = record["locator"]
                        self.assertEqual("logs/%s" % name, locator["file"])
                        # The round trip: the locator's 1-based line number,
                        # read back off disk, is byte-for-byte the content the
                        # tool recorded and hashed.
                        self.assertEqual(lines[locator["line"] - 1], record["content"])

    def test_query_traces_returns_spans_with_resolvable_locators(self):
        for folder in self.folders():
            if not self.trace_files(folder):
                continue
            with self.subTest(sample=os.path.basename(folder)):
                spans = self.dispatch(
                    "query_traces",
                    run_dir=folder,
                    limit=200,
                    observed_at="2026-12-14T00:00:00Z",
                )
                self.assertTrue(spans, "query_traces found no spans")
                for record in spans:
                    self.assertEqual("trace_span", record["kind"])
                    locator = record["locator"]
                    doc = read_json(os.path.join(folder, "traces", locator["trace_id"] + ".json"))
                    self.assertIn(
                        locator["span_id"],
                        [span["span_id"] for span in doc["spans"]],
                        "a span locator does not resolve in its own trace file",
                    )

    def test_read_deploys_returns_events_with_resolvable_locators(self):
        for sample, path in self.deploy_files():
            folder = os.path.dirname(os.path.dirname(path))
            with self.subTest(sample=sample):
                deploys = self.dispatch(
                    "read_deploys",
                    run_dir=folder,
                    limit=200,
                    observed_at="2026-12-14T00:00:00Z",
                )
                self.assertTrue(deploys, "read_deploys found no deploy events")
                on_disk = [event["deploy_id"] for event in read_json(path)]
                for record in deploys:
                    self.assertEqual("deploy_event", record["kind"])
                    self.assertIn(record["locator"]["deploy_id"], on_disk)

    def deploy_files(self):
        return DeployShape.deploy_files(self)


if __name__ == "__main__":
    unittest.main()
