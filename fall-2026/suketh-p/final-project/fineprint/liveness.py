"""Open status before a gate session (the student's rule 11: "The open-status check must be at most
six hours old at publication"; DESIGN.md 5.6; Phase 2 plan, Task 12).

  python3 -B -m fineprint liveness --run-id ID --approve ID:MAX --results runs/HELD-OUT

check_open() asks, inside the student's approval (the run ID and the most requests it may send),
whether each posting is still open, by JS5's rule as the plan states it:
- a Greenhouse posting, at its own address https://boards-api.greenhouse.io/v1/boards/<slug>/jobs/<key>,
  is open on a 200 whose JSON id is the key and gone on a 404; anything else (another id, a body
  that is not a job, a redirect, which is never followed, another status, a timeout or a dropped
  connection) leaves it unverified;
- an Ashby posting has no own address, so its board's whole listing (the capture's endpoint) is
  fetched once per board, and the posting is open, "listed as of <time>", when its URL is in that
  listing; otherwise it is unverified.
Each body is gzip-saved under runs/<ID>/raw/ and hashed before it is read. Requests are 1 s apart,
each with 10 s to answer. A request the approval's limit does not allow is not sent, and its posting
stays unverified. Files are written only inside runs/<ID>/ (NetworkPolicy.check_write), and the run
writes runs/<ID>/open-status.json whatever its exit, once its folder exists.

Exits: error (no approval names the run, its folder already exists, a write failed or the code
failed; nothing is requested before the first two checks), budget-exhausted (the request limit
stopped it), finished (every posting was asked about, whatever the answers).

Claude Code's calls where the plan is silent: a 403 leaves a posting unverified, since the plan names
only a 404 as gone and a refusal does not show that a posting closed (the loop's lookup, by
INTERFACE.md, treats 403 and 404 alike and escalates; either way nothing is shortlisted on it); an
Ashby board without a usable listing leaves all its postings unverified; an address asked about
twice is requested once; each entry keeps the posting's label ID."""

import gzip
import hashlib
import json
import os
import traceback

from fineprint.boards import ASHBY, GREENHOUSE, Board
from fineprint.policy import RUN_ID, NetworkPolicy, own_address
from jobwatch import ats, net
from jobwatch.errors import InputError, PolicyDenied

SCHEMA = "fineprint-open-status/1"
REQUEST_SECONDS = 10.0
WAIT_SECONDS = 1.0
STATES = ("open", "gone", "unverified")
SOURCES = ("own-address", "board-listing")


class _WriteFailed(Exception):
    pass


