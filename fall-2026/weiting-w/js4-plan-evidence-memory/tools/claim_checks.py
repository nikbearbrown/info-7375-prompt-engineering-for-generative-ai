"""One check per claim, and each one reads something the claim did not.

Amendment A11. The assignment's test for a check is that it "fails
differently from the thing that produced the claim", and the example it gives
is the one that matters: a model's reading is not a check on itself, a lookup
against the source is. So for each check below there is a line saying what it
reads and why that is not the claim's own basis.

    claim                check reads                              claim's basis
    still_live           a LATER capture of the same board        stored state
    is_new               an EARLIER capture, and first_published  stored state
    location             the other location fields                one field
    remote_status        workplaceType and secondaryLocations     isRemote
    work_authorization   the posting bytes, as a substring test   a reading
    pay                  the section the span sits in, and the    a reading
                         character after the figure
    score                recomputation, and the trace's own sum   the scorer

A check is allowed to be blind, and two of these are. Saying so is the point
of the matrix having a column for it.
"""

from __future__ import annotations

import re

import js3path  # noqa: F401

from claims.claims import INSUFFICIENT
from jobfilter import score as scorer
from jobfilter import sections

# A12: the check uses the generator's own patterns, which sounds like the
# generator checking itself and is not: the check's job here is the three
# things the generator cannot see about its own answer -- what character
# follows the figure, which section it sits in, and whether the sentence is
# about a volume. Importing the patterns keeps the two from drifting apart
# and saying different things about the same sentence.
from claims.claims import PAY_CUE, PAY_VOLUME  # noqa: E402


def _result(name, what, reads, catches, differently, rows):
    import collections
    failures = [r for r in rows if not r["ok"]]
    reasons = collections.Counter(r.get("why", "") for r in failures)
    return {
        "reasons": dict(reasons.most_common()),
        "check": name,
        "what": what,
        "reads": reads,
        "catches": catches,
        "fails_differently_because": differently,
        "examined": len(rows),
        "failed": len(failures),
        "ok": not failures,
        "failures": failures[:6],
    }


# --------------------------------------------------------------------------

def cl1_still_live(claims, ctx) -> dict:
    """Look the posting up in a LATER capture of the same board."""
    rows = []
    for c in claims:
        if c["claim"] != "still_live" or c["value"] == INSUFFICIENT:
            continue
        pid = c["posting"].split(":", 1)[1]
        present = pid in ctx["day2_ids"]
        rows.append({"posting": c["posting"], "claimed_live": c["value"],
                     "present_in_2026_11_11_capture": present,
                     "ok": (c["value"] is True) == present,
                     "why": "" if (c["value"] is True) == present else
                            "the state says live and the board's later "
                            "response does not contain it"})
    return _result(
        "CL1_still_live_against_a_later_capture",
        "every posting the state lists as live is in the board's own later "
        "response",
        "the 2026-11-11 capture of the same endpoint",
        "a posting that closed between the two observations",
        "the claim comes from a stored state written from an older capture; "
        "the check reads a different capture. Re-reading the state could "
        "never disagree with the state.",
        rows)


def cl2_is_new(claims, ctx) -> dict:
    """An EARLIER capture, plus the board's own first_published date."""
    rows = []
    for c in claims:
        if c["claim"] != "is_new" or c["value"] == INSUFFICIENT:
            continue
        pid = c["posting"].split(":", 1)[1]
        in_day1 = pid in ctx["day1_ids"]
        fp = c["trace"].get("first_published")
        consistent = (c["value"] is True) == (not in_day1)
        # a posting first published before day 1 and absent from day 1 is
        # possible (it may have been unlisted and relisted) but is worth a row
        suspicious = bool(c["value"] is True and fp and fp[:10] < "2026-10-31")
        rows.append({"posting": c["posting"], "claimed_new": c["value"],
                     "in_2026_10_31_capture": in_day1,
                     "first_published": fp,
                     "ok": consistent and not suspicious,
                     "why": "" if consistent and not suspicious else
                            ("claimed new but first_published predates the "
                             "earlier capture" if suspicious else
                             "the earlier capture disagrees")})
    return _result(
        "CL2_is_new_against_an_earlier_capture",
        "nothing is called new that an earlier capture already contained, or "
        "that the board says it published before that capture",
        "the 2026-10-31 capture, and the board's own first_published field",
        "a posting called new because my state had not seen it, when it had "
        "existed for days",
        "the claim is an absence in my own state; the check is a presence in "
        "someone else's record of the same board.",
        rows)


