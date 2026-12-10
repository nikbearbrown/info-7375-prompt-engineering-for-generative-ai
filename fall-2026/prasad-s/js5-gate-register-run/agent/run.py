"""The loop and its run report (GATE.md v0.8; CONTRACT.md v0.16-v0.26; PLAN.md v2.3; EVIDENCE_MATRIX.md v1.3).

run() reads the config, checks the run's own instructions against §5 before
anything is fetched or written, reads the newest state version (S2's read),
visits each configured board in order and diffs it against the cumulative seen
state (S1, S2), runs the filter on the new postings (S3), writes the draft
summary and checks every claim in it (S5, agent/summary.py), writes the next
state version (S7), creates the run's proposal in proposals/ only if S7 accepted
that write (S9, agent/proposal.py; PLAN.md v2.3 §8 A2), appends the two watchers'
entries to notes.md only if S7 accepted that write (S6, agent/notes.py; PLAN.md
v2.2 §8 A1), and writes the report (S8). Every fetch, read and write goes through
agent/tool_layer.py. The run approves nothing: its report names the proposal and
its SHA-256 and never states an approval (APPROVAL.md §0).
"""

import hashlib
import json
import time
from dataclasses import dataclass, replace
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

from . import CONTRACT_VERSION, DOCUMENTS
from .adapters import ADAPTERS, UnexpectedShape
from .config import parse_config
from .errors import Refusal, RunError
from .fetch import SIDECAR_SUFFIX, load_seed, save_evidence, utc_stamp
from .lookup import parse_sealed
from .memory import State, StaleWrite, diff_board, load_state, next_state, write_state
from .instructions import HEADING as INSTRUCTIONS_HEADING
from .instructions import scan as scan_instructions
from .notes import NO_NOTES_LINE, run_s6
from . import proposal as P
from .summary import (REPORT_LABELS, PlantRefused, checks_data, draft_data, plant, run_s3, run_s5, s7_checks,
                      s8_summary, trace_data)
from .persona import check_persona
from .policy import NOTES_FILE, Policy, PolicyRefusal
from .replies import CLAUDE_LABEL
from .rule import judge
from .tool_layer import FetchError, ToolLayer

GATE_VERSION = "v0.8"
# GATE.md §2. Budgets live there and in agent/limits.py, never in the config (§5).
from .limits import MAX_BOARDS, MAX_LOOKUPS, MAX_REQUESTS, MAX_SECONDS  # noqa: E402
BUDGET_LIMITS = {"boards": MAX_BOARDS, "requests": MAX_REQUESTS, "seconds": MAX_SECONDS}
MAX_ATTEMPTS = 2  # GATE.md §4: one retry, for timeout, 5xx or connection error only

NOT_STATED = "not stated"
# CONTRACT v0.5 item 7: JS1's verdict for a missing reply. The Claude judge is not run.
JUDGE_LINE = "rejected — no saved reply (judge not run in JS2)"
REPEAT_LINE = "repeat — not re-run"  # GATE.md §3
DEFAULT_OUTPUT_DIR = "output"
# PLAN.md v2.1 §0: the final's held-out set is read at runtime, excluded before any list is made,
# and never printed. Not a config key: config.json's six keys are fixed (CONTRACT v0.7 E1).
SEALED_PATH = "vault/final_heldout_ids.tsv"
# CONTRACT v0.13 item 5 and PREMORTEM.md §3: the one test hook. A second state write placed
# immediately before S7, for seeded runs only.
TEST_HOOKS = ("second-write-before-s7",)
# EVIDENCE_MATRIX.md v1.3 §4: seeded run (a)'s planted step, one board's new count in the draft.
PLANT_STEP = "plant-new-count"
# The note S8's report carries about its own record (Prasad, 2026-11-27).
RECORD_NOTE = ("report['boards'] and its JS2 records are the run's record of what S1 and S2 observed, not checked "
               "claims. The agent's statements are in report['summary'], where only what S5 supported is stated "
               "as fact.")
# APPROVAL.md §0 (G1): the run report is written before any approval exists, so it never states one.
NO_APPROVAL_NOTE = ("This report states no approval: a proposal is approved only by tools/approve.py, outside the "
                    "agent, and an approval's status is read from approvals.tsv (APPROVAL.md §0, §3).")
NO_PROPOSAL_LINE = "no proposal written"


def build_record(posting, persona):
    """One §2 record: the rule judge as in JS1, and the Claude line of v0.5 item 7."""
    rule_verdict, rule_justification = judge(posting, persona)
    location = posting.get("location")
    location_name = location.get("name") if isinstance(location, dict) else None
    return {
        "posting_id": posting["posting_id"],
        "title": posting.get("title"),
        "absolute_url": posting.get("absolute_url"),
        "location.name": location_name if isinstance(location_name, str) else NOT_STATED,
        "rule_verdict": rule_verdict,
        "rule_justification": rule_justification,
        "claude_verdict_label": CLAUDE_LABEL,
        "claude_verdict": "rejected",
        "claude_line": JUDGE_LINE,
        "claude_justification": {
            "reply": None,
            "reasons": ["no saved reply (judge not run in JS2)"],
            "note": "no saved reply was read",
        },
    }


