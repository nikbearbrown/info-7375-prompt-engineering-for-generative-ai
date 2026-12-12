"""One private run (PERSONAL.md, A private run): the course loop's board visit on the private board list, judged
by the author's real blockers, reported as the morning digest.

The order of a run:
1. Check every input before anything is fetched: the profile (profile.py), the board list and its approval
   (boards.py), the newest applications import (applications.py; a run without one says so), and each board's
   state in the private folder's state/.
2. Create runs/<run id>/ in the private folder, and its trace.
3. For each board in the listed order: a pause of limits.PAUSE_SECONDS after the first board, then the course
   loop's own visit (loop._visit), unchanged: the budgets, the permission policy, the GET, one retry for a transient
   failure, every answer saved with its SHA-256, the answer read, and the board compared with its state. A board
   that fails is unverified exactly as GATE.md says: its state stays as it was and nothing on it is new or gone.
4. Each new posting is checked against the imported applications (applications.py), then assessed (assess.py).
   Postings on boards read for the first time are assessed for baseline.md only; none counts as new.
5. Write the digest (digest.json, digest.md, hidden.md, and baseline.md after a first read), then the state of
   each board that was read, then trace.md.
No Claude call is made. The exit follows GATE.md's order: error, budget-exhausted, incomplete, finished.
"""

from __future__ import annotations

import hashlib
import json
import re
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

from .. import board_state, evidence, fetch, gate, loop
from ..errors import BrokenInput, Refused
from ..report import locations
from ..trace import Trace
from . import PERSONAL_VERSION, applications, assess, digest, limits, privacy
from . import boards as boards_mod
from . import profile as profile_mod

PACKAGE = Path(__file__).resolve().parent.parent
_ISO = re.compile(r"^(\d{4}-\d{2}-\d{2})[T ](\d{2}:\d{2}:\d{2})(?:\.(\d+))?(Z|[+-]\d{2}:?\d{2})?$")


def run(private: "privacy.PrivateDir", *, budgets=None, approve=None, get=fetch.get_board, now=None,
        monotonic=time.monotonic, sleep=time.sleep, say=print, pause=limits.PAUSE_SECONDS) -> dict:
    budgets = budgets or limits.budgets()
    now = now or (lambda: datetime.now(timezone.utc))
    clock_start = monotonic()
    files = private.files()

    # 1. Inputs, before anything is fetched.
    profile = profile_mod.load(files.check_read(private.profile))
    approved = boards_mod.load(files.check_read(private.boards))
    boards, repeats, over = loop.read_board_list(files.check_read(private.boards), budgets)
    import_path, imported = applications.newest(private, files)
    applied = applications.Applied(imported["applied"] if imported else [])
    for board in boards + over:
        board.state_path = files.check_read(board_state.path_for(private.state, board.system, board.name))
        board.on_disk = board_state.load(board.state_path, board.system, board.name)
        board.previous = board.on_disk

    # 2. The run folder and its trace.
    started = now()
    run_id = evidence.run_id_for(started)
    run_dir = files.check_write(private.runs / run_id)
    try:
        run_dir.mkdir(parents=True, exist_ok=False)
    except FileExistsError:
        raise Refused(f"refused: {files.shown(run_dir)} already exists, and a saved run is never overwritten") from None
    trace = Trace(files.check_write(run_dir / "trace.jsonl"), now)
    context = {"run_id": run_id, "started_at": _iso_z(started), "source": "live", "started": started,
               "applications": _describe(import_path, imported)}
    trace.add("run_start", run_id=run_id, mode="private (PERSONAL.md)", source="live",
              personal_version=PERSONAL_VERSION, gate_version=gate.GATE_VERSION, budgets=budgets.as_dict(),
              pause_seconds=pause, profile=privacy.PROFILE, boards=privacy.BOARDS,
              boards_approved_on=approved["approval"]["on"], applications=context["applications"],
              code_sha256=code_fingerprint(), git_head=evidence.git_head(), marker=privacy.MARKER)
    try:
        return _run(context, trace, files, run_dir, boards, repeats, over, profile, applied, budgets, approve, get,
                    monotonic, clock_start, sleep, say, pause)
    except Exception as exc:
        code = gate.REFUSED_CODE if isinstance(exc, Refused) else gate.BROKEN_INPUT_CODE
        trace.add("exit", status=gate.ERROR, code=code, reason=str(exc), state="no state was changed")
        files.check_write(run_dir / "error.txt").write_text(
            f"The run stopped with an error and no state was changed: {exc}\n{privacy.MARKER}\n", encoding="utf-8")
        _write_trace_md(files, run_dir, trace, run_id)
        raise


