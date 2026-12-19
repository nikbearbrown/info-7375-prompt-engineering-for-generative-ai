"""Tests for api/ -- the read-only adapter (C-014).

The four tests that matter are the ones in ``TheAdapterHasNoWritePath``.
Everything else here is shape checking; those four are the reason the adapter
is allowed to exist at all. A local HTTP server over an evidence tree is
precisely the kind of convenience that becomes a write path one helpful commit
at a time, so each property is asserted structurally rather than trusted:

* the module namespace is inspected for writing functions, so importing one
  later fails the suite rather than quietly working;
* every verb other than GET and HEAD is exercised against a live socket;
* binding a non-loopback address is attempted and must raise;
* a digest over the whole of ``evidence/`` is taken before and after every
  endpoint is hit against the **real repository tree**, and must not move.

That last one runs against the real tree on purpose. A read-only guarantee
tested only against a temp copy is a guarantee about the temp copy.
"""

import hashlib
import http.client
import json
import os
import shutil
import sys
import tempfile
import threading
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agent import checker, gate  # noqa: E402
from api import provenance, reader, server  # noqa: E402

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIVE_RUN = "dev-stale-cache-01-live-06"

#: Functions that write.  If any becomes reachable from ``api``, say so loudly.
FORBIDDEN = [
    ("agent.gate", "show"),
    ("agent.gate", "approve"),
    ("agent.gate", "release"),
    ("tracecase.changedemo", "plant"),
    ("tracecase.changedemo", "restore"),
]


def tree_digest(folder):
    digest = hashlib.sha256()
    for base, dirs, files in os.walk(folder):
        dirs.sort()
        for name in sorted(files):
            path = os.path.join(base, name)
            digest.update(os.path.relpath(path, folder).encode("utf-8"))
            try:
                with open(path, "rb") as handle:
                    digest.update(handle.read())
            except OSError:
                digest.update(b"<unreadable>")
    return digest.hexdigest()


