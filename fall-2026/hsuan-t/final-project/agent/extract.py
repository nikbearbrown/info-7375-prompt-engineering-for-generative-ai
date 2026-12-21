"""F4: Claude reads one posting and returns the facts the decide rules need, each with a quote
(GATE §2.1, D10, D11).

Why Claude and not keywords: companies write Required vs Preferred, "one of" lists and refusals of
sponsorship in too many ways for word lists (the rule-only baseline, agent/baseline.py, is kept to
measure exactly that). Why Claude only extracts: code decides (agent/decide.py), and every quote is
checked by agent/quote_check.py, so a wrong extraction is caught instead of trusted.

`ask(system, user) -> Reply` is either line from agent/claude/ (cli = `claude -p`, the default, D20;
api = optional), or a fake in tests, so this file never starts a real call by itself.
"""

import json
import re
from pathlib import Path

from .extraction import ExtractionError, problems
from .quote_check import plain_text

PROMPT = Path(__file__).resolve().parents[1] / "prompts" / "extract_system.md"
_FENCE = re.compile(r"^```(?:json)?\s*\n(.*)\n```$", re.S)


def system_prompt() -> str:
    return PROMPT.read_text()


def posting_text(content: str) -> str:
    """The text Claude reads: the quote check's own plain text (same words), with blank lines
    squeezed. Line breaks keep headings and bullets visible, which Claude needs to tell Required
    from Preferred."""
    return re.sub(r"[ \t\xa0]+\n", "\n", re.sub(r"\n\s*\n+", "\n", plain_text(content))).strip()


def user_message(posting) -> str:
    return (f"Title: {posting.title}\nLocation: {posting.location or '(none written)'}\n\n"
            f"Posting text:\n{posting_text(posting.content)}")


def parse_reply(text: str) -> dict:
    """Strict JSON in the §2.1 shape. One surrounding ``` fence is removed first: models add one
    now and then despite the prompt, and a fence is never content. Anything else wrong is an error."""
    t = text.strip()
    m = _FENCE.match(t)
    if m:
        t = m.group(1).strip()
    try:
        e = json.loads(t)
    except json.JSONDecodeError as err:
        raise ExtractionError(f"reply is not JSON: {err}", text) from None
    shape = problems(e)
    if shape:
        raise ExtractionError("reply is not the GATE §2.1 shape: " + "; ".join(shape), text)
    return e


def extract(posting, ask) -> dict:
    reply = ask(system_prompt(), user_message(posting))
    # A cut-off answer may still parse as JSON with fields missing; refuse it on the stop reason.
    if reply.stop_reason not in (None, "end_turn", "stop_sequence"):
        raise ExtractionError(f"reply stopped early: {reply.stop_reason}", reply.text)
    return parse_reply(reply.text)
