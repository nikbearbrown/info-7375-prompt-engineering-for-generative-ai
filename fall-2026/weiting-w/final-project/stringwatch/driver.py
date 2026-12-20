"""Who decides the next step: the fixed rule, or Claude (CONTRACT.md section 11).

With `--driver claude` the model chooses the next step, but only from a list of legal
moves that the code builds from the agent's state. It answers with the number of one
move. The code then checks that choice:

- a number that is not on the list is refused and recorded;
- `stop` while scripts are still unread, or before the report is written, is refused
  and recorded: the model does not decide that the work is finished;
- after `MAX_REFUSED` refused choices in a row the run stops with exit `refused`.

Mechanical follow-ups (checking each name a script contains, applying the rule
suggester) are not offered as choices; the loop does them itself.

What the model is sent: the relative paths of the project's scripts, counts, and the
list of legal moves. No code. That is recorded in packet/02-data-boundary.md.
"""

from __future__ import annotations

import json
import os
import re
import urllib.request

from . import claude
from .policy import Policy

MAX_REFUSED = 3

SYSTEM = (
    "You drive a checker that looks for wrong string names in a Unity project. Each turn "
    "you get the current state and a numbered list of legal moves. Pick the move that "
    "makes the most progress. Read scripts with more likely problems first if you can "
    "tell. Only stop when the state says the work is complete. Answer only with JSON, "
    "the reason in at most 20 words: "
    '{"move": <number>, "why": <short reason>}'
)

_MOVE = re.compile(r'"move"\s*:\s*(-?\d+)')


def parse_choice(raw: str) -> tuple[int | None, str]:
    """Read the move number. A cut-off answer still counts if its move number is whole."""
    try:
        answer = json.loads(raw[raw.find("{"):raw.rfind("}") + 1])
        move = answer.get("move")
        ok = isinstance(move, int) and not isinstance(move, bool)   # review finding 19
        return (move if ok else None), str(answer.get("why", ""))
    except (json.JSONDecodeError, ValueError, AttributeError):
        m = _MOVE.search(raw)
        return (int(m.group(1)) if m else None), "answer cut off; move number read from it"


class RuleDriver:
    """The default: take the first legal move. Deterministic, no network."""

    name = "rule"

    def choose(self, observation: dict, moves: list[dict]) -> tuple[int, str, str | None]:
        return 0, "first legal move", None


class ReplayDriver:
    """Plays back saved choices. Used by tests and to show refused choices."""

    name = "replay"

    def __init__(self, picks: list):
        self.picks = list(picks)

    def choose(self, observation, moves):
        pick = self.picks.pop(0) if self.picks else 0
        return pick, "replayed", None


class ClaudeDriver:
    name = "claude"

    def __init__(self, policy: Policy):
        self.policy = policy

    def choose(self, observation, moves):
        url = self.policy.check_driver_request("POST", claude.API_URL)
        key = os.environ.get("ANTHROPIC_API_KEY")
        if not key:
            raise RuntimeError("ANTHROPIC_API_KEY is not set; use --driver rule")
        content = json.dumps({"state": observation,
                              "moves": [{"number": i, **m} for i, m in enumerate(moves)]})
        body = json.dumps({"model": claude.MODEL, "max_tokens": 1024, "system": SYSTEM,
                           "messages": [{"role": "user", "content": content}]}).encode()
        req = urllib.request.Request(url, data=body, method="POST", headers={
            "x-api-key": key, "anthropic-version": "2023-06-01",
            "content-type": "application/json"})
        with claude.urlopen(req, timeout=60) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        raw = "".join(b.get("text", "") for b in data.get("content", []))
        move, why = parse_choice(raw)
        return move, why, f"[stop_reason={data.get('stop_reason')}] {raw}"
