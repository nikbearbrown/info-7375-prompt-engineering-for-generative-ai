"""Deciding what the agent gets to see, when it cannot see everything.

WHY THIS MODULE EXISTS

`agent/loop.py` used to render every collected evidence record into every
prompt. That is fine for three records and a catastrophe for a hundred. In the
live run preserved at evidence/runs/dev-stale-cache-01-live-02/ the agent
collected 116 records; the prompt built from them ran roughly five times past
the input ceiling the model would actually read, and ollama capped it in
silence. The instruction block was cut away, so the model stopped emitting
actions; the journal was cut away, so the model stopped remembering what it
had already done. Both read, from the outside, exactly like a 7B model being
stupid. Neither was.

That is the same failure this project already recorded once, against the
single-prompt baseline, as docs/CONTRACT-CHANGES.md C-007. It was found there
and not looked for here.

So: the prompt gets a budget, the budget is derived from a MEASURED ceiling
rather than a guess, and what is dropped is dropped on purpose, by a rule
fixed in advance, and written down in the step record.

THE ORDER OF OPERATIONS IS THE POLICY
  1. Never drop the instructions, the tool list, or the journal. Those are
     what the model needs in order to act at all; an agent that can still see
     a hundred log lines but no longer knows it may call a tool is worse off
     than one that sees ten log lines and knows what to do with them.
  2. Remove exact duplicates. Free, lossless, and on the preserved run it
     alone removes 59 of 116 records -- the four repeated read_deploys calls
     returned the same three deploy events each time.
  3. Rank what survives, and spend the remaining budget top-down.
  4. Below the full-content line, keep a one-line REFERENCE for as many more
     as fit, so the model can see that a record exists even when it cannot
     see inside it.
  5. Only then omit, and say in the prompt how many were omitted and that the
     full text is on disk.

NOTHING IS EVER DELETED. Every record stays in evidence.json at full length.
This module decides what is QUOTED, not what is kept.

NO GROUND TRUTH, NO SCENARIO IDENTITY. The ranking below reads severity,
kind and recency off each record. It does not know the scenario, the fault
family, or the answer, and it cannot: nothing of the sort is passed in.
"""

from __future__ import annotations

import hashlib
import json

#: Characters of any one record's content that may be quoted in a prompt.
#: The mean record in the preserved run is 189 characters, so this truncates
#: the long tail and almost nothing else.
PER_RECORD_CHARS = 400

#: How the evidence allocation is split. Full content buys comprehension;
#: references buy awareness that something exists. Both are worth having, and
#: spending the whole budget on full content means the model cannot tell the
#: difference between "no such evidence" and "evidence I was not shown".
FULL_SHARE = 0.70
REF_SHARE = 0.20
#: The remaining 10% is slack.

#: Characters held back for the "and N more" summary BEFORE anything is
#: chosen. It has to be reserved rather than paid for afterwards: appending
#: it after the allocations were spent is how the budgeted renderer first
#: overran its own budget by 48 characters at num_ctx 4096 -- a small number
#: and exactly the wrong kind of bug for this module to have.
SUMMARY_RESERVE = 320

#: Severity, read from the record's own content. Deliberately coarse.
SEVERITY_WEIGHTS = {
    "fatal": 3,
    "critical": 3,
    "error": 3,
    "warn": 2,
    "warning": 2,
    "info": 0,
    "debug": 0,
    "trace": 0,
}

#: A floor by kind. Deploy events are few, short, and are the things an action
#: can target, so losing them costs the agent its only grounded action
#: vocabulary (see C-004 and C-008 on action groundedness). Trace spans are
#: likewise few. Log lines are many and carry no floor.
KIND_FLOOR = {
    "deploy_event": 1.5,
    "trace_span": 1.0,
    "log_line": 0.0,
}


def content_digest(record):
    """Identity of a record's CONTENT, ignoring which call produced it.

    The tools already compute a sha256 per record; use it when present rather
    than hashing the same bytes twice, and fall back to hashing so that a
    record from some other producer still dedupes.
    """
    existing = record.get("sha256")
    if isinstance(existing, str) and existing:
        return existing
    payload = "%s\x00%s" % (record.get("kind", ""), record.get("content", ""))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _level_of(record):
    """Best-effort severity for a record. Unknown is not an error: it is 0."""
    content = record.get("content")
    if not isinstance(content, str):
        return 0
    # Log lines and trace spans are JSON; parse rather than substring-match,
    # so that the word "error" inside a message body does not promote an
    # info-level line. A line that says 'retrying after error' is info.
    try:
        parsed = json.loads(content)
    except (ValueError, TypeError):
        return 0
    if not isinstance(parsed, dict):
        return 0
    for key in ("level", "severity", "status"):
        value = parsed.get(key)
        if isinstance(value, str):
            weight = SEVERITY_WEIGHTS.get(value.strip().lower())
            if weight is not None:
                return weight
    # A trace span can carry a boolean error flag instead of a level.
    if parsed.get("error") is True:
        return 3
    return 0


def priority(record, position, total):
    """Rank one record. Higher sorts earlier. Deterministic.

    THE RULE, FIXED BEFORE ANY EVALUATION RUN AND IDENTICAL FOR EVERY
    SCENARIO:

        4 * severity  +  2 * kind_floor  +  recency

    severity   0, 2 or 3 from the record's own level field
    kind_floor a small constant per kind, see KIND_FLOOR
    recency    position in collection order, scaled into [0, 1)

    Recency is the tie-breaker rather than a driver: the records the agent
    asked for most recently are the ones it is currently reasoning about, but
    an error line from step 2 should still outrank an info line from step 7.

    IS RANKING ERRORS FIRST THE SAME AS HANDING OVER THE ANSWER? No, and it
    is worth being precise about why, because it is a fair thing to ask.
    Ten of the eighteen evaluation scenarios contain no error-level log lines
    at all, so on those this rule reorders nothing of consequence. On the trap
    scenarios the loud lines deliberately name the wrong subsystem, so
    error-first actively points away from the cause. The rule is a triage
    heuristic of the sort any on-call engineer applies before reading
    anything; it is applied identically everywhere, it never sees a label,
    and it is recorded here before the runs rather than tuned after them.
    """
    recency = (float(position) / float(total)) if total else 0.0
    return (
        4.0 * _level_of(record)
        + 2.0 * KIND_FLOOR.get(record.get("kind"), 0.0)
        + recency
    )


