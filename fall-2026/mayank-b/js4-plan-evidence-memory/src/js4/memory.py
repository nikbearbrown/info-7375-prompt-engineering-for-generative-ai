"""What the memory holds and how a watcher's facts are merged into it (PLAN.md §4). Pure functions.

memory body = {"boards": {board: {"last_ok_fetch": fact}}, "postings": {"<board>/<id>": {"board", "id", "facts": {field: fact}}}}
fact        = {"value": ..., "source": {"kind", "run", ...}, "observed_at": "<UTC ISO>"}

Source kinds (every remembered fact says where it came from):
  board-list            the posting was in a live board-list response (raw file + SHA-256)
  board-list-REPLAYED   the same, from a response saved by an earlier run and replayed (day 1)
  detail-get            Greenhouse per-posting GET (HTTP status)
  list-recheck          Ashby: a second list fetch (NOT independent of board-list)
  claude-claim-checked  a Claude Haiku claim that passed the S7 check (claim id + check verdict)
  human                 written by Mayank
"""
from __future__ import annotations

import copy

SOURCE_KINDS = ("board-list", "board-list-REPLAYED", "detail-get", "list-recheck", "claude-claim-checked", "human")
STATUS = ("listed", "gone", "missing-unconfirmed")
KEEP_EARLIEST = ("first_seen",)


def empty() -> dict:
    return {"boards": {}, "postings": {}}


def fact(value, source: dict, observed_at: str) -> dict:
    if source.get("kind") not in SOURCE_KINDS:
        raise ValueError(f"unlabelled fact: source kind {source.get('kind')!r} not in {SOURCE_KINDS}")
    return {"value": value, "source": dict(source), "observed_at": observed_at}


def key(board: str, pid: str) -> str:
    return f"{board}/{pid}"


def listed_ids(mem: dict, board: str) -> set[str]:
    """Postings memory holds as listed for a board. Gone postings are retired (rule 3), never 'missing' again."""
    return {p["id"] for p in mem["postings"].values()
            if p["board"] == board and p["facts"].get("status", {}).get("value") == "listed"}


def is_baseline(mem: dict, board: str) -> bool:
    """Per board (review C14): a board memory has never fetched ok is a baseline, whatever the day."""
    return board not in mem["boards"]


def diff(mem: dict, board: str, today_ids: list[str]) -> dict:
    """S4 for one board whose fetch was ok today."""
    today = set(today_ids)
    if is_baseline(mem, board):
        return {"board": board, "baseline": True, "new": [], "still_listed": [], "missing": [], "reappeared": []}
    known = {p["id"] for p in mem["postings"].values() if p["board"] == board}
    listed = listed_ids(mem, board)
    gone = {p["id"] for p in mem["postings"].values()
            if p["board"] == board and p["facts"].get("status", {}).get("value") == "gone"}
    return {"board": board, "baseline": False,
            "new": sorted(today - known),
            "still_listed": sorted(today & listed),
            "missing": sorted(listed - today),
            "reappeared": sorted(today & gone)}


def apply(mem: dict, updates: list[dict]) -> tuple[dict, list[dict]]:
    """Merge [{"key", "board", "id", "field", "fact"} | {"board_fact": board, "field", "fact"}] into a COPY of mem.

    Fact-time rule (PLAN §4 rule 2): an incoming fact replaces a stored one only if it was observed at the
    same time or later. first_seen keeps the earliest. Returns (new memory, refused updates with the reason).
    """
    new = copy.deepcopy(mem)
    refused = []
    for u in updates:
        f = u["fact"]
        if f.get("source", {}).get("kind") not in SOURCE_KINDS:
            refused.append(dict(u, refused="unlabelled source"))
            continue
        if "board_fact" in u:
            slot = new["boards"].setdefault(u["board_fact"], {})
        else:
            p = new["postings"].setdefault(u["key"], {"board": u["board"], "id": u["id"], "facts": {}})
            slot = p["facts"]
        old = slot.get(u["field"])
        if old is not None:
            if u["field"] in KEEP_EARLIEST:
                if f["observed_at"] >= old["observed_at"]:
                    continue                                   # an earlier first_seen is already stored
            elif f["observed_at"] < old["observed_at"]:
                refused.append(dict(u, refused=f"older observation ({f['observed_at']}) than stored ({old['observed_at']})"))
                continue
        slot[u["field"]] = f
    return new, refused


def boards_touched(updates: list[dict]) -> set[str]:
    return {u.get("board_fact") or u["board"] for u in updates}


def same_boards(a: dict, b: dict, boards: set[str]) -> bool:
    """Did anyone else change MY boards between my read (a) and now (b)? If so a re-merge is not safe."""
    def part(m):
        return ({k: v for k, v in m["postings"].items() if v["board"] in boards},
                {k: v for k, v in m["boards"].items() if k in boards})
    return part(a) == part(b)


def stats(mem: dict) -> dict:
    out = {}
    for p in mem["postings"].values():
        b = out.setdefault(p["board"], {"postings": 0, "listed": 0, "gone": 0, "missing-unconfirmed": 0})
        b["postings"] += 1
        s = p["facts"].get("status", {}).get("value")
        if s in b:
            b[s] += 1
    return out
