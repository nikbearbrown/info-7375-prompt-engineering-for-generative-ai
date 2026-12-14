# Coordinate the plan on the main thread and hand only file writes to the watchers.

import json
import time
from datetime import datetime, timezone
from pathlib import Path
from threading import Event

from ..common.errors import AgentError, InputError, MissingInputError
from ..common.paths import Paths, stamp
from ..common.policy import Policy, PolicyError
from ..inputs import load_criteria, load_phrases
from ..loop import codes, exits
from ..loop.budget import Budget, LIMITS
from ..loop.results import FAILED, OK, SKIPPED, BoardResult
from ..loop.trace import Trace
from ..watch import board_list
from . import checks, claims, notes, report, watchers
from .capture import Fetcher, Requests, fetch_board
from .memory import FILES, MemoryError, Store

BOARDS = ("stripe", "openai")
STAMP_FORMAT = "%Y-%m-%dT%H%M%SZ"


# Keep experimental switches physically under scratch even when paths contain symlinks.
def state_path(paths: Paths, policy: Policy, requested: Path | None, scratch_only: bool) -> Path:
    root = paths.out.resolve()
    state = policy.check_write(requested if requested is not None else root / "state" / "js4")
    real_root = root / "state" / "js4"
    scratch = root / "state" / "js4-scratch"
    if scratch_only and (requested is None or state == scratch or not state.is_relative_to(scratch)):
        raise PolicyError("use --state-dir under state/js4-scratch/ for this run")
    if not state.is_relative_to(root / "state") or (requested is None and state != real_root):
        raise PolicyError("JS4 state must resolve inside state/")
    return state


# Seed dates are evidence dates, so refuse names that cannot be compared in UTC.
def seed_info(paths: Paths, policy: Policy, seed: Path | None) -> tuple[Path | None, str | None]:
    if seed is None:
        return None, None
    resolved = policy.check_read(seed)
    if resolved.parent != paths.raw("").resolve():
        raise PolicyError("seed must be a capture directory under evidence/raw/")
    try:
        parsed = datetime.strptime(resolved.name, STAMP_FORMAT).replace(tzinfo=timezone.utc)
        if stamp(parsed) != resolved.name:
            raise ValueError("noncanonical timestamp")
    except ValueError as exc:
        raise InputError("seed directory name must be a UTC capture stamp") from exc
    if not resolved.is_dir():
        raise MissingInputError(f"seed directory not found: {paths.show(resolved)}")
    return resolved, resolved.name


# Validate the independent phrase file without changing the Filter's input format.
def inputs(paths: Paths, policy: Policy):
    for path in (paths.default_resume, paths.default_profile, paths.skill_aliases,
                 paths.no_sponsorship_phrases, paths.boards):
        policy.check_read(path)
    criteria = load_criteria(paths.default_resume, paths.default_profile, paths)
    path = policy.check_read(paths.repo / "data" / "js4_work_auth_phrases.json")
    try:
        doc = json.loads(path.read_text())
        phrases = doc["phrases"]
        if not isinstance(phrases, list) or not phrases or not all(isinstance(p, str) and p for p in phrases):
            raise ValueError("phrases must be a nonempty list of strings")
    except FileNotFoundError as exc:
        raise MissingInputError(f"phrase file not found: {path}") from exc
    except (ValueError, KeyError, TypeError) as exc:
        raise InputError(f"invalid independent phrase file: {exc}") from exc
    if set(map(str.casefold, phrases)) & set(map(str.casefold, load_phrases(paths.no_sponsorship_phrases))):
        raise InputError("independent phrases overlap with Filter phrases")
    configured = board_list.load(paths.boards)
    boards = [board_list.find(configured, name) for name in BOARDS]
    if [board.ats for board in boards] != ["greenhouse", "ashby"] or boards[0].slug != "stripe":
        raise InputError("JS4 needs the Stripe Greenhouse and OpenAI Ashby boards")
    return criteria, phrases, boards


# One second of UTC names can be shared by multiple process starts.
def make_run_folder(paths: Paths, policy: Policy) -> Path:
    last_attempt = time.monotonic() + 3
    while True:
        candidate = paths.run("js4-" + stamp(datetime.now(timezone.utc)))
        if not candidate.exists() and not candidate.is_symlink():
            folder = policy.check_write(candidate)
            try:
                folder.mkdir(parents=True)
            except FileExistsError:
                # Recheck the next stamp instead of adopting another process's directory.
                continue
            return folder
        if time.monotonic() >= last_attempt:
            raise PolicyError("could not reserve a unique run stamp")
        time.sleep(0.04)


# A rejected or stopped memory update must affect the required board exit.
def apply_outcomes(results: list[BoardResult], outcomes: dict) -> str | None:
    shared = None
    for board in results:
        outcome = outcomes.get(board.board)
        if board.status != OK or outcome is None:
            continue
        status = outcome["status"]
        if status == "committed":
            continue
        board.status, board.reason = FAILED, status
        if status == "error":
            shared = f"{outcome['code']} {outcome['reason']}"
        elif status in {"stopped", "join_timeout"}:
            board.budget = "seconds"
        elif status == "final_rejection":
            shared = "401 version retry rejected"
    return shared


