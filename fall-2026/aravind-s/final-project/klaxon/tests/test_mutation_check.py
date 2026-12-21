"""The mutation runner's command line (scripts/mutation_check.py): its help, and a usage error for what it cannot run.

Week 4 found that --help stopped with an IndexError: the script read its first two arguments as folders."""

import importlib.util
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "mutation_check.py"
USAGE = (
    "usage: python scripts/mutation_check.py REPO WORKDIR [--with-stack | --stack-only] [--shard K/N] [--only FILE ...]"
)


def run(*args):
    return subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True, timeout=60)


@pytest.mark.parametrize("flag", ["--help", "-h"])
def test_help_prints_what_the_runner_does_and_how_to_call_it(flag):
    done = run(flag)
    assert done.returncode == 0
    assert done.stdout.startswith("Break the code on purpose, one way at a time")
    assert USAGE.replace("usage", "Usage", 1) in done.stdout
    assert "--stack-only runs" in done.stdout


@pytest.mark.parametrize("args", [[], ["/a/repo"], ["--only", "Makefile"], ["/a/repo", "--with-stack"]])
def test_without_a_repo_and_a_work_folder_first_it_says_how_to_call_it(args):
    done = run(*args)
    assert done.returncode == 2
    assert done.stderr.strip() == USAGE
    assert "Traceback" not in done.stderr


def load_runner():
    spec = importlib.util.spec_from_file_location("mutation_check", SCRIPT)
    runner = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(runner)
    return runner


def test_the_stack_only_runs_leave_out_every_offline_mutant():
    runner = load_runner()
    stack = runner.select(True, True, [])
    assert stack and all(m[4] for m in stack) and len(stack) == sum(1 for m in runner.MUTANTS if m[4])
    assert runner.select(True, True, ["src/klaxon/evaluation.py"]) == []  # a file with offline mutants only
    assert runner.select(False, True, []) == stack  # --stack-only needs no --with-stack


def test_the_runner_picks_the_offline_mutants_or_all_of_them_and_only_the_files_named():
    runner = load_runner()
    offline = runner.select(False, False, [])
    assert offline and not any(m[4] for m in offline)
    assert runner.select(True, False, []) == runner.MUTANTS
    named = runner.select(False, False, ["Makefile"])
    assert named and {m[1] for m in named} == {"Makefile"}


def test_the_runners_copy_holds_what_its_tests_need():
    # The week 5 review's H1: this file's tests call the runner's own script, so the copy must hold scripts/.
    text = SCRIPT.read_text()
    assert '"scripts", "compose.yaml"' in text


def test_each_mutants_text_is_in_its_file_exactly_once():
    # A change that moves a line a mutant breaks would stop a full run partway, as week 5's overnight run stopped
    # (2026-11-09, at mutant 1,013 of 1,118): make test catches such a mutant at once instead.
    runner = load_runner()
    repo = SCRIPT.parents[1]
    stale = [name for name, file, old, _new, _stack in runner.MUTANTS if (repo / file).read_text().count(old) != 1]
    assert stale == []


def test_a_mutants_run_leaves_out_the_guard_on_the_list_itself(monkeypatch, tmp_path):
    # Week 6, item 5: the guard above reads the runner's copy, where a mutant is applied, so under nearly every mutant
    # it failed first, and pytest -x stopped before the test files that sort after it (item 4's 39 mutants of 137).
    runner = load_runner()
    calls = []

    def fake_run(args, **kwargs):
        calls.append(args)
        return subprocess.CompletedProcess(args, 0, "", "")

    monkeypatch.setattr(runner.subprocess, "run", fake_run)
    for integration in (False, True):
        runner.run_tests(tmp_path, "python", integration)
    assert len(calls) == 2
    assert all(args[args.index("--deselect") + 1] == runner.LIST_GUARD for args in calls)
    file, name = runner.LIST_GUARD.split("::")
    assert f"\ndef {name}(" in (SCRIPT.parents[1] / file).read_text()  # the guard it names is still there


def test_the_runners_copy_holds_every_folder_kind_ups_image_tag_reads():
    # Week 6, item 3: the tag reads requirements/, which the copy once left out, so its baseline would have failed.
    # Week 8: kind-up tags the Go receiver's image too, from go/.
    import re

    from klaxon.patient import cluster

    listed = re.search(r"for item in \((.*?)\):", SCRIPT.read_text(), re.DOTALL).group(1)
    copied = set(re.findall(r'"([^"]+)"', listed))
    inputs = cluster.build_inputs() + cluster.receiver_build_inputs()
    needed = {path.relative_to(cluster.REPO).parts[0] for path in inputs}
    assert needed <= copied and {"requirements", "go"} <= copied
    assert ".github" in copied  # tests/test_go_receiver.py reads the CI workflow