def classify(result=None, error=None):
    """GATE.md §4 for one attempt: ("ok" | "retry" | "failed", reason)."""
    if error is not None:
        return "retry", "timeout" if error.kind == "timeout" else "connection error"
    status = result.status
    if status == 200:
        return "ok", "200"
    if status == 404:  # decided on the status; the body is never parsed as jobs
        return "failed", "not found (404)"
    if 300 <= status < 400:
        return "failed", "redirect refused"
    if 500 <= status < 600:
        return "retry", f"HTTP {status}"
    # Prasad, CP5b: every status §4 does not list fails, with no retry.
    return "failed", f"HTTP {status}"


def final_reason(last_reason):
    """§4's wording once the retry is spent, from the last attempt's failure."""
    if last_reason == "timeout":
        return f"timeout after {MAX_ATTEMPTS} attempts"
    return f"5xx / connection error after {MAX_ATTEMPTS} attempts"


@dataclass(frozen=True)
class Outcome:
    """One board's fetch action, after its retries."""

    status: str  # "ok", "failed", "not completed", "not attempted"
    reason: str = ""
    attempts: int = 0
    body: bytes = None
    budget: str = None
    repeat: bool = False
    evidence: dict = None  # {"file", "sha256", "at"}: the saved response an ok outcome came from


class Loop:
    """One run's boards, budgets, trace and repeat ledger."""

    def __init__(self, tools, config, persona, state, seeded, clock, now, started, sealed=frozenset()):
        self.tools = tools
        self.config = config
        self.persona = persona
        self.state = state if state is not None else State(0, None, {})  # S2's read
        self.sealed = frozenset(sealed)
        self.diffs = []  # S2's diff per board accounted for with a 200 of the right shape, for S3 and S7
        self.postings = {}  # board key -> the adapter's postings, for S3 and the draft
        self.sources = {}  # board key -> {"file", "sha256", "at"} of the 200 (or seed) it read, for S9's scope
        self.seeded = seeded  # board key -> (raw, source)
        self.clock = clock
        self.now = now
        self.started = started
        self.requests = 0
        self.boards_started = 0
        self.trace = []
        self.ledger = {}  # GATE.md §3: fetch key -> recorded Outcome
        self.lines = []

    def elapsed(self):
        return self.clock() - self.started

    def budget_stop(self, live=True):
        """The budget that stops the next request (or seeded board), or None. §2: checked between requests."""
        if live and self.requests >= MAX_REQUESTS:
            return "requests"
        if self.elapsed() >= MAX_SECONDS:
            return "seconds"
        return None

    def fetch_board(self, board):
        """One fetch action and its §4 retries. A repeat returns the recorded outcome (§3).

        A retry is not a repeat: it happens inside this call, before any result
        is recorded, and it counts as a request.
        """
        key = ("GET", board.host, urlsplit(board.url).path, board.key)
        if key in self.ledger:
            self.trace.append({"board": board.key, "url": board.url, "note": REPEAT_LINE})
            return replace(self.ledger[key], repeat=True)
        attempt, last_reason = 0, None
        while True:
            stop = self.budget_stop()
            if stop:
                if attempt == 0:
                    return Outcome("not attempted", budget=stop)
                # Prasad, CP5b: the board in progress is not completed, not failed.
                return Outcome("not completed", attempts=attempt, budget=stop,
                               reason=f"{last_reason} on attempt {attempt}; retry not started: {stop} budget exhausted")
            attempt += 1
            self.requests += 1
            fetched_at, began = self.now(), self.clock()
            result = error = None
            try:
                result = self.tools.fetch(board.url)
            except FetchError as exc:
                error = exc
            entry = {"board": board.key, "attempt": attempt, "url": board.url,
                     "elapsed_s": round(self.clock() - began, 3)}
            if result is not None:
                entry["status"] = result.status
                if result.location:
                    entry["location"] = result.location
            else:
                entry["error"] = str(error)
            self.trace.append(entry)
            note = save_evidence(self.tools, self.config.evidence_dir, board, attempt, fetched_at, board.url,
                                 result=result, error=error)
            entry["saved"], entry["sidecar"] = note["file"], note["sidecar"]

            category, last_reason = classify(result, error)
            if category == "retry" and attempt < MAX_ATTEMPTS:
                continue
            if category == "ok":
                outcome = Outcome("ok", attempts=attempt, body=result.body,
                                  evidence={"file": note["file"], "sha256": note["sha256"],
                                            "at": fetched_at.isoformat(timespec="seconds")})
            elif category == "failed":
                outcome = Outcome("failed", reason=last_reason, attempts=attempt)
            else:
                outcome = Outcome("failed", reason=final_reason(last_reason), attempts=attempt)
            self.ledger[key] = outcome
            return outcome

    def visit(self, board):
        """Fetch or seed one board and account for it (§1). Returns its line."""
        line = {"board": board.key, "mode": "seeded" if board.key in self.seeded else "live"}
        if board.key in self.seeded:
            raw, source = self.seeded[board.key]
            line["source"] = source
            outcome = Outcome("ok", attempts=0, body=raw,
                              evidence={"file": source["file"], "sha256": source["sha256"], "at": source["at"]})
        else:
            outcome = self.fetch_board(board)
        if outcome.repeat:
            line["repeat"] = REPEAT_LINE
        line["attempts"] = outcome.attempts

        if outcome.status in ("not completed", "not attempted"):
            line.update(status=outcome.status, reason=outcome.reason, budget=outcome.budget,
                        line=f"{outcome.status} — {outcome.reason}" if outcome.reason else outcome.status)
            return line
        if outcome.status == "failed":
            return self._failed(line, outcome.reason)
        self.sources[board.key] = outcome.evidence
        try:
            postings = ADAPTERS[board.ats](outcome.body)
        except UnexpectedShape as exc:
            line["detail"] = str(exc)
            return self._failed(line, "unexpected shape")
        return self._ok(line, board, postings, outcome.evidence)

    def _failed(self, line, reason):
        """§4: the word failed, the reason and the attempts; never 0 jobs, never an empty list. Ids unchanged."""
        line.update(status="failed", reason=reason, line=f"failed — {reason}; attempts: {line['attempts']}")
        return line

    def _ok(self, line, board, postings, source):
        """S2 for a board with a 200 of the expected shape (agent/memory.py)."""
        section = self.state.section(board.key)
        if not postings and not section:
            # GATE.md v0.3 §4: no saved ids, so zero is a real answer. A board at its baseline
            # saves no section, and an empty section stays as it is.
            line.update(status="ok", jobs_fetched=0, new_ids=[], already_seen=0, baseline=False, gone_ids=[],
                        new_postings=[], line="ok — 0 jobs, 0 new")
            return line
        diff = diff_board(self.state, board.key, postings, self.sealed, source)
        self.diffs.append(diff)
        self.postings[board.key] = postings
        if diff.status == "failed":
            # GATE.md v0.3 §4's empty board (W5 pins this exact line, with no attempts suffix), or
            # PLAN.md v2.1 §4's suspected partial drop: the section is held exactly as it was.
            line.update(status="failed", reason=diff.reason, line=f"failed — {diff.reason}")
            return line
        by_id = {}
        for posting in postings:
            by_id.setdefault(posting["posting_id"], posting)  # JS1 v0.4 decision 11
        line.update(
            status="ok",
            jobs_fetched=diff.fetched,  # distinct unsealed listed ids (CONTRACT v0.14 item 16)
            new_ids=list(diff.new),
            already_seen=len(diff.still_live),
            baseline=diff.baseline,
            gone_ids=list(diff.gone),
            new_postings=[build_record(by_id[posting_id], self.persona) for posting_id in diff.new],
            line=f"ok — {diff.fetched} jobs, {len(diff.new)} new" + (" (baseline)" if diff.baseline else ""),
        )
        return line


