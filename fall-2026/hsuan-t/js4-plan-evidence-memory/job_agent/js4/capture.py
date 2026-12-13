# Save list evidence before Compare so checks can independently reopen it.

import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

from ..common import net
from ..common.errors import CountMismatchError, FetchError, MissingInputError, WatchError
from ..common.paths import Paths, stamp
from ..common.policy import Policy, PolicyError
from ..common.posting import Posting
from ..loop import codes
from ..loop.budget import Budget
from ..loop.results import BoardResult, FAILED, OK, SKIPPED
from ..loop.trace import Trace
from ..watch.board_list import Board

Fetcher = Callable[[str], tuple[bytes, str]]


@dataclass
class Capture:
    """Tie the adapter output to the exact saved evidence used by that board."""

    board: Board
    source: dict
    raw_path: Path
    postings: dict[str, Posting]
    source_root: Path

    # Seed pointers remain small, and both modes can be independently recounted.
    def jobs(self, policy: Policy) -> dict:
        saved = policy.check_read(self.raw_path)
        if self.source["mode"] == "SEEDED":
            pointer = json.loads(saved.read_text())
            saved = policy.check_read(self.source_root / pointer["seeded_from"])
        return json.loads(saved.read_bytes())


class Requests:
    """Keep all charged requests on the main thread, including injected ones."""

    # The same boundary covers both list and optional detail requests.
    def __init__(self, policy: Policy, budget: Budget, trace: Trace, fetcher: Fetcher | None):
        self.policy, self.budget, self.trace, self.fetcher = policy, budget, trace, fetcher

    # Keep HTTP error bodies for evidence and apply Policy even when using a fake.
    def get(self, board: str, url: str, attempt: int) -> tuple[bytes, int | None, str | None, str]:
        timeout = self.budget.start_request()
        started = self.budget.clock()
        code, reason = None, ""
        try:
            self.policy.check_url(url)
            body, headers = self.fetcher(url) if self.fetcher else net.http_get(url, self.policy, timeout)
            first = headers.split("\n", 1)[0].split()
            status = int(first[1]) if len(first) >= 2 and first[0] == "HTTP" and first[1].isdigit() else None
            if status is not None and status >= 400:
                raise FetchError(f"HTTP {status}: {url}", "http", status, body)
        except (FetchError, PolicyError) as exc:
            body, status = getattr(exc, "body", b""), getattr(exc, "status", None)
            code, reason = codes.for_fetch(exc), str(exc)
        self.trace.request(board, url, attempt, status, code, self.budget.clock() - started,
                           len(body), self.budget.snapshot())
        return body, status, code, reason


# JS2 retries a temporary code once, and a different temporary code allows one final try.
def fetch_list(board: Board, url: str, requests: Requests) -> bytes | BoardResult:
    last = None
    for attempt in range(1, 4):
        stop = requests.budget.stops_request()
        if stop:
            return BoardResult(board.name, board.ats, FAILED if last else SKIPPED, last,
                               f"request not started: {stop} budget", stop, attempt - 1)
        body, _, code, reason = requests.get(board.name, url, attempt)
        if code is None:
            return body
        if not codes.CODES[code].retryable or code == last or attempt == 3:
            return BoardResult(board.name, board.ats, FAILED, code, reason, attempts=attempt)
        last = code
    raise AssertionError("the third attempt must return")


# A failed or rejected board never turns into an empty successful capture.
def fetch_board(board: Board, folder: Path, seed: Path | None, seed_time: str | None,
                paths: Paths, requests: Requests) -> tuple[BoardResult, Capture | None]:
    policy, trace, budget = requests.policy, requests.trace, requests.budget
    url = board.adapter.board_url(board.slug)
    stop = budget.stops_board() if not seed else ("seconds" if budget.seconds_left() <= 0 else None)
    if stop:
        return BoardResult(board.name, board.ats, SKIPPED, reason=f"{stop} budget", budget=stop), None
    budget.start_board()
    if seed:
        raw_path = policy.check_read(seed / f"{board.name}_content.json")
        if not raw_path.is_file():
            raise MissingInputError(f"seed capture file not found: {paths.show(raw_path)}")
        body = raw_path.read_bytes()
        fetched_at = seed_time
        saved = policy.check_write(folder / "raw" / f"{board.name}.seed.json")
        saved.write_text(json.dumps({"seeded_from": paths.show(raw_path), "captured_at": fetched_at}))
    else:
        outcome = fetch_list(board, url, requests)
        if isinstance(outcome, BoardResult):
            trace._add("fetch", board=board.name, status=outcome.status, code=outcome.code,
                       reason=outcome.reason, url=url)
            return outcome, None
        body = outcome
        fetched_at = stamp(datetime.now(timezone.utc))
        raw_path = policy.check_write(folder / "raw" / f"{board.name}.json")
        raw_path.write_bytes(body)
        saved = raw_path

    # An injected fetcher (tests, the injection demo) returns made-up responses: label them
    # SIMULATED so no remembered fact claims a live capture it never had (grader finding, 12-06).
    mode = "SEEDED" if seed else "SIMULATED" if requests.fetcher else "LIVE"
    source = {"run": folder.name, "mode": mode, "fetched_at": fetched_at,
              "raw_file": paths.show(saved), "url": url}
    try:
        postings = board.adapter.parse(body)
        if any(not isinstance(posting.content, str) for posting in postings):
            raise WatchError("board response has a job with non-text content")
    except (WatchError, UnicodeError, TypeError, AttributeError) as exc:
        code = "203" if isinstance(exc, CountMismatchError) else "202"
        trace._add("fetch", board=board.name, status=FAILED, code=code, **source)
        if code == "203":
            raw = json.loads(body)
            trace._add("check", claim_id=f"{board.name}/meta_total", board=board.name,
                       kind="meta_total", key=None, value=raw["meta"]["total"], status="contradicted",
                       reason="Greenhouse meta.total disagrees with list length",
                       evidence={**source, "observed": len(raw["jobs"])})
        return BoardResult(board.name, board.ats, FAILED, code, str(exc)), None

    trace._add("fetch", board=board.name, status=OK if postings else FAILED,
               fetched=len(postings), **source)
    if not postings:
        return BoardResult(board.name, board.ats, FAILED, "201", "empty job list"), None
    unique = {}
    for posting in postings:
        key = f"{board.ats}:{board.name}:{posting.id}"
        if key in unique:
            trace.repeat(board.name, "posting", key)
        else:
            unique[key] = posting
    return BoardResult(board.name, board.ats, OK), Capture(board, source, saved, unique, paths.repo)