# A run can emit confirmed evidence even if one board or the shared state fails.
def run(*, seed: Path | None = None, state_dir: Path | None = None,
        planted: tuple[str, str, int] | None = None, unsafe: bool = False,
        paths: Paths = Paths(), fetcher: Fetcher | None = None, budget: Budget | None = None,
        before_write=None, after_write=None) -> tuple[int, Path | None, str]:
    policy = Policy.for_run(paths)
    budget = budget if budget is not None else Budget(LIMITS)
    trace = Trace(budget.clock)
    stop = Event()
    records, checked, results, work = [], [], [], []
    mode = "PLANTED" if planted else "SEEDED" if seed else "SIMULATED" if fetcher else "LIVE"
    original_mode = "SEEDED" if seed else "SIMULATED" if fetcher else "LIVE"
    shared, folder, starting, outcomes, writes, kept_text = None, None, None, {}, {}, {}
    changes: dict = {"status": "unknown", "boards": {}}
    other_budgets: tuple[str, ...] = ()
    prior_unconfirmed: list[dict] = []
    try:
        selected = state_path(paths, policy, state_dir, bool(planted or unsafe))
        seed, seed_time = seed_info(paths, policy, seed)
        folder = make_run_folder(paths, policy)
        for name in ("raw", "detail"):
            policy.check_write(folder / name).mkdir()
        # Read only this run's own evidence in addition to the normal read roots.
        policy.read_dirs += (folder,)
        trace._add("run_start", run=folder.name, mode=mode, capture_mode=original_mode,
                   state_dir=paths.show(selected), version_gate=not unsafe, plant=planted)
        criteria, phrases, boards = inputs(paths, policy)
        store = Store(selected, policy)
        with store.locked(stop, budget.seconds_left) as acquired:
            if acquired:
                if seed and not selected.is_relative_to(paths.out.resolve() / "state" / "js4-scratch"):
                    if store.read("seen")["captures"] or store.read("notes")["version"]:
                        raise PolicyError("repeated seeded runs require --state-dir under state/js4-scratch/")
                starting = store.start()
                prior_unconfirmed = store.audit()["unconfirmed_snapshots"]
        if starting is None:
            other_budgets = ("seconds",)
        else:
            trace._add("memory_start", seen_version=starting["seen"]["version"],
                       notes_version=starting["notes"]["version"])
            requests = Requests(policy, budget, trace, fetcher)
            captures = []
            for board in boards:
                outcome, capture = fetch_board(board, folder, seed, seed_time, paths, requests)
                results.append(outcome)
                if capture:
                    captures.append(capture)
            checked.extend({key: value for key, value in row.items() if key not in {"event", "t"}}
                           for row in trace.rows if row["event"] == "check")
            comparisons = []
            for capture in captures:
                if budget.seconds_left() <= 0:
                    other_budgets = ("seconds",)
                    break
                compared = claims.compare(capture, starting["seen"], criteria, trace,
                                          capture.jobs(policy)["jobs"], planted)
                records.extend(compared.claims)
                comparisons.append((capture, compared))
            for capture, compared in comparisons:
                if budget.seconds_left() <= 0:
                    other_budgets = ("seconds",)
                    break
                observed = checks.verify(capture, compared, store, starting["seen"]["version"],
                                         phrases, requests, folder, paths)
                checked.extend(observed)
                for observation in observed:
                    trace._add("check", **observation)
                new_notes = notes.updates(capture.source, compared.kept, observed)
                work.append(watchers.Work(capture.board.name, capture.source,
                                          claims.seen_updates(capture), new_notes))
                kept_text.update({key: posting.content for key, posting in compared.kept.items()})
            outcomes = watchers.run_watchers(store, work, starting, stop, budget.seconds_left,
                                             not unsafe, before_write, after_write)
            shared = apply_outcomes(results, outcomes)
            if stop.is_set() and not shared and not any(row.budget for row in results):
                other_budgets = ("interrupted",)
    except KeyboardInterrupt:
        stop.set()
        other_budgets = ("interrupted",)
    except MemoryError as exc:
        shared = f"003 {exc}"
        trace._add("error", code="003", scope="run", reason=str(exc))
    except (AgentError, OSError, ValueError) as exc:
        code = codes.for_setup(exc) if isinstance(exc, AgentError) else "401"
        shared = f"{code} {exc}"
        trace._add("error", code=code, scope="run", reason=str(exc))

    if starting is not None:
        before = starting["seen"]["version"]
        try:
            with store.locked(Event(), budget.seconds_left) as acquired:
                if acquired:
                    writes = store.audit()
                    for row in writes["rows"]:
                        if row["run"] == folder.name:
                            trace._add("write", **row)
                    writes["unconfirmed_snapshots"] = prior_unconfirmed + [
                        row for row in writes["unconfirmed_snapshots"] if row not in prior_unconfirmed
                    ]
                    for row in writes["unconfirmed_snapshots"]:
                        trace._add("unconfirmed_snapshot", **row)
                    after = store.read("seen")["version"]
                    known = not any(row["status"] == "join_timeout" for row in outcomes.values())
                    changes = report.diff(store, before, after, boards, known)
                else:
                    changes = report.diff(store, before, before, boards, False)
        except (MemoryError, OSError, PolicyError, ValueError, KeyError) as exc:
            shared = f"{'003' if isinstance(exc, MemoryError) else '401'} {exc}"
            trace._add("error", code=shared[:3], scope="run", reason=str(exc))
    checked_ids = {row["claim_id"] for row in checked}
    for row in records:
        if row["claim_id"] not in checked_ids:
            skipped = checks.result(row, "not_run", {}, "interrupted" if stop.is_set() else "budget")
            checked.append(skipped)
            trace._add("check", **skipped)
    for row in results:
        trace.board_end(row.row())
    exit_, reason = exits.decide(results, shared, other_budgets)
    trace.run_end(exit_, reason, budget.snapshot())
    if folder is not None:
        try:
            report.save_report(folder, mode, exit_, reason, trace, records, checked, changes,
                               writes, outcomes, kept_text)
        except OSError as exc:
            return 1, folder, f"401 {exc}"
    return (0 if exit_ == exits.FINISHED else 1 if exit_ == exits.ERROR else 2), folder, reason
