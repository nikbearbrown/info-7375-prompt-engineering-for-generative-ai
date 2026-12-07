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

# A12. The first currency figure in a body is usually not pay. Ramp's blurb
# says it automates "over $275B in annualized spend", and the naive version
# of this claim reported $275 as the salary for 177 postings. Three tests,
# each of which the $275B case fails:
#
#   whole     the character after the figure is not alphanumeric and not `+`
#   cued      a pay word appears in the same sentence, with word boundaries
#             -- the first version had none, so "annual payment volume"
#             matched "annual pay"
#   not-size  the sentence contains no volume word
#
# A "not in a company section" rule was tried and dropped: JS3's heading
# classifier calls Linear's own compensation paragraph `company`, so it cost
# 15 legitimate claims and caught nothing the cue rule had not.
PAY_CUE = re.compile(
    r"\b(salary|salaries|compensation|base pay|pay range|pay for this role|"
    r"annual(?:ized)?\s+(?:pay|salary)\b|total rewards|cash compensation|"
    r"target earnings|\bOTE\b)", re.IGNORECASE)

PAY_VOLUME = re.compile(
    r"\b(payment volume|annualized spend|spend flows|in annual payment|"
    r"revenue|valuation|funding|raised|market cap|billion in|trillion)",
    re.IGNORECASE)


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
                f"posting. Its workplaceType is {f.get('workplaceType')!r}, "
                f"and this claim deliberately does not read it: it is the "
                f"only workplace field this board ships, so a claim built on "
                f"it would have nothing to be checked against. Measured "
                f"(A12): of 85 postings on this board the body mentions a "
                f"workplace word for 3, and for 1 of those 3 the body and "
                f"the field disagree.")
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
    rejected = []
    for m in PAY_FIGURE.finditer(body):
        after = body[m.end():m.end() + 1]
        sentence = _sentence(body, m.start(), m.end())
        if after.isalnum():
            rejected.append({"figure": m.group(0), "why": f"cut off before "
                             f"{after!r}"})
            continue
        if after == "+":
            rejected.append({"figure": m.group(0),
                             "why": "a floor, not a figure: followed by '+'"})
            continue
        if not PAY_CUE.search(sentence):
            rejected.append({"figure": m.group(0),
                             "why": "no pay word in the same sentence"})
            continue
        if PAY_VOLUME.search(sentence):
            rejected.append({"figure": m.group(0),
                             "why": "the sentence is about a volume, not pay"})
            continue
        return Claim(
            posting=posting["id"], board=posting["board"], claim="pay",
            value=m.group(0).strip(),
            basis="body-span",
            span=sentence,
            trace={"matched": m.group(0), "start": m.start(), "end": m.end(),
                   "figures_rejected_before_it": rejected},
            note="the figure the posting prints, in a sentence that says it "
                 "is pay. Not a figure for the role, and not an offer.",
        )
    return Claim(
        posting=posting["id"], board=posting["board"], claim="pay",
        value=INSUFFICIENT, basis="body",
        trace={"matched": None, "figures_rejected": rejected},
        note="insufficient: " + (
            f"{len(rejected)} currency figure(s) in the text and none of them "
            f"survives the pay tests (A12). Not 'unpaid' and not "
            f"'undisclosed by policy'."
            if rejected else
            "no currency figure in the text. Not 'unpaid' and not "
            "'undisclosed by policy'."),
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


def for_a_posting_that_is_gone(record: dict) -> list[Claim]:
    """A12(b). Claims about a posting the state has and the board no longer does.

    Before A12, X1 emitted claims only for the postings in the current
    corpus, so the 23 postings that disappeared were never claimed about and
    CL1 passed 140 of 140 with nothing to fail on. Two claims, which are the
    two the 2026-10-31 record can support -- `is_new` is meaningless for a
    posting that is gone, and `pay` and `score` need a body the Greenhouse
    list endpoint never shipped.
    """
    pid = record["posting_id"]
    return [
        Claim(posting=record["id"], board=record["board"], claim="still_live",
              value=True, basis="seen-state@2026-10-31",
              trace={"in_day1_state": True, "in_day2_capture": False,
                     "board": record["board"]},
              note="the state lists it live from the 2026-10-31 capture. The "
                   "board's 2026-11-11 response does not contain it, which is "
                   "what CL1 is for."),
        Claim(posting=record["id"], board=record["board"], claim="location",
              value=record.get("location") or INSUFFICIENT,
              basis="field:location@2026-10-31",
              trace={"location": record.get("location"),
                     "observed_at": "2026-10-31"}),
    ]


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
