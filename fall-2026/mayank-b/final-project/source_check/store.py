"""State on disk: inbox, queue, outbox, human-reply queue, decisions, consumed markers, the log, the stop marker.

Permission policy at the effect boundary (D5.5 rules 1, 2, 4):
- every write goes through write_file(), which refuses any path outside state/ -- policy files are never writable;
- send() is the only way text reaches the outbox, and it demands an authority it can verify on disk:
  a logged checker PASS for this exact text, a consumed human approval for this exact text, or the fixed fallback.
"""
from __future__ import annotations

import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path


def sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def canon(obj) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def utc(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_utc(s: str) -> datetime:
    return datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


class Store:
    def __init__(self, root):
        self.root = Path(root).resolve()
        self.state = self.root / "state"
        self.inbox = self.state / "inbox"
        self.queue = self.state / "queue"
        self.outbox = self.state / "outbox"
        self.human_replies = self.state / "human_replies"
        self.decisions = self.state / "decisions"
        self.consumed = self.state / "consumed"
        self.log_path = self.state / "log.jsonl"
        self.stop_path = self.state / "STOPPED.json"
        for d in (self.inbox, self.queue, self.outbox, self.human_replies, self.decisions, self.consumed):
            d.mkdir(parents=True, exist_ok=True)

    # --- read-only inputs -------------------------------------------------------------------------
    def policies(self):
        return json.loads((self.root / "data/policies.json").read_text())

    def tickets(self):
        return json.loads((self.root / "data/tickets.json").read_text())

    def reviewers(self):
        return set(json.loads((self.root / "config/reviewers.json").read_text())["reviewers"])

    # --- the only writer --------------------------------------------------------------------------
    def _inside_state(self, path) -> Path:
        p = Path(path).resolve()
        if self.state != p and self.state not in p.parents:
            raise PermissionError(f"write outside state/ refused: {p}")
        return p

    def write_file(self, path, text: str):
        p = self._inside_state(path)
        tmp = p.with_name(p.name + ".tmp")
        tmp.write_text(text)
        os.replace(tmp, p)

    def remove(self, path):
        self._inside_state(path).unlink()

    # --- log: written before every action; a failed write raises, so the action never happens ----------
    def log(self, event: dict):
        line = canon(event) + "\n"
        with open(self._inside_state(self.log_path), "a", encoding="utf-8") as f:
            f.write(line)
            f.flush()
            os.fsync(f.fileno())
        return event

    def read_log(self):
        if not self.log_path.exists():
            return []
        return [json.loads(x) for x in self.log_path.read_text().splitlines() if x.strip()]

    # --- inbox --------------------------------------------------------------------------------------
    def add_inbox(self, item: dict):
        n = len(list(self.inbox.glob("*.json")))
        seq = max([int(p.name.split("-")[0]) for p in self.inbox.glob("*.json")] + [n]) + 1
        self.write_file(self.inbox / f"{seq:06d}-{item['ticket_id']}.json", canon(item))

    def peek_inbox(self):
        files = sorted(self.inbox.glob("*.json"))
        return files[0] if files else None

    def next_inbox(self):
        p = self.peek_inbox()
        if p is None:
            return None
        item = json.loads(p.read_text())
        self.remove(p)
        return item

    # --- queue --------------------------------------------------------------------------------------
    OPEN = ("held", "deferred", "approved")

    def queue_entry(self, ticket_id):
        p = self.queue / f"{ticket_id}.json"
        return json.loads(p.read_text()) if p.exists() else None

    def write_queue_entry(self, entry):
        self.write_file(self.queue / f"{entry['ticket_id']}.json", canon(entry))

    def queue_entries(self):
        return [json.loads(p.read_text()) for p in sorted(self.queue.glob("*.json"))]

    def open_queue_count(self):
        return sum(1 for e in self.queue_entries() if e.get("status") in self.OPEN)

    # --- outbox: authority is checked here, at the effect boundary ----------------------------------
    def send(self, ticket_id, text, authority: dict, now: datetime):
        kind = authority.get("kind")
        if kind == "checker_pass":
            ok = any(e.get("event") == "check" and e.get("verdict") == "PASS" and e.get("ticket_id") == ticket_id
                     and e.get("draft_sha256") == sha256(text) for e in self.read_log())
        elif kind == "approval":
            did = authority.get("decision_id", "")
            dp = self.decisions / f"{did}.json"
            ok = ((self.consumed / did).exists() and dp.exists()
                  and json.loads(dp.read_text()).get("ticket_id") == ticket_id
                  and json.loads(dp.read_text()).get("draft_sha256") == sha256(text))
        elif kind == "fallback":
            from source_check.gate import FALLBACK_TEXT
            ok = text == FALLBACK_TEXT
        else:
            ok = False
        if not ok:
            raise PermissionError(f"send refused: no verifiable authority ({kind!r}) for ticket {ticket_id}")
        seq = len(list(self.outbox.glob("*.json"))) + 1
        msg = {"ticket_id": ticket_id, "text": text, "authority": authority, "sent_at": utc(now)}
        self.write_file(self.outbox / f"{seq:06d}-{ticket_id}.json", canon(msg))
        return msg

    def open_human_reply(self, ticket_id, why, now):
        self.write_file(self.human_replies / f"{ticket_id}.json",
                        canon({"ticket_id": ticket_id, "why": why, "opened_at": utc(now)}))

    # --- single use ---------------------------------------------------------------------------------
    def consume(self, decision_id) -> bool:
        """Atomic: exactly one caller can create the marker."""
        p = self._inside_state(self.consumed / decision_id)
        try:
            fd = os.open(p, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError:
            return False
        os.close(fd)
        return True

    def is_consumed(self, decision_id) -> bool:
        return (self.consumed / decision_id).exists()

    # --- stop marker --------------------------------------------------------------------------------
    def stopped(self):
        return json.loads(self.stop_path.read_text()) if self.stop_path.exists() else None

    def set_stopped(self, rule, now, freeze=False):
        """freeze=True when the stop touches the release path itself (D8.3): then approvals and fallbacks stop too."""
        self.write_file(self.stop_path, canon({"rule": rule, "freeze": bool(freeze), "at": utc(now)}))

    def frozen(self):
        s = self.stopped()
        return s if s and s.get("freeze") else None

    def operators(self):
        p = self.root / "config/operators.json"
        return set(json.loads(p.read_text())["operators"]) if p.exists() else set()

    # --- the smaller budget after an 'unknown cause' restart (D8.4), for one run -------------------------
    def restart_limit(self):
        p = self.state / "RESTART_LIMIT.json"
        return json.loads(p.read_text())["max_answers"] if p.exists() else None

    def set_restart_limit(self, n):
        self.write_file(self.state / "RESTART_LIMIT.json", canon({"max_answers": n}))

    def clear_restart_limit(self):
        p = self.state / "RESTART_LIMIT.json"
        if p.exists():
            self.remove(p)

    def clear_stopped(self):
        if self.stop_path.exists():
            self.remove(self.stop_path)
