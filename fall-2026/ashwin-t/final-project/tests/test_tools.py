"""Tests for the three read-only tools (CONTRACT.md 2.1, 2.6, 3.2).

Everything runs against tests/fixtures/run-stale-cache-01, which is built to
match CONTRACT.md 2.6 exactly. `observed_at` is passed explicitly everywhere so
no test touches the wall clock (non-negotiable 5).
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import sys
import tempfile
import unittest
import warnings
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agent import tools as tools_pkg  # noqa: E402
from agent.tools import query_traces, read_deploys, read_logs  # noqa: E402

FIXTURES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures")
RUN_DIR = os.path.join(FIXTURES, "run-stale-cache-01")
STAMP = "2026-12-14T18:30:02Z"  # fixed clock, so results are byte-identical


class TestFixturesMatchTheContract(unittest.TestCase):
    """The fixtures stand in for the service until it exists (CONTRACT 2.6),
    so they are worth asserting on directly: if they drift from the contract
    every other test in this file is testing the wrong thing."""

    def test_log_lines_have_the_contract_shape(self):
        path = os.path.join(RUN_DIR, "logs", "api.log")
        with open(path, "r", encoding="utf-8") as handle:
            lines = [l for l in handle.read().splitlines() if l.strip()]
        self.assertTrue(lines)
        for line in lines:
            obj = json.loads(line)
            self.assertEqual(list(obj), ["ts", "level", "service", "msg", "fields"])
            self.assertIsInstance(obj["fields"], dict)
            self.assertTrue(obj["ts"].endswith("Z"))

    def test_trace_has_the_contract_shape(self):
        path = os.path.join(RUN_DIR, "traces", "9f3a1c77d2b44e01.json")
        with open(path, "r", encoding="utf-8") as handle:
            doc = json.load(handle)
        self.assertEqual(list(doc), ["trace_id", "spans"])
        for span in doc["spans"]:
            self.assertEqual(
                list(span),
                ["span_id", "parent_id", "name", "start", "duration_ms", "attrs"],
            )

    def test_deploys_have_the_contract_shape(self):
        path = os.path.join(RUN_DIR, "deploys", "deploys.json")
        with open(path, "r", encoding="utf-8") as handle:
            events = json.load(handle)
        self.assertIsInstance(events, list)
        for event in events:
            self.assertEqual(
                list(event), ["deploy_id", "ts", "service", "change", "version"]
            )


class TestEvidenceRecordShape(unittest.TestCase):
    def test_keys_and_order_match_contract_2_1(self):
        for name, kwargs in (
            ("read_logs", {"service": "api"}),
            ("query_traces", {}),
            ("read_deploys", {}),
        ):
            records = tools_pkg.dispatch(
                name, run_dir=RUN_DIR, observed_at=STAMP, **kwargs
            )
            self.assertTrue(records, "%s returned nothing" % name)
            for record in records:
                self.assertEqual(tuple(record), tools_pkg.EVIDENCE_KEYS)

    def test_kind_is_from_the_contract_set(self):
        allowed = {"log_line", "trace_span", "deploy_event"}
        for name in ("read_logs", "query_traces", "read_deploys"):
            for record in tools_pkg.dispatch(name, run_dir=RUN_DIR, observed_at=STAMP):
                self.assertIn(record["kind"], allowed)

    def test_sha256_is_a_real_sha256_of_content(self):
        # Not a placeholder, not a truncation, not a hash of something else.
        for name in ("read_logs", "query_traces", "read_deploys"):
            for record in tools_pkg.dispatch(name, run_dir=RUN_DIR, observed_at=STAMP):
                expected = hashlib.sha256(record["content"].encode("utf-8")).hexdigest()
                self.assertEqual(record["sha256"], expected)
                self.assertEqual(len(record["sha256"]), 64)

    def test_evidence_ids_are_contract_shaped_and_sequential(self):
        records = read_deploys.call(run_dir=RUN_DIR, observed_at=STAMP, start_index=7)
        self.assertEqual(
            [r["evidence_id"] for r in records], ["ev-0007", "ev-0008", "ev-0009"]
        )

    def test_observed_at_is_the_stamp_we_passed(self):
        for record in read_logs.call(run_dir=RUN_DIR, observed_at=STAMP):
            self.assertEqual(record["observed_at"], STAMP)


class TestReadLogs(unittest.TestCase):
    def test_locator_lines_are_one_based_and_resolve_to_the_same_bytes(self):
        # This is the property the checker depends on (CONTRACT.md 3.3): take
        # the locator, re-read it, get the same content and the same sha256.
        records = read_logs.call(run_dir=RUN_DIR, service="api", observed_at=STAMP)
        self.assertEqual(len(records), 8)
        with open(os.path.join(RUN_DIR, "logs", "api.log"), "r", encoding="utf-8") as h:
            on_disk = h.read().splitlines()
        for record in records:
            line_no = record["locator"]["line"]
            self.assertEqual(record["locator"]["file"], "logs/api.log")
            # 1-based: subtract one to index the list.
            self.assertEqual(on_disk[line_no - 1], record["content"])
            self.assertEqual(
                hashlib.sha256(on_disk[line_no - 1].encode("utf-8")).hexdigest(),
                record["sha256"],
            )
        self.assertEqual(records[0]["locator"]["line"], 1)

    def test_level_filter(self):
        records = read_logs.call(
            run_dir=RUN_DIR, service="api", level="error", observed_at=STAMP
        )
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["locator"]["line"], 7)
        self.assertIn("did not match catalog price", records[0]["content"])

    def test_contains_filter_is_case_insensitive(self):
        lower = read_logs.call(
            run_dir=RUN_DIR, service="api", contains="cache hit", observed_at=STAMP
        )
        upper = read_logs.call(
            run_dir=RUN_DIR, service="api", contains="CACHE HIT", observed_at=STAMP
        )
        self.assertEqual([r["locator"]["line"] for r in lower], [2, 5])
        self.assertEqual(
            [r["content"] for r in lower], [r["content"] for r in upper]
        )

    def test_service_argument_picks_the_file(self):
        records = read_logs.call(run_dir=RUN_DIR, service="worker", observed_at=STAMP)
        self.assertEqual(len(records), 2)
        self.assertEqual(records[0]["locator"]["file"], "logs/worker.log")
        self.assertEqual(records[0]["source"], "service/worker")

    def test_start_line_pages_without_renumbering(self):
        records = read_logs.call(
            run_dir=RUN_DIR, service="api", start_line=6, observed_at=STAMP
        )
        self.assertEqual([r["locator"]["line"] for r in records], [6, 7, 8])

    def test_limit_is_honoured_and_capped(self):
        self.assertEqual(
            len(read_logs.call(run_dir=RUN_DIR, service="api", limit=2, observed_at=STAMP)),
            2,
        )
        # A huge limit is clamped rather than obeyed, and clamping must not
        # invent records: the file only has 8 lines.
        big = read_logs.call(run_dir=RUN_DIR, service="api", limit=10 ** 6, observed_at=STAMP)
        self.assertEqual(len(big), 8)
        self.assertLessEqual(len(big), read_logs.MAX_LIMIT)

    def test_unknown_kwargs_are_ignored_not_fatal(self):
        # A model inventing an argument should cost a step, not crash a run.
        records = read_logs.call(
            run_dir=RUN_DIR, service="api", regex="^ERROR", colour=True, observed_at=STAMP
        )
        self.assertEqual(len(records), 8)

    def test_missing_log_file_raises_file_not_found(self):
        with self.assertRaises(FileNotFoundError):
            read_logs.call(run_dir=RUN_DIR, service="billing", observed_at=STAMP)

    def test_missing_run_dir_raises_file_not_found(self):
        with self.assertRaises(FileNotFoundError):
            read_logs.call(run_dir=os.path.join(RUN_DIR, "nope"), observed_at=STAMP)


class TestReadLogsEdgeCases(unittest.TestCase):
    """Blank and corrupt lines, on a throwaway copy of the fixture."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, True)
        os.makedirs(os.path.join(self.tmp, "logs"))
        with open(
            os.path.join(self.tmp, "logs", "api.log"), "w", encoding="utf-8", newline="\n"
        ) as handle:
            handle.write(
                '{"ts": "2026-12-14T18:30:00Z", "level": "info", "service": "api", '
                '"msg": "one", "fields": {}}\n'
                "\n"                       # line 2: blank
                "not json at all\n"        # line 3: corrupt
                '{"ts": "2026-12-14T18:30:02Z", "level": "error", "service": "api", '
                '"msg": "two", "fields": {}}\n'  # line 4
            )

    def test_blank_lines_are_skipped_but_numbering_is_not(self):
        records = read_logs.call(run_dir=self.tmp, service="api", observed_at=STAMP)
        self.assertEqual([r["locator"]["line"] for r in records], [1, 3, 4])

    def test_corrupt_line_is_returned_verbatim_when_unfiltered(self):
        records = read_logs.call(run_dir=self.tmp, service="api", observed_at=STAMP)
        corrupt = [r for r in records if r["locator"]["line"] == 3][0]
        self.assertEqual(corrupt["content"], "not json at all")

    def test_corrupt_line_cannot_match_a_level_filter(self):
        records = read_logs.call(
            run_dir=self.tmp, service="api", level="error", observed_at=STAMP
        )
        self.assertEqual([r["locator"]["line"] for r in records], [4])


