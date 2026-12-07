"""The claims the agent makes about a posting, each carrying its basis.

Amendment A11. The assignment asks for an evidence matrix over the claims I
would rely on, and the two words that do the work are *which check* and
*differently*: a check has to fail for a reason the generator cannot also
fail for. So every claim here records the **basis** it came from -- a stored
state, a structured field of the board's response, a span of the posting's
own prose, or the scorer -- and the check for that claim is required to read
something else.

Three rules carried from JS3's evidence rules, because they are the whole
reason this layer can abstain:

  E1  a span claim must be quotable: the text must be a verbatim substring.
  E2  "the posting mentions X" is supported by a span; "this is an X job"
      is not. Nothing here claims the second kind.
  E3  absence is not denial. A posting that says nothing about sponsorship
      yields `insufficient`, never "does not sponsor".

`insufficient` is a value, not a failure. It is the answer for 277 of the 295
bodies on the work-authorization claim, and reporting it as "no" would be the
most consequential lie this agent could tell.
"""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field

INSUFFICIENT = "insufficient"

CLAIM_KINDS = (
    "still_live",
    "is_new",
    "location",
    "remote_status",
    "work_authorization",
    "pay",
    "score",
)

# What the employer says about authorization. Deliberately broad on the
# matching side and strict on the conclusion side: a hit yields a span and
# the claim "the posting mentions work authorization", never "it sponsors".
AUTHORIZATION = re.compile(
    r"(sponsor\w*|work authoriz\w*|authorized to work|right to work|"
    r"eligible to work|\bvisa\b|\bH-?1B\b|\bOPT\b|\bCPT\b|green card)",
    re.IGNORECASE,
)

