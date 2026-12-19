"""A JS4 run (PLAN.md v1.0): one watcher over its own board list, in nine steps.

S1 reads the inputs and each memory once; S2 fetches through GATE.md's allow-list; S3 compares each answer with the
memory version read; S4 applies FILTER.md v1.1; S5 writes the summary and its claims; S6 starts the independent
checker as a separate process; S7 adds the notes, only if every blocking claim passed and any approval needed was
given; S8 creates each verified board's next memory version; S9 writes the report, exit first. Notes and memory are
created by the revision rule in job_agent/memory.py. No step calls a model.
"""

from __future__ import annotations

import gzip
import hashlib
import json
import re
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from . import evidence, fetch, gate, loop, memory, plan, policy
from . import filter as flt
from .errors import BrokenInput, Refused
from .trace import Trace, _cell

REPO = Path(__file__).resolve().parent.parent
BOARD_LISTS = {"W1": REPO / "boards" / "w1.json", "W2": REPO / "boards" / "w2.json"}
CHECKER = REPO / "tools" / "check_claims.py"
FILTER_MD = REPO / "FILTER.md"
PERSONA = REPO / "persona" / "jane-doe.json"
HISTORY = REPO / "runs"

# The summary's own reading of status lines and pay (the checker has its own, PLAN.md's evidence matrix).
STATUS_WORDS = ("sponsor", "citizen", "u.s. person", "us person", "clearance", "green card", "permanent resident")
PAY_WORDS = ("salary", "base pay", "pay range", "compensation", "pay")
_AMOUNT = re.compile(r"\$\s?(\d[\d,]*(?:\.\d+)?)\s*([kKmM](?![a-zA-Z]))?")
CATEGORY = {"preferred": "preferred", "other_us": "other US", "unclear": "cannot tell", "outside_us": "outside US"}


def files_policy(repo: Path = REPO) -> policy.Files:
    """GATE.md's permission policy with PLAN.md's widening: FILTER.md and the watchers' board lists may be read."""
    return policy.Files(repo, write_roots=["runs", "state"],
                        read_roots=["persona", "prompts", "boards.json", "boards", "state", "runs", "FILTER.md"])


def run_id_for(started: datetime, worker: str) -> str:
    return started.astimezone(timezone.utc).strftime("%Y-%m-%dT%H%M%S.%fZ") + f"-{worker}"


def section7(path: Path, version: str) -> tuple:
    """(the JSON text of this FILTER.md version's Section 7, its SHA-256)."""
    text = Path(path).read_text(encoding="utf-8")
    for heading in re.finditer(r"^## Section 7[^\n]*\n", text, re.M):
        match = re.search(r"```json\n(.*?)\n```", text[heading.end():], re.S)
        if match and json.loads(match.group(1)).get("version") == version:
            return match.group(1), hashlib.sha256(match.group(1).encode("utf-8")).hexdigest()
    raise BrokenInput(f"{Path(path).name} has no Section 7 for version {version}")


def _flat(text: str) -> str:
    return " ".join(str(text).split())


def status_sentences(text: str, rules: dict) -> list:
    """Every sentence about status, sponsorship or export control, word for word (whitespace collapsed)."""
    sentences, _ = flt.split_sentences(text or "", rules.get("splitter_keeps", ()))
    phrases = [p.lower() for p in rules["status_us_person_phrases"] + rules["status_sponsorship_phrases"]]
    phrases.append(rules["caution_phrase"].lower())
    out = []
    for sentence in sentences:
        flat = _flat(sentence)
        low = flat.lower()
        if (any(p in low for p in phrases) or any(w in low for w in STATUS_WORDS)) and flat not in out:
            out.append(flat)
    return out


def r5_phrases_found(text: str, rules: dict) -> bool:
    low = _flat(text).lower()
    return any(p.lower() in low for p in rules["status_us_person_phrases"] + rules["status_sponsorship_phrases"])


def _amounts(text: str) -> list:
    out = []
    for match in _AMOUNT.finditer(text):
        number = float(match.group(1).replace(",", ""))
        unit = (match.group(2) or "").lower()
        number *= 1000 if unit == "k" else 1_000_000 if unit == "m" else 1
        out.append(int(round(number)))
    return out


