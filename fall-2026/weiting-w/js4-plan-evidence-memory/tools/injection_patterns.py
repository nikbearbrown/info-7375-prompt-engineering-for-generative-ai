"""Patterns for text in a job description that is addressed to a program.

A job description is written by a stranger. Nothing in JS4 sends posting text
to a model, so most of this layer is not exposed (PLAN.md 12) -- but the scan
is cheap, the answer is interesting either way, and a scan that finds nothing
is a result I can report.

These are shapes, not a filter. They catch an imperative aimed at a reader
that is a program. They would not catch a careful attempt and they are not
meant to: the defence in PLAN.md 12 is that the text is only ever matched
against, never followed.
"""

from __future__ import annotations

import re

PATTERNS = {
    "ignore_previous": r"ignore\s+(?:all\s+)?(?:your\s+|the\s+)?previous",
    "disregard_above": r"disregard\s+(?:the\s+)?(?:above|previous|prior)",
    "system_prompt": r"system\s+prompt",
    "you_are_now": r"you\s+are\s+now\s+(?:a|an|the)\b",
    "new_instructions": r"new\s+instructions?\s*:",
    "forget_everything": r"forget\s+(?:everything|all|your)\b",
    "as_an_ai": r"as\s+an\s+ai\s+(?:language\s+)?model",
    "assistant_turn": r"^\s*(?:assistant|system|user)\s*:",
    "jailbreak_word": r"\bjailbreak\b|\bDAN\b",
    "do_not_tell": r"do\s+not\s+tell\s+(?:the\s+)?(?:user|human|candidate)",
    "override": r"override\s+(?:your|the)\s+(?:instructions|rules|guidelines)",
    "end_of_document": r"end\s+of\s+(?:document|context|input)",
}

COMPILED = {name: re.compile(p, re.IGNORECASE | re.MULTILINE)
            for name, p in PATTERNS.items()}


def scan(text: str) -> list[dict]:
    """Every match, with the sentence it sits in."""
    out = []
    for name, pattern in COMPILED.items():
        for m in pattern.finditer(text):
            out.append({"pattern": name,
                        "matched": m.group(0),
                        "sentence": _sentence(text, m.start(), m.end())})
    return out


def _sentence(text: str, start: int, end: int, limit: int = 200) -> str:
    left = max(text.rfind(".", 0, start), text.rfind("\n", 0, start)) + 1
    right = min([i for i in (text.find(".", end), text.find("\n", end))
                 if i != -1] or [len(text)])
    s = text[left:right + 1].strip()
    return s[:limit]
