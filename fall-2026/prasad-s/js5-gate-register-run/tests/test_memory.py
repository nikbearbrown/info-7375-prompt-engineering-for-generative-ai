"""JS4's memory (agent/memory.py, agent/run0.py, tools/state_diff.py; CONTRACT.md v0.13 items 3-5,
v0.14; PLAN.md v2.1 §0, S2, S7, §4).

Offline: no test sends a request (the tool layer's opener and every socket are patched to fail).
Every board body, id, sidecar, sums file and sealed list here is constructed; none comes from a
saved board response, the corpus, ~/js3-snap-runner or vault/.
"""

import hashlib
import io
import json
import socket
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import support

from agent import memory as M
from agent import run0, tool_layer
from agent.adapters import ashby, greenhouse
from agent.policy import Policy, PolicyRefusal
from agent.tool_layer import ToolLayer

GH, AS = "greenhouse:duolingo", "ashby:notion"
SEALED_TSV = "board_key\tid\tgroup\trank\ngreenhouse:duolingo\t9000001\tproduct\tconstructed\n"  # constructed
SEALED = {(GH, "9000001")}


def gh_body(*ids):
    return json.dumps({"jobs": [{"id": i, "title": f"Constructed {i}", "location": {"name": "New York, NY"},
                                 "content": "constructed", "absolute_url": f"https://example.invalid/{i}"}
                                for i in ids]}).encode()


def ashby_body(*jobs):
    return json.dumps({"jobs": [{"id": j[0], "title": "Constructed", "location": "New York, New York",
                                 "descriptionPlain": "constructed", "isListed": j[1]} for j in jobs]}).encode()


def src(day):
    body = f"constructed day {day}".encode()
    return {"file": f"greenhouse_duolingo_2026-11-{27 + day:02d}T120000Z_a1.json",
            "sha256": hashlib.sha256(body).hexdigest(), "at": f"2026-11-{27 + day:02d}T12:00:00+00:00"}


