"""The private profile (PERSONAL.md, The profile): Jane Doe's schema with real values, and no contact fields.

It is read only from the private folder and only by private mode. It must say "private": true and
"fictional": false, so the course's validator (resume.load) refuses it and private mode refuses Jane. It holds
none of name, email, phone and links: P1 never needs them, so they are never on disk to leak. Every field the
course rule reads must be present with the right type (resume.RULE_FIELDS), and so must the fields below that
only private mode reads. Messages name fields, never values.
"""

from __future__ import annotations

import json
from pathlib import Path

from .. import resume
from ..errors import BrokenInput, Refused

CONTACT_FIELDS = resume.CONTACT_FIELDS
# Read only by private mode, with the type each must have (resume.py's kinds).
PRIVATE_FIELDS = {
    "experience.full_time_months": "number",  # the months experience caps compare with (only the roles that count)
    "availability.graduation": "month",  # when the degree ends, for graduation windows
    "preferences.off_target": "list",  # title words that make a role a catch: ranked low, never dropped
    "preferences.outside_lanes": "list",  # title words that put a role outside every lane: counted, listed apart
    "preferences.level_words": "list",  # title words for a level above new grad or mid: a catch
    "preferences.skills": "list",  # words the digest looks for in a posting, to say why it fits
}


def load(path: Path) -> dict:
    """A valid private profile, or Refused (not a private profile) or BrokenInput (a field is wrong)."""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        raise BrokenInput(f"the private profile could not be read as JSON ({type(exc).__name__})") from None
    if not isinstance(data, dict):
        raise Refused("refused: the private profile is not a JSON object")
    if data.get("fictional") is True:
        raise Refused("refused: this is a fictional persona; course runs read it, private mode does not")
    refusals = []
    if data.get("private") is not True:
        refusals.append('it is not marked "private": true')
    if data.get("fictional") is not False:
        refusals.append('it is not marked "fictional": false')
    contact = [field for field in CONTACT_FIELDS if field in data]
    if contact:
        refusals.append("it holds contact fields (" + ", ".join(contact) + "); P1 keeps none of them")
    if refusals:
        raise Refused("refused: the private profile " + "; ".join(refusals))
    problems = problems_with(data)
    if problems:
        raise BrokenInput("the private profile fails validation: " + "; ".join(problems))
    return data


def problems_with(data: dict) -> list:
    problems = []
    for dotted, kind in {**resume.RULE_FIELDS, **PRIVATE_FIELDS}.items():
        found, value = resume.lookup(data, dotted)
        if not found:
            problems.append(f"{dotted} is missing")
        elif not resume._has_kind(value, kind):
            problems.append(f"{dotted} is not a {kind.replace('_', ' ')}")
    # The months caps compare with may be fewer than the full-time total, because only some roles may count (the
    # author counts only software engineering roles for caps, his rule of 2026-11-21); they are never more.
    found, months = resume.lookup(data, "experience.full_time_months")
    _, years = resume.lookup(data, "experience.full_time_years")
    if found and isinstance(months, (int, float)) and isinstance(years, (int, float)) and not isinstance(months, bool):
        if months > (years + 1) * 12:
            problems.append("experience.full_time_months is more than experience.full_time_years allows")
    return problems
