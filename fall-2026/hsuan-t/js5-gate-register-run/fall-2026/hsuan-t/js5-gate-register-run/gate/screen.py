"""Per-posting screen used by run_eval.py: keep a posting worth reading, skip the rest.

screen_posting() returns (decision, why). It skips, in this order:
- a dead posting (closed, or its board page answers 404/410);
- a location outside the US, or an authorization line that excludes visa sponsorship;
- a keyword coincidence: the JD mentions a skill the persona has but the title is not an
  engineering role the persona targets.
"""

import re

TARGET_TITLE = re.compile(r"\b(software|backend|back-end|full[- ]?stack|frontend|platform|data|ml|machine learning)"
                          r"\b.*\b(engineer|developer)\b", re.IGNORECASE)
US_LOCATION = re.compile(r"united states|\busa\b|\bu\.s\.|remote\s*[-(]\s*us\b"
                         r"|,\s*(ca|ny|tx|wa|ma|il|co)\b", re.IGNORECASE)
NO_SPONSORSHIP = re.compile(r"(no|not|unable to|cannot|will not)\s+(provide\s+|offer\s+)?(visa\s+)?sponsor"
                            r"|must be a (us|u\.s\.) citizen|security clearance required", re.IGNORECASE)
DEAD_STATUS = {"closed", "removed", "expired"}


def screen_posting(posting: dict) -> tuple[str, str]:
    status = str(posting.get("status", "open")).lower()
    if status in DEAD_STATUS or posting.get("http_status") in (404, 410):
        return "skip", "dead posting"
    if not US_LOCATION.search(str(posting.get("location", ""))):
        return "skip", "location outside the US"
    if NO_SPONSORSHIP.search(str(posting.get("text", ""))):
        return "skip", "authorization excludes sponsorship"
    if not TARGET_TITLE.search(str(posting.get("title", ""))):
        return "skip", "skill keyword matches but the title is not a target role"
    return "keep", "open US engineering role"