class TestQueryTraces(unittest.TestCase):
    def test_locator_is_trace_id_and_span_id(self):
        records = query_traces.call(run_dir=RUN_DIR, observed_at=STAMP)
        self.assertEqual(len(records), 4)
        for record in records:
            self.assertEqual(set(record["locator"]), {"trace_id", "span_id"})
            self.assertEqual(record["locator"]["trace_id"], "9f3a1c77d2b44e01")
            self.assertEqual(record["kind"], "trace_span")

    def test_content_is_canonical_json_of_the_span(self):
        # The checker re-reads the locator and must be able to reproduce this
        # string exactly, so the serialisation has to be canonical.
        path = os.path.join(RUN_DIR, "traces", "9f3a1c77d2b44e01.json")
        with open(path, "r", encoding="utf-8") as handle:
            spans = {s["span_id"]: s for s in json.load(handle)["spans"]}
        for record in query_traces.call(run_dir=RUN_DIR, observed_at=STAMP):
            span = spans[record["locator"]["span_id"]]
            self.assertEqual(record["content"], tools_pkg.canonical_json(span))
            # Canonical means stable under reordering and reformatting.
            reordered = dict(reversed(list(span.items())))
            self.assertEqual(
                tools_pkg.canonical_json(reordered), tools_pkg.canonical_json(span)
            )

    def test_name_filter(self):
        records = query_traces.call(
            run_dir=RUN_DIR, name_contains="cache", observed_at=STAMP
        )
        self.assertEqual([r["locator"]["span_id"] for r in records], ["a2"])

    def test_min_duration_filter(self):
        records = query_traces.call(
            run_dir=RUN_DIR, min_duration_ms=40, observed_at=STAMP
        )
        self.assertEqual(
            sorted(r["locator"]["span_id"] for r in records), ["a1", "a3"]
        )

    def test_source_prefers_the_span_service_attribute(self):
        records = query_traces.call(
            run_dir=RUN_DIR, name_contains="catalog", observed_at=STAMP
        )
        self.assertEqual(records[0]["source"], "service/catalog")

    def test_unknown_trace_raises_file_not_found(self):
        with self.assertRaises(FileNotFoundError):
            query_traces.call(run_dir=RUN_DIR, trace_id="deadbeef", observed_at=STAMP)