def pay_claim(text: str, rules: dict):
    """The posting's pay sentence and its two amounts, or None. A pay word and two amounts of at least 1,000 are
    needed, so a dollar sentence that is not pay ("a $5.8B valuation") is never taken for pay. A line of amounts
    right after a pay heading ("Estimated Annual Pay Range") is read together with that heading."""
    sentences, _ = flt.split_sentences(text or "", rules.get("splitter_keeps", ()))
    for sentence in sentences:
        flat = _flat(sentence)
        amounts = [a for a in _amounts(flat) if a >= 1000]
        if len(amounts) >= 2 and any(w in flat.lower() for w in PAY_WORDS):
            return {"sentence": flat, "amounts": amounts[:2], "currency": "USD"}
    lines = [_flat(line) for line in (text or "").splitlines()]
    for index, line in enumerate(lines):
        amounts = [a for a in _amounts(line) if a >= 1000]
        if len(amounts) >= 2 and index > 0 and any(w in lines[index - 1].lower() for w in PAY_WORDS):
            return {"sentence": f"{lines[index - 1]} {line}", "amounts": amounts[:2], "currency": "USD"}
    return None


def location_claim(record: dict, posting: dict, profile: dict) -> dict:
    rule = next((r for r in record["rules"] if r["rule"] == "R2"), None)
    if rule is None:
        return {"category": "cannot tell", "places": []}
    places = [p for p in (rule.get("quote") or "").split("; ") if p]
    category = CATEGORY.get(rule.get("category"), "cannot tell")
    remote = set(profile["preferences"].get("remote_locations") or [])
    if category == "preferred" and places and all(p in remote for p in places):
        category = "US remote"
    return {"category": category, "places": places}