def _preflight(tools, config, seeds, started_at):
    """§5 and §1 item 6 before any fetch or write. Raises Refusal or RunError; returns the seeds read."""
    for board in config.boards:
        tools.policy.check("fetch", board.url)
    tools.policy.check("read", config.resume_path)
    for folder in (config.state_dir, config.evidence_dir, config.output_dir):
        tools.policy.check("write", f"{folder}/.preflight")  # a new file there must be writable
    keys = {board.key for board in config.boards}
    seeded = {}
    for key, path in seeds.items():
        if key not in keys:
            raise RunError(f"--seed names board {key}, which is not in the config")
        raw, source = load_seed(tools, path, config.evidence_dir)
        source["at"], source["at_from"] = _seed_time(tools, path, source, started_at)
        seeded[key] = (raw, source)
    return seeded


def _seed_time(tools, seed_path, source, started_at):
    """A seeded body's observation time: its sidecar's fetched_at when a sidecar beside it holds
    the body's own SHA-256, else the run's start, labeled so (decision 2026-11-27)."""
    try:
        note = json.loads(tools.read(f"{seed_path}{SIDECAR_SUFFIX}"))
    except (OSError, ValueError, PolicyRefusal):
        note = None
    if isinstance(note, dict) and note.get("sha256") == source["sha256"] and isinstance(note.get("fetched_at"), str):
        return note["fetched_at"], "sidecar"
    return started_at.isoformat(timespec="seconds"), "run start (the seed has no matching sidecar)"


def _load_sealed(tools):
    """The final's sealed ids, as (board key, id) pairs. Never printed or counted."""
    try:
        return parse_sealed(tools.read(SEALED_PATH))
    except (OSError, ValueError) as exc:
        raise RunError(f"cannot read the sealed list {SEALED_PATH}: {type(exc).__name__}") from exc