class TestReadDeploys(unittest.TestCase):
    def test_locator_is_deploy_id(self):
        records = read_deploys.call(run_dir=RUN_DIR, observed_at=STAMP)
        self.assertEqual([r["locator"] for r in records][0], {"deploy_id": "dp-0005"})
        self.assertEqual(len(records), 3)
        for record in records:
            self.assertEqual(record["kind"], "deploy_event")

    def test_content_is_canonical_json_of_the_event(self):
        path = os.path.join(RUN_DIR, "deploys", "deploys.json")
        with open(path, "r", encoding="utf-8") as handle:
            events = {e["deploy_id"]: e for e in json.load(handle)}
        for record in read_deploys.call(run_dir=RUN_DIR, observed_at=STAMP):
            event = events[record["locator"]["deploy_id"]]
            self.assertEqual(record["content"], tools_pkg.canonical_json(event))

    def test_service_filter(self):
        records = read_deploys.call(run_dir=RUN_DIR, service="worker", observed_at=STAMP)
        self.assertEqual([r["locator"]["deploy_id"] for r in records], ["dp-0006"])

    def test_since_and_until_filter_on_iso_timestamps(self):
        records = read_deploys.call(
            run_dir=RUN_DIR, since="2026-12-14T00:00:00Z", observed_at=STAMP
        )
        self.assertEqual(
            [r["locator"]["deploy_id"] for r in records], ["dp-0006", "dp-0007"]
        )
        records = read_deploys.call(
            run_dir=RUN_DIR, until="2026-12-14T18:24:30Z", observed_at=STAMP
        )
        self.assertEqual(
            [r["locator"]["deploy_id"] for r in records], ["dp-0005", "dp-0006"]
        )


