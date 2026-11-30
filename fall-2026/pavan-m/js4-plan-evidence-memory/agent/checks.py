"""JS4 checks (EVIDENCE.md). Each check takes a different path from the code that made the claim.

check_report      report numbers vs numbers recomputed from saved files (S9, planted 99)
recompute_diff    plain set arithmetic over str ids, separate from memory.observe (S6)
location_verbatim the raw location text, no aliases, no normalization tables (S6)
liveness_plan     run the whole liveness batch only if it fits the remaining budget (S6)
"""

VERBATIM_TARGETS = ("mountain view", "san francisco", "remote")


def check_report(reported, recomputed):
    """[(key, reported value, recomputed value)] for every key whose values differ.

    A key present on only one side is a mismatch (the other side is None)."""
    keys = list(reported) + [k for k in recomputed if k not in reported]
    out = []
    for k in keys:
        a, b = reported.get(k), recomputed.get(k)
        if a != b:
            out.append((k, a, b))
    return out


def recompute_diff(prior_live_ids, today_ids):
    prior = {str(i) for i in prior_live_ids}
    today = {str(i) for i in today_ids}
    return {"new": today - prior, "gone": prior - today, "still": today & prior}


def location_verbatim(raw_location, points):
    """Is the filter's location points value supported by the raw text alone?

    points == 0: no location claim was made, so nothing to support.
    points == 2: the raw text must literally contain one of VERBATIM_TARGETS
                 (case-insensitive). No aliases: "SF" is not "San Francisco" here.
    any other value: no verbatim rule exists, so it is not supported."""
    raw = raw_location if isinstance(raw_location, str) else ""
    result = {"raw": raw_location, "points": points, "matched": None}
    if points == 0:
        return result | {"supported": True, "reason": "0 location points: no location claim"}
    if points == 2:
        low = raw.lower()
        for phrase in VERBATIM_TARGETS:
            if phrase in low:
                return result | {"supported": True, "matched": phrase,
                                 "reason": f"raw text contains '{phrase}'"}
        return result | {"supported": False,
                         "reason": f"2 points claimed but raw text contains none of {VERBATIM_TARGETS}"}
    return result | {"supported": False, "reason": f"no verbatim rule for {points} location points"}


def liveness_plan(n_targets, remaining_requests):
    if n_targets <= 0:
        return "nothing_to_check"
    return "run" if remaining_requests >= n_targets else "skip_budget"
