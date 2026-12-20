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
import re
from datetime import datetime, timezone
from pathlib import Path


# D14 #1: "only allow ids made of letters, digits and hyphens". Lengths are Claude Code's MECHANISM (a decision id
# is the ticket id plus about 30 characters).
TICKET_ID_RE = re.compile(r"[A-Za-z0-9-]{1,64}")
ID_RE = re.compile(r"[A-Za-z0-9-]{1,128}")


def valid_ticket_id(x) -> bool:
    return isinstance(x, str) and TICKET_ID_RE.fullmatch(x) is not None


def valid_id(x) -> bool:
    return isinstance(x, str) and ID_RE.fullmatch(x) is not None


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
        self.quarantine_dir = self.state / "quarantine"
        self.log_path = self.state / "log.jsonl"
        self.stop_path = self.state / "STOPPED.json"
        for d in (self.inbox, self.queue, self.outbox, self.human_replies, self.decisions, self.consumed,
                  self.quarantine_dir):
            d.mkdir(parents=True, exist_ok=True)

    # --- read-only inputs -------------------------------------------------------------------------
    def policies(self):
        return json.loads((self.root / "data/policies.json").read_text())

    def policies_sha256(self):
        return hashlib.sha256((self.root / "data/policies.json").read_bytes()).hexdigest()

    def tickets(self):
        t = json.loads((self.root / "data/tickets.json").read_text())
        return t if isinstance(t, dict) else {}

    def ticket(self, ticket_id):
        """The ticket record, or None when it is missing or not a record (D14 #8: a bad record is a HOLD, not a crash)."""
        t = self.tickets().get(ticket_id)
        return t if isinstance(t, dict) else None

    @staticmethod
    def _id_list(path, key):
        """D14 #13: 'refuse to start' unless the allowlist is a list of ids (a string would become single letters)."""
        ids = json.loads(path.read_text())[key]
        if not isinstance(ids, list) or not all(isinstance(x, str) and x.strip() for x in ids):
            raise ValueError(f"{path.parent.name}/{path.name}: '{key}' must be a list of ids, got {ids!r}")
        return set(ids)

    def reviewers(self):
        return self._id_list(self.root / "config/reviewers.json", "reviewers")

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

    def _named(self, folder: Path, name, suffix=".json", ticket=True) -> Path:
        """D14 #1: a file named after an id must be a plain id and must land directly inside its own folder."""
        if not (valid_ticket_id(name) if ticket else valid_id(name)):
            raise ValueError(f"refused id {name!r}: ids may only contain letters, digits and hyphens")
        p = (folder / f"{name}{suffix}").resolve()
        if p.parent != folder.resolve():
            raise PermissionError(f"refused path outside {folder.name}/: {p}")
        return p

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
        tid = item.get("ticket_id") if isinstance(item, dict) else None
        if not valid_ticket_id(tid):
            raise ValueError(f"refused ticket id {tid!r}: ids may only contain letters, digits and hyphens")
        names = [p.name.split("-")[0] for p in self.inbox.glob("*.json")]
        seq = max([int(x) for x in names if x.isdigit()] + [len(names)]) + 1
        self.write_file(self._named(self.inbox, f"{seq:06d}-{tid}"), canon(item))

    def quarantine(self, path: Path, why: str, now: datetime):
        """D14 #1/#8 MECHANISM: an inbox file that can't be processed safely (unreadable, or a bad ticket id) is moved
        out of the inbox with a log event, so it never blocks the inbox and Claude never sees it. Log first."""
        p = Path(path).resolve()
        if p.parent != self.inbox.resolve():
            raise PermissionError(f"quarantine only takes files from the inbox: {p}")
        dest = self.quarantine_dir / f"{len(list(self.quarantine_dir.iterdir())) + 1:06d}.json"
        self.log({"event": "quarantined", "file": p.name, "moved_to": f"state/quarantine/{dest.name}", "why": why,
                  "at": utc(now)})
        self.write_file(dest, p.read_text(errors="replace"))
        self.remove(p)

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
        p = self._named(self.queue, ticket_id)
        return json.loads(p.read_text()) if p.exists() else None

    def write_queue_entry(self, entry):
        self.write_file(self._named(self.queue, entry.get("ticket_id")), canon(entry))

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
            dp = self._named(self.decisions, did, ticket=False)
            logged = [e for e in self.read_log() if e.get("event") == "decision" and e.get("decision_id") == did]
            ok = (self.is_consumed(did) and dp.exists() and bool(logged)                  # D14 #7: log event required
                  and json.loads(dp.read_text()).get("ticket_id") == ticket_id == logged[-1].get("ticket_id")
                  and json.loads(dp.read_text()).get("draft_sha256") == sha256(text) == logged[-1].get("draft_sha256"))
        elif kind == "fallback":
            from source_check.gate import FALLBACK_TEXT
            ok = text == FALLBACK_TEXT
        else:
            ok = False
        if not ok:
            raise PermissionError(f"send refused: no verifiable authority ({kind!r}) for ticket {ticket_id}")
        if not valid_ticket_id(ticket_id):
            raise ValueError(f"refused ticket id {ticket_id!r}")
        seq = len(list(self.outbox.glob("*.json"))) + 1
        msg = {"ticket_id": ticket_id, "text": text, "authority": authority, "sent_at": utc(now)}
        self.write_file(self._named(self.outbox, f"{seq:06d}-{ticket_id}", ticket=False), canon(msg))
        return msg

    def open_human_reply(self, ticket_id, why, now):
        self.write_file(self._named(self.human_replies, ticket_id),
                        canon({"ticket_id": ticket_id, "why": why, "opened_at": utc(now)}))

    # --- single use ---------------------------------------------------------------------------------
    def consume(self, decision_id) -> bool:
        """Atomic: exactly one caller can create the marker."""
        p = self._inside_state(self._named(self.consumed, decision_id, suffix="", ticket=False))
        try:
            fd = os.open(p, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError:
            return False
        os.close(fd)
        return True

    def is_consumed(self, decision_id) -> bool:
        return self._named(self.consumed, decision_id, suffix="", ticket=False).exists()

    def decision_path(self, decision_id) -> Path:
        return self._named(self.decisions, decision_id, ticket=False)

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
        return self._id_list(p, "operators") if p.exists() else set()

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