def dedupe(evidence):
    """Split into (unique, duplicates). Order preserved; first occurrence wins.

    A duplicate entry is {"evidence_id", "same_as"} so the prompt can still
    say "you have seen this one twice" if it ever needs to, and so the step
    record can name exactly which ids were collapsed.
    """
    seen = {}
    unique = []
    duplicates = []
    for record in evidence:
        digest = content_digest(record)
        first = seen.get(digest)
        if first is None:
            seen[digest] = record["evidence_id"]
            unique.append(record)
        else:
            duplicates.append(
                {"evidence_id": record["evidence_id"], "same_as": first}
            )
    return unique, duplicates


def render_full(record, cap=PER_RECORD_CHARS):
    content = record.get("content", "")
    if len(content) > cap:
        content = content[:cap] + "...[cut here, full text on disk]"
    return "  %s %s %s %s" % (
        record["evidence_id"],
        record.get("kind", "?"),
        json.dumps(record.get("locator", {}), sort_keys=True),
        content,
    )


def render_ref(record):
    """One line that says a record exists, without quoting it."""
    return "  %s %s %s (not quoted here)" % (
        record["evidence_id"],
        record.get("kind", "?"),
        json.dumps(record.get("locator", {}), sort_keys=True),
    )


def _omission_summary(omitted):
    if not omitted:
        return []
    kinds = {}
    for record in omitted:
        kinds[record.get("kind", "?")] = kinds.get(record.get("kind", "?"), 0) + 1
    breakdown = ", ".join("%d %s" % (n, k) for k, n in sorted(kinds.items()))
    ids = [r["evidence_id"] for r in omitted]
    return [
        "  ... and %d more records collected but not shown in this prompt"
        % len(omitted),
        "      (%s; %s to %s)." % (breakdown, min(ids), max(ids)),
        "      Their full text is on disk. To see any of them, narrow your",
        "      next tool call -- do not cite a record you have not read.",
    ]


def plan(evidence, char_budget, per_record_chars=PER_RECORD_CHARS):
    """Choose what to quote. Returns the rendered lines and what it cost.

    `char_budget` is what is left for evidence AFTER the instructions, the
    tool list and the journal have been laid out -- the caller measures those
    and passes the remainder, so this is an exact budget and not a fraction
    guessed in advance.

    Returns a dict:
        lines                 the evidence section, ready to join
        chars                 how many characters those lines occupy
        total                 records handed in
        unique                records after dedupe
        included_full         ids quoted in full
        included_ref          ids named but not quoted
        omitted               ids neither quoted nor named
        duplicates_dropped    ids collapsed as exact duplicates
    """
    evidence = list(evidence)
    total = len(evidence)
    unique, duplicates = dedupe(evidence)

    if not unique:
        return {
            "lines": ["  (none yet)"],
            "chars": len("  (none yet)"),
            "total": total,
            "unique": 0,
            "included_full": [],
            "included_ref": [],
            "omitted": [],
            "duplicates_dropped": [d["evidence_id"] for d in duplicates],
        }

    order = {r["evidence_id"]: i for i, r in enumerate(unique)}
    ranked = sorted(
        unique,
        key=lambda r: (-priority(r, order[r["evidence_id"]], len(unique)),
                       r["evidence_id"]),
    )

    usable = max(int(char_budget) - SUMMARY_RESERVE, 0)
    full_budget = int(usable * FULL_SHARE)
    ref_budget = int(usable * REF_SHARE)

    chosen_full, chosen_ref, omitted = [], [], []
    spent_full = spent_ref = 0
    for record in ranked:
        line = render_full(record, per_record_chars)
        if spent_full + len(line) + 1 <= full_budget:
            chosen_full.append(record)
            spent_full += len(line) + 1
            continue
        ref = render_ref(record)
        if spent_ref + len(ref) + 1 <= ref_budget:
            chosen_ref.append(record)
            spent_ref += len(ref) + 1
            continue
        omitted.append(record)

    # Rendered back in collection order, not rank order. Rank decides what
    # survives; it has no business deciding what the model reads first, and
    # evidence out of chronological order is harder to reason about.
    chosen_full.sort(key=lambda r: order[r["evidence_id"]])
    chosen_ref.sort(key=lambda r: order[r["evidence_id"]])
    omitted.sort(key=lambda r: order[r["evidence_id"]])

    lines = [render_full(r, per_record_chars) for r in chosen_full]
    if chosen_ref:
        lines.append("  -- collected, not quoted (narrow a tool call to read them):")
        lines.extend(render_ref(r) for r in chosen_ref)
    lines.extend(_omission_summary(omitted))

    return {
        "lines": lines,
        "chars": sum(len(line) + 1 for line in lines),
        "total": total,
        "unique": len(unique),
        "included_full": [r["evidence_id"] for r in chosen_full],
        "included_ref": [r["evidence_id"] for r in chosen_ref],
        "omitted": [r["evidence_id"] for r in omitted],
        "duplicates_dropped": [d["evidence_id"] for d in duplicates],
    }