def _hook_state(state, written_at):
    """The test hook's write: the state S2 read, unchanged but for its version, base and run name."""
    return {"format": state.meta.get("format", "CONTRACT.md v0.13 item 4"), "version": state.version + 1,
            "built_from": state.version, "run": "test hook: second-write-before-s7 (seeded run)",
            "report_file": None, "written_at": written_at, "boards": state.boards}


def _rejected_lists(diffs, read_version, rejection):
    """PLAN.md v2.1 §4: a stale write's lists are saved as evidence, so the write can be redone."""
    return {"rejected": rejection.line, "read_version": read_version, "file_version": rejection.file_version,
            "boards": {d.board: {"status": d.status, "baseline": d.baseline, "held": d.held, "reason": d.reason,
                                 "fetched": d.fetched, "new": d.new, "still_live": d.still_live, "gone": d.gone,
                                 "listed": d.listed, "source": d.source} for d in diffs}}


def _load_persona(tools, path):
    """The persona, read through the tool layer. Reasons never echo values (§3.2)."""
    try:
        persona = json.loads(tools.read(path))
    except (OSError, ValueError) as exc:
        raise RunError(f"cannot read résumé {Path(path).name}: {type(exc).__name__}") from exc
    check_persona(persona)
    return persona


def _exit(kind, line, **extra):
    return {"kind": kind, "line": line, **extra}


def _exit_record(stopped, exhausted, lines):
    """GATE.md §1's exit from the loop's outcome so far: the report's exit at S8, and S9's exit
    line "as of S7" (CONTRACT.md v0.19 item 1)."""
    by_status = lambda *statuses: [line["board"] for line in lines if line["status"] in statuses]  # noqa: E731
    lists = {
        "completed_boards": by_status("ok", "failed"),
        "failed_boards": by_status("failed"),
        "not_completed_boards": by_status("not completed"),
        "not_attempted_boards": by_status("not attempted"),
    }
    if stopped:
        return _exit(stopped[0], f"{stopped[0]} — {stopped[1]}", **lists)
    if exhausted:
        budget, board = exhausted
        return _exit("budget-exhausted",
                     f"budget-exhausted — {budget} budget ({BUDGET_LIMITS[budget]} per run) ran out on {board.key}",
                     budget=budget, budget_board=board.key, **lists)
    if lists["failed_boards"]:
        return _exit("finished", "finished — with failures: " + ", ".join(lists["failed_boards"]), **lists)
    return _exit("finished", "finished", **lists)