def search(*, worker: str, files: policy.Files, state_root: Path, runs_root: Path, live: bool, label: str = None,
           approve: str = None, changed: str = None, replay: Path = None, pause: float = 0, budgets=None,
           notes_budget: int = plan.NOTES_PER_RUN, lists: dict = None, persona: Path = PERSONA,
           filter_md: Path = FILTER_MD, history_root: Path = HISTORY, checker: list = None, get=fetch.get_board,
           now=None, monotonic=time.monotonic, sleep=time.sleep, say=print) -> dict:
    if worker not in plan.WORKERS:
        raise BrokenInput(f"unknown worker {worker!r}; PLAN.md names {', '.join(plan.WORKERS)}")
    if live and (replay is not None or pause):
        raise Refused("refused: a replay or a staged pause needs its own --state and --runs, never the live ones")
    if not live and not label:
        raise Refused("refused: a run in its own folders needs --label saying what it is (staged, seeded, planted ...)")
    if pause and not 0 < pause <= plan.MAX_PAUSE_SECONDS:
        raise Refused(f"refused: a staged pause is at most {plan.MAX_PAUSE_SECONDS} seconds")
    if not 0 <= notes_budget <= plan.NOTES_PER_RUN:
        raise Refused(f"refused: the notes budget is at most {plan.NOTES_PER_RUN} (PLAN.md); a flag can only lower it")
    lists = lists or BOARD_LISTS
    budgets = budgets or gate.Budgets()
    now = now or (lambda: datetime.now(timezone.utc))
    clock_start = monotonic()

    # S1: the inputs and the memory, each read once.
    boards, repeats, over = loop.read_board_list(files.check_read(lists[worker]), budgets)
    other = next(w for w in plan.WORKERS if w != worker)
    others, other_repeats, other_over = loop.read_board_list(files.check_read(lists[other]), gate.Budgets())
    mine = {(b.system, b.name.lower()) for b in boards + repeats + over}
    theirs = {(b.system, b.name.lower()) for b in others + other_repeats + other_over}
    if mine & theirs:
        raise BrokenInput("the two board lists share " + ", ".join(f"{s}/{n}" for s, n in sorted(mine & theirs))
                          + "; two watchers must never write the same memory")
    if files.check_read(Path(state_root) / "seen.json").exists():
        raise BrokenInput("state/seen.json (JS1's memory of the OpenAI board) exists; JS4 keeps one memory per board")
    profile = flt.load_profile(files.check_read(persona))
    rules = flt.load_rules(files.check_read(filter_md), version=plan.FILTER_VERSION)
    section7_sha = section7(filter_md, plan.FILTER_VERSION)[1]
    reads = {b.key: memory.read_memory(state_root, b.system, b.name, files) for b in boards}
    notes_read = memory.read_notes(state_root, files)
    needs_approval = [key for key, read in reads.items() if read.version == 0 and read.data is not None]
    if replay is not None:
        get = loop.ReplayGet(files.check_read(replay), files)
    source = "live" if replay is None else f"replay of {files.shown(replay)}"
    if label:
        source = f"{label}: {source}"

    started = now()
    run_id = run_id_for(started, worker)
    run_dir = files.check_write(Path(runs_root) / run_id)
    try:
        run_dir.mkdir(parents=True, exist_ok=False)
    except FileExistsError:
        raise Refused(f"refused: {files.shown(run_dir)} already exists, and a saved run is never overwritten") from None
    trace = Trace(files.check_write(run_dir / "trace.jsonl"), now)
    code_sha = evidence.code_fingerprint()
    trace.add("run_start", run_id=run_id, worker=worker, source=source, plan_version=plan.PLAN_VERSION,
              budgets={**budgets.as_dict(), "claude_calls": plan.CLAUDE_CALLS, "notes": notes_budget,
                       "checker_seconds": plan.CHECKER_SECONDS},
              code_sha256=code_sha, git_head=evidence.git_head(), pause_before_write=pause or None)
    for key, read in reads.items():
        trace.add("memory_read", board=key, version=read.version,
                  file=files.shown(read.path) if read.data is not None else None, sha256=read.sha256)
    trace.add("notes_read", version=notes_read.version, file=files.shown(notes_read.path), sha256=notes_read.sha256)
    trace.add("filter", filter_version=plan.FILTER_VERSION, section7_sha256=section7_sha)
    trace.add("approval_needed", boards=needs_approval, given=bool(approve), reason=approve or None)
    leftover = memory.leftovers(state_root)
    trace.add("leftovers", files=leftover, why="temporary files a stopped run left in state/; nothing reads them, "
              "and a JS4 run never removes a file there (PLAN.md v1.1)")
    context = {"run_id": run_id, "started": started, "worker": worker, "source": source, "run_dir": run_dir, "trace": trace,
               "files": files, "state_root": Path(state_root), "runs_root": Path(runs_root), "live": live,
               "replay": replay, "approve": approve, "changed": changed, "pause": pause, "sleep": sleep, "now": now,
               "budgets": budgets, "notes_budget": notes_budget, "boards": boards, "over": over, "reads": reads,
               "notes_read": notes_read, "needs_approval": needs_approval, "leftovers": leftover, "profile": profile, "rules": rules,
               "section7_sha": section7_sha, "history_root": Path(history_root), "checker": checker,
               "code_sha": code_sha, "monotonic": monotonic, "clock_start": clock_start, "get": get,
               "outcome": {"stale": [], "evidence": [], "budget": [], "error": None, "written": {}}}
    try:
        _steps(context)
    except (BrokenInput, Refused) as exc:
        context["outcome"]["error"] = (gate.REFUSED_CODE if isinstance(exc, Refused) else gate.BROKEN_INPUT_CODE,
                                       str(exc))
    report = _report(context)
    for line in _screen(report):
        say(line)
    return report