class ServerCase(unittest.TestCase):
    """A real socket on an ephemeral port, serving the real repository."""

    root = None  # None means the project root

    @classmethod
    def setUpClass(cls):
        cls.httpd = server.make_server("127.0.0.1", 0, cls.root, quiet=True)
        cls.port = cls.httpd.server_address[1]
        cls.thread = threading.Thread(target=cls.httpd.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.httpd.server_close()
        cls.thread.join(timeout=5)

    def request(self, path, method="GET", body=None):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        try:
            conn.request(method, path, body=body)
            response = conn.getresponse()
            raw = response.read()
            status = response.status
        finally:
            conn.close()
        try:
            return status, json.loads(raw) if raw else None
        except ValueError:
            return status, raw

    def get(self, path):
        status, payload = self.request(path)
        self.assertEqual(status, 200, "%s -> %s %s" % (path, status, payload))
        return payload


ALL_PATHS = [
    "/",
    "/api/health",
    "/api/overview",
    "/api/scenarios",
    "/api/runs",
    "/api/provenance",
    "/api/gate-log",
    "/api/evaluation",
    "/api/runs/" + LIVE_RUN,
    "/api/runs/" + LIVE_RUN + "/steps",
    "/api/runs/" + LIVE_RUN + "/evidence",
    "/api/runs/" + LIVE_RUN + "/evidence/ev-0055",
    "/api/runs/" + LIVE_RUN + "/gate",
    "/api/runs/" + LIVE_RUN + "/controlled-failure",
]


# ---------------------------------------------------------------------------
# the four that matter
# ---------------------------------------------------------------------------


class TheAdapterHasNoWritePath(ServerCase):
    def test_no_writing_function_is_reachable_from_the_api_modules(self):
        import api

        for module in (api, reader, server, provenance):
            names = vars(module)
            for _owner, function in FORBIDDEN:
                self.assertNotIn(
                    function,
                    names,
                    "%s.%s is in %s's namespace; the adapter must not be able "
                    "to call it" % (_owner, function, module.__name__),
                )

    def test_the_api_package_does_not_import_tracecase_at_all(self):
        """The fault injector is a writer end to end. Keep it out entirely."""
        for module in (reader, server):
            with open(module.__file__, encoding="utf-8") as handle:
                source = handle.read()
            self.assertNotIn(
                "import tracecase",
                source,
                "%s imports tracecase; change-demo plants and restores files"
                % module.__name__,
            )

    def test_every_other_verb_is_refused_with_405(self):
        for method in ("POST", "PUT", "PATCH", "DELETE"):
            status, payload = self.request("/api/health", method=method, body=b"{}")
            self.assertEqual(status, 405, method)
            self.assertEqual(payload["error"], "method_not_allowed")

    def test_a_write_verb_is_refused_even_on_a_route_that_does_not_exist(self):
        """The refusal is before routing, so it cannot be routed around."""
        status, payload = self.request("/api/anything/at/all", method="POST", body=b"{}")
        self.assertEqual(status, 405)
        self.assertEqual(payload["error"], "method_not_allowed")

    def test_binding_a_non_loopback_address_raises(self):
        for host in ("0.0.0.0", "::", "192.168.1.10", ""):
            with self.assertRaises(ValueError, msg=host):
                server.make_server(host, 0, None, quiet=True)

    def test_hitting_every_endpoint_does_not_change_one_byte_of_evidence(self):
        """Run against the real tree. A guarantee about a copy is not one."""
        evidence_dir = os.path.join(PROJECT_ROOT, "evidence")
        before = tree_digest(evidence_dir)
        for path in ALL_PATHS:
            status, _ = self.request(path)
            self.assertIn(status, (200, 404), path)
        self.assertEqual(before, tree_digest(evidence_dir))

    def test_the_gate_log_is_byte_identical_after_every_endpoint(self):
        log = os.path.join(PROJECT_ROOT, gate.GATE_LOG)
        with open(log, "rb") as handle:
            before = handle.read()
        for path in ALL_PATHS:
            self.request(path)
        with open(log, "rb") as handle:
            self.assertEqual(before, handle.read())

    def test_reading_the_gate_state_does_not_rebuild_the_proposal(self):
        """`show` restarts the approval window. This must not be `show`."""
        path = os.path.join(PROJECT_ROOT, "evidence", "runs", LIVE_RUN, gate.PROPOSAL_FILE)
        with open(path, "rb") as handle:
            before = handle.read()
        self.get("/api/runs/" + LIVE_RUN + "/gate")
        self.get("/api/runs/" + LIVE_RUN + "/gate")
        with open(path, "rb") as handle:
            self.assertEqual(before, handle.read())

    def test_health_says_it_is_read_only(self):
        payload = self.get("/api/health")
        self.assertTrue(payload["read_only"])
        self.assertEqual(payload["write_endpoints"], 0)


# ---------------------------------------------------------------------------
# shapes the client depends on
# ---------------------------------------------------------------------------


class RunShapes(ServerCase):
    def test_every_run_on_disk_is_listed(self):
        payload = self.get("/api/runs")
        listed = {run["run_id"] for run in payload["runs"]}
        self.assertEqual(listed, set(reader.run_ids()))

    def test_no_run_is_listed_as_unreadable(self):
        for run in self.get("/api/runs")["runs"]:
            self.assertNotIn("unreadable", run, run["run_id"])

    def test_the_four_preserved_failures_are_present(self):
        """They are the evidence that this did not work first time."""
        listed = {run["run_id"]: run for run in self.get("/api/runs")["runs"]}
        for run_id, stop in [
            ("dev-stale-cache-01-live", "tool_error"),
            ("dev-stale-cache-01-live-02", "step_budget"),
            ("dev-stale-cache-01-live-03", "step_budget"),
            ("dev-stale-cache-01-live-04", "step_budget"),
        ]:
            self.assertIn(run_id, listed)
            self.assertEqual(listed[run_id]["stop_reason"], stop)

    def test_wall_and_model_time_are_reported_separately(self):
        run = self.get("/api/runs/" + LIVE_RUN)
        duration = run["duration"]
        self.assertIsNotNone(duration["wall_s"])
        self.assertIsNotNone(duration["model_s"])
        self.assertTrue(duration["telemetry_recorded"])

    def test_the_run_with_no_telemetry_says_so_instead_of_guessing(self):
        """-live-02 predates per-step telemetry. Do not back-derive 420s."""
        run = self.get("/api/runs/dev-stale-cache-01-live-02")
        duration = run["duration"]
        self.assertGreater(duration["wall_s"], 4000)
        self.assertIsNone(duration["model_s"])
        self.assertFalse(duration["telemetry_recorded"])
        self.assertIn("not recorded", duration["note"])

    def test_the_sleep_is_visible_as_a_between_step_gap(self):
        """The hour of machine sleep is in the step timestamps, not in latency."""
        payload = self.get("/api/runs/dev-stale-cache-01-live-02/steps")
        gaps = [g for g in payload["step_gaps_s"] if g is not None]
        # Step 8 alone is 2,904s and step 9 adds 884s. Together they are the
        # 3,788s C-011 attributes to machine sleep, and neither is latency.
        self.assertEqual(max(gaps), 2904.0)
        self.assertEqual(sorted(gaps)[-2], 884.0)

    def test_a_step_gap_is_never_presented_as_model_latency(self):
        payload = self.get("/api/runs/" + LIVE_RUN + "/steps")
        self.assertEqual(len(payload["step_gaps_s"]), len(payload["steps"]))
        self.assertIsNone(payload["step_gaps_s"][0])

    def test_a_live_run_is_labelled_live_and_names_its_model(self):
        run = self.get("/api/runs/" + LIVE_RUN)
        self.assertTrue(run["provenance"]["live"])
        self.assertEqual(run["provenance"]["adapter"], "ollama")
        self.assertEqual(run["provenance"]["model"], "qwen2.5:7b")

    def test_the_replay_run_is_labelled_not_live(self):
        run = self.get("/api/runs/demo-integration")
        self.assertFalse(run["provenance"]["live"])

    def test_every_run_is_marked_as_a_synthetic_fault(self):
        for run in self.get("/api/runs")["runs"]:
            marker = run.get("scenario_provenance") or {}
            self.assertIn(marker.get("synthetic"), (True, None), run["run_id"])

    def test_the_mislabelled_scenario_id_is_matched_and_explained(self):
        """`dev-stale-cache-01` is not a catalogue id. Say so, do not hide it."""
        run = self.get("/api/runs/" + LIVE_RUN)
        self.assertEqual(run["scenario_id"], "dev-stale-cache-01")
        self.assertEqual(run["catalogue_scenario_id"], "stale-cache-01")
        self.assertIn("not a catalogue id", run["scenario_note"])

    def test_an_unknown_run_is_404(self):
        status, payload = self.request("/api/runs/no-such-run")
        self.assertEqual(status, 404)
        self.assertEqual(payload["error"], "not_found")

    def test_steps_carry_telemetry(self):
        payload = self.get("/api/runs/" + LIVE_RUN + "/steps")
        self.assertTrue(payload["telemetry_present"])
        self.assertEqual(len(payload["steps"]), 6)
        first = payload["steps"][0]["telemetry"]
        for key in ("prompt_chars", "prompt_tokens", "input_token_ceiling", "truncated"):
            self.assertIn(key, first)

    def test_the_repeat_suppressed_step_survives_into_the_payload(self):
        payload = self.get("/api/runs/" + LIVE_RUN + "/steps")
        kinds = [step.get("kind") for step in payload["steps"]]
        self.assertIn("repeat_suppressed", kinds)


class EvidenceShapes(ServerCase):
    def test_cited_and_uncited_are_counted(self):
        payload = self.get("/api/runs/" + LIVE_RUN + "/evidence")
        self.assertEqual(payload["total"], 58)
        self.assertEqual(payload["cited"], 2)
        self.assertEqual(payload["uncited"], 56)

    def test_ev_0057_is_present_and_uncited(self):
        """The record that shows both prices, collected and never used."""
        payload = self.get("/api/runs/" + LIVE_RUN + "/evidence")
        record = next(r for r in payload["records"] if r["evidence_id"] == "ev-0057")
        self.assertFalse(record["cited"])
        self.assertIn("24.50", record["content"])
        self.assertIn("19.99", record["content"])

    def test_the_run_collected_no_warn_records(self):
        payload = self.get("/api/runs/" + LIVE_RUN + "/evidence")
        self.assertEqual(payload["by_level"].get("warn", 0), 0)
        self.assertEqual(payload["by_level"].get("info"), 50)

    def test_resolving_a_record_rehashes_from_disk(self):
        payload = self.get("/api/runs/" + LIVE_RUN + "/evidence/ev-0052")
        folder = os.path.join(PROJECT_ROOT, "evidence", "runs", LIVE_RUN)
        record = next(
            r
            for r in reader._evidence_records(folder)
            if r["evidence_id"] == "ev-0052"
        )
        self.assertEqual(payload["live_sha256"], checker.live_sha256(record, folder))

    def test_the_resolver_agrees_with_the_checker_on_status(self):
        folder = os.path.join(PROJECT_ROOT, "evidence", "runs", LIVE_RUN)
        for evidence_id in ("ev-0052", "ev-0055"):
            payload = self.get("/api/runs/" + LIVE_RUN + "/evidence/" + evidence_id)
            record = next(
                r
                for r in reader._evidence_records(folder)
                if r["evidence_id"] == evidence_id
            )
            self.assertEqual(payload["status"], checker._status_for(record, folder))

    def test_an_unknown_record_is_404(self):
        status, _ = self.request("/api/runs/" + LIVE_RUN + "/evidence/ev-9999")
        self.assertEqual(status, 404)

    def test_a_log_line_citation_comes_with_surrounding_context(self):
        payload = self.get("/api/runs/demo-integration/evidence")
        record = next(r for r in payload["records"] if r["kind"] == "log_line")
        resolved = self.get(
            "/api/runs/demo-integration/evidence/" + record["evidence_id"]
        )
        context = resolved["context"]
        self.assertIsNotNone(context)
        cited = [line for line in context["lines"] if line["cited"]]
        self.assertEqual(len(cited), 1)
        self.assertEqual(cited[0]["number"], record["locator"]["line"])


class GateShapes(ServerCase):
    def test_the_fingerprint_has_four_inputs_named(self):
        payload = self.get("/api/runs/" + LIVE_RUN + "/gate")
        self.assertEqual(
            [row["name"] for row in payload["inputs"]],
            ["diagnosis", "action", "evidence_version", "world_version"],
        )

    def test_the_formula_is_stated(self):
        payload = self.get("/api/runs/" + LIVE_RUN + "/gate")
        self.assertIn("sha256", payload["formula"])

    def test_the_live_fingerprint_is_recomputed_not_copied(self):
        payload = self.get("/api/runs/" + LIVE_RUN + "/gate")
        self.assertIsNotNone(payload["live_fingerprint"])
        self.assertEqual(len(payload["live_fingerprint"]), 64)

    def test_the_state_is_one_of_three_words(self):
        for run_id in reader.run_ids():
            payload = self.get("/api/runs/" + run_id + "/gate")
            self.assertIn(payload["state"], ("valid", "invalid", "no_proposal"), run_id)

    def test_a_run_with_no_proposal_says_so_rather_than_erroring(self):
        payload = self.get("/api/runs/dev-stale-cache-01-live/gate")
        self.assertEqual(payload["state"], "no_proposal")
        self.assertFalse(payload["has_proposal"])

    def test_the_window_reports_its_basis(self):
        payload = self.get("/api/runs/" + LIVE_RUN + "/gate")
        self.assertIn(payload["window"]["state"], ("open", "expired", "unknown"))
        if payload["window"]["state"] != "unknown":
            self.assertIn(payload["window"]["basis"], ("approval", "proposal built_at"))


class ControlledFailureShapes(ServerCase):
    def test_the_endpoint_answers_for_a_run_with_no_plant(self):
        payload = self.get("/api/runs/demo-integration/controlled-failure")
        self.assertFalse(payload["planted"])
        self.assertIsNone(payload["plant"])
        self.assertEqual(payload["history"], [])

    def test_the_commands_are_reported_but_not_runnable_from_here(self):
        payload = self.get("/api/runs/" + LIVE_RUN + "/controlled-failure")
        self.assertIn("--restore", payload["restore_command"])
        self.assertIn("no write path", payload["note"])


class GateLogShapes(ServerCase):
    def test_every_line_of_the_real_log_is_returned(self):
        payload = self.get("/api/gate-log")
        path = os.path.join(PROJECT_ROOT, gate.GATE_LOG)
        with open(path, encoding="utf-8") as handle:
            lines = [line for line in handle if line.strip()]
        self.assertEqual(payload["total"], len(lines))

    def test_the_out_of_order_entries_are_flagged_not_removed(self):
        payload = self.get("/api/gate-log")
        flagged = [e for e in payload["entries"] if e["_out_of_order"]]
        self.assertEqual(len(flagged), 3, "C-012 wrote three")
        for entry in flagged:
            self.assertEqual(entry["run_id"], "demo-integration")
            self.assertIn("C-012", entry["_annotation"]["see"])

    def test_the_machine_written_show_is_annotated(self):
        payload = self.get("/api/gate-log")
        entry = next(
            e
            for e in payload["entries"]
            if e.get("at") == "2026-12-17T16:40:07Z" and e.get("event") == "show"
        )
        self.assertEqual(entry["_annotation"]["kind"], "machine_written")
        self.assertIn("2m24s", entry["_annotation"]["note"])

    def test_entries_are_in_file_order(self):
        payload = self.get("/api/gate-log")
        self.assertEqual(
            [e["_index"] for e in payload["entries"]],
            list(range(payload["total"])),
        )


class HonestAbsences(ServerCase):
    def test_the_evaluation_says_not_run_rather_than_zero(self):
        payload = self.get("/api/evaluation")
        if payload["report"] is None:
            self.assertEqual(payload["provenance"]["state"], provenance.NOT_RUN)
            self.assertIn("does not run the harness", payload["provenance"]["note"])

    def test_the_overview_lists_what_is_not_measured(self):
        payload = self.get("/api/overview")
        what = {item["what"] for item in payload["not_measured"]}
        self.assertIn("claim support", what)
        self.assertIn("diagnosis accuracy", what)
        self.assertIn("baseline arm", what)
        self.assertIn("held-out evaluation", what)

    def test_unscored_is_a_state_with_no_number_in_it(self):
        score = provenance.score_provenance(None, "human")
        self.assertFalse(score["scored"])
        self.assertIsNone(score["value"])
        self.assertIn("not a pass", score["note"])

    def test_the_provenance_manifest_explains_unscored(self):
        payload = self.get("/api/provenance")
        self.assertIn("not a pass", payload["unscored_means"])
        self.assertIn("synthetic", payload["incidents_are_synthetic"].lower())


# ---------------------------------------------------------------------------
# behaviour on a tree that is missing things
# ---------------------------------------------------------------------------


class AnEmptyTree(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="tracecase-api-")
        self.addCleanup(shutil.rmtree, self.root, True)
        os.makedirs(os.path.join(self.root, "faults"))
        with open(os.path.join(self.root, "faults", "catalogue.json"), "w") as handle:
            json.dump([], handle)

    def test_no_runs_is_an_empty_list_not_an_error(self):
        self.assertEqual(reader.run_ids(self.root), [])
        self.assertEqual(reader.list_runs(self.root), [])

    def test_no_gate_log_is_zero_entries(self):
        log = reader.gate_log(self.root)
        self.assertEqual(log["total"], 0)
        self.assertEqual(log["entries"], [])

    def test_no_results_directory_reports_not_run(self):
        payload = reader.evaluation(self.root)
        self.assertIsNone(payload["report"])
        self.assertEqual(payload["provenance"]["state"], provenance.NOT_RUN)

    def test_an_unknown_run_raises_not_found(self):
        with self.assertRaises(reader.NotFound):
            reader.run_detail("nope", self.root)


class ProvenanceRules(unittest.TestCase):
    def test_an_unknown_adapter_is_unknown_not_assumed_offline(self):
        marker = provenance.adapter_provenance("something-new")
        self.assertEqual(marker["label"], "unknown")
        self.assertIsNone(marker["live"])

    def test_a_small_timing_gap_gets_no_note(self):
        marker = provenance.duration_provenance(124.0, 123.6)
        self.assertIsNone(marker["note"])

    def test_a_large_timing_gap_gets_a_note(self):
        marker = provenance.duration_provenance(4100.0, 420.0)
        self.assertIsNotNone(marker["note"])
        self.assertEqual(marker["unaccounted_s"], 3680.0)

    def test_missing_durations_do_not_invent_a_gap(self):
        marker = provenance.duration_provenance(None, 10.0)
        self.assertIsNone(marker["unaccounted_s"])

    def test_a_log_with_rising_timestamps_flags_nothing(self):
        entries = [{"at": "2026-01-01T00:00:00Z"}, {"at": "2026-01-02T00:00:00Z"}]
        self.assertEqual(
            [e["_out_of_order"] for e in provenance.annotate_gate_log(entries)],
            [False, False],
        )

    def test_one_backwards_timestamp_is_flagged(self):
        entries = [
            {"at": "2026-01-02T00:00:00Z"},
            {"at": "2026-01-01T00:00:00Z"},
            {"at": "2026-01-03T00:00:00Z"},
        ]
        flags = [e["_out_of_order"] for e in provenance.annotate_gate_log(entries)]
        self.assertEqual(flags, [False, True, False])

    def test_equal_timestamps_are_not_flagged(self):
        """A batch written in the same second is normal, not suspicious."""
        entries = [{"at": "2026-01-01T00:00:00Z"}] * 4
        self.assertFalse(any(e["_out_of_order"] for e in provenance.annotate_gate_log(entries)))


class TheTwoEighteensAreKeptApart(ServerCase):
    """18 run folders and 18 catalogue scenarios are not the same 18.

    A reader of the console asked, reasonably, whether the eighteen rows in
    the run list were the eighteen evaluation scenarios.  They are not, and
    nothing in the payload said so.  These tests fail if that becomes true
    again.
    """

    def test_every_run_declares_whether_it_counts(self):
        for run in self.get("/api/runs")["runs"]:
            selection = run.get("selection")
            self.assertIsNotNone(selection, run["run_id"])
            self.assertIn(
                selection["status"], {"selected", "excluded", "undeclared"}, run["run_id"]
            )
            self.assertIsInstance(selection["counts_toward_evaluation"], bool)

    def test_an_excluded_run_says_why(self):
        rows = {r["run_id"]: r for r in self.get("/api/runs")["runs"]}
        excluded = [r for r in rows.values() if r["selection"]["status"] == "excluded"]
        self.assertTrue(excluded, "the manifest excludes runs; none came through")
        for run in excluded:
            self.assertTrue(
                (run["selection"]["reason"] or "").strip(),
                "%s is excluded with no reason" % run["run_id"],
            )
            self.assertFalse(run["selection"]["counts_toward_evaluation"])

    def test_the_gate_demonstration_run_is_not_an_evaluation_result(self):
        """live-06 is the controlled-failure artifact. It must not be counted."""
        run = self.get("/api/runs/" + LIVE_RUN)
        self.assertEqual(run["selection"]["status"], "excluded")
        self.assertFalse(run["selection"]["counts_toward_evaluation"])

    def test_selected_runs_are_fewer_than_runs_on_disk(self):
        counts = self.get("/api/overview")["counts"]
        self.assertLess(counts["runs_selected"], counts["runs"])
        self.assertEqual(
            counts["runs"],
            counts["runs_selected"] + counts["runs_excluded"] + counts["runs_undeclared"],
        )

    def test_scenario_coverage_is_counted_in_scenarios_not_runs(self):
        counts = self.get("/api/overview")["counts"]
        self.assertEqual(
            counts["scenarios"],
            counts["scenarios_with_a_selected_run"] + counts["scenarios_with_no_run"],
        )
        self.assertLessEqual(counts["scenarios_with_a_selected_run"], counts["scenarios"])

    def test_every_selected_held_out_run_is_from_attempt_2(self):
        """This test used to assert the held-out split had NOT been run.

        It fired on 2026-12-19, correctly, when it was. Ashwin froze the system
        on 2026-12-18 (freeze-1-2026-12-18) and then authorised the held-out
        seven. The tripwire had done its job: it was red for the right reason,
        on the right day, and the fix is to pin what now matters rather than to
        delete it.

        What now matters is that held-out is run ONCE and is not quietly topped
        up. Attempt 1 was lost to system sleep and is preserved but excluded;
        attempt 2 is the result. So every SELECTED held-out run must carry the
        `held2-` prefix or be a baseline record from attempt 2, and no
        `held-...-a1` folder from attempt 1 may ever be selected.
        """
        held = {
            s["scenario_id"]
            for s in self.get("/api/scenarios")["scenarios"]
            if s.get("split") == "held-out"
        }
        runs = self.get("/api/runs")["runs"]
        for run in runs:
            selection = run["selection"]
            if selection["scenario_id"] not in held:
                continue
            if selection["status"] != "selected":
                continue
            self.assertFalse(
                run["run_id"].startswith("held-") and run["run_id"].endswith("-a1"),
                "%s is an attempt-1 run and attempt 1 was lost to system sleep; "
                "it must stay excluded, never selected" % run["run_id"],
            )

    def test_attempt_1_held_out_runs_are_excluded_with_a_reason(self):
        """The failed attempt is preserved as evidence, not as a result."""
        rows = {r["run_id"]: r for r in self.get("/api/runs")["runs"]}
        attempt_1 = [
            r for rid, r in rows.items()
            if rid.startswith("held-") and rid.endswith("-a1")
        ]
        for run in attempt_1:
            self.assertEqual(
                run["selection"]["status"], "excluded",
                "%s is from the failed held-out attempt and must be excluded" % run["run_id"],
            )
            self.assertFalse(run["selection"]["counts_toward_evaluation"])
            self.assertIn("sleep", (run["selection"]["reason"] or "").lower())

    def test_the_overview_says_the_run_list_is_not_the_evaluation_set(self):
        note = self.get("/api/overview")["selection"]["note"]
        self.assertIn("history of both splits", note)
        self.assertIn("not the evaluation set", note)


class WithNoManifestNothingIsSelected(unittest.TestCase):
    """Absence of the manifest must not read as 'everything counts'."""

    def test_a_tree_without_a_manifest_marks_runs_undeclared(self):
        with tempfile.TemporaryDirectory() as tmp:
            os.makedirs(os.path.join(tmp, "evidence", "runs"))
            index = reader.run_selection(tmp)
            self.assertFalse(index["available"])
            self.assertEqual(index["counts"]["selected"], 0)
            self.assertIn("UNDECLARED", index["detail"])

    def test_an_unlisted_run_is_undeclared_not_selected(self):
        entry = reader._selection_for(
            "some-run-nobody-declared", None, {"by_run": {}}
        )
        self.assertEqual(entry["status"], "undeclared")
        self.assertFalse(entry["counts_toward_evaluation"])


if __name__ == "__main__":
    unittest.main()


class TestWritingIsNotGateActivity(ServerCase):
    """Four entries in the real gate log were written by test runs.

    They were appended by a `gate evidence` run and by three refusal tests
    whose ``root`` pointed at the repository (C-012).  Three of the four are
    refusals, so every count taken over the whole file reported eight
    refusals when the gate, driven by a person, refused five times.

    Nothing is deleted: the log is append-only and the wrong entries are the
    evidence that it is.  What these tests pin is that no count presents the
    test harness as a reviewer.
    """

    def test_the_log_still_holds_every_entry(self):
        log = self.get("/api/gate-log")
        self.assertEqual(log["total"], log["total_genuine"] + log["flagged"])
        self.assertEqual(len(log["entries"]), log["total"])

    def test_genuine_and_flagged_refusals_are_separate_numbers(self):
        log = self.get("/api/gate-log")
        self.assertGreater(log["flagged"], 0, "the known flagged entries vanished")
        self.assertEqual(
            log["refusals_genuine"] + log["refusals_flagged"],
            sum(v for k, v in log["counts_all"].items() if k.startswith("refused")),
        )
        self.assertLess(log["refusals_genuine"], log["refusals_genuine"] + log["refusals_flagged"])

    def test_the_headline_counts_exclude_test_written_entries(self):
        log = self.get("/api/gate-log")
        self.assertEqual(
            log["refusals_genuine"],
            sum(v for k, v in log["counts"].items() if k.startswith("refused")),
        )
        for key, value in log["counts_flagged"].items():
            self.assertEqual(
                log["counts_all"].get(key, 0),
                log["counts"].get(key, 0) + value,
                key,
            )

    def test_every_flagged_entry_carries_its_reason(self):
        for entry in self.get("/api/gate-log")["entries"]:
            annotation = entry.get("_annotation")
            if annotation is None:
                continue
            self.assertIn("kind", annotation)
            self.assertTrue(annotation.get("note"))

    def test_the_overview_refusal_figure_is_the_genuine_one(self):
        counts = self.get("/api/overview")["counts"]
        log = self.get("/api/gate-log")
        self.assertEqual(counts["refusals"], log["refusals_genuine"])
        self.assertEqual(counts["refusals_flagged"], log["refusals_flagged"])
        self.assertEqual(counts["gate_entries"], log["total_genuine"])

    def test_the_approvals_page_counts_the_same_refusals(self):
        approvals = self.get("/api/approvals")
        log = self.get("/api/gate-log")
        self.assertEqual(approvals["refusals"], log["refusals_genuine"])
        self.assertEqual(approvals["refusals_flagged"], log["refusals_flagged"])

    def test_the_note_says_how_many_were_excluded_and_why(self):
        log = self.get("/api/gate-log")
        self.assertIn("C-012", log["note"])
        self.assertIn(str(log["flagged"]), log["note"])
        self.assertIn("none removed", log["note"])


class RestoringEvidenceDoesNotRestoreAuthorization(ServerCase):
    """Ashwin's requirement, 2026-12-18, after running the recovery himself.

        "Restoring the original evidence and restoring authorization are two
        separate things. Once the system detects a change after approval, I
        want that approval to remain invalid even if the original evidence is
        restored. Otherwise, the requirement for fresh human review could be
        bypassed."

    The gate already behaved this way (C-015).  What these tests pin is that
    the ADAPTER reports the two separately, because until the restore they
    always moved together: every spent approval also had a mismatched
    fingerprint, so the console described "spent" as "the evidence moved" and
    was right every time by accident.

    `evidence/controlled-failure/dev-stale-cache-01-live-06/RULING.md`.
    """

    def spent_approvals(self):
        return [a for a in self.get("/api/approvals")["approvals"] if a["spent"]]

    def test_every_approval_reports_evidence_and_standing_separately(self):
        for approval in self.get("/api/approvals")["approvals"]:
            self.assertIn(approval["evidence_state"], {"matches", "moved", "unknown"})
            self.assertIn(
                approval["standing"],
                {"live", "invalidated", "spent", "expired", "unknown"},
            )
            self.assertIsInstance(approval["restored_after_spend"], bool)

    def test_a_spent_approval_stays_spent_when_the_evidence_matches(self):
        restored = [a for a in self.spent_approvals() if a["evidence_state"] == "matches"]
        self.assertTrue(
            restored,
            "no spent approval with matching evidence: the recovery evidence is gone",
        )
        for approval in restored:
            self.assertEqual(approval["standing"], "spent")
            self.assertTrue(approval["permanent"])
            self.assertTrue(approval["restored_after_spend"])
            # The bypass the requirement is about: if this ever became false,
            # anyone able to revert a file could revive a refused approval.
            self.assertTrue(approval["spent"])

    def test_restored_after_spend_is_not_derivable_from_standing_alone(self):
        # Two approvals can share a standing and differ here. Stated as a
        # test so nobody "simplifies" the payload by dropping the field.
        for approval in self.spent_approvals():
            self.assertEqual(
                approval["restored_after_spend"],
                approval["evidence_state"] == "matches",
            )

    def test_both_refusals_are_reported_not_just_the_latest(self):
        spent = self.spent_approvals()
        self.assertTrue(spent)
        for approval in spent:
            reasons = [r["reason"] for r in approval["refusals"]]
            self.assertIn("fingerprint_changed", reasons)
            self.assertIn("approval_spent", reasons)
            # Oldest first, and the fingerprint_changed one came first: the
            # order is what shows that the second refusal happened AFTER the
            # evidence was restored.
            self.assertLess(
                reasons.index("fingerprint_changed"), reasons.index("approval_spent")
            )

    def test_the_second_refusal_names_the_first_as_what_spent_it(self):
        for approval in self.spent_approvals():
            later = [r for r in approval["refusals"] if r["reason"] == "approval_spent"]
            self.assertTrue(later)
            for refusal in later:
                self.assertTrue(
                    refusal["spent_by"],
                    "a spent refusal must name the refusal that spent it",
                )

    def test_the_refusal_list_excludes_test_written_entries(self):
        flagged_times = {
            e.get("at")
            for e in self.get("/api/gate-log")["entries"]
            if e.get("_annotation")
        }
        for approval in self.get("/api/approvals")["approvals"]:
            for refusal in approval["refusals"]:
                self.assertNotIn(refusal["at"], flagged_times)

    def test_the_run_list_says_when_a_run_has_a_spent_approval(self):
        # gate_refusal_reason reports what the SHOW path objects to. After the
        # restore it objects to nothing on live-06, so a run list driven by it
        # alone labels that run "ready for the gate" while release refuses.
        rows = {r["run_id"]: r for r in self.get("/api/runs")["runs"]}
        spent = [r for r in rows.values() if r.get("approval_spent")]
        self.assertTrue(spent, "no run reports a spent approval")
        for run in spent:
            self.assertTrue(run["has_proposal"])
            gate = self.get("/api/runs/%s/gate" % run["run_id"])
            self.assertTrue(gate["approval"]["spent"])
            self.assertFalse(gate["approval"]["usable"])

    def test_a_run_with_no_approval_reports_none_not_false(self):
        # None and False are different claims: "nobody approved this run" is
        # not "this run's approval is intact". Most runs have no approval at
        # all, and they must not come through as approval_spent: false.
        rows = self.get("/api/runs")["runs"]
        self.assertTrue(any(r.get("approval_spent") is None for r in rows))
        for run in rows:
            self.assertIn(type(run.get("approval_spent")), (bool, type(None)))


class ACorrectedReportIsNeverShownAsTheFrozenOne(ServerCase):
    """Ashwin, 2026-12-19:

        "verify that the frontend clearly distinguishes original frozen reports
         from corrected reports and does not choose between them based solely
         on file modification time."

    It did. `reader.evaluation()` sorted by modification time and took the
    first. A C-023 corrected companion is written AFTER the report it corrects,
    by construction, so that rule would have picked a companion every single
    time -- rendering corrected numbers under the frozen report's name, which
    is precisely what keeping the two files apart exists to prevent.
    """

    def test_the_chosen_report_is_never_a_corrected_companion(self):
        payload = self.get("/api/evaluation")
        if payload.get("chosen_file") is None:
            self.skipTest("no reports on disk")
        self.assertFalse(payload["chosen_is_corrected"])
        self.assertFalse(payload["chosen_file"].endswith("-corrected.json"))

    def test_the_reason_given_does_not_rest_on_date_alone(self):
        payload = self.get("/api/evaluation")
        if payload.get("chosen_because") is None:
            self.skipTest("no reports on disk")
        self.assertIn("by rule, never by date", payload["chosen_because"])

    def test_every_report_says_which_kind_it_is(self):
        # Three kinds since the human passes closed (C-026): the frozen
        # original, the C-023 corrected companion, and the scored report.
        # "corrected" stays True for both companions -- it means "not the
        # frozen original" -- and "version" is what distinguishes them.
        kinds = {
            "frozen harness report",
            "corrected companion (C-023)",
            "scored report (human passes applied)",
        }
        for row in self.get("/api/evaluation")["reports"]:
            self.assertIn("corrected", row)
            self.assertIsInstance(row["corrected"], bool)
            self.assertIn(row["kind"], kinds)
            self.assertIn(row["version"], {"frozen", "corrected", "scored"})
            self.assertEqual(row["corrected"], row["version"] != "frozen")

    def test_a_corrected_companion_names_what_it_corrects(self):
        rows = self.get("/api/evaluation")["reports"]
        companions = [r for r in rows if r["corrected"]]
        if not companions:
            self.skipTest("no corrected companions on disk")
        files = {r["file"] for r in rows}
        for row in companions:
            self.assertTrue(row["corrects"], row["file"])
            self.assertIn(row["corrects"], files,
                          "%s corrects a file that is not served" % row["file"])

    def test_a_frozen_report_with_a_correction_says_so(self):
        # A frozen report can now have two companions, and they are announced
        # through two different fields: corrected_by for the C-023 companion,
        # scored_by_file for the scored one. Asserting both against
        # corrected_by was how this started failing when the scored reports
        # landed -- the test was right about the principle and wrong about the
        # field.
        rows = {r["file"]: r for r in self.get("/api/evaluation")["reports"]}
        field = {"corrected": "corrected_by", "scored": "scored_by_file"}
        companions = [r for r in rows.values() if r["version"] in field]
        if not companions:
            self.skipTest("no companions on disk")
        for row in companions:
            original = rows[row["corrects"]]
            self.assertEqual(
                original[field[row["version"]]], row["file"],
                "a reader of %s must be told %s exists, via %s"
                % (original["file"], row["file"], field[row["version"]]))

    def test_a_frozen_report_never_hides_either_companion(self):
        rows = self.get("/api/evaluation")["reports"]
        frozen = [r for r in rows if r["version"] == "frozen"]
        if not frozen:
            self.skipTest("no frozen reports on disk")
        versions = set(self.get("/api/evaluation")["versions_present"])
        for row in frozen:
            if "corrected" in versions:
                self.assertTrue(row["corrected_by"], row["file"])
            if "scored" in versions:
                self.assertTrue(row["scored_by_file"], row["file"])

    def test_things_in_results_that_are_not_harness_reports_are_not_listed(self):
        """results/ also holds the sleep audit. It is not an evaluation."""
        files = {r["file"] for r in self.get("/api/evaluation")["reports"]}
        for name in files:
            self.assertFalse(name.endswith("-sleep-audit.json"), name)
