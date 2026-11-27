"""S5's liveness lookup (CONTRACT.md v0.13 items 1-3; GATE.md v0.4 §2, §3, §5; PLAN.md v2.1 §4).

One GET per posting at the Greenhouse single-posting URL, through the tool layer, so the
policy check, the honest User-Agent, the 10-second timeout and the refusal to follow a
redirect are the tool layer's own. A lookup is never retried. Lookups count against their
own budget of 12 (GATE.md v0.4 §2), never the request budget, and the two controls count too.

Each answer is exactly one of v0.13 item 1's three:
- found: a 200 whose body's id equals the id looked up;
- not found: a 404;
- no answer: anything else (another status, a timeout, a connection error, a 200 with a
  different id or a body that is not a job, a redirect). The claim stays unchecked.

A liveness claim gets one label (EVIDENCE_MATRIX.md §3; PLAN.md v2.1 §4):
- supported: the list and the lookup agree;
- disputed: they disagree, and neither side is picked; both results are kept;
- unchecked: no answer, the lookup could not start (the lookup budget was spent, or fewer than
  10 of the run's 60 seconds remain), or the policy refused the lookup;
- list-only: the posting's ATS has no lookup (Ashby, v0.13 item 3), or a control failed,
  so no lookup is trusted for the rest of the run (v0.13 item 2).

Nothing here reads, prints or looks up a sealed id: a claim about one is refused.
"""

import hashlib
import json
import time
from dataclasses import dataclass, field

from .errors import Refusal
from .fetch import SIDECAR_SUFFIX, utc_stamp
from .policy import PolicyRefusal
from .tool_layer import FetchError

MAX_LOOKUPS = 12  # GATE.md v0.4 §2. Budgets live there and here; never in the config (§5).
RUN_SECONDS = 60  # GATE.md §2: the seconds budget is per run, so it covers lookups too (Prasad, 2026-11-27)
LOOKUP_MIN_REMAINING = 10  # a lookup starts only with this much of the run left: one timeout, so none can carry the run past 60
FAKE_ID = "999999999"  # v0.13 item 2: the fake-id control
LOOKUP_URL = "https://boards-api.greenhouse.io/v1/boards/{token}/jobs/{posting_id}"

FOUND, NOT_FOUND, NO_ANSWER = "found", "not found", "no answer"
SUPPORTED, DISPUTED, UNCHECKED, LIST_ONLY = "supported", "disputed", "unchecked", "list-only"
LIVE, GONE = "live", "gone"  # what the board's list says about a posting
CONTROL_FAILED = "lookup control failed"


def lookup_url(token, posting_id):
    return LOOKUP_URL.format(token=token, posting_id=posting_id)


def parse_sealed(raw):
    """vault/final_heldout_ids.tsv's (board_key, id) pairs. The file's header is
    board_key, id, group, rank (tools/seal_draw.py). Never printed: the caller keeps the set."""
    text = raw.decode("utf-8") if isinstance(raw, bytes) else raw
    lines = [line for line in text.splitlines() if line.strip()]
    if not lines:
        return frozenset()
    header = lines[0].split("\t")
    if header[:2] != ["board_key", "id"]:
        raise ValueError("sealed list: the header does not start with board_key, id")
    pairs = set()
    for number, line in enumerate(lines[1:], start=2):
        cells = line.split("\t")
        if len(cells) < 2 or not cells[0] or not cells[1]:
            raise ValueError(f"sealed list: line {number} has no board_key and id")  # no cell is quoted
        pairs.add((cells[0], cells[1]))
    return frozenset(pairs)


def classify_lookup(posting_id, result=None, error=None):
    """v0.13 item 1 for one lookup: (answer, detail)."""
    if error is not None:
        return NO_ANSWER, f"{getattr(error, 'kind', 'error')}: no status came back"
    if result.status == 404:
        return NOT_FOUND, "404"
    if result.status != 200:
        if 300 <= result.status < 400:
            return NO_ANSWER, f"redirect {result.status} not followed"
        return NO_ANSWER, f"HTTP {result.status}"
    try:
        body = json.loads(result.body)
    except (ValueError, UnicodeDecodeError):
        return NO_ANSWER, "200, but the body is not JSON"
    body_id = body.get("id") if isinstance(body, dict) else None
    if isinstance(body_id, bool) or not isinstance(body_id, (int, str)):
        return NO_ANSWER, "200, but the body has no id"
    if str(body_id) != posting_id:
        return NO_ANSWER, "200, but the body's id is a different id"  # the other id is in the saved body
    return FOUND, "200 with the same id"


@dataclass
class Lookup:
    """One lookup's answer and where its evidence is."""

    board: str
    posting_id: str
    url: str
    answer: str
    detail: str
    sidecar: str
    file: str = None
    repeat: bool = False