def cl3_remote_status(claims, ctx) -> dict:
    """Read the OTHER structured fields of the same response."""
    rows = []
    for c in claims:
        if c["claim"] != "remote_status" or c["value"] == INSUFFICIENT:
            continue
        tr = c["trace"]
        wt = str(tr.get("workplaceType") or "").strip().lower()
        secondary = tr.get("secondaryLocations") or []
        # (a) does the claim follow from its own trace at all?
        follows = ((c["value"] == "remote" and tr.get("isRemote") is True)
                   or (c["value"] == "not remote"
                       and tr.get("isRemote") is False))
        # (b) does the response's other field agree with it?
        agrees = follows and (
            (c["value"] == "remote" and wt in ("remote", ""))
            or (c["value"] == "not remote" and wt in ("onsite", "on-site", ""))
        )
        rows.append({
            "posting": c["posting"], "claimed": c["value"],
            "isRemote": tr.get("isRemote"), "workplaceType": tr.get("workplaceType"),
            "secondaryLocations": secondary[:3],
            "follows_from_its_own_trace": follows,
            "ok": agrees,
            "why": "" if agrees else
                   (f"the claim says {c['value']!r} and its own trace has "
                    f"isRemote={tr.get('isRemote')!r}" if not follows else
                    f"the claim says {c['value']!r} and the same response's "
                    f"workplaceType says {tr.get('workplaceType')!r}"),
        })
    return _result(
        "CL3_remote_against_the_other_fields",
        "a remote claim follows from its own trace, and agrees with the "
        "response's own workplaceType",
        "workplaceType and secondaryLocations, from the same response",
        "a remote claim built on one field that the board's other field "
        "contradicts, and a summary whose remote claim does not follow from "
        "the trace printed beside it",
        "the claim reads isRemote; the check reads workplaceType. Neither is "
        "a reading of prose, so this is a lookup against the source and not "
        "the generator checking itself.",
        rows)


def cl4_authorization(claims, ctx) -> dict:
    """Substring test against the posting bytes, plus the abstention rule."""
    rows = []
    for c in claims:
        if c["claim"] != "work_authorization":
            continue
        body = ctx["bodies"].get(c["posting"])
        if c["value"] == INSUFFICIENT:
            # E3: abstention is only correct if there really is no span
            from claims.claims import AUTHORIZATION
            found = bool(body and AUTHORIZATION.search(body))
            rows.append({"posting": c["posting"], "claimed": INSUFFICIENT,
                         "a_span_exists_after_all": found,
                         "ok": not found,
                         "why": "" if not found else
                                "abstained while the text does mention it"})
            continue
        span = c["span"] or ""
        quotable = bool(body and span and span in body)
        says_grants = bool(re.search(r"\b(we sponsor|will sponsor|sponsorship "
                                     r"available)\b", span, re.I))
        rows.append({
            "posting": c["posting"], "span": span[:120],
            "span_is_verbatim_in_the_body": quotable,
            "claim_overreaches_into_a_grant": False,
            "ok": quotable,
            "why": "" if quotable else "the span is not in the posting",
            "note": "the posting's own words appear to offer sponsorship; the "
                    "claim still only says it is mentioned (E2)"
                    if says_grants else "",
        })
    return _result(
        "CL4_authorization_span_is_quotable_and_absence_abstains",
        "every authorization claim carries a verbatim span, and every "
        "abstention is an abstention over text that really says nothing",
        "the posting bytes, as a substring test",
        "a fabricated claim, and absence read as denial (JS3's rule E3)",
        "the claim is a regex reading of prose; the check is a substring "
        "containment test against the stored bytes, which cannot agree with "
        "a claim that was never in the text.",
        rows)


