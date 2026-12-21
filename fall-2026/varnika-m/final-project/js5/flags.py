"""APPROVAL.md section 4: text the agent cannot judge for Aarav, because the persona says nothing about work authorization.

A match does not mean Aarav fails the requirement. It means the agent does not know, so the item needs the candidate.
"""

import re

AUTH = re.compile(
    r"(?i)\b(?:"
    r"u\.?\s?s\.?\s+citizen(?:s|ship)?"
    r"|united states citizen(?:s|ship)?"
    r"|security clearance|active clearance|(?:ts|top secret)\s*/\s*sci|top secret clearance|secret clearance"
    r"|clearance (?:is )?required|eligib\w* (?:to|for) (?:obtain|hold) (?:a |an )?(?:u\.?s\.? )?(?:government |security )?clearance"
    r"|u\.?\s?s\.?\s+persons?"
    r"|itar|export control\w*"
    r"|(?:not|unable to|cannot|can ?not|will not|won't|do not|does not) (?:\w+ ){0,2}sponsor\w*"
    r"|no (?:visa )?sponsorship"
    r")\b")

WHO = "the candidate (work authorization unknown)"
# v2 (2026-12-13, before any decision, FINDINGS.md F1): v1 also flagged "clearance ... is beneficial but not
# necessary". A match is not a requirement when the next 120 characters, up to a full stop, say so.
# v3 (same evening, before any decision, FINDINGS.md F2): v2 dropped "U.S. Person Required ... preferred in fields",
# because list items have no full stops. The window now also ends at "require..." or "what we ...".
END = re.compile(r"(?i)\. |\bwhat we\b|\brequire")
OPTIONAL = re.compile(r"(?i)\b(?:beneficial|not necessary|not required|a plus|preferred|nice[- ]to[- ]have|bonus)\b")


def escalation(text):
    """None, or the flag: who the item needs and the words that triggered it (first three, verbatim)."""
    found = []
    text = text or ""
    for match in AUTH.finditer(text):
        after = END.split(text[match.end():match.end() + 120])[0]
        if OPTIONAL.search(after):
            continue
        words = match.group(0)
        if words.lower() not in (w.lower() for w in found):
            found.append(words)
        if len(found) == 3:
            break
    if not found:
        return None
    return {"needs": WHO, "because": found}