@dataclass
class Controls:
    """The two controls of v0.13 item 2, run first. passed is False when either failed or could
    not run. stopped names the budget ("lookups" or "seconds") when a control could not start:
    that is not a failed control, and the claims are then unchecked, not list-only."""

    passed: bool
    board: str = None
    fake: Lookup = None
    known_live: Lookup = None
    reason: str = ""
    stopped: str = None


@dataclass
class LivenessResult:
    board: str
    posting_id: str
    list_says: str
    label: str
    lookup: str = None  # the lookup's answer, when one ran
    detail: str = ""
    evidence: list = field(default_factory=list)  # [list source, lookup sidecar], as given


class Lookups:
    """One run's lookups: the budget, the repeat ledger (GATE.md §3) and the evidence files."""

    def __init__(self, tools, evidence_dir, sealed, now, budget=MAX_LOOKUPS, clock=time.monotonic, started=None):
        """started is the run's start on clock (the loop's own), so the seconds budget is the run's."""
        self.tools = tools
        self.evidence_dir = evidence_dir
        self.sealed = frozenset(sealed)
        self.now = now
        self.budget = budget
        self.clock = clock
        self.started = clock() if started is None else started
        self.used = 0
        self.stopped = None  # "lookups" or "seconds": why the last lookup could not start
        self.ledger = {}  # url -> Lookup, so the same lookup asked twice is not re-run (§3)
        self.trace = []

    def remaining(self):
        return self.budget - self.used

    def budget_stop(self):
        """The budget that stops the next lookup, or None (GATE.md v0.4 §2)."""
        if self.used >= self.budget:
            return "lookups"
        if RUN_SECONDS - (self.clock() - self.started) < LOOKUP_MIN_REMAINING:
            return "seconds"
        return None

    def lookup(self, board, posting_id):
        """One lookup, never retried. None when a budget stops it (self.stopped says which).
        Raises PolicyRefusal before anything is sent."""
        if board.ats != "greenhouse":
            raise Refusal(f"{board.key}: no lookup on {board.ats} (CONTRACT v0.13 item 3)")
        if (board.key, posting_id) in self.sealed:
            raise Refusal(f"{board.key}: a sealed id is never looked up (PLAN.md v2.1 §0)")
        url = lookup_url(board.name, posting_id)
        if url in self.ledger:
            recorded = self.ledger[url]
            self.trace.append({"board": board.key, "url": url, "note": "repeat — not re-run"})
            return Lookup(**{**recorded.__dict__, "repeat": True})
        self.tools.policy.check("fetch", url)  # a refused URL spends no budget and sends nothing
        self.stopped = self.budget_stop()
        if self.stopped:
            return None
        self.used += 1
        fetched_at = self.now()
        result = error = None
        try:
            result = self.tools.fetch(url)
        except FetchError as exc:
            error = exc
        answer, detail = classify_lookup(posting_id, result, error)
        names = self._save(board, posting_id, url, fetched_at, answer, detail, result, error)
        found = Lookup(board.key, posting_id, url, answer, detail, sidecar=names[1], file=names[0])
        self.ledger[url] = found
        self.trace.append({"board": board.key, "url": url, "answer": answer, "detail": detail,
                           "sidecar": names[1], "lookups_used": self.used})
        return found

    def _save(self, board, posting_id, url, fetched_at, answer, detail, result, error):
        """Every lookup response under evidence/ with a sidecar, as fetches are (v0.7 item 1).

        Named <ats>_<board>_lookup_<id>_<UTC>.json, so a lookup never collides with a board
        fetch's file or with another lookup in the same second. A timeout or connection error
        has no body, so it gets the sidecar only.
        """
        name = f"{board.ats}_{board.name}_lookup_{posting_id}_{utc_stamp(fetched_at)}.json"
        note = {"board": board.key, "lookup": True, "posting_id": posting_id, "url": url,
                "fetched_at": fetched_at.isoformat(timespec="seconds"), "answer": answer, "detail": detail}
        body_file = None
        if result is not None:
            self.tools.write(f"{self.evidence_dir}/{name}", result.body)
            body_file = name
            note.update({"status": result.status, "content_type": result.content_type, "file": name,
                         "bytes": len(result.body), "sha256": hashlib.sha256(result.body).hexdigest()})
            if result.location:
                note["location"] = result.location
        else:
            note.update({"status": None, "error": str(error), "error_kind": getattr(error, "kind", None), "file": None})
        self.tools.write(f"{self.evidence_dir}/{name}{SIDECAR_SUFFIX}", json.dumps(note, indent=2) + "\n")
        return body_file, name + SIDECAR_SUFFIX

    def run_controls(self, boards, lists):
        """v0.13 item 2. The control board is the first Greenhouse board in config order with a
        list this run; the known-live id is the first id in its list that is not sealed; the
        fake id must be absent from that list before it is looked up. A control that cannot run,
        or that runs out of budget, is a failed control."""
        board = next((b for b in boards if b.ats == "greenhouse" and b.key in lists), None)
        if board is None:
            return Controls(False, reason=f"{CONTROL_FAILED}: no Greenhouse board has a list this run")
        ids = [str(i) for i in lists[board.key]]
        if FAKE_ID in ids:
            return Controls(False, board.key, reason=f"{CONTROL_FAILED}: {board.key}: the fake id {FAKE_ID} "
                                                     "is in this run's list, so it cannot be the fake-id control")
        known = next((i for i in ids if (board.key, i) not in self.sealed), None)
        if known is None:
            return Controls(False, board.key, reason=f"{CONTROL_FAILED}: {board.key}: no unsealed id for the known-live control")
        controls = Controls(False, board.key)
        controls.fake = self.lookup(board, FAKE_ID)
        if controls.fake is None:
            controls.stopped, controls.reason = self.stopped, f"the fake-id control could not start: {_stop_text(self)}"
            return controls
        if controls.fake.answer != NOT_FOUND:
            controls.reason = (f"{CONTROL_FAILED}: greenhouse, fake id {FAKE_ID} on {board.key}: expected not found, "
                               f"got {controls.fake.answer} ({controls.fake.detail})")
            return controls
        controls.known_live = self.lookup(board, known)
        if controls.known_live is None:
            controls.stopped, controls.reason = self.stopped, f"the known-live control could not start: {_stop_text(self)}"
            return controls
        if controls.known_live.answer != FOUND:
            controls.reason = (f"{CONTROL_FAILED}: greenhouse, known-live id on {board.key}: expected found, "
                               f"got {controls.known_live.answer} ({controls.known_live.detail})")
            return controls
        controls.passed = True
        return controls


