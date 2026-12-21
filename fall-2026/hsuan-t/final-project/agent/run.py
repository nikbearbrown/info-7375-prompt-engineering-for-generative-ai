"""The loop (GATE §1, §3): observe -> decide -> act -> record -> stop, once per run.

Why one function with injected fetch / ask / now: the same code path runs live, on saved SEEDED
boards, and in the tests (fake board, fake Claude, fixed clock), so the tests check the loop that
actually runs, not a copy of it.

The stop is decided here, by code: the run ends when the candidate list is used up, a budget runs
out, or an error stops it. A model answer never ends the run; "the model said done" is not an
exit (GATE §3). The run never approves its own list: it writes the cards and the pending
fingerprint, and only `python -m agent gate` (a person) clears them.
"""

import hashlib
import json
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

from .boards import ADAPTERS
from .budget import LIMITS, Budget, Limits
from .common.errors import AgentError, ClaudeCallError, FetchError, InputError, WatchError
from .common.net import http_get
from .common.paths import Paths, stamp
from .common.policy import PACKAGE, Policy
from .decide import Verdict, decide, prefilter
from .extract import extract
from .extraction import ExtractionError
from .gate import fingerprint
from .morning_list import make_cards, shown, to_markdown
from .state import State

__all__ = ["LIMITS", "RunResult", "run_once"]


@dataclass
class RunResult:
    exit: str                    # finished | incomplete | budget-exhausted | error | paused
    reason: str
    queued: int = 0              # postings waiting for Claude (state/queue.json)
    run_dir: Path | None = None
    fingerprint: str | None = None
    counts: dict = field(default_factory=dict)


def _load_inputs(paths: Paths, policy: Policy):
    """Boards come from paths.repo (which companies to watch can be pointed elsewhere); the persona
    and the alias list are shipped with the package (policy.PACKAGE)."""
    boards = json.loads(policy.check_read(paths.boards).read_text())["boards"]
    if paths.persona:     # --persona: a real person's files, outside the repo's tracked files
        profile_file, resume_file = paths.persona / "profile.json", paths.persona / "resume.json"
    else:
        profile_file = PACKAGE / "personas" / "aarav-patel.profile.json"
        resume_file = PACKAGE / "personas" / "aarav-patel.resume.json"
    profile = json.loads(policy.check_read(profile_file).read_text())
    resume = json.loads(policy.check_read(resume_file).read_text())
    aliases = json.loads(policy.check_read(PACKAGE / "data" / "skill_aliases.json").read_text())
    skills = [k for s in resume["skills"] for k in s["keywords"]]
    # Each board entry is checked here, before any request (audit F3): a typo such as
    # "ats": "lever" used to crash mid-run with a traceback and no record. Now it is an input
    # error, which the caller turns into exit `error` like any other unreadable input.
    for b in boards:
        if not (isinstance(b, dict) and isinstance(b.get("name"), str) and isinstance(b.get("slug"), str)
                and b.get("ats") in ADAPTERS):
            raise InputError(f"data/boards.json: a board entry needs name, slug and ats in {sorted(ADAPTERS)}: {b!r}")
    return boards, profile, skills, aliases


def _new_run_dir(paths: Paths, now: datetime) -> tuple[str, Path]:
    """runs/<stamp>/, with -2, -3 ... when two runs start in the same second: a run never writes
    into another run's record (GATE §7)."""
    base = stamp(now)
    name, n = base, 1
    while paths.run(name).exists() or paths.raw(name).exists():
        n += 1
        name = f"{base}-{n}"
    return name, paths.run(name)


# Audit F12 (Isaac, 2026-12-20): a board that times out once used to be skipped for the whole day.
# Most such faults pass in seconds (a dropped connection, a 503 while the board deploys), so the
# loop now tries once more. Only once, and only when a request is still in the budget: the 10
# request cap (GATE §3) stays the hard limit, and a board that is really down still ends the run
# `incomplete` / `error` instead of being hammered.
RETRY_WAIT_S = 2.0


def _passing_fault(e: Exception) -> bool:
    """A fault worth one more try. A 404 or other 4xx means the request itself is wrong (bad slug,
    board moved), so asking again would only get the same answer."""
    if not isinstance(e, FetchError):
        return False
    return e.kind in ("timeout", "connection") or (e.status is not None and (e.status == 429 or e.status >= 500))