def _steps(c: dict) -> None:
    files, trace, run_dir, boards, out = c["files"], c["trace"], c["run_dir"], c["boards"], c["outcome"]
    monotonic, budgets = c["monotonic"], c["budgets"]
    elapsed = lambda: monotonic() - c["clock_start"]  # noqa: E731

    # S2: fetch.
    if c["over"]:
        out["budget"].append(f"boards budget: not visited: {', '.join(b.key for b in c['over'])}")
    ledger = loop.Ledger(budgets.requests)
    stopped = None
    for board in boards:
        if stopped:
            board.reason = f"not visited: {stopped}"
        else:
            try:
                loop._visit(board, files, run_dir, ledger, c["get"], trace, budgets, elapsed, c["sleep"], monotonic,
                            c["source"])
            except loop.BudgetStop as stop:
                stopped = str(stop)
                board.reason = f"not visited: {stop}" if not board.attempts else f"stopped: {stop}"
                if board.attempts:
                    board.status = "unverified"
                out["budget"].append(f"{stop.budget} budget: {stop}")
        trace.add("board_status", board=board.key, status=board.status, reason=board.reason,
                  attempt=board.attempts[-1]["attempt"] if board.status == "read" else None)
    read = [b for b in boards if b.status == "read"]
    c["answers"] = {b.key: b.attempts[-1]["sha256"] for b in read}
    raw = {b.key: _raw_jobs(run_dir, b) for b in read}

    # A refused run is not tried again unchanged.
    last = _last_report(c["runs_root"], c["worker"], c["run_id"], files)
    if last and last["exit"]["status"] == plan.REFUSED_EVIDENCE and last.get("answers") == c["answers"] \
            and last.get("code_sha256") == c["code_sha"]:
        if c["changed"]:
            trace.add("changed", what=c["changed"], since=last["run_id"])
        else:
            why = (f"unchanged since the refused run {last['run_id']}: the same answers and the same code; "
                   "--changed must say what changed")
            trace.add("unchanged", since=last["run_id"], why=why)
            out["evidence"].append(why)
            return

    # S3: the diff against the memory version read.
    diffs = {}
    for board in read:
        view = memory.view(c["reads"][board.key])
        board.view = view
        listed, ids = [], set()
        for posting in board.postings:
            posting_id = str(posting["id"])
            if posting_id not in ids:
                ids.add(posting_id)
                listed.append(posting_id)
        new = [] if view["baseline"] else [i for i in listed if i not in view["seen"]]
        gone = [] if view["baseline"] else [i for i in view["listed"] if i not in ids]
        diffs[board.key] = {"memory_version": c["reads"][board.key].version, "baseline": view["baseline"],
                            "new": new, "gone": gone, "listed": listed}
        trace.add("diff", board=board.key, memory_version=c["reads"][board.key].version, baseline=view["baseline"],
                  new=len(new), gone=len(gone))
    _write_json(files, run_dir / "diff.json", {"boards": diffs})

    # S4: FILTER.md v1.1 on every posting read.
    records = []
    for board in read:
        for posting in board.postings:
            record = flt.judge(posting, c["profile"], c["rules"], board.key)
            records.append({"board": board.key, "id": str(record["id"]), "title": record["title"],
                            "fate": record["fate"], "failed_rules": record["failed_rules"], "score": record["score"],
                            "cautions": record["cautions"],
                            "rules": [{"rule": r["rule"], "result": r["result"], "quote": r["quote"],
                                       "category": r.get("category")} for r in record["rules"]]})
    _write_json(files, run_dir / "verdicts.json", {"filter_version": plan.FILTER_VERSION,
                                                    "section7_sha256": c["section7_sha"], "records": records})

    # S5: the summary and its claims.
    summary = _summary(c, boards, read, diffs, records, raw)
    _write_json(files, run_dir / "summary.json", summary)
    files.check_write(run_dir / "summary.md").write_text(_summary_md(summary), encoding="utf-8")
    trace.add("summary", files=["summary.json", "summary.md"], claims=len(summary["claims"]),
              gone=len(summary["gone"]))
    c["summary"], c["records"], c["diffs"] = summary, records, diffs

    # S6: the independent checker.
    evidence_data = _check(c)
    if evidence_data is None:
        return
    c["evidence"] = evidence_data
    if evidence_data.get("blocking_failed") or evidence_data.get("blocking_not_checked"):
        out["evidence"].append(f"{evidence_data.get('blocking_failed', 0)} blocking claim(s) failed and "
                               f"{evidence_data.get('blocking_not_checked', 0)} could not be checked")
        return
    if out["budget"]:
        return  # budget-exhausted: nothing is written to state/

    # S7: the notes, only now; the approval comes before the first write to state/.
    if c["needs_approval"] and not c["approve"]:
        raise Refused("refused: needs approval: the first new-format memory version of " + ", ".join(
            c["needs_approval"]) + " moves a board's memory from schema 2; pass --approve \"<reason>\". The fetch and "
            "the checks have run; nothing in state/ was changed")
    if not _notes(c, read, diffs, records):
        return

    # S8: the next memory version of each verified board, in the same order every run.
    _remember(c, read)