class FolderCase(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        (self.root / "state").mkdir()
        self.tools = ToolLayer(Policy(self.root, [("boards-api.greenhouse.io", "duolingo"), ("api.ashbyhq.com", "notion")]))
        for patcher in (mock.patch.object(tool_layer, "_send", mock.Mock(side_effect=AssertionError("a request"))),
                        mock.patch.object(socket, "create_connection", mock.Mock(side_effect=AssertionError("a socket")))):
            patcher.start()
            self.addCleanup(patcher.stop)

    def day(self, ids, day, sealed=SEALED, read=None):
        """One run on greenhouse:duolingo: S2 against the newest state, then S7. Returns (diff, path)."""
        state = read or M.load_state(self.tools, "state")
        diff = M.diff_board(state, GH, greenhouse(gh_body(*ids)), sealed, src(day))
        data = M.next_state(state, [diff], f"constructed day {day}", src(day)["at"])
        return diff, M.write_state(self.tools, "state", state.version, data)

    def newest(self):
        return M.load_state(self.tools, "state")


class ThreeDayTest(FolderCase):
    """PLAN.md v2.1 §6: X present on day 1, absent on day 2, present on day 3."""

    def test_gone_on_day_2_still_seen_and_never_new_twice(self):
        self.day([101, 102, 103], 0)  # the baseline: 0 new
        one, _ = self.day([101, 102, 103, 555], 1)
        self.assertEqual(one.new, ["555"])
        two, _ = self.day([101, 102, 103], 2)
        self.assertEqual((two.status, two.new, two.gone), ("ok", [], ["555"]))
        entry = self.newest().boards[GH]["555"]
        self.assertEqual((entry["flag"], entry["observed_at"]), ("gone", src(2)["at"]))
        three, _ = self.day([101, 102, 103, 555], 3)
        self.assertEqual(three.new, [])
        self.assertIn("555", three.still_live)
        state = self.newest()
        self.assertEqual(state.version, 4)
        self.assertEqual((state.boards[GH]["555"]["flag"], state.boards[GH]["555"]["first_seen"]["at"]),
                         ("live", src(1)["at"]))
        news = [d.new for d in (one, two, three)]
        self.assertEqual(sum(n.count("555") for n in news), 1)


class DiffTests(FolderCase):
    def test_baseline_has_0_new_and_saves_every_id_live_with_source_and_time(self):
        diff, path = self.day([1, 2], 0)
        self.assertEqual((diff.baseline, diff.new, diff.fetched), (True, [], 2))
        self.assertEqual(path, "state/state_v1.json")
        for entry in self.newest().boards[GH].values():
            self.assertEqual((entry["flag"], entry["label"], entry["observed_at"]), ("live", "unchecked", src(0)["at"]))
            self.assertEqual(entry["source"], {"file": src(0)["file"], "sha256": src(0)["sha256"]})

    def test_an_empty_section_is_not_a_baseline(self):
        state = M.State(1, "state/state_v1.json", {GH: {}})
        diff = M.diff_board(state, GH, greenhouse(gh_body(1, 2)), set(), src(1))
        self.assertEqual((diff.baseline, diff.new), (False, ["1", "2"]))

    def test_zero_jobs_at_baseline_saves_no_section(self):
        diff, _ = self.day([], 0)
        self.assertEqual((diff.status, diff.baseline), ("ok", True))
        self.assertNotIn(GH, self.newest().boards)

    def test_zero_jobs_with_saved_ids_is_failed_and_holds_flags(self):
        self.day([1, 2], 0)
        before = self.newest().boards[GH]
        diff, _ = self.day([], 1)
        self.assertEqual((diff.status, diff.reason), ("failed", "empty board: 0 jobs, 2 ids saved before"))
        self.assertEqual(self.newest().boards[GH], before)

    def test_fetched_counts_distinct_unsealed_ids(self):
        state = M.State(1, "x", {GH: {}})
        diff = M.diff_board(state, GH, greenhouse(gh_body(1, 1, 2, 9000001)), SEALED, src(1))
        self.assertEqual((diff.fetched, diff.new), (2, ["1", "2"]))

    def test_a_sealed_id_never_reaches_any_list_count_or_state(self):
        self.day([1, 9000001], 0)
        diff, _ = self.day([1, 2, 9000001], 1)
        for listed in (diff.new, diff.still_live, diff.gone, diff.listed):
            self.assertNotIn("9000001", listed)
        self.assertEqual(diff.fetched, 2)
        self.assertNotIn("9000001", self.newest().boards[GH])
        self.assertFalse([name for name in vars(diff) if "seal" in name])  # no count of the sealed set is kept
        self.assertNotIn("9000001", (self.root / "state" / "state_v2.json").read_text())

    def test_same_id_on_two_boards_is_two_postings(self):
        state = M.State(1, "x", {GH: {}, AS: {}})
        gh = M.diff_board(state, GH, greenhouse(gh_body(777)), set(), src(1))
        ash = M.diff_board(state, AS, ashby(ashby_body(("777", True))), set(), src(1))
        self.assertEqual((gh.new, ash.new), (["777"], ["777"]))

    def test_isListed_false_is_absent_not_new_not_live_not_saved(self):
        state = M.State(1, "x", {AS: {}})
        diff = M.diff_board(state, AS, ashby(ashby_body(("a1", True), ("a2", False))), set(), src(1))
        self.assertEqual((diff.new, diff.fetched, diff.listed), (["a1"], 1, ["a1"]))
        data = M.next_state(state, [diff], "constructed", src(1)["at"])
        self.assertEqual(list(data["boards"][AS]), ["a1"])
        self.assertEqual(data["boards"][AS]["a1"]["label"], "list-only")  # Ashby has no lookup

    def test_a_seen_posting_whose_isListed_turns_false_is_gone(self):
        live = {"first_seen": {"file": "f", "sha256": "0" * 64, "at": "t"}, "flag": "live",
                "source": {"file": "f", "sha256": "0" * 64}, "observed_at": "t", "label": "list-only"}
        state = M.State(1, "x", {AS: {"a1": dict(live), "a2": dict(live)}})
        diff = M.diff_board(state, AS, ashby(ashby_body(("a1", True), ("a2", False))), set(), src(1))
        self.assertEqual(diff.gone, ["a2"])

    def test_partial_drop_is_a_failed_board_throughout(self):
        """PLAN.md v2.1 §0, §4 (Prasad, 2026-11-27): no flag changes, and the response's new ids are
        neither added nor reported as new; they become new on the first full response."""
        self.day(list(range(1, 11)), 0)  # 10 ids live
        before = self.newest().boards[GH]
        diff, _ = self.day([1, 2, 3, 99], 1)  # 4 of them: fewer than half of 10
        self.assertEqual((diff.status, diff.held, diff.new), ("failed", True, []))
        self.assertEqual(diff.reason, "suspected partial drop: 4 jobs returned, 10 ids live before")
        self.assertEqual(self.newest().boards[GH], before)  # exactly as it was
        full, _ = self.day(list(range(1, 11)) + [99], 2)
        self.assertEqual(full.new, ["99"])  # new once, on the first full response

    def test_exactly_half_is_not_a_partial_drop(self):
        self.day(list(range(1, 11)), 0)
        diff, _ = self.day([1, 2, 3, 4, 5], 1)
        self.assertEqual((diff.status, sorted(diff.gone, key=int)), ("ok", ["6", "7", "8", "9", "10"]))

    def test_a_board_left_out_of_the_run_is_unchanged(self):
        self.day([1], 0)
        state = self.newest()
        data = M.next_state(state, [], "constructed", "t")
        self.assertEqual(data["boards"], state.boards)

    def test_a_disputed_check_holds_the_flag_with_both_sources(self):
        self.day([1, 2], 0)
        state = self.newest()
        diff = M.diff_board(state, GH, greenhouse(gh_body(1)), set(), src(1))  # 2 is gone by the list
        data = M.next_state(state, [diff], "constructed", "t",
                            checks={(GH, "2"): {"label": "disputed", "evidence": {"lookup": "x.sidecar.json"}},
                                    (GH, "1"): {"label": "supported", "evidence": {"lookup": "y.sidecar.json"}}})
        two = data["boards"][GH]["2"]
        self.assertEqual((two["flag"], two["held_flag"], two["label"]), ("disputed", "live", "disputed"))
        self.assertEqual(two["observed_at"], src(0)["at"])  # held as it was, with its older time
        self.assertEqual(two["dispute"]["lookup"], {"lookup": "x.sidecar.json"})
        self.assertEqual(data["boards"][GH]["1"]["label"], "supported")


class WriteTests(FolderCase):
    def test_two_writers_that_read_the_same_version_only_the_first_succeeds(self):
        self.day([1], 0)
        first_read, second_read = self.newest(), self.newest()
        _, path = self.day([1, 2], 1, read=first_read)
        self.assertEqual(path, "state/state_v2.json")
        with self.assertRaises(M.StaleWrite) as caught:
            self.day([1, 3], 1, read=second_read)
        self.assertEqual(caught.exception.line, "stale write rejected: read version 1, file at version 2")
        self.assertNotIn("3", self.newest().boards[GH])  # nothing merged
        self.assertEqual(sorted(p.name for p in (self.root / "state").iterdir()), ["state_v1.json", "state_v2.json"])

    def test_a_write_whose_read_version_is_older_than_the_newest_is_rejected(self):
        self.day([1], 0)
        old = self.newest()
        self.day([1, 2], 1)
        self.day([1, 2, 3], 2)
        written = (self.root / "state" / "state_v3.json").read_bytes()
        with self.assertRaises(M.StaleWrite) as caught:
            self.day([1, 4], 3, read=old)
        self.assertEqual(caught.exception.line, "stale write rejected: read version 1, file at version 3")
        self.assertEqual((self.root / "state" / "state_v3.json").read_bytes(), written)

    def test_the_name_is_claimed_atomically_even_between_two_processes(self):
        """Another process claims state_v2.json after this writer's version check passed: the
        writer's own claim fails at the O_EXCL open, and the write is stale, not an overwrite."""
        self.day([1], 0)
        state = self.newest()
        data = M.next_state(state, [M.diff_board(state, GH, greenhouse(gh_body(1, 2)), set(), src(1))], "mine", "t")
        other = ("import os, sys; fd = os.open(sys.argv[1], os.O_CREAT | os.O_EXCL | os.O_WRONLY); "
                 "os.write(fd, b'{\"other process\": true}'); os.close(fd)")
        real_check = self.tools.policy.check

        def check_then_lose_the_race(action, target):
            permit = real_check(action, target)  # the name is still free here
            subprocess.run([sys.executable, "-I", "-c", other, str(self.root / "state" / "state_v2.json")], check=True)
            return permit

        with mock.patch.object(self.tools.policy, "check", check_then_lose_the_race), \
                mock.patch.object(M, "newest_version", side_effect=[1, 2]):
            with self.assertRaises(M.StaleWrite) as caught:
                M.write_state(self.tools, "state", 1, data)
        self.assertEqual(caught.exception.line, "stale write rejected: read version 1, file at version 2")
        self.assertEqual((self.root / "state" / "state_v2.json").read_bytes(), b'{"other process": true}')

    def test_a_second_process_cannot_claim_a_name_the_first_holds(self):
        script = ("import sys; sys.path.insert(0, sys.argv[1]); from agent.policy import Policy; "
                  "from agent.tool_layer import ToolLayer; "
                  "ToolLayer(Policy(sys.argv[2], ())).create('state/state_v1.json', sys.argv[3])")
        run = lambda text: subprocess.run([sys.executable, "-B", "-I", "-c", script, str(support.JS1), str(self.root), text],
                                          capture_output=True, text=True)
        self.assertEqual(run("first").returncode, 0)
        second = run("second")
        self.assertNotEqual(second.returncode, 0)
        self.assertIn("already exists", second.stderr)
        self.assertEqual((self.root / "state" / "state_v1.json").read_text(), "first")

    def test_no_approval_turns_create_into_an_overwrite(self):
        (self.root / "state" / "state_v1.json").write_text("kept")
        tools = ToolLayer(Policy(self.root, (), approvals=["state/state_v1.json"]))
        with self.assertRaises(PolicyRefusal):
            tools.create("state/state_v1.json", "overwritten")
        self.assertEqual((self.root / "state" / "state_v1.json").read_text(), "kept")

    def test_newest_is_the_highest_version_and_other_names_are_ignored(self):
        self.day([1], 0)
        self.day([1, 2], 1)
        for name in ("state_v01.json", "state_v9.json.tmp", "state_2026-11-07T000611Z.json", "notes.txt"):
            (self.root / "state" / name).write_text("{not state")
        self.assertEqual(self.newest().version, 2)
        (self.root / "state" / "state_v10.json").write_text("{not json")
        with self.assertRaises(M.StateError):
            self.newest()

    def test_a_file_whose_version_disagrees_with_its_name_is_an_error(self):
        (self.root / "state" / "state_v2.json").write_text(json.dumps({"version": 1, "boards": {}}))
        with self.assertRaises(M.StateError):
            self.newest()


class Run0Case(unittest.TestCase):
    SEED = "evidence/seed_constructed"
    SUMS = "SHA256SUMS_constructed.txt"

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        for patcher in (mock.patch.object(tool_layer, "_send", mock.Mock(side_effect=AssertionError("a request"))),
                        mock.patch.object(socket, "create_connection", mock.Mock(side_effect=AssertionError("a socket")))):
            patcher.start()
            self.addCleanup(patcher.stop)
        (self.root / "vault").mkdir()
        (self.root / "vault" / "final_heldout_ids.tsv").write_text(SEALED_TSV)
        config = {"boards": [{"ats": "greenhouse", "name": "duolingo"}, {"ats": "ashby", "name": "notion"},
                             {"ats": "ashby", "name": "js2nosuchboard"}],
                  "allow_list": ["boards-api.greenhouse.io", "api.ashbyhq.com"], "resume_path": "resume_persona.json",
                  "state_dir": "state", "evidence_dir": "evidence", "output_dir": "output"}
        (self.root / "config.json").write_text(json.dumps(config))
        self.folder = self.root / self.SEED
        self.folder.mkdir(parents=True)
        self.files = {}
        self.add("greenhouse_duolingo_2026-11-17T195340Z_a1.json", GH, 200, gh_body(1, 2, 9000001), "2026-11-17T19:53:40+00:00")
        self.add("ashby_notion_2026-11-17T195340Z_a1.json", AS, 200, ashby_body(("n1", True), ("n2", False)),
                 "2026-11-17T19:53:40+00:00")
        self.add("ashby_js2nosuchboard_2026-11-17T195340Z_a1.json", "ashby:js2nosuchboard", 404, b"Not Found",
                 "2026-11-17T19:53:40+00:00")

    def add(self, name, board, status, body, fetched_at):
        note = {"board": board, "attempt": 1, "url": "constructed", "fetched_at": fetched_at, "status": status,
                "file": name, "sha256": hashlib.sha256(body).hexdigest()}
        self.files[name] = body
        self.files[name + ".sidecar.json"] = (json.dumps(note, indent=2) + "\n").encode()

    def lay_out(self, tamper=None):
        for name, data in self.files.items():
            (self.folder / name).write_bytes(data)
        sums = "".join(f"{hashlib.sha256(d).hexdigest()}  {n}\n" for n, d in sorted(self.files.items()))
        (self.folder / self.SUMS).write_text(sums)
        if tamper:
            tamper()
        return {p.name: p.read_bytes() for p in self.folder.iterdir()}

    def build(self):
        return run0.build(self.root, self.SEED, self.SUMS)

    def written(self):
        return sorted(str(p.relative_to(self.root)) for p in self.root.rglob("*")
                      if p.is_file() and p.parts[len(self.root.parts)] in ("state", "output"))


class Run0Tests(Run0Case):
    def test_builds_version_1_with_the_body_as_source_and_its_fetch_time(self):
        before = self.lay_out()
        report = self.build()
        state = json.loads((self.root / "state" / "state_v1.json").read_text())
        self.assertEqual((state["version"], state["built_from"]), (1, 0))
        self.assertEqual(sorted(state["boards"]), [AS, GH])  # the 404 board gets no section
        self.assertEqual(sorted(state["boards"][GH]), ["1", "2"])  # the sealed id never enters
        self.assertEqual(sorted(state["boards"][AS]), ["n1"])  # isListed false never enters
        entry = state["boards"][GH]["1"]
        body = self.files["greenhouse_duolingo_2026-11-17T195340Z_a1.json"]
        self.assertEqual(entry["source"], {"file": "seed_constructed/greenhouse_duolingo_2026-11-17T195340Z_a1.json",
                                           "sha256": hashlib.sha256(body).hexdigest()})
        self.assertEqual((entry["observed_at"], entry["flag"]), ("2026-11-17T19:53:40+00:00", "live"))
        self.assertEqual(report["requests"], 0)
        self.assertEqual({p.name: p.read_bytes() for p in self.folder.iterdir()}, before)  # the seed folder is untouched
        self.assertEqual(len(self.written()), 2)  # state_v1.json and the Run 0 report

    def test_the_sums_file_is_not_an_unlisted_file_and_the_run_name_is_the_report_name(self):
        self.lay_out()
        self.assertIn(self.SUMS, [p.name for p in self.folder.iterdir()])
        report = self.build()  # the sums file sits beside the bodies and does not stop Run 0
        state = json.loads((self.root / "state" / "state_v1.json").read_text())
        self.assertEqual(f"output/{state['run']}.json", report["report_file"])
        self.assertEqual(state["report_file"], report["report_file"])
        self.assertTrue((self.root / report["report_file"]).is_file())
        self.assertNotIn(self.SUMS, report["checked"])

    def test_run_0_exits_non_zero_when_its_report_cannot_be_written(self):
        self.lay_out()
        with mock.patch.object(run0.ToolLayer, "write", side_effect=OSError("disk full (constructed)")), \
                mock.patch("sys.stdout", io.StringIO()), mock.patch("sys.stderr", io.StringIO()) as err:
            code = run0.main(["--config", str(self.root / "config.json"), "--seed-dir", self.SEED, "--sums", self.SUMS])
        self.assertEqual(code, 5)
        self.assertIn("report_error", err.getvalue())
        self.assertTrue((self.root / "state" / "state_v1.json").is_file())  # the state landed first

    def test_a_body_whose_hash_does_not_match_stops_run_0_and_nothing_is_written(self):
        name = "greenhouse_duolingo_2026-11-17T195340Z_a1.json"
        self.lay_out(tamper=lambda: (self.folder / name).write_bytes(gh_body(1, 2, 3)))
        with self.assertRaises(run0.Run0Error) as caught:
            self.build()
        self.assertIn(f"{name}: SHA-256", str(caught.exception))
        self.assertEqual(self.written(), [])

    def test_a_missing_or_unlisted_file_stops_run_0(self):
        cases = {
            "missing": lambda: (self.folder / "ashby_notion_2026-11-17T195340Z_a1.json.sidecar.json").unlink(),
            "unlisted": lambda: (self.folder / "extra.json").write_bytes(b"{}"),
        }
        for label, tamper in cases.items():
            with self.subTest(label):
                for p in self.folder.iterdir():
                    p.unlink()
                self.lay_out(tamper=tamper)
                with self.assertRaises(run0.Run0Error):
                    self.build()
                self.assertEqual(self.written(), [])

    def test_run_0_never_overwrites_a_state(self):
        self.lay_out()
        (self.root / "state").mkdir()
        (self.root / "state" / "state_v1.json").write_text(json.dumps({"version": 1, "boards": {}}))
        with self.assertRaises(run0.Run0Error):
            self.build()


class StateDiffToolTests(unittest.TestCase):
    def test_prints_new_gone_and_changed_with_sources_and_never_text(self):
        sys.path.insert(0, str(support.JS1 / "tools"))
        self.addCleanup(sys.path.remove, str(support.JS1 / "tools"))
        import state_diff

        def entry(flag, day, label="unchecked"):
            return {"first_seen": {"file": "f0", "sha256": "a" * 64, "at": "t0"}, "flag": flag,
                    "source": {"file": src(day)["file"], "sha256": src(day)["sha256"]}, "observed_at": src(day)["at"],
                    "label": label}

        old = {"version": 1, "run": "constructed 1", "boards": {GH: {"1": entry("live", 0), "2": entry("live", 0),
                                                                        "3": entry("live", 0)}}}
        new = {"version": 2, "run": "constructed 2", "boards": {GH: {"1": entry("live", 1), "2": entry("gone", 1),
                                                                        "3": entry("disputed", 0, "disputed"),
                                                                        "4": entry("live", 1)}}}
        out = io.StringIO()
        with tempfile.TemporaryDirectory() as tmp:
            for data in (old, new):
                Path(tmp, f"state_v{data['version']}.json").write_text(json.dumps(data))
            self.assertEqual(state_diff.main(["1", "2", "--state-dir", tmp], out=out), 0)
        text = out.getvalue()
        self.assertIn(f"{GH}: 1 new, 1 gone, 1 other flag changes", text)
        self.assertIn(f"new      4  live  from {src(1)['file']}", text)
        self.assertIn("gone     2  live -> gone", text)
        self.assertIn("changed  3  live -> disputed", text)
        self.assertNotIn("constructed\n", text)
        with self.assertRaises(ValueError):
            state_diff.diff(new, old)  # an id removed between versions is never accepted


if __name__ == "__main__":
    unittest.main()