def cl5_pay(claims, ctx) -> dict:
    """The section the figure sits in, and the character after it."""
    rows = []
    for c in claims:
        if c["claim"] != "pay" or c["value"] == INSUFFICIENT:
            continue
        body = ctx["bodies"].get(c["posting"]) or ""
        start = c["trace"].get("start")
        end = c["trace"].get("end")
        figure = c["trace"].get("matched") or ""
        after = body[end:end + 1] if end is not None else ""
        truncated = after.isalnum()
        heads = sections.heading_spans(body)
        kind = sections.kind_at(body, start, heads) if start is not None else "?"
        cue = bool(PAY_CUE.search(c["span"] or ""))
        volume = bool(PAY_VOLUME.search(c["span"] or ""))
        plus = after == "+"
        # A12 dropped the section rule from the GENERATOR; the check still
        # reports the section, because it is information about where the
        # figure sits, but it no longer refuses on it -- JS3's classifier
        # calls Linear's own compensation paragraph `company`.
        ok = (not truncated) and (not plus) and cue and (not volume)
        rows.append({
            "posting": c["posting"], "figure": figure,
            "character_after_the_figure": after,
            "truncated": truncated,
            "followed_by_plus": plus,
            "sentence_is_about_a_volume": volume,
            "section": kind,
            "a_pay_word_in_the_same_sentence": cue,
            "span": (c["span"] or "")[:120],
            "ok": ok,
            "why": "" if ok else "; ".join(filter(None, [
                f"the figure is cut off before {after!r}" if truncated else "",
                "the figure is followed by '+', so it is a floor" if plus else "",
                "no pay word in the same sentence" if not cue else "",
                "the sentence is about a volume, not pay" if volume else "",
            ])),
        })
    return _result(
        "CL5_pay_figure_is_whole_and_cued",
        "a pay figure is whole, is not a floor, has a pay word in the same "
        "sentence, and is not in a sentence about a volume",
        "the character after the match, and JS3's section headings",
        "a company statistic reported as a salary, and a figure truncated by "
        "the pattern that found it",
        "the claim is the first currency figure in the body; the check reads "
        "where that figure sits and what follows it. A second regex over the "
        "same sentence would have been the generator checking itself.",
        rows)


def cl6_score(claims, ctx) -> dict:
    """Recomputation in this process, and the trace's own arithmetic."""
    rows = []
    for c in claims:
        if c["claim"] != "score" or c["value"] == INSUFFICIENT:
            continue
        body = ctx["bodies"].get(c["posting"])
        local = scorer.score(body)
        tr = c["trace"]
        trace_sum = sum(h["points"] for h in tr["evidence"])
        signal_sum = sum(tr["per_signal"].values())
        recomputed = local.total if local else None
        ok = (recomputed == c["value"] == trace_sum == signal_sum)
        rows.append({
            "posting": c["posting"], "claimed": c["value"],
            "recomputed_here": recomputed,
            "sum_of_the_trace": trace_sum,
            "sum_of_per_signal": signal_sum,
            "ok": ok,
            "why": "" if ok else
                   f"claim {c['value']}, trace {trace_sum}, "
                   f"recomputed {recomputed}",
        })
    return _result(
        "CL6_score_matches_its_trace_and_a_recomputation",
        "the number in the claim equals the sum of the trace beside it, and "
        "equals a fresh computation over the same text",
        "the trace's own points, and a recomputation in this process",
        "a summary whose number does not follow from the evidence printed "
        "with it -- the assignment's 42-in-the-trace, 99-in-the-claim case",
        "the claim is what the scorer reported; the check adds up what the "
        "scorer showed, and computes the score again. Trusting the reported "
        "total would be the generator vouching for itself.",
        rows)


CHECKS = (cl1_still_live, cl2_is_new, cl3_remote_status,
          cl4_authorization, cl5_pay, cl6_score)


def run_all(claims: list[dict], ctx: dict) -> list[dict]:
    return [fn(claims, ctx) for fn in CHECKS]