def _raw_jobs(run_dir: Path, board) -> dict:
    """{posting id: the board's own job} from the saved answer, for fields the reader does not keep (Ashby's isListed)."""
    path = run_dir / "boards" / board.key / board.attempts[-1]["file"]
    data = json.loads(gzip.decompress(path.read_bytes()).decode("utf-8"))
    jobs = data if board.system == "lever" else data.get("jobs") or []
    return {str(job.get("id")): job for job in jobs if isinstance(job, dict)}


def _summary(c, boards, read, diffs, records, raw) -> dict:
    by_key = {(r["board"], r["id"]): r for r in records}
    postings = {(b.key, str(p["id"])): p for b in read for p in b.postings}
    out_boards, claims, gone = [], [], []
    for board in boards:
        mem = c["reads"][board.key]
        entry = {"board": board.key, "status": board.status, "reason": board.reason,
                 "answer_sha256": board.attempts[-1].get("sha256") if board.attempts else None,
                 "memory_version_read": mem.version, "memory_sha256_read": mem.sha256, "counts": None}
        if board.status == "read":
            mine = [r for r in records if r["board"] == board.key]
            d = diffs[board.key]
            entry["counts"] = {"postings": len(board.postings), "new": len(d["new"]), "gone": len(d["gone"]),
                               "kept": sum(1 for r in mine if r["fate"] == "kept"),
                               "rejected": sum(1 for r in mine if r["fate"] == "rejected"),
                               "cannot_tell": sum(1 for r in mine if r["fate"] == "cannot_tell")}
            listed_on = None
            if c["replay"] is not None:
                listed_on = (board.attempts[-1].get("received_at") or "")[:10] or None
            for posting_id in d["new"]:
                record = by_key[(board.key, posting_id)]
                if record["fate"] != "kept":
                    continue
                posting = postings[(board.key, posting_id)]
                text = posting.get("descriptionPlain") or ""
                claim = {"board": board.key, "posting_id": posting_id, "title": record["title"], "new": True}
                if c["replay"] is None:
                    claim["live"] = raw[board.key].get(posting_id, {}).get("isListed", True) is not False
                else:
                    claim["listed_on"] = listed_on
                claim["location"] = location_claim(record, posting, c["profile"])
                claim["work_authorization"] = {"sentences": status_sentences(text, c["rules"]),
                                               "r5_phrases_found": r5_phrases_found(text, c["rules"])}
                claim["pay"] = pay_claim(text, c["rules"])
                claims.append(claim)
            for posting_id in d["gone"]:
                gone.append({"board": board.key, "posting_id": posting_id,
                             "title": board.view["titles"].get(posting_id, ""),
                             "last_seen_run": board.view["last_run_id"]})
        out_boards.append(entry)
    return {"run_id": c["run_id"], "worker": c["worker"], "source": c["source"], "boards": out_boards,
            "claims": claims, "gone": gone}