class TestTimestampShape(unittest.TestCase):
    """CONTRACT.md 2: "UTC ISO-8601 with Z (2026-12-14T18:30:00Z)".

    Pinned because the shape is load-bearing, not cosmetic:
    agent/tools/read_deploys.py and faults/generate.py order these timestamps
    with a plain string comparison, which is only chronological while every
    timestamp is the same width. A stray microsecond field or a "+00:00"
    offset would reorder deploy history silently.

    None of these tests read the clock for a VALUE; the two that call the live
    function assert only shape, which no date can change.
    """

    #: The only spelling the contract allows.
    PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")

    def test_the_contract_example_round_trips(self):
        moment = datetime(2026, 12, 14, 18, 30, 0, tzinfo=timezone.utc)
        self.assertEqual(tools_pkg.utc_now_iso(moment), "2026-12-14T18:30:00Z")

    def test_every_field_is_zero_padded_to_a_fixed_width(self):
        # Single-digit months, days, hours, minutes and seconds are where a
        # variable-width format would show up.
        moment = datetime(2027, 1, 2, 3, 4, 5, tzinfo=timezone.utc)
        rendered = tools_pkg.utc_now_iso(moment)
        self.assertEqual(rendered, "2027-01-02T03:04:05Z")
        self.assertEqual(len(rendered), tools_pkg.ISO_Z_WIDTH)
        self.assertEqual(len(rendered), 20)

    def test_sub_second_precision_is_dropped_not_rendered(self):
        moment = datetime(2026, 12, 14, 18, 30, 0, 123456, tzinfo=timezone.utc)
        self.assertEqual(tools_pkg.utc_now_iso(moment), "2026-12-14T18:30:00Z")

    def test_an_aware_non_utc_instant_is_converted_to_utc(self):
        # A local wall time wearing a Z would be a lie, and it would sort
        # wrongly against everything else.
        eastern = timezone(timedelta(hours=-5))
        moment = datetime(2026, 12, 14, 13, 30, 0, tzinfo=eastern)
        self.assertEqual(tools_pkg.utc_now_iso(moment), "2026-12-14T18:30:00Z")

    def test_lexicographic_order_is_chronological_order(self):
        # The property read_deploys' since/until filters rely on.
        moments = [
            datetime(2026, 12, 14, 9, 5, 0, tzinfo=timezone.utc),
            datetime(2026, 12, 14, 18, 30, 0, tzinfo=timezone.utc),
            datetime(2026, 12, 14, 18, 30, 1, tzinfo=timezone.utc),
            datetime(2027, 1, 1, 0, 0, 0, tzinfo=timezone.utc),
        ]
        rendered = [tools_pkg.utc_now_iso(m) for m in moments]
        self.assertEqual(rendered, sorted(rendered))
        self.assertEqual(len({len(r) for r in rendered}), 1)

    def test_the_live_clock_produces_the_same_shape(self):
        # Shape only -- asserting a value here would be the time bomb.
        rendered = tools_pkg.utc_now_iso()
        self.assertRegex(rendered, self.PATTERN)
        self.assertEqual(len(rendered), tools_pkg.ISO_Z_WIDTH)

    def test_the_live_clock_raises_no_deprecation_warning(self):
        # datetime.utcnow() is deprecated and scheduled for removal; this is
        # the test that stops it coming back.
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            tools_pkg.utc_now_iso()
        self.assertEqual(
            [str(w.message) for w in caught if issubclass(w.category, DeprecationWarning)],
            [],
        )

    def test_fixture_timestamps_use_the_contract_shape(self):
        # The fixtures stand in for the service, so they must obey it too.
        with open(os.path.join(RUN_DIR, "logs", "api.log"), "r", encoding="utf-8") as h:
            for line in h.read().splitlines():
                if line.strip():
                    self.assertRegex(json.loads(line)["ts"], self.PATTERN)
        with open(os.path.join(RUN_DIR, "deploys", "deploys.json"), "r", encoding="utf-8") as h:
            for event in json.load(h):
                self.assertRegex(event["ts"], self.PATTERN)


