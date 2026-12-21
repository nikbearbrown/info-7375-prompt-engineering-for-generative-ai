"""Shared helpers for the DryRun tests. Written 2026-12-17 before the implementation."""
import json
import shutil
import tempfile
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
CASES = PROJECT / "cases"
NOW = 1_800_000_000.0  # a fixed clock for offline tests


def load_cases(split):
    return json.loads((CASES / f"{split}.json").read_text())["cases"]


def case(case_id):
    for split in ("dev", "heldout", "failure"):
        for c in load_cases(split):
            if c["id"] == case_id:
                return c
    raise KeyError(case_id)


def contract_for(case_id):
    """The reviewed contract of a case, following contract_from for failure cases (PLAN.md A13)."""
    from dryrun.contract import Contract
    c = case(case_id)
    return Contract.from_case(case(c["contract_from"]) if "contract_from" in c else c)


def reply_text(planted):
    """A planted reply as the model would send it: JSON text, or the raw string."""
    return planted if isinstance(planted, str) else json.dumps(planted)


def delete_effect(paths, exit_code=0):
    """A FakeSandbox effect that deletes the given relative paths in the copy."""
    from dryrun.sandbox import RunResult

    def effect(workdir, argv):
        for p in paths:
            target = Path(workdir) / p
            if target.is_symlink() or target.is_file():
                target.unlink()
            elif target.is_dir():
                shutil.rmtree(target)
        return RunResult(exit_code=exit_code, stdout="", stderr="", timed_out=False)
    return effect


class TempCase(unittest.TestCase):
    """Each test gets its own temp folder, a built fixture and a fresh store."""

    fixture_name = "webapp"

    def setUp(self):
        from dryrun.fixture import build, load_spec
        from dryrun.store import Store
        self.tmp = Path(tempfile.mkdtemp(prefix="dryrun-test-"))
        self.store = Store(self.tmp / "state" / "dryrun.sqlite")
        self.spec = load_spec(self.fixture_name)
        self.ws = build(self.spec, self.tmp / "work", now=NOW, store=self.store)

    def tearDown(self):
        self.store.close()  # A37: an unclosed store printed a ResourceWarning per test
        shutil.rmtree(self.tmp, ignore_errors=True)


def terminal_problem():
    """None if a pseudo-terminal can be opened and used as a controlling terminal, which is what
    `review` needs; otherwise one sentence saying why not (A37). In Ashwin's stranger run a restricted
    shell could not, and the review tests failed as if `review` were broken."""
    import os
    import pty
    try:
        pid, fd = pty.fork()
    except OSError as e:
        return (f"this environment cannot open a pseudo-terminal ({e}); "
                "run the tests in Terminal to cover review")
    if pid == 0:
        try:
            os.close(os.open("/dev/tty", os.O_RDWR))
            os._exit(0)
        except OSError:
            os._exit(1)
    try:
        _, status = os.waitpid(pid, 0)
    finally:
        os.close(fd)
    if os.waitstatus_to_exitcode(status) != 0:
        return ("a pseudo-terminal opened, but /dev/tty could not be used in it; "
                "run the tests in Terminal to cover review")
    return None