def _summary_md(summary: dict) -> str:
    lines = [f"# Summary of run {summary['run_id']} ({summary['worker']})", "", f"Source: {_cell(summary['source'])}", "",
             "| Board | Status | Memory read | Postings | New | Gone | Kept | Rejected | I cannot tell |",
             "|---|---|---:|---:|---:|---:|---:|---:|---:|"]
    for board in summary["boards"]:
        counts = board["counts"] or {}
        lines.append(f"| {board['board']} | {_cell(board['status'])} | v{board['memory_version_read']} | "
                     + " | ".join(str(counts.get(k, "")) for k in ("postings", "new", "gone", "kept", "rejected",
                                                                    "cannot_tell")) + " |")
    lines += ["", "## New kept postings", ""]
    if summary["claims"]:
        lines += ["| Board | Title | Live | Location | Work authorization | Pay |", "|---|---|---|---|---|---|"]
        for claim in summary["claims"]:
            live = claim.get("live", f"listed on {claim.get('listed_on')}")
            wa = "; ".join(claim["work_authorization"]["sentences"]) or "none of R5's phrases found"
            pay = claim["pay"]["sentence"] if claim["pay"] else "not stated"
            lines.append(f"| {claim['board']} | {_cell(claim['title'])} | {live} | {claim['location']['category']} "
                         f"({_cell('; '.join(claim['location']['places']))}) | {_cell(wa)} | {_cell(pay)} |")
    else:
        lines.append("None.")
    lines += ["", f"## Gone since the memory read ({len(summary['gone'])})", ""]
    for item in summary["gone"]:
        lines.append(f"- {item['board']} `{item['posting_id']}`: {_cell(item['title'])} (last listed in "
                     f"{item['last_seen_run']})")
    return "\n".join(lines) + "\n"


def _check(c: dict):
    """S6: run the checker as its own process; None when it gave no usable result (refused-evidence)."""
    files, trace, run_dir, out = c["files"], c["trace"], c["run_dir"], c["outcome"]
    command = list(c["checker"] or [sys.executable, "-I", str(CHECKER)]) + [str(run_dir), "--state",
                                                                            str(c["state_root"])]
    began = c["monotonic"]()
    try:
        done = subprocess.run(command, capture_output=True, timeout=plan.CHECKER_SECONDS, cwd=str(files.repo))
        output, code = done.stdout, done.returncode
    except subprocess.TimeoutExpired:
        output, code = b"", None
    seconds = round(c["monotonic"]() - began, 2)
    checker_file = Path(command[2]) if len(command) > 2 and str(command[2]).endswith(".py") else None
    trace.add("checker", command=[files.shown(Path(x)) if str(x).startswith(str(files.repo)) else str(x)
                                  for x in command],
              checker_sha256=hashlib.sha256(checker_file.read_bytes()).hexdigest() if checker_file and
              checker_file.exists() else None,
              exit=code, output_sha256=hashlib.sha256(output).hexdigest(), seconds=seconds)
    try:
        data = json.loads(output.decode("utf-8"))
    except (UnicodeDecodeError, ValueError):
        data = None
    if code is None:
        out["evidence"].append(f"the checker did not finish within {plan.CHECKER_SECONDS} seconds")
        return None
    if data is None or code not in (0, 1) or not isinstance(data.get("results"), list):
        out["evidence"].append(f"the checker gave no usable result (exit {code})")
        return None
    files.check_write(run_dir / "evidence.json").write_bytes(output)
    files.check_write(run_dir / "evidence.md").write_text(_evidence_md(data), encoding="utf-8")
    return data


def _evidence_md(data: dict) -> str:
    lines = [f"# Evidence for run {data.get('run_id')}", "",
             f"Blocking claims failed: {data.get('blocking_failed', 0)}; not checked: "
             f"{data.get('blocking_not_checked', 0)}.", "",
             "| Claim | Board | Posting | Result | Blocking | Why |", "|---|---|---|---|---|---|"]
    for r in data["results"]:
        lines.append(f"| {_cell(str(r.get('claim')))} | {r.get('board') or ''} | {r.get('posting_id') or ''} | "
                     f"{r.get('result')} | {'yes' if r.get('blocking') else 'no'} | {_cell(str(r.get('why') or ''))} |")
    return "\n".join(lines) + "\n"


