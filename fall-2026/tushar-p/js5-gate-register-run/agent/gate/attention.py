"""Attention budget (APPROVAL.md §6).

Per review session: at most 2 packets shown, 10 distinct postings, 20 minutes of active
review, 1 escalation per posting; at most 5 postings per packet. After my no or defer the
unchanged proposal is not shown again in that session; a revised proposal still counts.
Live sessions are kept under out/review-sessions/, seeded-test sessions under
out/synthetic-test/review-sessions/ (synthetic decisions and clocks never count as my review).
"""

import json
import os
import re
from pathlib import Path

from . import MAX_POSTINGS_PER_PACKET, mode_dir
from .clock import format_utc
from .decision import reason

MAX_PACKETS = 2
MAX_DISTINCT_POSTINGS = 10
MAX_REVIEW_SECONDS = 20 * 60
MAX_ESCALATIONS_PER_POSTING = 1
_SESSION = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,79}")


class Session:
    def __init__(self, root, mode: str, session_id: str):
        if not isinstance(session_id, str) or not _SESSION.fullmatch(session_id):
            raise ValueError(f"session id {session_id!r} must be a plain identifier")
        self.root, self.mode, self.session_id = Path(root), mode, session_id
        self.rel = f"{mode_dir(mode, 'review-sessions')}/{session_id}.json"
        path = self.root / self.rel
        self.data = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {
            "session_id": session_id, "mode": mode, "shown": [], "postings_examined": [], "escalations": {},
            "declined_fingerprints": [], "decisions": [], "active_review_seconds": 0.0}

    def save(self) -> None:
        path = self.root / self.rel
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
        tmp.write_text(json.dumps(self.data, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        os.replace(tmp, path)

    def check_can_show(self, fingerprint: str, posting_keys: list[str]) -> list[dict]:
        """Reasons (defer) if showing this packet would exceed the budget."""
        out = []
        if len(posting_keys) > MAX_POSTINGS_PER_PACKET:
            out.append(reason("budget_exceeded", f"{len(posting_keys)} postings in one packet (limit {MAX_POSTINGS_PER_PACKET})"))
        if fingerprint in self.data["declined_fingerprints"]:
            out.append(reason("budget_exceeded", "this unchanged proposal was already declined or deferred in this session"))
        if len(self.data["shown"]) >= MAX_PACKETS:
            out.append(reason("budget_exceeded", f"{len(self.data['shown'])} packets already shown (limit {MAX_PACKETS})"))
        distinct = set(self.data["postings_examined"]) | set(posting_keys)
        if len(distinct) > MAX_DISTINCT_POSTINGS:
            out.append(reason("budget_exceeded", f"{len(distinct)} distinct postings (limit {MAX_DISTINCT_POSTINGS})"))
        if self.data["active_review_seconds"] >= MAX_REVIEW_SECONDS:
            out.append(reason("budget_exceeded", f"{self.data['active_review_seconds']:.0f} s of active review "
                              f"(limit {MAX_REVIEW_SECONDS} s)"))
        return out

    def remaining_review_seconds(self) -> float:
        return max(0.0, MAX_REVIEW_SECONDS - self.data["active_review_seconds"])

    def record_shown(self, fingerprint: str, posting_keys: list[str], now) -> None:
        self.data["shown"].append({"fingerprint": fingerprint, "postings": posting_keys, "at": format_utc(now),
                                   "within_budget": True})
        self.data["postings_examined"] = sorted(set(self.data["postings_examined"]) | set(posting_keys))

    def was_shown(self, fingerprint: str) -> bool:
        return any(s["fingerprint"] == fingerprint and s.get("within_budget") for s in self.data["shown"])

    def escalation_allowed(self, posting_key: str) -> bool:
        return self.data["escalations"].get(posting_key, 0) < MAX_ESCALATIONS_PER_POSTING

    def record_escalation(self, posting_key: str) -> None:
        self.data["escalations"][posting_key] = self.data["escalations"].get(posting_key, 0) + 1

    def record_decision(self, fingerprint: str, decision: str, now, review_seconds: float) -> None:
        self.data["decisions"].append({"fingerprint": fingerprint, "decision": decision, "at": format_utc(now),
                                       "review_seconds": round(review_seconds, 3)})
        self.data["active_review_seconds"] += max(0.0, review_seconds)
        if decision != "approve":
            self.data["declined_fingerprints"].append(fingerprint)
