"""Disagreement attribution helpers (CONTRACT.md §6).

classify() applies the contract's precedence; check_edit() enforces that a proposed clause
edit changes only the disputed phrase; agreement() and probe_order() compute the numbers the
loop uses to pick the next clause.
"""

POLICY, NOISE, EVIDENCE, WORDING = "POLICY", "NOISE", "EVIDENCE", "WORDING"


def classify(*, policy_denied, self_flip, same_test, same_evidence, distinct_readings):
    """Classify one valid split. Callers fold a quote that is still invalid into same_evidence=False."""
    if policy_denied:
        return POLICY
    if self_flip:
        return NOISE
    if not same_evidence:
        return EVIDENCE
    if distinct_readings and not same_test:
        return WORDING
    return NOISE


def _occurrences(text, phrase):
    starts, i = [], text.find(phrase)
    while i != -1:
        starts.append(i)
        i = text.find(phrase, i + 1)
    return starts


def check_edit(old_text, phrase, proposed_text):
    """True only if `phrase` occurs exactly once in old_text and proposed_text differs from
    old_text only by a nonempty replacement of that occurrence."""
    if not all(isinstance(s, str) for s in (old_text, phrase, proposed_text)) or not phrase:
        return False
    starts = _occurrences(old_text, phrase)
    if len(starts) != 1:
        return False
    prefix, suffix = old_text[:starts[0]], old_text[starts[0] + len(phrase):]
    if len(proposed_text) < len(prefix) + len(suffix):
        return False
    if not (proposed_text.startswith(prefix) and proposed_text.endswith(suffix)):
        return False
    replacement = proposed_text[len(prefix):len(proposed_text) - len(suffix)]
    return bool(replacement.strip()) and replacement != phrase


def agreement(pairs, scheduled):
    """pairs: {item_id: (verdict_a, verdict_b)}, a verdict is "pass", "fail" or None (no valid verdict).

    Agreement is matching valid pairs divided by all scheduled items; coverage (valid pairs /
    scheduled) is reported separately; with no valid pair, agreement is None (N/A).
    """
    n = len(scheduled)
    valid = [i for i in scheduled if i in pairs and None not in pairs[i]]
    match = [i for i in valid if pairs[i][0] == pairs[i][1]]
    splits = [i for i in valid if pairs[i][0] != pairs[i][1]]
    return {
        "scheduled": n,
        "valid_pairs": len(valid),
        "matching": len(match),
        "agreement": (len(match) / n) if (n and valid) else None,
        "coverage": (len(valid) / n) if n else None,
        "splits": splits,
    }


def clears(stats, threshold):
    return (stats["coverage"] == 1.0 and stats["agreement"] is not None
            and stats["agreement"] >= threshold)


def probe_order(stats_by_clause, rubric_order, exclude=()):
    """Unresolved clauses, lowest agreement first: N/A sorts first; ties go to the most valid
    splits, then rubric order."""
    cands = [c for c in rubric_order if c in stats_by_clause and c not in exclude]

    def key(c):
        s = stats_by_clause[c]
        a = -1.0 if s["agreement"] is None else s["agreement"]
        return (a, -len(s["splits"]), rubric_order.index(c))

    return sorted(cands, key=key)