def run(config_path, seeds=None, approvals=(), clock=time.monotonic, now=None, test_hook=None, plant_new_count=None):
    """One run of the loop. Returns the report; writes it to output/ unless the run is refused.

    seeds maps a board key to a saved board response under evidence/. test_hook names the one
    test hook (TEST_HOOKS); it is refused before any fetch or write unless every configured
    board is seeded, so a run that fetches anything can never use it. plant_new_count, (board key,
    whole number), turns on seeded run (a)'s planted step under the same refusal.
    """
    now = now or (lambda: datetime.now(timezone.utc))
    started, started_at = clock(), now()
    stamp = utc_stamp(started_at)
    config_file = Path(config_path).resolve()
    root = config_file.parent
    seeds = dict(seeds or {})
    report = {
        "contract_version": CONTRACT_VERSION,
        "gate_version": GATE_VERSION,
        "documents": dict(DOCUMENTS),
        "run_at": started_at.isoformat(timespec="seconds"),
        "exit": None,
        "boards": [],
        "trace": [],
        "budgets": None,
        "approvals": [],
        "repeats": [],
        "state": {"read": None, "read_version": None, "written": None, "written_version": None, "rejected": None},
        "test_hook": None,
        "planted": None,
        "summary": None,
        "proposal": None,
        "notes": None,
        "instructions_in_postings": {"heading": INSTRUCTIONS_HEADING, "matches": []},
        "record_note": RECORD_NOTE,
        "report_file": None,
    }

    def finish_early(tools, output_dir, kind, message):
        """refused: no write at all (§1). error before the loop: the report only, no state."""
        report["exit"] = _exit(kind, f"{kind} — {message}")
        reason = f"S7 was not attempted: the run ended before it ({kind} — {message})"
        report["proposal"] = _no_proposal("the state write was not accepted", reason)
        report["notes"] = _no_notes(reason)
        report["approvals"] = tools.policy.approval_record()
        if kind == "refused":
            return report
        _write_report(tools, report, f"{output_dir}/run_report_{stamp}.json")
        return report

    bootstrap = ToolLayer(Policy(root, (), approvals=approvals))
    try:
        # GATE.md v0.7 §5 and §1: --approve on approvals.tsv or under proposals/approved/ is the run's
        # own instructions breaking §5, so the run ends refused before anything is read, fetched or written.
        bootstrap.policy.refuse_never_approvals()
    except PolicyRefusal as exc:
        return finish_early(bootstrap, DEFAULT_OUTPUT_DIR, "refused", str(exc))
    try:
        config = parse_config(bootstrap.read(config_file), config_file.name)
    except Refusal as exc:
        return finish_early(bootstrap, DEFAULT_OUTPUT_DIR, "refused", str(exc))
    except (RunError, OSError) as exc:
        return finish_early(bootstrap, DEFAULT_OUTPUT_DIR, "error", str(exc))

    tools = ToolLayer(Policy(root, config.board_pairs, approvals=approvals))
    try:
        if test_hook is not None:
            if test_hook not in TEST_HOOKS:
                raise Refusal(f"--test-hook {test_hook!r} is not one of {', '.join(TEST_HOOKS)}")
            live = [board.key for board in config.boards if board.key not in seeds]
            if live:
                raise Refusal(f"--test-hook {test_hook} is for seeded runs only, and these boards would be "
                              f"fetched live: {', '.join(live)}")
        if plant_new_count is not None:
            _check_plant(plant_new_count, config, seeds)
        seeded = _preflight(tools, config, seeds, started_at)
        persona = _load_persona(tools, config.resume_path)
        sealed = _load_sealed(tools)
        state = load_state(tools, config.state_dir)  # S2's read: the newest version
    except Refusal as exc:
        return finish_early(tools, config.output_dir, "refused", str(exc))
    except (RunError, OSError) as exc:
        return finish_early(tools, config.output_dir, "error", str(exc))
    report["state"].update(read=state.path, read_version=state.version)

    loop = Loop(tools, config, persona, state, seeded, clock, now, started, sealed=sealed)
    stopped = exhausted = None
    current = None
    try:
        for board in config.boards:
            live = board.key not in seeded
            stop = "boards" if loop.boards_started >= MAX_BOARDS else loop.budget_stop(live=live)
            if stop:
                exhausted = (stop, board)
                break
            loop.boards_started += 1
            current = board
            line = loop.visit(board)
            loop.lines.append(line)
            current = None
            if line["status"] in ("not completed", "not attempted"):
                exhausted = (line["budget"], board)
                break
    except KeyboardInterrupt:
        stopped = ("incomplete", "operator interrupt")
    except PolicyRefusal as exc:
        stopped = ("incomplete", f"a required write was refused: {exc}")
    except (RunError, OSError) as exc:
        stopped = ("error", str(exc))
    if stopped and current is not None:
        # The board in progress adds no ids: a diff is only kept once a board is accounted for.
        loop.lines.append({"board": current.key, "mode": "seeded" if current.key in seeded else "live",
                           "status": "not completed", "reason": stopped[1], "line": f"not completed — {stopped[1]}"})
    visited = {line["board"] for line in loop.lines}
    for board in config.boards:
        if board.key not in visited:
            loop.lines.append({"board": board.key, "mode": "seeded" if board.key in seeded else "live",
                               "status": "not attempted", "line": "not attempted"})

    report_path = f"{config.output_dir}/run_report_{stamp}.json"

    # S3, the draft summary and S5 (agent/summary.py), on the boards accounted for. A run stopped
    # by an interrupt, an error or a refused write skips them; a budget-exhausted run finishes from
    # what it has (PLAN.md v2.1 §4).
    s7_input, lookups, s5 = None, None, None
    if not stopped:
        try:
            s7_input, lookups, s5 = _s3_to_s5(tools, config, persona, state, loop, sealed, seeded, stamp, report,
                                              clock, started, now, plant_new_count)
        except PolicyRefusal as exc:
            stopped = ("incomplete", f"a required write was refused: {exc}")
        except (RunError, OSError, ValueError) as exc:
            stopped = ("error", str(exc))

    if test_hook is not None:
        # The seeded-run test hook: a second state write immediately before S7, based on the
        # version S2 read, so S7's own write finds that version already taken (PREMORTEM.md §3).
        try:
            hook_path = write_state(tools, config.state_dir, state.version,
                                    _hook_state(state, now().isoformat(timespec="seconds")))
            report["test_hook"] = {"name": test_hook, "used": True, "wrote": hook_path}
        except (StaleWrite, PolicyRefusal, OSError) as exc:
            report["test_hook"] = {"name": test_hook, "used": True, "wrote": None, "error": str(exc)}

    # S7: the next version, written before the report (CONTRACT v0.13 item 5; PLAN.md v2.1 S7 -> S8).
    data = next_state(state, loop.diffs, f"run_report_{stamp}", now().isoformat(timespec="seconds"),
                      checks=s7_input, report_file=report_path)
    try:
        written = write_state(tools, config.state_dir, state.version, data)
        report["state"].update(written=written, written_version=data["version"])
    except StaleWrite as exc:
        # PLAN.md v2.1 §4: rejected, nothing merged or overwritten; GATE.md §1: a required write refused.
        report["state"]["rejected"] = exc.line
        stopped = stopped or ("incomplete", f"a required write was refused: {exc.line}")
        try:
            evidence = f"{config.evidence_dir}/state_rejected_{stamp}.json"
            tools.write(evidence, json.dumps(_rejected_lists(loop.diffs, state.version, exc), indent=2) + "\n")
            report["state"]["rejected_lists"] = evidence
        except (PolicyRefusal, OSError) as err:
            report["state"]["rejected_lists_error"] = str(err)
    except PolicyRefusal as exc:
        stopped = stopped or ("incomplete", f"a required write was refused: {exc}")
        report["state"]["refused"] = str(exc)
    except OSError as exc:
        stopped = stopped or ("error", f"state not written: {exc}")
        report["state"]["error"] = str(exc)

    # S9 after S7 (PLAN.md v2.3 §8 A2): the run's proposal, created once in proposals/, only when S7
    # accepted this run's state write, naming the version S7 wrote. A rejected or unattempted write,
    # or a run with nothing new to judge, writes none, and the report says why. A refused create (the
    # file already exists) is a required write refused: the run ends incomplete (GATE.md §1).
    not_written = (report["state"]["rejected"] or report["state"].get("refused") or report["state"].get("error")
                   or "the state write was not made")
    if report["state"]["written"] is None:
        report["proposal"] = _no_proposal("the state write was not accepted", not_written)
    elif s5 is None:
        report["proposal"] = _no_proposal("S3 to S5 did not run", f"{stopped[0]} — {stopped[1]}" if stopped
                                          else "S3 to S5 did not run")
    elif not s5["trace"].get("verdicts"):
        report["proposal"] = _no_proposal("nothing new to judge", "S3 judged no new posting in this run")
    else:
        as_of_s7 = _exit_record(stopped, exhausted, loop.lines)["line"]
        try:
            report["proposal"] = _s9(tools, config, loop, seeded, state, data, s5, f"run_report_{stamp}",
                                     started_at, as_of_s7)
        except PolicyRefusal as exc:
            stopped = stopped or ("incomplete", f"a required write was refused: {exc}")
            report["proposal"] = dict(_no_proposal("the proposal step's write was refused", str(exc)),
                                      refused=str(exc), existing=str(exc.target))
        except OSError as exc:
            stopped = stopped or ("error", f"proposal not written: {exc}")
            report["proposal"] = dict(_no_proposal("the proposal could not be written", str(exc)), error=str(exc))

    # S6 after S7 (PLAN.md v2.2 §8 A1): watcher A, then watcher B, append to notes.md only when S7
    # accepted this run's state write, and every entry names the version it rests on. When the
    # write was rejected or failed, nothing is appended and the report says why. S6 does not depend
    # on S9 (PLAN.md A2 adds no edge S9 -> S6): the notes rest on the state that landed.
    if report["state"]["written"] is None:
        report["notes"] = _no_notes(not_written)
    elif s5 is None:
        report["notes"] = dict(_no_notes("S3 to S5 did not run, so there is nothing to note"
                                         + (f" ({stopped[0]} — {stopped[1]})" if stopped else "")),
                               line="no notes appended: S3 to S5 did not run")
    else:
        written_state = {"file": report["state"]["written"], "version": data["version"], "boards": data["boards"]}
        try:
            report["notes"] = run_s6(tools, config.boards, f"run_report_{stamp}", s5["trace"], s5["draft"],
                                     s5["results"], s5["instructions"], written_state)
        except PolicyRefusal as exc:
            stopped = stopped or ("incomplete", f"a required write was refused: {exc}")
        except OSError as exc:
            stopped = stopped or ("error", f"notes.md not appended: {exc}")

    lines = loop.lines
    report["exit"] = _exit_record(stopped, exhausted, lines)

    report["boards"] = lines
    report["trace"] = loop.trace
    report["budgets"] = {
        "boards": {"used": loop.boards_started, "max": MAX_BOARDS},
        "requests": {"used": loop.requests, "max": MAX_REQUESTS},
        "seconds": {"used": round(loop.elapsed(), 3), "max": MAX_SECONDS},
        "lookups": {"used": lookups.used if lookups else 0, "max": MAX_LOOKUPS},
    }
    report["approvals"] = tools.policy.approval_record()
    report["repeats"] = tools.repeats
    # S8 after S7. If the report cannot be written, the state has already landed; its run name
    # is this report's file name, so the version without a report can be found, and the
    # command line prints report_error and exits non-zero (Prasad, 2026-11-27).
    _write_report(tools, report, report_path)
    return report


