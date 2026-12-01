"""JS4's memory: the versioned state file, S2's cumulative diff and S7's write
(CONTRACT.md v0.13 items 3-5, v0.14 items 3, 16, 17; PLAN.md v2.1 §0, S2, S7, §3, §4).

The state file is state/state_v<N>.json. It holds every (board, id) ever seen and never
removes one. Each entry records when and where it was first seen, its live flag (live, gone
or disputed), that flag's source and observation time, and its label (EVIDENCE_MATRIX §3:
supported, unchecked, list-only or disputed). The newest state is the highest N.

S2 (diff_board) compares one board's postings with that board's section, by (board, id):
- sealed ids are dropped in one step before any list is made, and no count of them is kept;
- an Ashby posting whose isListed is false is absent from the list: not new, not live, and
  not added to the seen state;
- fetched is the distinct unsealed listed ids; new is those not in the section; still live
  is those in it; gone is the ids the section held live that the full response no longer has;
- a board with no section is at its baseline: 0 new, and all its ids are saved;
- zero jobs on a board with saved ids is a failure (GATE.md v0.3 §4), and a response with
  fewer than half the ids the board held live is a suspected partial drop (PLAN.md §4): in
  both, and for any failed board, the section stays exactly as it was and nothing is new.

S7 (write_state) writes version N+1 only if N is still the newest version and the name
state_v<N+1>.json is still free. The name is claimed atomically (ToolLayer.create), so of two
writers that read the same version only the first succeeds; anything else is a stale write,
rejected with nothing merged and nothing overwritten.

Nothing here reads notes.md or compares it with the state (PREMORTEM.md §4).
"""

import json
import re
from dataclasses import dataclass, field

from .errors import RunError
from .policy import PolicyRefusal

STATE_FILE = re.compile(r"state_v([1-9][0-9]*)\.json")
FORMAT = "CONTRACT.md v0.13 item 4"
LIVE, GONE, DISPUTED = "live", "gone", "disputed"
SUPPORTED, UNCHECKED, LIST_ONLY = "supported", "unchecked", "list-only"
FLAGS = (LIVE, GONE, DISPUTED)
LABELS = (SUPPORTED, UNCHECKED, LIST_ONLY, DISPUTED)


class StateError(RunError):
    """The newest state file cannot be read or is not the v0.13 format: the run ends error."""


class StaleWrite(Exception):
    """CONTRACT v0.13 item 5: the version read is no longer the newest, or its successor's name is taken."""

    def __init__(self, read_version, file_version):
        self.read_version = read_version
        self.file_version = file_version
        self.line = f"stale write rejected: read version {read_version}, file at version {file_version}"
        super().__init__(self.line)


@dataclass
class State:
    version: int  # 0 when state/ holds no state file
    path: str
    boards: dict  # board key -> {id: entry}
    meta: dict = field(default_factory=dict)

    def section(self, board_key):
        """That board's entries, or None when it has no section (its next valid run is its baseline)."""
        return self.boards.get(board_key)

    def live_ids(self, board_key):
        return [i for i, entry in (self.boards.get(board_key) or {}).items() if entry["flag"] == LIVE]


# ---------------------------------------------------------------- reading

def versions(tools, state_dir):
    """{N: name} for every state_v<N>.json in state/. Other names are ignored."""
    found = {}
    for name in tools.list_dir(state_dir):
        match = STATE_FILE.fullmatch(name)
        if match:
            found[int(match.group(1))] = name
    return found


def newest_version(tools, state_dir):
    found = versions(tools, state_dir)
    return max(found) if found else 0


def _check_entry(board_key, posting_id, entry):
    where = f"{board_key} {posting_id}"
    if not isinstance(entry, dict):
        raise StateError(f"state entry {where} is not an object")
    if entry.get("flag") not in FLAGS:
        raise StateError(f"state entry {where} has flag {entry.get('flag')!r}, not one of {', '.join(FLAGS)}")
    if entry.get("label") not in LABELS:
        raise StateError(f"state entry {where} has label {entry.get('label')!r}, not one of {', '.join(LABELS)}")
    for key in ("first_seen", "source", "observed_at"):
        if not entry.get(key):
            raise StateError(f"state entry {where} has no {key}")