def _stop_text(lookups):
    if lookups.stopped == "seconds":
        return (f"fewer than {LOOKUP_MIN_REMAINING} of the run's {RUN_SECONDS} seconds remain (GATE.md §2); "
                "the run's exit does not change")
    return f"lookup budget spent ({lookups.budget} per run, GATE.md v0.4 §2); the run's exit does not change"


def _label(list_says, answer):
    if answer == NO_ANSWER:
        return UNCHECKED
    agrees = (list_says == LIVE and answer == FOUND) or (list_says == GONE and answer == NOT_FOUND)
    return SUPPORTED if agrees else DISPUTED


def check_liveness(lookups, boards, lists, claims):
    """S5's liveness check over one run's claims. Returns (Controls or None, [LivenessResult]).

    boards: the config's Board objects, in config order. lists: board key -> that run's list of
    ids, for boards with a valid response. claims: dicts with board, id, list_says ("live" or
    "gone") and optionally source (the response file the list came from).
    Controls run first, and only when some claim is on Greenhouse: with no Greenhouse claim
    there is no lookup to start.
    """
    by_key = {board.key: board for board in boards}
    for claim in claims:
        if claim["list_says"] not in (LIVE, GONE):
            raise ValueError(f"list_says must be {LIVE!r} or {GONE!r}, not {claim['list_says']!r}")
        if claim["board"] not in by_key:
            raise ValueError(f"{claim['board']} is not a configured board")
        if (claim["board"], str(claim["id"])) in lookups.sealed:
            raise Refusal(f"{claim['board']}: a claim about a sealed id reached S5 (PLAN.md v2.1 §0)")
    greenhouse = [c for c in claims if by_key[c["board"]].ats == "greenhouse"]
    controls = lookups.run_controls(boards, lists) if greenhouse else None
    results = []
    for claim in claims:
        board, posting_id = by_key[claim["board"]], str(claim["id"])
        result = LivenessResult(board.key, posting_id, claim["list_says"], UNCHECKED)
        if claim.get("source"):
            result.evidence.append({"list": claim["source"]})
        if board.ats != "greenhouse":
            result.label, result.detail = LIST_ONLY, f"no lookup on {board.ats} (CONTRACT v0.13 item 3)"
        elif controls.stopped:
            result.detail = controls.reason  # unchecked: no lookup could start, so no control failed
        elif not controls.passed:
            result.label, result.detail = LIST_ONLY, controls.reason
        else:
            try:
                found = lookups.lookup(board, posting_id)
            except PolicyRefusal as exc:
                result.detail = f"lookup refused: {exc}"
            else:
                if found is None:
                    result.detail = _stop_text(lookups)
                else:
                    result.lookup, result.label = found.answer, _label(claim["list_says"], found.answer)
                    result.evidence.append({"lookup": found.sidecar})
                    if result.label == DISPUTED:
                        result.detail = (f"cannot tell: the list says {claim['list_says']}, "
                                         f"the lookup says {found.answer} ({found.detail})")
                    else:
                        result.detail = found.detail
        results.append(result)
    return controls, results