def _run(context, trace, files, run_dir, boards, repeats, over, profile, applied, budgets, approve, get, monotonic,
         clock_start, sleep, say, pause):
    elapsed = lambda: monotonic() - clock_start  # noqa: E731
    stops = []
    trace.add("board_list", visiting=[b.key for b in boards], repeats=[b.key for b in repeats],
              not_visited_boards_budget=[b.key for b in over])
    if over:
        stops.append(f"boards budget: {len(boards) + len(over)} boards listed, {budgets.boards} allowed; "
                     f"not visited: {', '.join(b.key for b in over)}")
        trace.add("budget_stop", budget="boards", not_visited=[b.key for b in over])
    if approve:
        trace.add("approval", reason=approve, given_on_the_command_line=True,
                  needed_for="replacing a board's state, if this run does that")

    # 3. The boards, in order, by the course loop's own visit.
    ledger = loop.Ledger(budgets.requests)
    capture = Capture(get)
    published, stopped = {}, None
    for index, board in enumerate(boards):
        if stopped:
            board.reason = f"not visited: {stopped}"
            continue
        if index and pause:
            sleep(pause)
        try:
            loop._visit(board, files, run_dir, ledger, capture, trace, budgets, elapsed, sleep, monotonic, "live")
        except loop.BudgetStop as stop:
            stopped = str(stop)
            board.reason = f"not visited: {stop}" if not board.attempts else f"stopped: {stop}"
            if board.attempts:
                board.status = "unverified"
            stops.append(f"{stop.budget} budget: {stop}")
            trace.add("budget_stop", budget=stop.budget, board=board.key, why=str(stop))
        body = capture.take(board.url)
        if board.status == "read":
            board.diff = board_state.diff(board.previous, board.postings)
            published[board.key] = publication_times(board.system, body)
            trace.add("diff", board=board.key, baseline=board.diff.baseline, new=len(board.diff.new),
                      gone=len(board.diff.gone))

    # 4. Applications, then the blockers and catches.
    today = context["started"].date()
    items, first_read = [], []
    for board in boards:
        if board.status != "read":
            continue
        times = published.get(board.key, {})
        if board.diff.baseline:
            first_read += [_item(board, p, times, profile, applied, context["started"], today) for p in board.postings]
        else:
            items += [_item(board, p, times, profile, applied, context["started"], today) for p in board.diff.new]
    trace.add("judge_rule", judge="the private blockers and catches (assess.py), not the course rule",
              new=len(items), first_read=len(first_read),
              places={place: sum(1 for i in items if digest.place_of(i) == place)
                      for place in ("fits", "catches", "reposts", "applied", "blocked", "outside", "unlisted")})

    # 5. The digest, then the states.
    status = loop.exit_status(boards, stops)
    reasons = stops + [f"{b.key} unverified: {b.reason}" for b in boards if b.status == "unverified"]
    context.update(exit=status, exit_code=gate.EXIT_CODES[status], reasons=reasons)
    rows = [_board_row(b) for b in boards] + [_board_row(b, over_budget=True) for b in over]
    data = digest.build(context, rows, items, first_read)
    written = _write_digest(files, run_dir, data)
    trace.add("report", files=written, exit=status, reasons=reasons, counts=data["counts"])
    for line in digest.screen_lines(data, run_dir / "digest.md"):
        say(line)
    _save_states(boards, files, trace, approve, context)
    trace.add("exit", status=status, code=gate.EXIT_CODES[status], reasons=reasons)
    _write_trace_md(files, run_dir, trace, context["run_id"])
    return data


class Capture:
    """Passes each GET to the real one and keeps the last answer's body per URL, for the publication times."""

    def __init__(self, get):
        self.get, self.bodies = get, {}

    def __call__(self, url, timeout=None):
        response = self.get(url, timeout)
        self.bodies[url] = response.body
        return response

    def take(self, url) -> bytes:
        return self.bodies.pop(url, b"")


def publication_times(system: str, body: bytes) -> dict:
    """Posting id -> when the job system says it was published (and a Greenhouse application deadline, if any)."""
    try:
        data = json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, ValueError):
        return {}
    jobs = data if system == "lever" else (data.get("jobs") if isinstance(data, dict) else None)
    out = {}
    for job in jobs if isinstance(jobs, list) else []:
        if not isinstance(job, dict):
            continue
        if system == "ashby":
            out[str(job.get("id"))] = {"published": _parse_time(job.get("publishedAt")), "field": "publishedAt"}
        elif system == "greenhouse":
            raw = job.get("id")
            pid = str(raw) if isinstance(raw, int) and not isinstance(raw, bool) else str(raw)
            first = _parse_time(job.get("first_published"))
            out[pid] = {"published": first or _parse_time(job.get("updated_at")),
                        "field": "first_published" if first else "updated_at",
                        "deadline": _parse_date(job.get("application_deadline"))}
        else:
            created = job.get("createdAt")
            moment = (datetime.fromtimestamp(created / 1000, tz=timezone.utc)
                      if isinstance(created, (int, float)) and not isinstance(created, bool) else None)
            out[str(job.get("id"))] = {"published": moment, "field": "createdAt"}
    return out


