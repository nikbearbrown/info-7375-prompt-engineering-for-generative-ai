"""Shared helpers for the JS4 tests (SEEDED, offline). Written by Claude Code (claude-opus-5-5),
2026-12-06. Reuses the JS2 test kit (SeededTransport, setup_workdir) without changing it.

`two_day(path)` builds a SEEDED two-day run in `path` through the real entry point cli.main:
day 1 = a JS2-mode loop + dataset (like the imported day-1 run, which predates JS4 memory), then
memory init (version 1) and notes init; day 2 = the JS4 run S1-S10 with SEEDED per-posting 404s.
"""
import json
import os
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
_JS2 = str(ROOT / "tests" / "js2")
if _JS2 not in sys.path:
    sys.path.insert(0, _JS2)

from js2kit import ASHBY, GH, LEVER_EU, JSON, FakeClock, SeededTransport, board, seeded, setup_workdir  # noqa: E402

DAY1 = datetime(2026, 12, 1, 15, 0, 0, tzinfo=timezone.utc)
DAY2 = datetime(2026, 12, 2, 15, 0, 0, tzinfo=timezone.utc)
R1, R2 = "20261201T150000Z", "20261202T150000Z"
BOARDS = [board("greenhouse", "seeded-gh", "boards-api.greenhouse.io"),
          board("lever", "seeded-lv", "api.eu.lever.co"),
          board("ashby", "seeded-ab", "api.ashbyhq.com")]
GH_GONE = "9100003"
LV_GONE = "bbbb2222-0000-4000-8000-000000000002"
AB_GONE = "ab000002-0000-4000-8000-000000000002"
GH_JOB = "https://boards-api.greenhouse.io/v1/boards/seeded-gh/jobs/{}"
LV_POST = "https://api.eu.lever.co/v0/postings/seeded-lv/{}"


def ok(body):
    return (200, body, JSON)


def day_routes(day):
    return {GH.format("seeded-gh"): ok(seeded(f"SEEDED_js4_gh_day{day}.json")),
            LEVER_EU.format("seeded-lv"): ok(seeded(f"SEEDED_js4_lever_day{day}.json")),
            ASHBY.format("seeded-ab"): ok(seeded(f"SEEDED_js4_ashby_day{day}.json"))}


def lookup_routes():
    return {GH_JOB.format(GH_GONE): (404, seeded("SEEDED_js4_gh_job_404.json"), JSON),
            LV_POST.format(LV_GONE): (404, seeded("SEEDED_js4_lever_posting_404.json"), JSON)}


def cli(argv, opener=None, now=None):
    from jobwatch import cli as c

    clock = FakeClock()
    return c.main(argv, opener=opener, now=now, clock=clock.now, sleep=clock.sleep)


def setup(path):
    setup_workdir(path, BOARDS)
    return path


def add_js4_marker(path):
    shutil.copy(ROOT / "config" / "js4_budgets.json", path / "config" / "js4_budgets.json")


def day1(path):
    """A JS2-mode day-1 run + dataset, then memory init v1 and notes init."""
    assert cli(["loop", "--config", "config/boards.json"], opener=SeededTransport(day_routes(1)), now=DAY1) == 0
    assert cli(["dataset", "--run", f"runs/{R1}"]) == 0
    (path / "state" / "seen.json").unlink()  # the JS2-mode loop wrote legacy state; JS4 starts from init
    add_js4_marker(path)
    assert cli(["memory", "init", "--run", f"runs/{R1}"]) == 0
    assert cli(["notes", "init"]) == 0


def day2_fetch(path):
    """S1-S3 of day 2. Returns the loop exit code."""
    code = cli(["loop", "--config", "config/boards.json"], opener=SeededTransport(day_routes(2)), now=DAY2)
    assert cli(["dataset", "--run", f"runs/{R2}"]) == 0
    return code


def day2_rest(path, *, race=True):
    """S4-S10 of day 2. Returns {step: exit code}."""
    run = f"runs/{R2}"
    codes = {"S4": cli(["diff", "--run", run])}
    from jobwatch import js4steps

    codes["S5"] = js4steps.liveness(run, transport=SeededTransport(lookup_routes()), sleep=lambda s: None)
    codes["S6"] = cli(["claims", "--run", run])
    codes["S7"] = cli(["check", "--run", run])
    codes["S8"] = cli(["memory", "commit", "--run", run, "--expect-version", "1"])
    codes["S9"] = cli(["workers", "--run", run] + (["--race"] if race else []))
    codes["S10"] = cli(["report", "--run", run])
    return codes


def two_day(path):
    cwd = os.getcwd()
    os.chdir(path)
    try:
        setup(path)
        day1(path)
        loop_code = day2_fetch(path)
        codes = day2_rest(path)
        return loop_code, codes
    finally:
        os.chdir(cwd)


def load(path, rel):
    return json.loads((path / rel).read_text(encoding="utf-8"))


def load_jsonl(path, rel):
    return [json.loads(x) for x in (path / rel).read_text(encoding="utf-8").splitlines() if x.strip()]
