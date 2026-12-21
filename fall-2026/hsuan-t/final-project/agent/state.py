"""The agent's memory between runs (R24): what it already decided, what waits for Claude, and which
cards wait for Isaac.

Why three small files and not one: each answers one question and is changed at one point of the
loop, so a crash mid-run leaves the others readable.
- state/seen.json     (board, id) -> SHA-256 of the posting text and the label. A posting is decided
                      once; it counts as new again only when its text changes.
- state/queue.json    postings past the prefilter that the Claude budget did not reach (GATE §3).
                      They go first next run.
- state/waiting.json  every card no person has answered yet: the ones shown on the last list and
                      the ones past the attention budget of 20 (GATE §5). They go first on the next
                      list; only the gate's approve or refuse takes a card out (audit F2).

Every write goes through the run's Policy (state/ is a write folder; GATE §7).
"""

import json
from pathlib import Path

from .common.errors import InputError


class State:
    def __init__(self, folder: Path, policy):
        self.folder, self.policy = folder, policy
        self.seen: dict[str, dict] = self._load("seen.json", {})
        self.queue: list[list[str]] = self._load("queue.json", [])
        self.waiting: list[dict] = self._load("waiting.json", [])

    def _load(self, name: str, empty):
        path = self.folder / name
        if not path.exists():
            return empty                   # first run: nothing decided yet
        try:
            data = json.loads(self.policy.check_read(path).read_text())
        except json.JSONDecodeError as e:
            # A broken memory file stops the run (exit error) instead of being read as "nothing
            # seen": that would send every posting to Claude again and show old cards as new.
            raise InputError(f"state file {name} is not JSON: {e}") from e
        if type(data) is not type(empty):
            raise InputError(f"state file {name} has the wrong shape")
        # Each entry is checked too (audit F3): a queue entry that is not [board, id] used to crash
        # the loop mid-run. Now it stops the run at the start with exit `error` and a clear reason.
        if name == "queue.json" and not all(isinstance(e, list) and len(e) == 2 and all(isinstance(x, str) for x in e) for e in data):
            raise InputError("state file queue.json has an entry that is not [board, posting id]")
        if name == "waiting.json" and not all(isinstance(c, dict) and isinstance(c.get("board"), str)
                                              and isinstance(c.get("posting_id"), str) for c in data):
            raise InputError("state file waiting.json has a card without board and posting_id")
        return data

    @staticmethod
    def key(board: str, posting_id) -> str:
        return f"{board}:{posting_id}"

    def is_new(self, board: str, posting_id, text_sha: str) -> bool:
        old = self.seen.get(self.key(board, posting_id))
        return old is None or old.get("text_sha256") != text_sha

    def mark(self, board: str, posting_id, text_sha: str, label: str, when: str, status: str = "decided") -> None:
        self.seen[self.key(board, posting_id)] = {"text_sha256": text_sha, "label": label, "at": when, "status": status}

    def set_status(self, board: str, posting_id, status: str) -> None:
        k = self.key(board, posting_id)
        if k in self.seen:
            self.seen[k]["status"] = status

    def save(self) -> None:
        self.policy.check_action("write_state")
        self.folder.mkdir(parents=True, exist_ok=True)
        for name, data in (("seen.json", self.seen), ("queue.json", self.queue), ("waiting.json", self.waiting)):
            path = self.policy.check_write(self.folder / name)
            path.write_text(json.dumps(data, indent=1, ensure_ascii=False, sort_keys=True) + "\n")