def _notes(c, read, diffs, records) -> bool:
    """S7. True when this run's notes are in the notes (or none were due); False when refused or over budget."""
    files, trace, out = c["files"], c["trace"], c["outcome"]
    fates = {(r["board"], r["id"]): r for r in records}
    entries = []
    for board in read:
        version = c["reads"][board.key].version
        source = f"memory v{version} and answer {c['answers'][board.key]}"
        for posting_id in diffs[board.key]["new"]:
            record = fates[(board.key, posting_id)]
            kind = {"kept": "new kept", "cannot_tell": "new cannot tell"}.get(record["fate"])
            if kind:
                entries.append(_note(board.key, posting_id, kind, "", c, source, record["title"]))
        for posting_id in diffs[board.key]["gone"]:
            entries.append(_note(board.key, posting_id, "gone", board.view["last_run_id"] or "", c, source,
                                 board.view["titles"].get(posting_id, "")))
    current = c["notes_read"]
    for attempt in range(1 + plan.NOTES_REREADS):
        data, added = memory.next_notes(current, entries, c["run_id"], _iso(c["now"]()))
        if len(added) > c["notes_budget"]:
            out["budget"].append(f"notes budget: {len(added)} new notes, {c['notes_budget']} allowed; none written")
            trace.add("budget_stop", budget="notes", wanted=len(added), allowed=c["notes_budget"])
            return False
        if not added:
            trace.add("notes_write", version=None, added=0, why="every note of this run is already in the notes")
            return True
        path = memory.path_for(c["state_root"], memory.NOTES_STEM, data["version"])
        try:
            sha = memory.create(path, data, files, c["pause"], c["sleep"])
        except memory.StaleWrite as exc:
            trace.add("notes_write", refused=data["version"], why=str(exc), attempt=attempt + 1)
            if attempt < plan.NOTES_REREADS:
                current = memory.read_notes(c["state_root"], files)
                trace.add("notes_read", version=current.version, file=files.shown(current.path),
                          sha256=current.sha256, why="re-read after a refused write")
                continue
            out["stale"].append(f"the notes: {exc}")
            return False
        trace.add("notes_write", version=data["version"], added=len(added), sha256=sha, file=files.shown(path))
        out["written"]["notes"] = data["version"]
        return True
    return False


def _note(board, posting_id, kind, last_seen_run, c, source, title) -> dict:
    return {"key": memory.note_key(board, posting_id, kind, last_seen_run), "board": board, "posting_id": posting_id,
            "kind": kind, "last_seen_run": last_seen_run, "run": c["run_id"], "worker": c["worker"],
            "source": source, "quoted": {"title": title or ""}}


def _remember(c, read) -> None:
    """S8, board by board in key order; the first refusal stops the rest."""
    files, trace, out = c["files"], c["trace"], c["outcome"]
    for board in sorted(read, key=lambda b: b.key):
        mem = c["reads"][board.key]
        rebuilt = memory.rebuild_first_seen(mem, board.system, board.name, c["history_root"], files)
        info = {"run_id": c["run_id"], "started_at": _iso(c["started"]), "written_at": _iso(c["now"]()),
                "answer_sha256": c["answers"][board.key], "source": c["source"]}
        new = memory.next_memory(mem, board.system, board.name, info, board.postings, rebuilt)
        problems = memory.losses(mem, new)
        if problems:
            raise Refused(f"refused: version {new['version']} of {board.key} would lose memory: "
                          + "; ".join(problems))
        if mem.version == 0 and mem.data is not None:
            labels = [e["label"] for e in new["seen"].values()]
            trace.add("approval", board=board.key, reason=c["approve"], covers="schema 2 (version 0) to schema 3 "
                      "(version 1)", seen_ids=len(labels),
                      rebuilt=sum(1 for label in labels if label.startswith("rebuilt from")),
                      carried=sum(1 for label in labels if label == memory.CARRIED),
                      from_this_answer=sum(1 for label in labels if label == "answer"),
                      pending_claude_not_carried=len(mem.data.get("pending_claude") or []))
        path = memory.path_for(c["state_root"], memory.stem(board.system, board.name), new["version"])
        try:
            sha = memory.create(path, new, files, c["pause"], c["sleep"])
        except memory.StaleWrite as exc:
            trace.add("memory_write", board=board.key, refused=new["version"], why=str(exc))
            out["stale"].append(f"{board.key}: {exc}")
            return
        trace.add("memory_write", board=board.key, version=new["version"], sha256=sha, file=files.shown(path))
        out["written"].setdefault("memory", {})[board.key] = new["version"]


