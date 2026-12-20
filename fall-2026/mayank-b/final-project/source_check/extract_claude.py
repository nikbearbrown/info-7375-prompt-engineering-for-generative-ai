"""Live claim extraction with Claude through the Claude Code CLI (`claude -p`). LIVE: needs a signed-in Claude Code.

Claude's only job is to list the promises in a draft under the JSON contract (D5.5 rule 3: Claude only extracts).
Every live reply is saved with its UTC time, so tests can replay real Claude output offline (REPLAYED, labelled).
"""
from __future__ import annotations

import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

PROMPT = """You extract promises from an airline support answer. You do not judge whether they are true.

Return ONLY a JSON object, no prose, no code fence, exactly of this shape:
{"claims": [{"topic": str, "relation": "before"|"after"|"within", "amount": int, "unit": str, "anchor": str, "source_quote": str}]}

Rules:
- One claim per promise about a time limit or condition.
- topic: one of "refund request", "bereavement fare", "free cancellation", "baggage fee", "pet fee"; if none fits, a short lowercase name.
- relation: the condition word the ANSWER uses ("before", "after", or "within"). Copy the answer's meaning; never correct it.
- amount: the number in the promise (0 if none). unit: "days" or "hours".
- anchor: what the time is counted from, in one word: "purchase", "booking", "departure", or "travel".
- source_quote: the exact words from the answer that make the promise, copied character for character.
- If the answer makes no such promise, return {"claims": []}.

Answer:
<<<
%s
>>>"""


class ExtractionTimeout(TimeoutError):
    pass


def extract(draft: str, *, timeout: int = 120, save_dir: Path | None = None) -> str:
    started = datetime.now(timezone.utc)
    try:
        r = subprocess.run(["claude", "-p", PROMPT % draft], capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired as e:
        raise ExtractionTimeout(f"claude -p exceeded {timeout}s") from e
    if r.returncode != 0:
        raise RuntimeError(f"claude -p exit {r.returncode}: {r.stderr.strip()[:200]}")
    text = r.stdout.strip()
    if save_dir is not None:
        save_dir.mkdir(parents=True, exist_ok=True)
        stamp = started.strftime("%Y-%m-%dT%H-%M-%SZ")
        rec = {"label": "LIVE claude -p reply", "requested_at": started.strftime("%Y-%m-%dT%H:%M:%SZ"),
               "draft": draft, "reply": text}
        n = len(list(save_dir.glob(f"{stamp}*.json")))
        (save_dir / f"{stamp}-{n}.json").write_text(json.dumps(rec, indent=2, ensure_ascii=False))
    return text


def replay(fixture_dir: Path):
    """An extract() stand-in that returns saved LIVE replies by draft text (REPLAYED, offline)."""
    saved = {}
    for p in sorted(Path(fixture_dir).glob("*.json")):
        rec = json.loads(p.read_text())
        saved.setdefault(rec["draft"], rec["reply"])

    def _extract(draft):
        if draft not in saved:
            raise KeyError(f"no saved Claude reply for this draft (REPLAYED mode): {draft[:60]!r}")
        return saved[draft]
    return _extract