def load_state(tools, state_dir):
    """The newest state (S2's read). An unreadable or malformed newest file is a StateError."""
    found = versions(tools, state_dir)
    if not found:
        return State(0, None, {})
    version = max(found)
    path = f"{state_dir}/{found[version]}"
    try:
        data = json.loads(tools.read(path))
    except (OSError, ValueError) as exc:
        raise StateError(f"cannot read state file {path}: {exc}") from exc
    if not isinstance(data, dict) or data.get("version") != version or not isinstance(data.get("boards"), dict):
        raise StateError(f"{path} is not a v0.13 state file for version {version}")
    for board_key, section in data["boards"].items():
        if not isinstance(section, dict):
            raise StateError(f"{path}: section {board_key} is not an object of id -> entry")
        for posting_id, entry in section.items():
            _check_entry(board_key, posting_id, entry)
    meta = {k: v for k, v in data.items() if k != "boards"}
    return State(version, path, data["boards"], meta)


# ---------------------------------------------------------------- S2

def listed_ids(board_key, postings, sealed):
    """Distinct unsealed ids in body order, without any Ashby posting whose isListed is false.

    The sealed ids are dropped here, in the same step, and nothing counts them.
    """
    ids = []
    for posting in postings:
        if posting.get("isListed") is False:
            continue
        posting_id = posting["posting_id"]
        if (board_key, posting_id) not in sealed:
            ids.append(posting_id)
    return list(dict.fromkeys(ids))


@dataclass
class BoardDiff:
    board: str
    status: str  # "ok", "failed", "not completed" or "not attempted"
    baseline: bool = False
    held: bool = True  # the board's flags are held as they were
    fetched: int = 0
    new: list = field(default_factory=list)
    still_live: list = field(default_factory=list)
    gone: list = field(default_factory=list)
    listed: list = field(default_factory=list)  # every listed id, for S7
    source: dict = None  # {"file", "sha256", "at"} of the response the lists came from
    reason: str = ""


def diff_board(state, board_key, postings, sealed, source):
    """S2 for one board with a 200 response of the expected shape. postings: the adapter's output."""
    section = state.section(board_key)
    if not postings and section:
        reason = f"empty board: 0 jobs, {len(section)} ids saved before"  # GATE.md v0.3 §4, unchanged
        return BoardDiff(board_key, "failed", reason=reason, source=source)
    listed = listed_ids(board_key, postings, sealed)
    if section is None:
        return BoardDiff(board_key, "ok", baseline=True, held=False, fetched=len(listed), listed=listed, source=source)
    new = [i for i in listed if i not in section]
    still = [i for i in listed if i in section]
    live_before = state.live_ids(board_key)
    if 2 * len(listed) < len(live_before):
        # PLAN.md v2.1 §0, §4 (Prasad, 2026-11-27): a failed board throughout. Its section stays
        # exactly as it was, nothing is listed as new, and its new ids wait for the first full
        # response, so they are still never new twice. The response is saved as evidence by S1.
        reason = f"suspected partial drop: {len(listed)} jobs returned, {len(live_before)} ids live before"
        return BoardDiff(board_key, "failed", held=True, source=source, reason=reason)
    present = set(listed)
    gone = [i for i in live_before if i not in present]
    return BoardDiff(board_key, "ok", held=False, fetched=len(listed), new=new, still_live=still, gone=gone,
                     listed=listed, source=source)


# ---------------------------------------------------------------- S7

def default_label(board_key):
    """The label a flag carries when S5 did not check it: Ashby has no lookup (v0.13 item 3)."""
    return LIST_ONLY if board_key.startswith("ashby:") else UNCHECKED


def _observation(source):
    return {"file": source["file"], "sha256": source["sha256"]}