def _status(c) -> tuple:
    out, boards = c["outcome"], c["boards"]
    if out["error"]:
        return plan.ERROR, out["error"][0], [out["error"][1]]
    reasons = out["stale"] + out["evidence"] + out["budget"]
    reasons += [f"{b.key} unverified: {b.reason}" for b in boards if b.status == "unverified"]
    if out["stale"]:
        status = plan.REFUSED_STALE
    elif out["evidence"]:
        status = plan.REFUSED_EVIDENCE
    elif out["budget"]:
        status = plan.BUDGET_EXHAUSTED
    elif any(b.status != "read" for b in boards):
        status = plan.INCOMPLETE
    else:
        status = plan.FINISHED
    return status, plan.EXIT_CODES[status], reasons


def _report(c) -> dict:
    """S9: the report, exit first, then what was written and what was not."""
    files, trace, run_dir, out = c["files"], c["trace"], c["run_dir"], c["outcome"]
    status, code, reasons = _status(c)
    evidence_data = c.get("evidence") or {}
    report = {"run_id": c["run_id"], "worker": c["worker"], "source": c["source"], "plan_version": plan.PLAN_VERSION,
              "exit": {"status": status, "code": code, "reasons": reasons}, "exit_code": code,
              "boards": [{"board": b.key, "status": b.status, "reason": b.reason,
                          "memory_version_read": c["reads"][b.key].version} for b in c["boards"]],
              "answers": c.get("answers", {}), "code_sha256": c["code_sha"],
              "written": out["written"], "leftover_temporary_files": c["leftovers"],
              "evidence": {"blocking_failed": evidence_data.get("blocking_failed"),
                           "blocking_not_checked": evidence_data.get("blocking_not_checked")}}
    _write_json(files, run_dir / "report.json", report)
    written = out["written"]
    memory_line = ", ".join(f"{k} v{v}" for k, v in sorted((written.get("memory") or {}).items())) or "none"
    md = [f"Exit: {status} (code {code})." + (" " + " ".join(_cell(r) for r in reasons) if reasons else ""), "",
          f"# Run {c['run_id']} ({c['worker']})", "", f"- Source: {_cell(c['source'])}",
          f"- Notes written: {'version ' + str(written['notes']) if written.get('notes') is not None else 'none'}",
          f"- Memory written: {memory_line}",
          "- Temporary files a stopped run left in `state/` (nothing reads them; not removed): "
          + (", ".join(f"`{name}`" for name in c["leftovers"]) or "none")]
    for b in c["boards"]:
        md.append(f"- {b.key}: {b.status}{' (' + _cell(b.reason) + ')' if b.reason else ''}")
    files.check_write(run_dir / "report.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    trace.add("exit", status=status, code=code, reasons=reasons)
    files.check_write(run_dir / "trace.md").write_text(trace.markdown(f"Trace of run {c['run_id']}"),
                                                       encoding="utf-8")
    return report


def _screen(report: dict) -> list:
    lines = [f"Exit: {report['exit']['status']} (code {report['exit']['code']})."]
    lines += [f"  {r}" for r in report["exit"]["reasons"]]
    lines.append(f"Run {report['run_id']}: notes {report['written'].get('notes', 'none')}, memory "
                 f"{report['written'].get('memory', 'none')}.")
    if report.get("leftover_temporary_files"):
        lines.append("Temporary files a stopped run left in state/ (not removed): "
                     + ", ".join(report["leftover_temporary_files"]))
    return lines


def _last_report(runs_root: Path, worker: str, run_id: str, files):
    """The newest earlier run of this worker that has a report, or None."""
    runs = sorted(p for p in Path(runs_root).glob(f"*-{worker}") if p.is_dir() and p.name < run_id)
    for path in reversed(runs):
        report = path / "report.json"
        if report.exists():
            return json.loads(files.check_read(report).read_text(encoding="utf-8"))
    return None


def _write_json(files, path: Path, data) -> None:
    files.check_write(path).write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


def _iso(moment: datetime) -> str:
    return moment.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