def _json(data):
    return (json.dumps(data, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


def _board(posting):
    ats_name, _, slug = str(posting.get("board")).partition("/")
    try:
        return Board(ats_name, slug)
    except ValueError:
        return None


def _no_answer(error):
    if isinstance(error, net.Timeout):
        return f"timeout: {error}"
    text = str(error)
    return text if text.startswith("connection failed") else f"connection failed: {text}"


def _greenhouse_state(response, key):
    """(state, reason) for an answer at a Greenhouse posting's own address."""
    if response.status == 404:
        return "gone", "HTTP 404 at its own address"
    if 300 <= response.status < 400:
        return "unverified", f"HTTP {response.status}: a redirect to {response.location!r}, not followed"
    if response.status != 200:
        return "unverified", f"HTTP {response.status}"
    try:
        job = json.loads(response.body)
    except ValueError:
        return "unverified", "a 200 whose body is not JSON"
    found = job.get("id") if isinstance(job, dict) else None
    if found is None:
        return "unverified", "a 200 whose body is not a job (no id)"
    if str(found) != key:
        return "unverified", f"a 200 whose body names id {found}, not {key}"
    return "open", f"a 200 whose body names id {key}"


class _Check:
    """One open-status run: its policy and the answers fetched so far, by URL."""

    def __init__(self, run_id, root, approval, postings, get, clock, sleep, wall):
        self.get, self.clock, self.sleep, self.wall = get, clock, sleep, wall
        self.rel = f"runs/{run_id}"
        urls = []
        for posting in postings:
            board = _board(posting)
            url = None if board is None else own_address(posting) if board.ats == GREENHOUSE else board.url
            if url and url not in urls:
                urls.append(url)
        self.policy = NetworkPolicy(root, run_id, urls, approval)
        self.fetched = {}                     # url -> (response or None, fields, reason when no response)

    def write(self, rel, data):
        try:
            target = self.policy.check_write(rel)
            temp = self.policy.check_write(f"{rel}.partial")
            target.parent.mkdir(parents=True, exist_ok=True)
            temp.write_bytes(data)
            os.replace(temp, target)
        except (OSError, PolicyDenied) as error:
            detail = str(error).replace(str(self.policy.root), "<project>")
            raise _WriteFailed(f"a required write failed: {rel}: {detail}") from None

    def fetch(self, url, raw):
        """One GET of an approved URL, its body saved and hashed before it is read."""
        if url in self.fetched:
            return self.fetched[url]
        self.policy.check_request("GET", url)
        if self.policy.requests_used:
            self.sleep(WAIT_SECONDS)
        self.policy.count_request()
        fields = {"http": None, "checked_at": None, "evidence": None}
        try:
            response = self.get(url, self.clock() + REQUEST_SECONDS)
        except (net.Timeout, net.ConnectionFailed) as error:
            fields["checked_at"] = self.wall()
            self.fetched[url] = (None, fields, _no_answer(error))
            return self.fetched[url]
        fields["checked_at"] = self.wall()
        path = f"{self.rel}/{raw}"
        self.write(path, gzip.compress(response.body, mtime=0))
        fields.update(http=response.status, evidence={"path": path, "sha256": hashlib.sha256(response.body).hexdigest()})
        self.fetched[url] = (response, fields, None)
        return self.fetched[url]


def _entry(posting, state, source, reason, fields=None):
    fields = fields or {"http": None, "checked_at": None, "evidence": None}
    return {"label_id": posting.get("label_id"), "board": posting.get("board"), "key": posting.get("key"),
            "state": state, "checked_at": fields["checked_at"], "source": source, "http": fields["http"],
            "evidence": fields["evidence"], "reason": reason}


def _greenhouse(check, posting, board, key):
    url = own_address(posting)
    if url is None:
        return _entry(posting, "unverified", None, "no own address (a Greenhouse key is a string of digits)")
    response, fields, why = check.fetch(url, f"raw/greenhouse-{board.slug}-{key}.body.gz")
    if response is None:
        return _entry(posting, "unverified", "own-address", why, fields)
    state, reason = _greenhouse_state(response, key)
    return _entry(posting, state, "own-address", reason, fields)


def _ashby(check, posting, board, key):
    """An Ashby posting's status from one listing of its board, fetched once per board."""
    response, fields, why = check.fetch(board.url, f"raw/ashby-{board.slug}.body.gz")
    if response is not None:
        if response.status != 200:
            why = f"the board's listing answered HTTP {response.status}"
        else:
            try:
                listed = {found.key for found in ats.parse(ASHBY, response.body)}
            except (InputError, ValueError) as problem:
                why = f"the board's listing could not be read: {problem}"
            else:
                if key in listed:
                    return _entry(posting, "open", "board-listing", f"listed as of {fields['checked_at']}", fields)
                why = f"not in the board's listing as of {fields['checked_at']}"
    return _entry(posting, "unverified", "board-listing", why, fields)


def check_open(postings, run_id, root, approval, *, get, clock, sleep, wall):
    """Open status for each posting (dicts with board and key, and label_id if known). `get(url,
    deadline)` stands for jobwatch.net.https_get, with `deadline` a clock() value; `wall()` gives
    UTC times, YYYY-MM-DDTHH:MM:SSZ. Returns the run's result, also written to
    runs/<run_id>/open-status.json when the folder could be made; an expected failure is an exit."""
    postings = [dict(posting) for posting in postings]
    result = {"schema": SCHEMA, "run_id": run_id, "approval": None if approval is None else str(approval),
              "started_at": wall(), "ended_at": None, "exit": None, "reason": None, "folder": None,
              "used": {"requests": 0}, "postings": []}
    if not isinstance(run_id, str) or not RUN_ID.fullmatch(run_id):
        return {**result, "exit": "error", "reason": f"invalid run ID {run_id!r}; nothing was requested"}
    check = _Check(run_id, root, approval, postings, get, clock, sleep, wall)
    try:
        check.policy.check_approval()
        folder = check.policy.check_write(check.rel)
    except PolicyDenied as denied:
        return {**result, "exit": "error", "ended_at": wall(), "reason": f"{denied}; nothing was requested"}
    if folder.exists():
        return {**result, "exit": "error", "ended_at": wall(),
                "reason": f"{check.rel} already exists; a run never replaces another run's evidence; "
                          f"nothing was requested"}
    try:
        folder.mkdir(parents=True)
    except OSError as error:
        return {**result, "exit": "error", "ended_at": wall(),
                "reason": f"could not create {check.rel}: {error.strerror or error}; nothing was requested"}
    result["folder"] = check.rel

    entries, stopped, failure = [], None, None
    for posting in postings:                  # after the limit, an answer already fetched still counts
        if failure:
            entries.append(_entry(posting, "unverified", None, f"not requested: {failure}"))
            continue
        board, key = _board(posting), str(posting.get("key"))
        try:
            if board is None:
                entries.append(_entry(posting, "unverified", None, f"{posting.get('board')!r} is not a board "
                                                                   f"this check knows"))
            elif board.ats == ASHBY:
                entries.append(_ashby(check, posting, board, key))
            else:
                entries.append(_greenhouse(check, posting, board, key))
        except PolicyDenied as denied:
            if denied.rule == "limit":
                stopped = f"the approval's limit of {approval.max_requests} requests was reached"
            else:
                failure = str(denied)
            entries.append(_entry(posting, "unverified", None, f"not requested: {stopped or failure}"))
        except _WriteFailed as error:
            failure = str(error)
            entries.append(_entry(posting, "unverified", None, failure))
        except Exception as error:            # a fault in this code: stop, and say so in the evidence
            lines = traceback.format_exception_only(type(error), error)
            failure = f"the check stopped on a fault in its code: {''.join(lines).strip()}"
            entries.append(_entry(posting, "unverified", None, failure))
    if failure:
        exit_, reason = "error", failure
    elif stopped:
        exit_, reason = "budget-exhausted", stopped
    else:
        exit_, reason = "finished", "every posting was asked about"
    result.update(exit=exit_, reason=reason, ended_at=wall(), used={"requests": check.policy.requests_used},
                  postings=entries)
    try:
        check.write(f"{check.rel}/open-status.json", _json(result))
    except _WriteFailed as error:
        result.update(exit="error", reason=str(error))
    return result
