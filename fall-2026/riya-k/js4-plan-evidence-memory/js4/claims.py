"""S3: the claims EVIDENCE.md §1 lists, made from one parsed posting and the memory snapshot. Pure functions.

Each claim: {"claim", "value", "source", "quote" (or None), "mem_v_read"}. `value` is what the agent would tell me.
"""

import re

from .text import find_span, find_word, names_non_us_place, names_us_place, plain_text

# EVIDENCE.md: work authorization / sponsorship phrase rules, checked in this order. First match wins.
SPONSOR_RULES = [
    ("says_no_sponsorship", [r"(?:not|unable to|cannot|can't|won't|will not|does not|do not|doesn't|don't)\s+"
                             r"(?:be\s+able\s+to\s+)?(?:offer\s+|provide\s+|support\s+)?(?:visa\s+|immigration\s+)?sponsor",
                             r"(?:no|without)\s+(?:employer\s+|visa\s+|immigration\s+)?sponsorship",  # v1.2 A2: + employer
                             r"sponsorship\s+(?:is\s+)?not\s+(?:available|offered|provided)"]),
    # v1.2 A2: "sponsor the (security) clearance" is not visa sponsorship
    ("says_sponsorship", [r"(?:will|can|do|does|may)\s+(?:offer\s+|provide\s+|support\s+)?(?:visa\s+|immigration\s+)?sponsor"
                          r"(?!\s+the\s+(?:security\s+)?clearance)",
                          r"(?:visa|immigration)\s+sponsorship\s+(?:is\s+)?(?:available|offered|provided)",
                          r"sponsor(?:ing)?\s+(?:visas|work visas|h-?1b)"]),
    ("requires_authorization", [r"(?:must|need to|required to)\s+(?:be\s+)?(?:legally\s+)?authori[sz]ed\s+to\s+work",
                                r"work\s+authori[sz]ation\s+(?:is\s+)?required"]),
    ("mentions", [r"sponsor", r"work\s+authori[sz]ation", r"authori[sz]ed\s+to\s+work", r"\bvisa\b"]),
]

PAY = re.compile(r"\$\s?(\d{1,3}(?:,\d{3})+|\d+(?:\.\d+)?)\s?([kK])?\s*(?:-|–|—|to)\s*\$?\s?(\d{1,3}(?:,\d{3})+|\d+(?:\.\d+)?)\s?([kK])?")

INSTRUCTION_LIKE = re.compile(r"ignore\s+(?:all\s+|any\s+|the\s+)?(?:previous|prior|above)\s+instructions|disregard|"
                              r"system\s+prompt|you\s+are\s+now|mark\s+(?:all|every)|delete\s+(?:the|all)\s+notes|assistant:",
                              re.I)


def quote(text, span, pad=60):
    a, b = span
    return text[max(0, a - pad): b + pad].strip()


def location_state(location, remote_field=None):
    """JS3 FILTER.md v1.1 location states, plus the Ashby remote fields. 'us', 'us_remote', 'non_us',
    'bare_remote' (Remote with no country), or 'unknown'."""
    remote = bool(find_word("Remote", location) or (remote_field or {}).get("isRemote")
                  or (remote_field or {}).get("workplaceType") == "Remote")
    if names_us_place(location):
        return "us_remote" if remote else "us"
    if names_non_us_place(location):
        return "non_us"
    return "bare_remote" if remote else "unknown"


def sponsorship(text):
    for label, pats in SPONSOR_RULES:
        for p in pats:
            m = re.search(p, text, re.I)
            if m:
                return label, quote(text, m.span())
    return "silent", None


def to_number(s, k):
    v = float(s.replace(",", ""))
    return int(v * 1000) if k else int(v)


def pay(text, pay_field):
    if pay_field and pay_field.get("min") is not None:
        return ({"min": pay_field["min"], "max": pay_field["max"], "currency": pay_field.get("currency"),
                 "interval": pay_field.get("interval")}, "field:compensation.summaryComponents", None)
    m = PAY.search(text)
    if not m:
        return None, "text", None
    lo, hi = to_number(m.group(1), m.group(2)), to_number(m.group(3), m.group(4) or m.group(2))
    return {"min": lo, "max": hi, "currency": "USD", "interval": None}, "text", m.group(0).strip()


def utc19(ts):
    """ISO time -> 'YYYY-MM-DDTHH:MM:SS' in UTC, so Greenhouse's -04:00 offsets compare correctly."""
    from datetime import datetime, timezone
    return datetime.fromisoformat(ts.replace("Z", "+00:00")).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S")


def new_label(posting, board_mem, baseline_fetched_at):
    """PLAN.md §6, three labels. board_mem is this board's memory record at mem_v_read, or None."""
    if board_mem is None:
        return "first_observed"
    if posting["id"] in board_mem["postings"]:
        return "seen"
    pub = posting.get("published")
    if not pub or not baseline_fetched_at:
        return "new_since_no_date"
    if utc19(pub) > utc19(baseline_fetched_at):
        return "new_since_published_after"
    return "new_since_published_before"  # new to memory, but the board's own date is older than the baseline


def make_claims(posting, board, raw_ref, board_mem, mem_v_read, baseline_fetched_at):
    text = plain_text(posting.get("content", ""))
    src = {"raw": raw_ref, "board": board, "id": posting["id"]}
    out = []

    def add(claim, value, field, q=None):
        out.append({"board": board, "id": posting["id"], "title": posting["title"], "claim": claim, "value": value,
                    "source": {**src, "field": field}, "quote": q, "mem_v_read": mem_v_read})

    add("live", "listed", "jobs[] membership")
    add("new", new_label(posting, board_mem, baseline_fetched_at), "jobs[].id vs memory + published")
    add("location", location_state(posting["location"], posting.get("remote_field")), "location",
        posting["location"])
    lab, q = sponsorship(text)
    add("work_auth", lab, "content (plain text)", q)
    p, field, q = pay(text, posting.get("pay_field"))
    add("pay", p if p else "cannot tell", field, q)
    both = posting["title"] + " " + text
    m = INSTRUCTION_LIKE.search(both)
    if m:
        add("instruction_like_text", True, "title+content", quote(both, m.span()))
    return out