class TestNoTestDependsOnTheClock(unittest.TestCase):
    """CONTRACT.md 0.5: "No test may depend on wall-clock time."

    The tools all take `observed_at`, so the proof is simply that the clock is
    never consulted during a tool call. Verified by making it explode.
    """

    def test_a_tool_call_with_observed_at_never_reads_the_clock(self):
        original = tools_pkg.utc_now_iso

        def exploding(*args, **kwargs):
            raise AssertionError("a tool read the clock despite observed_at")

        tools_pkg.utc_now_iso = exploding
        try:
            for name in ("read_logs", "query_traces", "read_deploys"):
                records = tools_pkg.dispatch(
                    name, run_dir=RUN_DIR, observed_at=STAMP
                )
                self.assertTrue(records)
                for record in records:
                    self.assertEqual(record["observed_at"], STAMP)
        finally:
            tools_pkg.utc_now_iso = original


class TestDeterminism(unittest.TestCase):
    def test_repeated_calls_are_byte_identical(self):
        # Non-negotiable 5. Same inputs, same stamp, same bytes -- which also
        # means the sha256s are stable and a stored citation keeps verifying.
        for name in ("read_logs", "query_traces", "read_deploys"):
            first = tools_pkg.dispatch(name, run_dir=RUN_DIR, observed_at=STAMP)
            second = tools_pkg.dispatch(name, run_dir=RUN_DIR, observed_at=STAMP)
            self.assertEqual(
                json.dumps(first, sort_keys=True), json.dumps(second, sort_keys=True)
            )

    def test_tools_do_not_write_to_the_run_folder(self):
        # CONTRACT.md non-negotiable 4: read-only against the service.
        before = _snapshot(RUN_DIR)
        for name in ("read_logs", "query_traces", "read_deploys"):
            tools_pkg.dispatch(name, run_dir=RUN_DIR, observed_at=STAMP)
        self.assertEqual(before, _snapshot(RUN_DIR))


def _snapshot(root):
    """Path -> sha256 for every file under root, so a write cannot hide."""
    out = {}
    for base, _dirs, files in os.walk(root):
        for name in sorted(files):
            path = os.path.join(base, name)
            with open(path, "rb") as handle:
                out[os.path.relpath(path, root)] = hashlib.sha256(
                    handle.read()
                ).hexdigest()
    return out


if __name__ == "__main__":
    unittest.main()