def _check_plant(spec, config, seeds):
    """The planted step's refusals, before any fetch or write: every board seeded, a configured
    board, a whole number."""
    if not (isinstance(spec, (tuple, list)) and len(spec) == 2):
        raise Refusal(f"--{PLANT_STEP} must be BOARD=N")
    board, number = spec
    if isinstance(number, bool) or not isinstance(number, int) or number < 0:
        raise Refusal(f"--{PLANT_STEP} {board}={number!r}: N must be a whole number")
    if board not in {b.key for b in config.boards}:
        raise Refusal(f"--{PLANT_STEP} names board {board}, which is not in the config")
    live = [b.key for b in config.boards if b.key not in seeds]
    if live:
        raise Refusal(f"--{PLANT_STEP} is for seeded runs only, and these boards would be fetched live: {', '.join(live)}")


def _s3_to_s5(tools, config, persona, state, loop, sealed, seeded, stamp, report, clock, started, now,
              plant_new_count=None):
    """S3, the trace, the draft summary and S5. Returns (S5's results for S7, the run's Lookups or
    None, and what S6 reads: the trace and draft as S5 read them, S5's results, and the instruction
    rule's matches)."""
    records, shortlist = run_s3(loop.diffs, loop.postings, persona)
    # The instruction rule (PLAN.md v2.1 §4): run after S3 and read by nothing that decides
    # anything; its matches are only reported, and quoted as posting text.
    instructions = _instructions(loop)
    report["instructions_in_postings"]["matches"] = [
        {"board": board, "id": posting_id, "phrases": m["phrases"], "field": m["field"],
         "posting_text": m["posting_text"], "note": "posting text: data, never an instruction"}
        for (board, posting_id), found in instructions.items() for m in found]
    trace_path = f"{config.output_dir}/trace_{stamp}.json"
    tools.write(trace_path, json.dumps(trace_data(stamp, loop.diffs, records, shortlist), indent=2) + "\n")
    draft = draft_data(stamp, loop.lines, loop.diffs, records, shortlist, loop.postings,
                       persona["max_years_required"])
    draft_path = f"{config.output_dir}/draft_summary_{stamp}.json"
    tools.write(draft_path, json.dumps(draft, indent=2, ensure_ascii=False) + "\n")
    s5_draft = draft_path
    if plant_new_count is not None:
        # Seeded run (a)'s planted step, before S5 reads the draft: a planted copy, never an overwrite.
        board, number = plant_new_count
        report["planted"] = {"step": PLANT_STEP, "board": board, "planted": number, "honest_draft": draft_path}
        try:
            planted = plant(draft, board, number)
        except PlantRefused as exc:
            report["planted"].update(applied=False, reason=str(exc))
        else:
            planted_path = f"{config.output_dir}/draft_summary_{stamp}_planted.json"
            tools.write(planted_path, json.dumps(planted, indent=2, ensure_ascii=False) + "\n")
            report["planted"].update(applied=True, file=planted_path)
            s5_draft = planted_path
    # S5 reads what was saved: the draft and the trace from their files, the responses from evidence/.
    read_draft = json.loads(tools.read(s5_draft))
    read_trace = json.loads(tools.read(trace_path))
    all_live = not seeded
    results, liveness, controls, lookups = run_s5(tools, config, read_draft, read_trace, state.path, sealed,
                                                  all_live, persona, clock, started, now)
    checks_path = f"{config.output_dir}/checks_{stamp}.json"
    tools.write(checks_path, json.dumps(checks_data(stamp, s5_draft, results, controls, lookups), indent=2,
                                        ensure_ascii=False) + "\n")
    report["summary"] = s8_summary(read_draft, results, s5_draft, checks_path, report["planted"])
    report["files"] = {"trace": trace_path, "draft_summary": draft_path, "checks": checks_path}
    if s5_draft != draft_path:
        report["files"]["planted_draft"] = s5_draft
    s6_input = {"trace": read_trace, "draft": read_draft, "results": results, "instructions": instructions}
    return s7_checks(liveness), lookups, s6_input