def next_state(state, diffs, run, written_at, checks=None, report_file=None):
    """The state S7 would write: version N+1, cumulative, nothing removed.

    diffs: S2's BoardDiff per board this run. A board whose flags are held (failed, or a
    suspected partial drop) keeps its section exactly as it was. A board with a full valid response sets every
    id it lists to live and every id it held live and no longer lists to gone, with this
    response as source and its fetch time as the observation time. checks: S5's liveness results
    by (board, id), as {"label", "evidence"}; a disputed result holds the flag as it was and marks
    it disputed with both sources (PLAN.md v2.1 §4). Boards absent from diffs are unchanged.
    run is the run's name, which is its report's file name (Prasad, 2026-11-27), so a state
    version whose report was never written can be found; report_file is that report's path.
    """
    checks = checks or {}
    boards = {key: {i: dict(entry) for i, entry in section.items()} for key, section in state.boards.items()}
    for diff in diffs:
        if diff.source is None or diff.held or (diff.baseline and not diff.listed):
            continue  # held, or a baseline with no ids, which saves no section (CONTRACT v0.7 item 6)
        section = boards.setdefault(diff.board, {})
        seen_at = {"file": diff.source["file"], "sha256": diff.source["sha256"], "at": diff.source["at"]}
        for posting_id in diff.listed:
            entry = section.setdefault(posting_id, {"first_seen": seen_at})
            entry.update(flag=LIVE, source=_observation(diff.source), observed_at=diff.source["at"],
                         label=default_label(diff.board))
            entry.pop("held_flag", None)
            entry.pop("dispute", None)
        for posting_id in diff.gone:
            section[posting_id].update(flag=GONE, source=_observation(diff.source), observed_at=diff.source["at"],
                                       label=default_label(diff.board))
            section[posting_id].pop("held_flag", None)
            section[posting_id].pop("dispute", None)
    for (board_key, posting_id), result in checks.items():
        entry = boards.get(board_key, {}).get(posting_id)
        if entry is None:
            raise ValueError(f"S5 checked {board_key} {posting_id}, which is not in the state")
        label = result["label"]
        if label not in LABELS:
            raise ValueError(f"S5 label {label!r} is not one of {', '.join(LABELS)}")
        if label == DISPUTED:
            # Both sources: this run's list observation and the lookup; the flag is held as it was.
            listed = {"flag": entry["flag"], "source": entry.get("source"), "observed_at": entry.get("observed_at")}
            prior = state.boards.get(board_key, {}).get(posting_id)
            held = dict(prior) if prior else dict(entry)
            entry.clear()
            entry.update(held)
            entry.update(held_flag=held.get("held_flag", held["flag"]), flag=DISPUTED, label=DISPUTED,
                         dispute={"list": listed, "lookup": result.get("evidence")})
        else:
            entry["label"] = label
            if result.get("evidence"):
                entry["lookup"] = result["evidence"]
    return {"format": FORMAT, "version": state.version + 1, "built_from": state.version, "run": run,
            "report_file": report_file, "written_at": written_at, "boards": {key: dict(sorted(section.items())) for key, section in sorted(boards.items())}}


def state_path(state_dir, version):
    return f"{state_dir}/state_v{version}.json"


def write_state(tools, state_dir, read_version, data):
    """S7's write (CONTRACT v0.13 item 5). Returns the path written, or raises StaleWrite."""
    newest = newest_version(tools, state_dir)
    if newest != read_version:
        raise StaleWrite(read_version, newest)
    if data.get("version") != read_version + 1:
        raise ValueError(f"the state to write is version {data.get('version')}, not {read_version + 1}")
    path = state_path(state_dir, read_version + 1)
    try:
        tools.create(path, json.dumps(data, indent=2, sort_keys=False) + "\n")
    except (FileExistsError, PolicyRefusal) as exc:
        if isinstance(exc, PolicyRefusal) and "already exists" not in str(exc):
            raise
        raise StaleWrite(read_version, newest_version(tools, state_dir)) from exc
    return path