# Week 8, item 2: the Go receiver's mutants, checked with make test-go.


def test_the_go_mutants_are_judged_by_make_test_go_and_the_others_as_before():
    runner = load_runner()
    go = [m for m in runner.MUTANTS if m[1].endswith(".go")]
    assert len(go) >= 30 and all(m[1].startswith("go/receiver/") and not m[4] for m in go)
    assert {runner.suite_of(m) for m in go} == {"go"}
    assert {runner.suite_of(m) for m in runner.MUTANTS if m not in go} == {"offline", "integration"}
    assert runner.select(False, True, []) == [m for m in runner.MUTANTS if m[4]]  # --stack-only: no Go mutant
    assert set(runner.select(False, False, ["go/receiver/kafka.go"])) == {m for m in go if m[1].endswith("kafka.go")}


def test_a_go_mutants_run_is_make_test_go_on_the_copy(monkeypatch, tmp_path):
    runner = load_runner()
    calls = []

    def fake_run(args, **kwargs):
        calls.append((args, kwargs))
        return subprocess.CompletedProcess(args, 0, "ok  \tklaxon/receiver\t0.5s\n", "")

    monkeypatch.setattr(runner.subprocess, "run", fake_run)
    runner.run_go_tests(tmp_path)
    [(args, kwargs)] = calls
    assert args == ["make", "--no-print-directory", "test-go"] and kwargs["cwd"] == tmp_path
    assert kwargs["env"]["PATH"] == "/usr/bin:/bin" and "HOME" in kwargs["env"]  # the Makefile finds docker from HOME


def test_only_a_failing_go_test_catches_a_go_mutant():
    runner = load_runner()

    def done(code: int, out: str):
        return subprocess.CompletedProcess(["make"], code, out, "")

    failed = "--- FAIL: TestTheGoReceiverAnswersEachSharedCase (0.01s)\n    --- FAIL: TestX/Kafka_down (0.00s)\nFAIL\n"
    assert runner.go_test_failed(done(2, failed))
    assert not runner.go_test_failed(done(2, '# klaxon/receiver\n./kafka.go:9:2: "strconv" imported and not used\n'))
    assert not runner.go_test_failed(done(1, "gofmt would change: receiver.go\n"))
    assert not runner.go_test_failed(done(0, "ok  \tklaxon/receiver\t3.0s\n"))


# Week 7, item 3: --shard K/N, so CI runs the full list as N parts side by side.


def test_shard_reads_part_k_of_n():
    runner = load_runner()
    assert runner.shard_of(["--with-stack"]) is None
    assert runner.shard_of(["--shard", "3/10"]) == (3, 10)
    assert runner.shard_of(["--stack-only", "--shard", "1/1", "--only", "Makefile"]) == (1, 1)


@pytest.mark.parametrize("value", ["0/10", "11/10", "3", "3/0", "-1/10", "a/b", "3/10/2", "03/10", " 3/10", ""])
def test_a_shard_that_is_not_k_of_n_is_refused(value):
    runner = load_runner()
    with pytest.raises(ValueError, match="--shard takes K/N"):
        runner.shard_of(["--shard", value] if value else ["--shard"])


@pytest.mark.parametrize("value", ["0/10", "11/10", "x"])
def test_the_command_line_refuses_a_bad_shard_before_it_copies_anything(value, tmp_path):
    work = tmp_path / "work"
    done = run(str(tmp_path / "repo"), str(work), "--shard", value)
    assert done.returncode == 2
    assert "--shard takes K/N" in done.stderr and USAGE in done.stderr
    assert "Traceback" not in done.stderr and not work.exists()


@pytest.mark.parametrize("parts", [1, 2, 3, 10, 2000])
def test_the_n_parts_together_are_every_mutant_picked_each_once(parts):
    runner = load_runner()
    picked = runner.select(False, False, [])
    shards = [runner.in_shard(picked, (part, parts)) for part in range(1, parts + 1)]
    names = [m[0] + m[1] + m[2] for shard in shards for m in shard]
    assert sorted(names) == sorted(m[0] + m[1] + m[2] for m in picked) and len(set(names)) == len(names)
    assert max(map(len, shards)) - min(map(len, shards)) <= 1  # even parts
    assert runner.in_shard(picked, None) == picked