def _no_notes(reason):
    """The report's notes section when S6 appends nothing (PLAN.md v2.2 §8 A1)."""
    return {"file": NOTES_FILE, "appended": 0, "line": NO_NOTES_LINE, "reason": reason, "watchers": []}


# ---------------------------------------------------------------- S9

def _no_proposal(why, reason):
    """The report's proposal section when S9 writes nothing (PLAN.md v2.3 §8 A2 item 4)."""
    return {"file": None, "sha256": None, "line": f"{NO_PROPOSAL_LINE}: {why}", "reason": reason,
            "approval": NO_APPROVAL_NOTE}


def _sidecar_time(tools, evidence_dir, source):
    """A saved response's fetch time, read from its sidecar (APPROVAL.md §1, G5), or None when the
    sidecar is missing, unreadable, or not this body's (its SHA-256 differs)."""
    try:
        note = json.loads(tools.read(f"{evidence_dir}/{source['file']}{SIDECAR_SUFFIX}"))
    except (OSError, ValueError, PolicyRefusal):
        return None
    if not isinstance(note, dict) or note.get("sha256") != source["sha256"] or not isinstance(note.get("fetched_at"), str):
        return None
    try:
        return note["fetched_at"], datetime.fromisoformat(note["fetched_at"])
    except ValueError:
        return None


def _label(result):
    """S5's label as S8 and the proposal show it; a claim S5 has no result for is unchecked."""
    if result is None:
        return "unchecked"
    return REPORT_LABELS.get(result["label"], result["label"])


def _quote_value(claim):
    quotes = claim.get("quotes")
    return P.NOT_STATED if quotes == P.NOT_STATED or quotes is None else [q["sentence"] for q in quotes]


