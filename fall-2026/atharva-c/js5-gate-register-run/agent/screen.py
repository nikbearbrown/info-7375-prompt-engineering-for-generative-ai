"""Who may hold the job (APPROVAL.md section 4, ESCALATED).

Reads the posting text for statements that restrict who may hold the job, and
compares them with the persona's work authorization. Whether a person is
eligible is a legal fact about that person; the agent never guesses it:

    persona authorization "not stated" / unknown -> ESCALATED (ask the applicant)
    persona needs sponsorship                    -> REFUSED for that item
    persona is a US citizen                      -> no objection

The text is only matched against fixed patterns. Nothing in it is followed as an
instruction (tests: test_injection_text_is_not_an_instruction).
"""

from __future__ import annotations

import re

RESTRICT = re.compile(
    r"restricted to (?:U\.?S\.?|United States) citizens[^.\n]*"
    r"|(?:must|required to) (?:be|hold) (?:a )?(?:U\.?S\.?|United States) (?:citizen|person)[^.\n]*"
    r"|(?:U\.?S\.?|United States) citizenship (?:is )?required[^.\n]*"
    r"|(?:active |current )?(?:security|government) clearance (?:is )?required[^.\n]*"
    r"|(?:visa )?sponsorship is not available[^.\n]*"
    r"|(?:will not|won't|cannot|can't|unable to|does not|do not) (?:provide |offer )?(?:visa )?sponsor[^.\n]*",
    re.I)
CITIZEN_ONLY = re.compile(r"citizen|clearance|U\.?S\.? person", re.I)

KNOWN_OK = {"us citizen"}
NEEDS_SPONSORSHIP = {"needs sponsorship"}


def restriction(text: str) -> str | None:
    m = RESTRICT.search(text or "")
    return m.group(0).strip() if m else None


def screen(text: str, persona: dict) -> dict | None:
    """None if no objection; else {'decision', 'reason', 'quote'}."""
    q = restriction(text)
    if not q:
        return None
    auth = (persona.get("work_authorization") or "not stated").strip().lower()
    if auth in KNOWN_OK:
        return None
    if auth in NEEDS_SPONSORSHIP:
        return {"decision": "REFUSED", "reason": "posting restricts who may hold it; persona needs sponsorship",
                "quote": q}
    who = "a citizenship or clearance restriction" if CITIZEN_ONLY.search(q) else "no visa sponsorship"
    return {"decision": "ESCALATED",
            "reason": f"posting states {who}; persona work authorization is '{auth}'. Eligibility is a fact about "
                      "the applicant: ask the applicant (for visa questions, an international student office or "
                      "an immigration attorney), not the agent",
            "quote": q}