def test_shards_split_what_only_and_stack_only_pick():
    runner = load_runner()
    for picked in (runner.select(False, False, ["src/klaxon/agent/claude_code.py"]), runner.select(True, True, [])):
        assert picked
        first, second = runner.in_shard(picked, (1, 2)), runner.in_shard(picked, (2, 2))
        assert first == picked[0::2] and second == picked[1::2]  # in turn, by place in what was picked


@pytest.mark.parametrize(
    "args", [["--shard", "1/2", "--only", "no/such.py"], ["--only", "no/such.py", "--shard", "1/2"]]
)
def test_the_shard_is_not_read_as_a_file_for_only(args, tmp_path):
    done = run(str(tmp_path / "repo"), str(tmp_path / "work"), *args)
    assert done.returncode == 2
    assert done.stdout.strip() == "no mutants for: no/such.py"  # not "--shard, 1/2, no/such.py"


# 2026-12-14: each test run starts from the copy as it was made. Three mutants make a test save a run in the copy's
# evidence/week4, and the tests that read the saved runs then failed for every later mutant of the run.

LEFTOVER = "2026-12-14T000000Z_fault-run_provider-outage"  # named as a gated run's folder is


def a_small_repo(repo: Path) -> Path:
    """A repo with every file and folder the runner copies, code with two lines to break, and one saved run."""
    repo.mkdir()
    listed = re.search(r"for item in \((.*?)\):", SCRIPT.read_text(), re.DOTALL).group(1)
    for item in re.findall(r'"([^"]+)"', listed):
        if item in {"compose.yaml", "pyproject.toml", "Makefile", ".gitignore"}:
            (repo / item).write_text("")
        else:
            (repo / item).mkdir()
    (repo / "src" / "klaxon").mkdir()
    (repo / "src" / "klaxon" / "__init__.py").write_text("")
    (repo / "src" / "klaxon" / "runs.py").write_text('FOLDER = "given"\nUNREAD = 1\n')
    (repo / "evidence" / "week4" / "saved-run").mkdir(parents=True)
    (repo / "evidence" / "week4" / "saved-run" / "run.json").write_text("{}")
    (repo / ".venv" / "bin").mkdir(parents=True)
    (repo / ".venv" / "bin" / "python").symlink_to(sys.executable)  # for the check that the copy is the code tested
    return repo


def test_one_mutants_leftovers_never_reach_the_next(monkeypatch, tmp_path, capsys):
    runner = load_runner()
    repo, work = a_small_repo(tmp_path / "repo"), tmp_path / "work"
    runs, unread = "src/klaxon/runs.py", "a line no test reads"
    broken = [("a run's folder ignores --evidence-dir", runs, 'FOLDER = "given"', 'FOLDER = "week4"', False)]
    monkeypatch.setattr(runner, "MUTANTS", [*broken, (unread, runs, "UNREAD = 1", "UNREAD = 2", False)])
    stale = Path("src", "klaxon", "__pycache__", "runs.cpython-312.pyc")  # an earlier test run's, in the repo
    (repo / stale).parent.mkdir()
    (repo / stale).write_bytes(b"")
    starts = []

    def the_tests(copy: Path, python: str, integration: bool) -> subprocess.CompletedProcess:
        # Stand-ins for the suite: a test of where a run is saved, and one that reads every saved run.
        week4 = copy / "evidence" / "week4"
        starts.append(sorted(path.name for path in week4.iterdir()))
        if 'FOLDER = "week4"' in (copy / runs).read_text():  # its test saves a run in the copy's week 4 folder
            (week4 / LEFTOVER).mkdir()
            (week4 / LEFTOVER / "run.json").write_text("{}")
            return subprocess.CompletedProcess([], 1, "FAILED tests/test_runs.py::test_a_run_is_saved_as_asked\n", "")
        if starts[-1] != ["saved-run"]:
            return subprocess.CompletedProcess([], 1, "FAILED tests/test_runs.py::test_each_saved_run_reads\n", "")
        return subprocess.CompletedProcess([], 0, "2 passed\n", "")

    monkeypatch.setattr(runner, "run_tests", the_tests)
    monkeypatch.setattr(sys, "argv", ["mutation_check.py", str(repo), str(work)])
    assert runner.main() == 1  # the second survives: no test reads the line it breaks
    assert starts == [["saved-run"]] * 3  # the baseline and each mutant started from the copy as it was made
    assert not (work / stale).exists()  # the copy leaves out bytecode caches
    assert capsys.readouterr().out.splitlines() == [
        "baseline passes (offline)",
        "caught    a run's folder ignores --evidence-dir  FAILED tests/test_runs.py::test_a_run_is_saved_as_asked",
        f"          removed evidence/week4/{LEFTOVER}/",
        f"SURVIVED  {unread}  ",
        "",
        "1 of 2 deliberate breaks caught",
    ]