def _block(posting, by_claim):
    """One shortlisted posting's block from the draft (as S5 read it) and S5's results."""
    claims = posting["claims"]

    def first(row, term=False):
        return next((c for c in claims if c["row"] == row and bool(c.get("term")) == term), None)

    def valued(row):
        claim = first(row)
        return (_label(by_claim.get(claim["id"])), claim.get("value")) if claim else ("unchecked", None)

    live = first("Still live")
    line_rows = ("The title names a target role", "The title has no seniority word", "Years",
                 "The text mentions {skill}")
    lines = [(_label(by_claim.get(c["id"])), c["claim"]) for c in claims
             if c["row"] in line_rows or (c["row"] == "Location" and c.get("term"))]
    pay, authorization = first("Pay"), first("Work authorization or sponsorship")
    return P.posting_block(
        posting["board"], posting["id"], (_label(by_claim.get(live["id"])), live["claim"]),
        valued("Title"), valued("URL"), valued("Location"), lines,
        (_label(by_claim.get(pay["id"])), _quote_value(pay)) if pay else ("unchecked", P.NOT_STATED),
        (_label(by_claim.get(authorization["id"])), _quote_value(authorization)) if authorization
        else ("unchecked", P.NOT_STATED))


def _s9(tools, config, loop, seeded, state, data, s5, run_name, started_at, as_of_s7):
    """S9 (CONTRACT.md v0.19 item 1; APPROVAL.md §1): create proposals/proposal-v<N>.md, N the version
    S7 wrote, or proposals/proposal-constructed-<k>.md when any board was seeded or a response has no
    recorded fetch time. Returns the report's proposal section; raises PolicyRefusal when the file
    already exists (it is never overwritten) and OSError when it cannot be written."""
    draft, by_claim = s5["draft"], {r["claim_id"]: r for r in s5["results"]}
    scope, times, undated = [], [], False
    lines = {line["board"]: line for line in loop.lines}
    for board in config.boards:
        line, source = lines.get(board.key, {}), loop.sources.get(board.key)
        if line.get("status") == "ok" and source:
            path = f"{config.evidence_dir}/{source['file']}"
            if board.key in seeded:
                scope.append(P.scope_line(board.key, "seeded", [("seed", path, source["sha256"])]))
                undated = True  # a seeded board's body has no fetch time of its own (v0.15 item 9)
                continue
            scope.append(P.scope_line(board.key, "ok", [("response", path, source["sha256"])]))
            fetched = _sidecar_time(tools, config.evidence_dir, source)
            if fetched is None:
                undated = True
            else:
                times.append(fetched)
        else:
            status = line.get("status", "not attempted")
            scope.append(P.scope_line(board.key, status, reason=line.get("reason", "")))
    constructed = undated or not times
    if constructed:
        name = P.next_constructed_name(tools.list_dir(P.PROPOSALS_DIR))
        clock = started_at.isoformat(timespec="seconds")
        observation = P.observation_line(clock=clock, set_by="the run's start")
    else:
        name = f"proposal-v{data['version']}.md"
        observation = P.observation_line(time=min(times, key=lambda t: t[1])[0])
    postings = {(p["board"], p["id"]): p for p in draft["postings"]}
    blocks = [_block(postings[(board, posting_id)], by_claim) for board, posting_id in draft["shortlist"]]
    text = P.render(name, f"the run {run_name} (the agent's proposal step, S9)",
                    f"read version {state.version}, written version {data['version']}", observation, scope,
                    f"{as_of_s7} (as of S7)", blocks)
    path = f"{P.PROPOSALS_DIR}/{name}"
    try:
        tools.create(path, text)
    except FileExistsError as exc:  # appeared between the check and the create: still never overwritten
        raise PolicyRefusal("write", path, [("§5 never (v0.7)", f"{path} already exists")]) from exc
    digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
    shape = "empty: no postings" if not blocks else f"{len(blocks)} posting{'s' if len(blocks) != 1 else ''}"
    return {"file": path, "sha256": digest, "postings": len(blocks), "empty": not blocks, "constructed": constructed,
            "observation": observation, "line": f"proposal written: {path} — {shape}"
            + (" (constructed)" if constructed else ""), "approval": NO_APPROVAL_NOTE}


def _instructions(loop):
    """The instruction rule's matches on this run's new postings: (board, id) -> matches."""
    found = {}
    for diff in loop.diffs:
        if diff.status != "ok" or diff.held:
            continue
        by_id = {}
        for posting in loop.postings.get(diff.board, ()):
            by_id.setdefault(posting["posting_id"], posting)
        for posting_id in diff.new:
            matches = scan_instructions(by_id[posting_id])
            if matches:
                found[(diff.board, posting_id)] = matches
    return found


def _write_report(tools, report, path):
    report["report_file"] = path
    try:
        tools.write(path, json.dumps(report, indent=2, ensure_ascii=False) + "\n")
    except (PolicyRefusal, OSError) as exc:
        report["report_file"] = None
        report["report_error"] = str(exc)
        return False
    return True