# A currency figure, which is what makes a pay claim checkable at all.
PAY_FIGURE = re.compile(
    r"\$\s?\d[\d,]{2,}(?:\s*(?:-|–|—|to)\s*\$?\s?\d[\d,]{2,})?",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class Claim:
    posting: str
    board: str
    claim: str
    value: object
    basis: str
    span: str | None = None
    trace: dict = field(default_factory=dict)
    note: str = ""

    def as_dict(self) -> dict:
        return asdict(self)


def _sentence(text: str, start: int, end: int, limit: int = 240) -> str:
    left = max(text.rfind(".", 0, start), text.rfind("\n", 0, start)) + 1
    right = min([i for i in (text.find(".", end), text.find("\n", end))
                 if i != -1] or [len(text)])
    return text[left:right + 1].strip()[:limit]


# --------------------------------------------------------------------------
# one function per claim. Each says where its value came from.
# --------------------------------------------------------------------------

def still_live(posting: dict, day1_live: dict) -> Claim:
    """From the stored seen-state, which is the only place it can come from.

    This is the claim most likely to be wrong and the hardest to check: it
    needs a second observation of the same board, and I have one for exactly
    one board.
    """
    pid = posting["posting_id"]
    known = pid in day1_live
    return Claim(
        posting=posting["id"], board=posting["board"], claim="still_live",
        value=day1_live.get(pid, INSUFFICIENT),
        basis="seen-state@2026-10-31" if known else "no earlier observation",
        trace={"in_day1_state": known, "board": posting["board"]},
        note="" if known else
             "insufficient: this board was captured once, so there is no "
             "earlier state to have listed it live",
    )


def is_new(posting: dict, day1_ids: set[str], day1_board: str) -> Claim:
    pid = posting["posting_id"]
    if posting["board"] != day1_board:
        return Claim(
            posting=posting["id"], board=posting["board"], claim="is_new",
            value=INSUFFICIENT, basis="no earlier observation",
            trace={"first_published": posting["fields"].get("first_published")},
            note="insufficient: 'new' means 'absent from an earlier "
                 "observation', and there is none for this board",
        )
    return Claim(
        posting=posting["id"], board=posting["board"], claim="is_new",
        value=pid not in day1_ids,
        basis="seen-state@2026-10-31",
        trace={"in_day1_state": pid in day1_ids,
               "first_published": posting["fields"].get("first_published")},
    )


def location(posting: dict) -> Claim:
    f = posting["fields"]
    value = posting.get("location") or f.get("location")
    if not value and isinstance(f.get("categories"), dict):
        value = f["categories"].get("location")
    return Claim(
        posting=posting["id"], board=posting["board"], claim="location",
        value=value or INSUFFICIENT,
        basis="field:location",
        trace={"location": f.get("location"),
               "secondaryLocations": f.get("secondaryLocations"),
               "categories.location": (f.get("categories") or {}).get("location")
               if isinstance(f.get("categories"), dict) else None,
               "country": f.get("country")},
    )


def remote_status(posting: dict) -> Claim:
    """From the board's own `isRemote`, with the other fields in the trace.

    A11's prediction 1 is about this claim: 140 postings say isRemote=true
    while their own workplaceType says Hybrid. The claim is deliberately
    generated from one field only, so that the check has something else to
    read. A claim that already consulted every field would leave the check
    nothing to do but repeat it.
    """
    f = posting["fields"]
    if "isRemote" not in f and "workplaceType" not in f:
        return Claim(
            posting=posting["id"], board=posting["board"],
            claim="remote_status", value=INSUFFICIENT,
            basis="no such field",
            trace={}, note="insufficient: this board ships no remote field",
        )
    value = ("remote" if f.get("isRemote") is True else
             "not remote" if f.get("isRemote") is False else INSUFFICIENT)
    note = ""
    if value is INSUFFICIENT or value == INSUFFICIENT:
        note = (f"insufficient: this board sent no isRemote field for this "
                f"posting. Its workplaceType is "
                f"{f.get('workplaceType')!r}, which this claim does not "
                f"read -- the claim is generated from one field on purpose, "
                f"so that the check has another to read.")
    return Claim(
        posting=posting["id"], board=posting["board"], claim="remote_status",
        value=value,
        basis="field:isRemote",
        note=note,
        trace={"isRemote": f.get("isRemote"),
               "workplaceType": f.get("workplaceType"),
               "secondaryLocations": f.get("secondaryLocations"),
               "location": f.get("location")},
    )


def work_authorization(posting: dict) -> Claim:
    """What the employer SAYS. E2 and E3 both bite here."""
    body = posting.get("body")
    if not body:
        return Claim(
            posting=posting["id"], board=posting["board"],
            claim="work_authorization", value=INSUFFICIENT,
            basis="no body", trace={},
            note="insufficient: this board ships no description",
        )
    m = AUTHORIZATION.search(body)
    if not m:
        return Claim(
            posting=posting["id"], board=posting["board"],
            claim="work_authorization", value=INSUFFICIENT,
            basis="body", trace={"matched": None},
            note="insufficient: the posting says nothing about it. Absence is "
                 "not denial (E3): this is NOT 'does not sponsor'.",
        )
    return Claim(
        posting=posting["id"], board=posting["board"],
        claim="work_authorization",
        value="the posting mentions work authorization or sponsorship",
        basis="body-span",
        span=_sentence(body, m.start(), m.end()),
        trace={"matched": m.group(0), "start": m.start(), "end": m.end()},
        note="E2: what the posting mentions, not what it grants",
    )


def pay(posting: dict) -> Claim:
    body = posting.get("body")
    if not body:
        return Claim(
            posting=posting["id"], board=posting["board"], claim="pay",
            value=INSUFFICIENT, basis="no body", trace={},
            note="insufficient: this board ships no description",
        )
    m = PAY_FIGURE.search(body)
    if not m:
        return Claim(
            posting=posting["id"], board=posting["board"], claim="pay",
            value=INSUFFICIENT, basis="body", trace={"matched": None},
            note="insufficient: no currency figure in the text. Not 'unpaid' "
                 "and not 'undisclosed by policy'.",
        )
    return Claim(
        posting=posting["id"], board=posting["board"], claim="pay",
        value=m.group(0).strip(),
        basis="body-span",
        span=_sentence(body, m.start(), m.end()),
        trace={"matched": m.group(0), "start": m.start(), "end": m.end()},
        note="the figure the posting prints, not a figure for the role",
    )


def score(posting: dict, decision: dict) -> Claim:
    s = decision.get("score")
    if s is None:
        return Claim(
            posting=posting["id"], board=posting["board"], claim="score",
            value=INSUFFICIENT, basis="filter",
            trace={"bucket": decision["bucket"],
                   "gate_failed": decision.get("gate_failed")},
            note="insufficient: a gate stopped it, or it has no body. Not a "
                 "score of zero (JS3's wrong version W1).",
        )
    return Claim(
        posting=posting["id"], board=posting["board"], claim="score",
        value=s["total"], basis=f"scorer:{s['scorer_version']}",
        trace={"total": s["total"], "per_signal": s["per_signal"],
               "evidence": [{"signal": h["signal"], "word": h["word"],
                             "points": h["points"], "sentence": h["sentence"],
                             "section": h.get("section")}
                            for h in s["hits"]],
               "threshold": s["threshold"],
               "bucket": decision["bucket"]},
    )


def for_posting(posting: dict, decision: dict, day1_live: dict,
                day1_board: str) -> list[Claim]:
    return [
        still_live(posting, day1_live),
        is_new(posting, set(day1_live), day1_board),
        location(posting),
        remote_status(posting),
        work_authorization(posting),
        pay(posting),
        score(posting, decision),
    ]