def _item(board, posting, times, profile, applied, started, today) -> dict:
    when = times.get(str(posting["id"]), {})
    moment = when.get("published")
    hours = round(max(0.0, (started - moment).total_seconds() / 3600), 1) if moment else None
    exact = applied.exact(board.system, board.name, posting)
    return {
        "board": board.key, "company": board.company or board.name, "id": posting["id"], "title": posting["title"],
        "link": posting.get("jobUrl"), "locations": locations(posting),
        "published_at": _iso_z(moment) if moment else None, "published_field": when.get("field"), "hours": hours,
        "deadline": when.get("deadline"), "unlisted": posting.get("isListed") is False,
        "applied": exact, "repost": None if exact else applied.repost(board.system, board.name, board.company, posting),
        "verdict": assess.assess(posting, profile, today),
    }


def _board_row(board, over_budget=False) -> dict:
    read = board.status == "read" and board.diff is not None
    return {"key": board.key, "system": board.system, "name": board.name, "company": board.company,
            "status": "not visited" if over_budget else board.status,
            "reason": "over the boards budget" if over_budget else board.reason,
            "postings": len(board.postings) if read else None, "baseline": board.diff.baseline if read else None,
            "new": len(board.diff.new) if read else 0,
            "gone": [{"id": i, "title": t} for i, t in board.diff.gone] if read else [],
            "attempts": board.attempts}


def _write_digest(files, run_dir, data) -> list:
    written = {"digest.json": json.dumps(data, indent=1, ensure_ascii=False, default=str) + "\n",
               "digest.md": digest.markdown(data), "hidden.md": digest.hidden_markdown(data)}
    if data["counts"]["boards_first_read"]:
        written["baseline.md"] = digest.baseline_markdown(data)
    for name, text in written.items():
        files.check_write(run_dir / name).write_text(text, encoding="utf-8")
    return list(written)


def _save_states(boards, files, trace, approve, context):
    for board in boards:
        if board.status != "read":
            trace.add("state_write", board=board.key, path=files.shown(board.state_path), write="none",
                      why=f"the board was {board.status}, so its state stays exactly as it was")
            continue
        run = {"run_id": context["run_id"], "started_at": context["started_at"], "postings": len(board.postings),
               "new": len(board.diff.new), "gone": len(board.diff.gone),
               "answer_sha256": board.attempts[-1]["sha256"], "source": context["source"]}
        state = privacy.stamped(board_state.next_state(board.previous, board.system, board.name, board.url,
                                                       board.postings, run, []))
        kind = files.check_state_write(board.state_path, board.on_disk, state, approve)
        files.check_write(board.state_path.with_name(board.state_path.name + ".tmp"))
        board_state.save(board.state_path, state)
        trace.add("state_write", board=board.key, path=files.shown(board.state_path), write=kind,
                  seen_ids=len(state["seen_ids"]))


def _describe(path, data) -> str:
    if not data:
        return "none imported yet, so the repost check and the applied check had nothing to compare with"
    dated = sum(1 for r in data["applied"] if r.get("applied_on"))
    return (f"{len(data['applied'])} applications from {data.get('source')}, imported {data.get('imported_at')} "
            f"({path.name}); {dated} with a date")


def code_fingerprint(package: Path = PACKAGE) -> str:
    """SHA-256 over every source file of the agent, this package included."""
    digest_ = hashlib.sha256()
    for path in sorted(Path(package).rglob("*.py")):
        digest_.update(path.relative_to(package).as_posix().encode("utf-8") + b"\0" + path.read_bytes() + b"\0")
    return digest_.hexdigest()


def _parse_time(value):
    if not isinstance(value, str):
        return None
    match = _ISO.match(value.strip())
    if not match:
        return None
    day, clock, fraction, zone = match.groups()
    moment = datetime.strptime(f"{day}T{clock}", "%Y-%m-%dT%H:%M:%S")
    if fraction:
        moment += timedelta(microseconds=int((fraction + "000000")[:6]))
    if zone in (None, "Z"):
        return moment.replace(tzinfo=timezone.utc)
    sign = 1 if zone[0] == "+" else -1
    hours, minutes = int(zone[1:3]), int(zone[-2:])
    return moment.replace(tzinfo=timezone(sign * timedelta(hours=hours, minutes=minutes)))


def _parse_date(value):
    if not isinstance(value, str) or not value.strip():
        return None
    moment = _parse_time(value) if "T" in value else None
    if moment:
        return moment.date().isoformat()
    match = re.match(r"^(\d{4}-\d{2}-\d{2})", value.strip())
    return match.group(1) if match else None


def _iso_z(moment: datetime) -> str:
    return moment.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _write_trace_md(files, run_dir, trace, run_id):
    files.check_write(run_dir / "trace.md").write_text(
        trace.markdown(f"Trace of private run {run_id}") + f"\n<!-- {privacy.MARKER} -->\n", encoding="utf-8")


def latest_digest(private: "privacy.PrivateDir", run_id=None) -> Path:
    files = private.files()
    runs = files.check_read(private.runs)
    if run_id:
        target = files.check_read(runs / run_id / "digest.md")
        if not target.is_file():
            raise BrokenInput(f"the private run {run_id} has no digest")
        return target
    found = sorted(runs.glob("*/digest.md")) if runs.is_dir() else []
    if not found:
        raise BrokenInput("no private run has written a digest yet")
    return files.check_read(found[-1])