def _fetch_board(fetch, url, budget, counts_request, board, log):
    """Fetch one board, with at most one retry (audit F12). The live fetch counts its own request
    inside fetch(); an injected fetch (SEEDED / tests) is counted here, so both pay for the retry."""
    for attempt in (1, 2):
        try:
            if counts_request:
                budget.start_request()
            return fetch(url)
        except FetchError as e:
            if attempt == 2 or not _passing_fault(e) or budget.stops_request():
                raise
            log("board", board=board, status="retry", error=str(e))
            time.sleep(RETRY_WAIT_S)


def run_once(paths: Paths, fetch=None, ask=None, limits: Limits = LIMITS, now: datetime | None = None,
             claude_via: str = "cli", policy: Policy | None = None, label: str = "LIVE") -> RunResult:
    now = now or datetime.now(timezone.utc)
    policy = policy or Policy.for_run(paths, claude_via=claude_via)
    # Pause switch (docs/03-action-surface-map.md): Isaac stops every later run, without editing
    # code or killing a process, by creating state/PAUSE. It is checked first, before any file is
    # read, any board is fetched or Claude is called, so a paused agent touches nothing. It has its
    # own exit, `paused` (D29, ISSUES 11.1): a pause is Isaac's choice, not a failure, and sharing
    # `error` would make a real outage and a deliberate stop look the same in the record.
    pause = paths.out / "state" / "PAUSE"
    if pause.exists():
        return RunResult("paused", f"{pause} exists; nothing was read, fetched or sent. Delete it to resume.")
    budget = Budget(limits)
    trace: list[dict] = []

    def log(event: str, **kw):
        trace.append({"event": event, **kw})

    # ---- inputs and memory: a failure here is shared by every board -> exit error ----
    try:
        boards, profile, skills, aliases = _load_inputs(paths, policy)
        state = State(paths.out / "state", policy)
    except (AgentError, OSError, KeyError, json.JSONDecodeError) as e:
        return RunResult("error", f"inputs or state unreadable: {e}")
    name, run_dir = _new_run_dir(paths, now)
    if fetch is None:
        def fetch(url):           # live: the only network door, checked by the policy (GATE §7)
            return http_get(url, policy, timeout=budget.start_request())[0]
        counts_request = False
    else:
        counts_request = True     # injected fetch (SEEDED / tests): still count it against the budget

    fetched: dict[str, dict] = {}          # board -> {"postings": [...], "urls": {...}}
    board_status: dict[str, str] = {}
    stopped_by: str | None = None
    # Every Claude reply is kept whole, with its time, before anything parses it: the honesty rule
    # says any Claude response shown must be one we actually got, and a rejected reply is evidence.
    # A failed call is kept too (audit F4), so an outage leaves a trace of what was tried.
    replies: list[dict] = []
    current: dict = {}
    items, verdict_rows, queue_left = [], [], []
    candidates: list[str] = []
    calls = claude_ok = claude_failed = 0
    claude_down: str | None = None         # set after repeated call failures: stop calling Claude
    failed_in_a_row = 0
    fatal: str | None = None               # a shared failure in the middle of the run (audit F3)
    dropped_queue: list[str] = []
    by_key: dict = {}                      # "board:id" -> (board, posting), from today's boards
    when = now.isoformat()
    try:
        # ---- observe ----
        for b in boards:
            stop = budget.stops_board()
            if stop:
                stopped_by = stopped_by or stop
                board_status[b["name"]] = f"not started: {stop} budget"
                continue
            policy.check_action("fetch_board")
            budget.start_board()
            adapter = ADAPTERS[b["ats"]]
            url = adapter.board_url(b["slug"])
            try:
                body = _fetch_board(fetch, url, budget, counts_request, b["name"], log)
                postings = adapter.parse(body)
                raw = policy.check_write(paths.raw(name) / f"{b['name']}.json")
                raw.parent.mkdir(parents=True, exist_ok=True)
                raw.write_bytes(body)
                fetched[b["name"]] = {"postings": postings, "urls": adapter.job_urls(body)}
                board_status[b["name"]] = "ok"
                log("board", board=b["name"], status="ok", postings=len(postings))
            except (WatchError, OSError, ValueError) as e:
                board_status[b["name"]] = f"failed: {e}"
                log("board", board=b["name"], status="failed", error=str(e))

        # ---- compare: queued first, then new postings, each once ----
        for board, f in fetched.items():
            for p in f["postings"]:
                by_key[State.key(board, p.id)] = (board, p)
        dropped = dropped_queue
        for board, pid in state.queue:
            k = State.key(board, pid)
            if k in by_key:
                candidates.append(k)
            elif board in fetched:
                dropped.append(k)                 # its board answered and it is gone: closed, not decided
            else:
                candidates.append(k)              # its board failed today: keep it queued (handled below)
        for k in sorted(by_key):
            board, p = by_key[k]
            if k not in candidates and state.is_new(board, p.id, _sha(p.content)):
                candidates.append(k)
        if dropped:
            log("queue", dropped_closed=dropped)

        # ---- decide ----
        def recorded_ask(system, user):
            # F5: the call gets only the Claude time that is left (never more than the client's own
            # 300 s cap), so the last call cannot run past the 600 s budget and the report reserve.
            try:
                reply = ask(system, user, timeout_s=current["timeout"])
            except ClaudeCallError as e:
                replies.append({"board": current.get("board"), "posting_id": current.get("id"),
                                "at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                                "error": str(e)})
                raise
            replies.append({"board": current.get("board"), "posting_id": current.get("id"),
                            "at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                            "text": reply.text, "stop_reason": reply.stop_reason, "meta": reply.meta})
            return reply

        for k in candidates:
            if k not in by_key:
                queue_left.append(k.split(":", 1))
                continue
            board, p = by_key[k]
            extraction = None
            v = prefilter(p, profile)
            if v is None:
                stop = budget.stops_claude()
                if stop:
                    stopped_by = stopped_by or stop
                    queue_left.append([board, str(p.id)])
                    continue
                if claude_down:
                    queue_left.append([board, str(p.id)])      # not sent: Claude is not answering today
                    continue
                policy.check_action("call_claude")
                current.update(board=board, id=str(p.id), timeout=budget.start_claude())
                calls += 1
                t0 = time.monotonic()
                try:
                    extraction = extract(p, recorded_ask)
                    v = decide(p, extraction, profile, skills, aliases)
                    claude_ok += 1
                    failed_in_a_row = 0
                except ExtractionError as e:
                    # Claude answered but the answer is unusable: that one posting goes to Isaac; it
                    # never ends the run (GATE §3, §6).
                    v = Verdict("needs_isaac", None, (), f"extraction error: {e}")
                    claude_ok += 1
                    failed_in_a_row = 0
                except ClaudeCallError as e:
                    # Audit F4: the call itself failed (logged out, rate limited, timeout). Nothing was
                    # read, so nothing is decided: the posting goes back to the queue for the next run,
                    # instead of becoming an error card that is marked seen and never retried.
                    claude_failed += 1
                    failed_in_a_row += 1
                    queue_left.append([board, str(p.id)])
                    # Two failures in a row means Claude is down, not one bad posting: stop spending
                    # calls (a logged-out CLI fails in about a second, so all 40 would go in a minute).
                    if failed_in_a_row >= 2:
                        claude_down = f"{failed_in_a_row} Claude calls in a row failed, last: {e}"
                    continue
                finally:
                    budget.end_claude(time.monotonic() - t0)
            state.mark(board, p.id, _sha(p.content), v.label, when)
            items.append((board, p, fetched[board]["urls"].get(str(p.id), ""), v, extraction))
            verdict_rows.append({"board": board, "posting_id": str(p.id), "title": p.title, "label": v.label,
                                 "step": v.step, "missing": list(v.missing), "reason": v.reason,
                                 "extraction": extraction})
        state.queue = queue_left
    except (AgentError, OSError, KeyError, ValueError, TypeError) as e:
        # Audit F3: a shared failure in the middle of the run (a policy refusal, a malformed queue
        # entry, a bug) ends the run `error` with a record, instead of a traceback with none. The
        # Claude replies already received are still written below; state is not saved, so
        # nothing is marked seen on the strength of a run that broke halfway.
        fatal = f"{type(e).__name__}: {e}"

    if fatal:
        # The record of a broken run: what happened, and every Claude reply already paid for. No
        # cards and no state change: the gate has nothing to approve (it escalates on missing
        # cards) and the next run starts from the same memory.
        summary = {"label": label, "run": name, "started_utc": when, "exit": "error",
                   "reason": f"the run stopped halfway: {fatal}", "boards": board_status,
                   "counts": {"claude_calls": calls}, "budget": budget.snapshot()}
        _write(policy, run_dir / "summary.json", json.dumps(summary, indent=1, ensure_ascii=False) + "\n")
        _write(policy, run_dir / "claude_replies.jsonl", "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in replies))
        _write(policy, run_dir / "trace.jsonl", "".join(json.dumps(t, ensure_ascii=False) + "\n" for t in trace))
        return RunResult("error", summary["reason"], 0, run_dir, None, summary["counts"])

    # ---- act: the morning list, at most 20 cards; earlier unanswered cards go first ----
    policy.check_action("write_list")
    new_cards = make_cards(items)
    decided_keys = {(i[0], str(i[1].id)) for i in items}
    # A card waits until a person answers it (audit F2): the cards shown today stay in
    # state/waiting.json with the ones past the attention budget, and only the gate's approve or
    # refuse takes them out. Before, a shown card was dropped from memory at once, so a list
    # nobody opened was lost for good. Old cards are dropped only when they no longer say
    # anything true: the posting was decided again today (its new card replaces it), or its board
    # answered and no longer lists it (closed, audit F6).
    keep, closed = [], []
    for c in state.waiting:
        k = (c["board"], c["posting_id"])
        if k in decided_keys:
            continue
        if c["board"] in fetched and State.key(*k) not in by_key:
            closed.append(State.key(*k))
            continue
        keep.append(c)
    if closed:
        log("waiting", dropped_closed=closed)
    # Old cards first, in the order they waited, then today's (audit F6): shown() keeps this
    # order, so a card that waited is never pushed back by newer ones.
    show, wait = shown(keep + new_cards)
    state.waiting = show + wait
    fp = fingerprint(show)

    # ---- exit (GATE §3, first match wins) ----
    ok = [b for b, s in board_status.items() if s == "ok"]
    if calls and not claude_ok:
        # Audit F4: every Claude call failed. Nothing was screened, so "finished" would be a lie.
        exit_, reason = "error", f"Claude could not be reached ({claude_down or f'{claude_failed} calls failed'}); {len(queue_left)} postings wait in the queue"
    elif stopped_by:
        exit_, reason = "budget-exhausted", f"the {stopped_by} budget stopped scheduled work; {len(queue_left)} postings wait"
    elif not ok:
        exit_, reason = "error", "no board ended ok"
    elif len(ok) < len(board_status):
        exit_, reason = "incomplete", "some boards did not end ok: " + ", ".join(b for b in board_status if b not in ok)
    elif claude_failed:
        exit_, reason = "incomplete", f"{claude_failed} Claude calls failed; those postings wait in the queue"
    else:
        exit_, reason = "finished", "every board ok and every new posting decided"

    # ---- record ----
    counts = {"candidates": len(candidates), "decided": len(items), "claude_calls": calls,
              "claude_calls_failed": claude_failed,
              "apply": sum(1 for i in items if i[3].label == "apply"),
              "skip": sum(1 for i in items if i[3].label == "skip"),
              "needs_isaac": sum(1 for i in items if i[3].label == "needs_isaac"),
              "cards_shown": len(show), "cards_waiting": len(wait), "queued": len(queue_left),
              # Audit F17: postings that left the queue or the waiting list because their board no
              # longer lists them are counted here, not only in the trace.
              "queue_dropped_closed": len(dropped_queue), "waiting_dropped_closed": len(closed)}
    summary = {"label": label, "run": name, "started_utc": when, "exit": exit_, "reason": reason,
               "boards": board_status, "counts": counts, "budget": budget.snapshot(),
               "pending_fingerprint": fp, "approval": "none yet: python -m agent gate " + paths.show(run_dir)}
    _write(policy, run_dir / "summary.json", json.dumps(summary, indent=1, ensure_ascii=False) + "\n")
    _write(policy, run_dir / "cards.json", json.dumps(show, indent=1, ensure_ascii=False) + "\n")
    _write(policy, run_dir / "verdicts.jsonl", "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in verdict_rows))
    _write(policy, run_dir / "claude_replies.jsonl", "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in replies))
    _write(policy, run_dir / "trace.jsonl", "".join(json.dumps(t, ensure_ascii=False) + "\n" for t in trace))
    _write(policy, run_dir / "list.md", to_markdown(show, len(wait), fp, f"{label} run {name}"))
    state.save()
    return RunResult(exit_, reason, len(queue_left), run_dir, fp, counts)


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _write(policy: Policy, path: Path, text: str) -> None:
    real = policy.check_write(path)
    real.parent.mkdir(parents=True, exist_ok=True)
    real.write_text(text)