def test_after_a_run_the_copy_is_put_back_as_it_was_made(tmp_path):
    runner = load_runner()
    repo, work = a_small_repo(tmp_path / "repo"), tmp_path / "work"
    shutil.copytree(repo, work, ignore=shutil.ignore_patterns(".venv"))
    made = runner.listing(work)
    (work / "evidence" / "week4" / LEFTOVER).mkdir()  # what a run might leave: a run saved in week 4's folder,
    (work / "evidence" / "week4" / LEFTOVER / "run.json").write_text("{}")
    (work / "src" / "klaxon" / "stray.txt").write_text("left")  # a file anywhere else, a bytecode cache,
    (work / "src" / "klaxon" / "__pycache__").mkdir()
    (work / "src" / "klaxon" / "__pycache__" / "runs.cpython-312.pyc").write_bytes(b"")
    (work / "evidence" / "week4" / "saved-run" / "run.json").write_text('{"changed": true}')  # a saved run changed,
    (work / "src" / "klaxon" / "runs.py").unlink()  # code removed, and an empty folder too
    (work / "docker").rmdir()
    assert runner.put_back(work, repo, made) == [
        f"removed evidence/week4/{LEFTOVER}/",
        "removed src/klaxon/stray.txt",
        "put back docker/",
        "put back evidence/week4/saved-run/run.json",
        "put back src/klaxon/runs.py",
    ]
    assert runner.listing(work) == made
    assert (work / "evidence" / "week4" / "saved-run" / "run.json").read_text() == "{}"
    assert runner.put_back(work, repo, made) == []


def test_the_run_stops_when_the_copy_cannot_be_put_back(monkeypatch, tmp_path, capsys):
    runner = load_runner()
    repo, work = a_small_repo(tmp_path / "repo"), tmp_path / "work"
    saved = Path("evidence", "week4", "saved-run", "run.json")
    monkeypatch.setattr(runner, "MUTANTS", [("a line", "src/klaxon/runs.py", "UNREAD = 1", "UNREAD = 2", False)])

    def the_tests(copy: Path, python: str, integration: bool) -> subprocess.CompletedProcess:
        (copy / saved).write_text('{"changed": true}')  # a run changes a saved run in the copy,
        (repo / saved).write_text('{"edited": true}')  # and someone edits it in the repo meanwhile
        return subprocess.CompletedProcess([], 0, "1 passed\n", "")

    monkeypatch.setattr(runner, "run_tests", the_tests)
    monkeypatch.setattr(sys, "argv", ["mutation_check.py", str(repo), str(work)])
    assert runner.main() == 2
    assert capsys.readouterr().out.splitlines() == [
        "baseline passes (offline)",
        f"STOPPED   the copy cannot be put back as it was made: {saved.as_posix()} changed in {repo} after the copy"
        " was made",
    ]


def test_a_broken_go_mutants_leftovers_are_removed_too(monkeypatch, tmp_path, capsys):
    runner = load_runner()
    repo, work = a_small_repo(tmp_path / "repo"), tmp_path / "work"
    (repo / "go" / "main.go").write_text("package main\n")
    monkeypatch.setattr(runner, "MUTANTS", [("a Go line", "go/main.go", "package main", "package mian", False)])

    def make_test_go(copy: Path) -> subprocess.CompletedProcess:
        if "mian" not in (copy / "go" / "main.go").read_text():
            return subprocess.CompletedProcess([], 0, "ok  \tklaxon/receiver\t0.5s\n", "")
        (copy / "go" / "build.log").write_text("")  # a run of a mutant that does not build leaves a file
        return subprocess.CompletedProcess([], 1, "./main.go:1:9: syntax error\n", "")

    monkeypatch.setattr(runner, "run_go_tests", make_test_go)
    monkeypatch.setattr(sys, "argv", ["mutation_check.py", str(repo), str(work)])
    assert runner.main() == 2
    assert capsys.readouterr().out.splitlines() == [
        "baseline passes (go)",
        "BROKEN    a Go line",
        "          removed go/build.log",
        "Go mutants that do not build, or that gofmt or go vet refuses:",
        "  a Go line: ./main.go:1:9: syntax error",
    ]
