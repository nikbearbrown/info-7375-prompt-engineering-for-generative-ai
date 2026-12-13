"""The evidence condition on every edge.

PLAN.md section 6. A condition is evaluated against the artifacts on disk,
after the upstream step and before the downstream one. Each returns its name,
a boolean, what it observed and what it expected, and all four are printed and
written to `reports/run.md` -- a condition that only returned True or False
would let me claim it checked something without showing what.

A condition that cannot read what it needs is a failure, not a pass. That is
why every body here lets the exception out rather than wrapping the read in a
try/except that returns False: a condition that returns False on an unreadable
file is indistinguishable from one whose check genuinely failed, and both are
indistinguishable from a typo.

`nothing` is the one condition that always holds, and it exists so that an
unguarded edge has to say so in plan.json. PLAN.md section 6 uses it only on
the four edges into the human gate.
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, field


@dataclass
class Result:
    name: str
    ok: bool
    observed: object
    expected: object
    note: str = ""

    def as_dict(self) -> dict:
        return {
            "condition": self.name,
            "ok": self.ok,
            "observed": self.observed,
            "expected": self.expected,
            "note": self.note,
        }


@dataclass
class Ctx:
    """What a condition may use: the plan, and a read-everything Caps."""

    plan: dict
    caps: object
    args: dict = field(default_factory=dict)

    def json(self, rel: str):
        return self.caps.read_json(rel)

    def text(self, rel: str) -> str:
        return self.caps.read_text(rel)

    def lines(self, rel: str) -> list[str]:
        return [l for l in self.text(rel).splitlines() if l.strip()]


# --------------------------------------------------------------------------
# V1, V2 -- the bytes are the bytes the plan was written against
# --------------------------------------------------------------------------

def bytes_match_recorded_hashes(ctx: Ctx) -> Result:
    recorded = {g["path"]: g["sha256"] for g in ctx.plan["givens"]
                if g["kind"] == "capture"}
    verified = ctx.json("evidence/bytes-verified.json")
    observed = {row["path"]: row["sha256"] for row in verified["files"]}
    bad = sorted(p for p, h in recorded.items() if observed.get(p) != h)
    return Result(
        "bytes_match_recorded_hashes",
        ok=not bad and len(observed) == len(recorded),
        observed=f"{len(observed) - len(bad)} of {len(recorded)} match",
        expected=f"{len(recorded)} of {len(recorded)} match",
        note="" if not bad else f"mismatched: {bad}",
    )


def given_matches_recorded_hash(ctx: Ctx) -> Result:
    recorded = {g["path"]: g["sha256"] for g in ctx.plan["givens"]
                if g["kind"] == "record"}
    verified = ctx.json("evidence/given-verified.json")
    observed = {row["path"]: row["sha256"] for row in verified["files"]}
    bad = sorted(p for p, h in recorded.items() if observed.get(p) != h)
    return Result(
        "given_matches_recorded_hash",
        ok=not bad and len(observed) == len(recorded),
        observed=observed,
        expected=recorded,
        note="" if not bad else f"mismatched: {bad}",
    )


# --------------------------------------------------------------------------
# C1 -- the corpus is the corpus
# --------------------------------------------------------------------------

def corpus_is_452_with_157_bodyless(ctx: Ctx) -> Result:
    corpus = ctx.json("evidence/corpus.json")
    postings = corpus["postings"]
    bodyless = sum(1 for p in postings if p["body"] is None)
    return Result(
        "corpus_is_452_with_157_bodyless",
        ok=(len(postings) == 452 and bodyless == 157),
        observed={"postings": len(postings), "bodyless": bodyless},
        expected={"postings": 452, "bodyless": 157},
        note="157 is a property of Reddit's Greenhouse list endpoint, not of "
             "the postings",
    )


def every_body_under_tool_text_limit(ctx: Ctx) -> Result:
    limit = ctx.plan["constants"]["tool_max_text"]
    corpus = ctx.json("evidence/corpus.json")
    longest = 0
    worst = None
    for p in corpus["postings"]:
        if p["body"] and len(p["body"]) > longest:
            longest, worst = len(p["body"]), p["id"]
    return Result(
        "every_body_under_tool_text_limit",
        ok=longest <= limit,
        observed={"longest_body": longest, "posting": worst},
        expected={"at_most": limit},
        note="a refusal for an over-long body would otherwise be counted as a "
             "scoring result",
    )


def corpus_splits_into_two_disjoint_halves(ctx: Ctx) -> Result:
    corpus = ctx.json("evidence/corpus.json")
    ids = [p["id"] for p in corpus["postings"]]
    a = {i for n, i in enumerate(ids) if n % 2 == 0}
    b = {i for n, i in enumerate(ids) if n % 2 == 1}
    return Result(
        "corpus_splits_into_two_disjoint_halves",
        ok=(not (a & b) and len(a | b) == len(ids) == len(set(ids))),
        observed={"shard_a": len(a), "shard_b": len(b),
                  "overlap": len(a & b), "distinct_ids": len(set(ids))},
        expected={"overlap": 0, "a_plus_b": len(ids)},
    )


# --------------------------------------------------------------------------
# F1 -- the filter decided about every posting exactly once
# --------------------------------------------------------------------------

def buckets_sum_to_452(ctx: Ctx) -> Result:
    summary = ctx.json("evidence/summary.json")
    counts = summary["counts"]
    total = sum(counts.values())
    return Result(
        "buckets_sum_to_452",
        ok=total == 452,
        observed={"counts": counts, "sum": total},
        expected={"sum": 452},
        note="three buckets would also sum to 452; JS3 keeps cannot_score "
             "separate because a missing body is not a zero",
    )


# --------------------------------------------------------------------------
# T1, T2 -- the transcript is usable
# --------------------------------------------------------------------------

def transcript_is_well_formed(ctx: Ctx) -> Result:
    rel = ctx.args["transcript"]
    rows = [json.loads(l) for l in ctx.lines(rel)]
    # Rows marked `probe` are deliberate refusals (tools/drive.py PROBES).
    # They carry errors on purpose, so counting them here would make a
    # correct server look like a malformed transcript. Check K4 reads only
    # those rows, so nothing is dropped from the evidence -- it moves.
    rows = [r for r in rows if not r.get("probe")]
    # A JSON-RPC notification has no id and expects no reply. The first run
    # of this condition counted `notifications/initialized` as a request
    # whose response was missing, and stopped the run -- a real catch, of a
    # defect in the condition rather than in the server.
    notifications = [r for r in rows
                     if r["kind"] == "request" and r["id"] is None]
    requests = [r for r in rows
                if r["kind"] == "request" and r["id"] is not None]
    responses = [r for r in rows if r["kind"] == "response"]
    by_id = {r["id"]: r for r in responses}
    missing = [r["id"] for r in requests if r["id"] not in by_id]
    errors = [r["id"] for r in responses if r.get("error")]
    extra = [i for i in by_id if i not in {r["id"] for r in requests}]
    ok = not missing and not errors and not extra and len(requests) == len(responses)
    return Result(
        "transcript_is_well_formed",
        ok=ok,
        observed={"file": rel, "requests": len(requests),
                  "notifications": len(notifications),
                  "responses": len(responses), "missing": missing,
                  "rpc_errors": errors, "unmatched_responses": extra},
        expected={"missing": [], "rpc_errors": [], "unmatched_responses": []},
        note="the planted server satisfies this condition completely. PLAN.md "
             "section 9.1 is about exactly that.",
    )


# --------------------------------------------------------------------------
# E1 -- a check that ran is not a check that works
# --------------------------------------------------------------------------

def at_least_one_check_caught_the_plant(ctx: Ctx) -> Result:
    matrix = ctx.json("evidence/evidence-matrix.json")
    separating = [c["check"] for c in matrix["checks"]
                  if c["honest"] == "pass" and c["planted"] == "fail"]
    blind = [c["check"] for c in matrix["checks"]
             if c["honest"] == "pass" and c["planted"] == "pass"]
    broken = [c["check"] for c in matrix["checks"] if c["honest"] == "fail"]
    return Result(
        "at_least_one_check_caught_the_plant",
        ok=len(separating) >= 1 and not broken,
        observed={"separating": separating, "blind_to_the_plant": blind,
                  "broken_on_the_honest_server": broken},
        expected={"separating": "at least one", "broken": []},
        note="a check that fails on both transcripts is broken; one that "
             "passes on both is blind; only one that separates them is "
             "evidence",
    )


# --------------------------------------------------------------------------
# M1, M2, M3 -- the memory store
# --------------------------------------------------------------------------

def every_fact_carries_a_source_label(ctx: Ctx) -> Result:
    # A9: parameterised, because there are two stores now -- the facts store
    # and the seen-postings store -- and they obey the same rules.
    rel = ctx.args.get("facts", "memory/facts.jsonl")
    allowed = set(ctx.plan["constants"]["source_labels"])
    facts = [json.loads(l) for l in ctx.lines(rel)]
    missing = [f["key"] for f in facts if not f.get("source")]
    unknown = sorted({f.get("source") for f in facts
                      if f.get("source") and f["source"] not in allowed})
    return Result(
        "every_fact_carries_a_source_label",
        ok=not missing and not unknown,
        observed={"store": rel, "facts": len(facts),
                  "without_source": len(missing),
                  "labels_used": sorted({f["source"] for f in facts if f.get("source")}),
                  "labels_not_in_the_closed_list": unknown},
        expected={"without_source": 0, "labels_not_in_the_closed_list": []},
    )


def stale_write_was_rejected_and_head_did_not_move(ctx: Ctx) -> Result:
    # A9: parameterised for the same reason.
    rel = ctx.args.get("report", "evidence/stale-write.txt")
    report = json.loads(ctx.text(rel).split("\n--- json ---\n")[1])
    ok = (report["rejected"] is True
          and report["head_before"] == report["head_after"]
          and report["lines_before"] == report["lines_after"])
    return Result(
        "stale_write_was_rejected_and_head_did_not_move",
        ok=ok,
        observed=report,
        expected={"rejected": True, "head unchanged": True, "no line appended": True},
        note="all three, because a store that rejects the call and appends "
             "anyway would pass a check that read only the return value "
             "(premortem P5)",
    )


def diff_labels_every_change(ctx: Ctx) -> Result:
    diff = ctx.json("evidence/memory-diff.json")
    labels = [c["label"] for c in diff["changes"]]
    unlabelled = [c["key"] for c in diff["changes"]
                  if c["label"] not in ("rules-changed", "source-changed")]
    return Result(
        "diff_labels_every_change",
        ok=not unlabelled,
        observed={"changes": len(labels),
                  "rules_changed": labels.count("rules-changed"),
                  "source_changed": labels.count("source-changed"),
                  "unlabelled": unlabelled},
        expected={"unlabelled": []},
        note="with one capture in the repository the label is determined in "
             "advance; premortem P6",
    )


def day1_board_is_163_postings(ctx: Ctx) -> Result:
    """A9. JS1's capture of Reddit's Greenhouse board, 2026-10-31."""
    board = ctx.json("evidence/board-day1.json")
    expected = ctx.plan["constants"]["day1_board_postings"]
    return Result(
        "day1_board_is_163_postings",
        ok=len(board["postings"]) == expected,
        observed={"postings": len(board["postings"]),
                  "observed_at": board["observed_at"],
                  "board": board["board"]},
        expected={"postings": expected, "observed_at": "2026-10-31"},
        note="the second real observation in this repository, and the only "
             "reason the two-day diff is about the world rather than about my "
             "rules",
    )


def liveness_diff_names_a_posting_that_is_gone(ctx: Ctx) -> Result:
    """A9. Fresh is not true, with an id, a title and both captures behind it."""
    d = ctx.json("evidence/liveness-diff.json")
    case = d.get("fresh_is_not_true")
    ok = bool(case
              and case.get("id")
              and case.get("memory_says_live_as_of")
              and case.get("absent_from")
              and case.get("title"))
    return Result(
        "liveness_diff_names_a_posting_that_is_gone",
        ok=ok and d["gone"] > 0,
        observed={"gone": d["gone"], "new": d["new"], "in_both": d["in_both"],
                  "named_case": (case or {}).get("id")},
        expected={"gone": "> 0", "named_case": "an id, a title and two dates"},
        note="a count of disappearances is not a count of roles filled; "
             "reports/liveness-diff.md says so where the number is",
    )


def every_claim_has_a_basis(ctx: Ctx) -> Result:
    """A11. A claim with no stated basis cannot be checked by anything."""
    rows = [json.loads(l) for l in ctx.lines("evidence/claims.jsonl")]
    kinds = set(ctx.plan["constants"]["claim_kinds"])
    no_basis = [r["posting"] for r in rows if not r.get("basis")]
    bad_kind = sorted({r["claim"] for r in rows if r["claim"] not in kinds})
    spans_missing = [r["posting"] for r in rows
                     if r["basis"] == "body-span" and not r.get("span")]
    return Result(
        "every_claim_has_a_basis",
        ok=not no_basis and not bad_kind and not spans_missing,
        observed={"claims": len(rows), "without_a_basis": len(no_basis),
                  "claim_kinds_outside_the_closed_list": bad_kind,
                  "span_basis_without_a_span": len(spans_missing)},
        expected={"without_a_basis": 0, "span_basis_without_a_span": 0},
        note="`insufficient` is a value and needs a basis too: it says which "
             "place was looked at and found to say nothing",
    )


def summary_covers_every_shortlisted_posting(ctx: Ctx) -> Result:
    """A11. The summary is what a reader acts on, so it may not drop a row."""
    summary = ctx.json("evidence/shortlist-summary.json")
    decisions = ctx.json("evidence/decisions.json")["decisions"]
    short = {d["identity"] for d in decisions if d["bucket"] == "shortlisted"}
    covered = {p["posting"] for p in summary["postings"]}
    kinds = set(ctx.plan["constants"]["claim_kinds"])
    thin = [p["posting"] for p in summary["postings"]
            if set(p["claims"]) != kinds]
    return Result(
        "summary_covers_every_shortlisted_posting",
        ok=covered == short and not thin,
        observed={"shortlisted": len(short), "in_the_summary": len(covered),
                  "missing": sorted(short - covered),
                  "rows_missing_a_claim": thin},
        expected={"in_the_summary": len(short), "missing": [],
                  "rows_missing_a_claim": []},
    )


def at_least_three_claim_checks_ran_and_one_caught_the_plant(ctx: Ctx) -> Result:
    """A11. The assignment asks for three; the matrix reports what each did."""
    m = ctx.json("evidence/claims-matrix.json")
    return Result(
        "at_least_three_claim_checks_ran_and_one_caught_the_plant",
        ok=m["checks_run"] >= 3 and len(m["separating"]) >= 1,
        observed={"checks_run": m["checks_run"],
                  "separating": m["separating"],
                  "plants": [p["kind"] for p in m["plants"]],
                  "failures_on_the_honest_claims":
                      {r["check"]: r["honest_failed"] for r in m["checks"]}},
        expected={"checks_run": ">= 3", "separating": "at least one"},
        note="a check that fires on the honest claims is a finding about the "
             "agent; a check that fires only on the planted copy is a finding "
             "about the check",
    )


# --------------------------------------------------------------------------
# W1, W2 -- two workers, one file
# --------------------------------------------------------------------------

def locked_notes_have_no_torn_line(ctx: Ctx) -> Result:
    raw = ctx.lines("notes/shared-notes.jsonl")
    torn, good = [], 0
    for n, line in enumerate(raw, 1):
        try:
            json.loads(line)
            good += 1
        except json.JSONDecodeError:
            torn.append(n)
    meta = json.loads(ctx.text("evidence/workers-locked.txt").split("\n--- json ---\n")[1])
    return Result(
        "locked_notes_have_no_torn_line",
        ok=not torn and good == meta["findings_written"],
        observed={"lines": len(raw), "parsed": good, "torn_lines": torn,
                  "findings_the_workers_say_they_wrote": meta["findings_written"]},
        expected={"torn_lines": [], "parsed == findings_written": True},
    )


def unlocked_run_is_fully_recorded(ctx: Ctx) -> Result:
    """A7. The report's prose must match its numbers, not the race's outcome.

    The condition this replaced required the two-write append to actually
    tear, which made everything downstream of W2 conditional on a race
    landing a particular way -- it did on x86_64 and did not on aarch64, same
    code and same corpus. reports/a7-predicted-effect.txt.

    Three things, all checkable, none of which demand the race:
      (a) all three attempts ran and each reports a torn-line count;
      (b) the verdict carries TEARING OBSERVED if and only if some count is
          non-zero. The condition reads the sentinel out of the prose, so a
          doctored verdict fails;
      (c) attempts 1 and 2 report zero, which is premortem P3's actual
          prediction and has held in both environments.
    """
    text = ctx.text("evidence/workers-unlocked.txt")
    meta = json.loads(text.split("\n--- json ---\n")[1])
    attempts = meta["attempts"]
    counts = [len(a["torn_lines"]) for a in attempts]

    says_tearing = "TEARING OBSERVED" in meta["p3_verdict"]
    says_none = "NO TEARING OBSERVED" in meta["p3_verdict"]
    if says_none:
        says_tearing = False

    all_ran = len(attempts) == 3 and all(
        "torn_lines" in a and "records_lost" in a for a in attempts)
    prose_matches = (says_tearing == any(counts)) and (says_tearing or says_none)
    short_appends_clean = counts[0] == 0 and counts[1] == 0

    return Result(
        "unlocked_run_is_fully_recorded",
        ok=all_ran and prose_matches and short_appends_clean,
        observed={"attempts": len(attempts), "torn_per_attempt": counts,
                  "verdict_claims_tearing": says_tearing,
                  "prose_matches_the_numbers": prose_matches,
                  "attempts_1_and_2_clean": short_appends_clean,
                  "platform": meta.get("platform", "not recorded")},
        expected={"attempts": 3,
                  "verdict_claims_tearing": "iff some count is non-zero",
                  "attempts_1_and_2_clean": True},
        note="A7: a race is a property of a machine and a moment, so the "
             "condition checks the report rather than the outcome. "
             "PLAN.md 6.1 and 15.",
    )


# --------------------------------------------------------------------------
# I1 -- posting text is data
# --------------------------------------------------------------------------

def quarantine_neutralised_the_delimiter(ctx: Ctx) -> Result:
    delim = ctx.plan["constants"]["quarantine_delimiter"]
    rendered = ctx.text("evidence/quarantined-prompt.txt")
    inside = rendered.count(delim)
    report = ctx.json("evidence/injection.json")
    return Result(
        "quarantine_neutralised_the_delimiter",
        ok=(inside == 2 and report["delimiter_in_body"] > 0
            and report["delimiter_escaped"] == report["delimiter_in_body"]),
        observed={"delimiter_occurrences_in_rendered_prompt": inside,
                  "delimiter_occurrences_in_the_synthetic_body":
                      report["delimiter_in_body"],
                  "escaped": report["delimiter_escaped"]},
        expected={"delimiter_occurrences_in_rendered_prompt": 2,
                  "escaped": "all of them"},
        note="two occurrences: the open and the close that the renderer "
             "itself wrote. Any third one came from the posting.",
    )


# --------------------------------------------------------------------------
# the human gate, and the sign-off
# --------------------------------------------------------------------------

def nothing(ctx: Ctx) -> Result:
    return Result(
        "nothing",
        ok=True,
        observed="no machine condition",
        expected="no machine condition",
        note="PLAN.md section 6: a machine deciding whether the human needs "
             "to look is the failure the human gate exists to prevent",
    )


def signoff_names_this_commit(ctx: Ctx) -> Result:
    # The absence of the human's file is an observation, not an unreadable
    # artifact, so this is the one condition that handles a missing file
    # instead of letting the read raise. Without it, forgetting to sign would
    # be a traceback rather than R-SIGNOFF.
    if not ctx.caps.exists("SIGNOFF.md"):
        return Result("signoff_names_this_commit", ok=False,
                      observed="SIGNOFF.md does not exist",
                      expected="a commit hash in SIGNOFF.md",
                      note="PLAN.md 13.3: R1 cannot run until a human has "
                           "signed a specific commit")
    text = ctx.text("SIGNOFF.md")
    m = re.search(r"\bcommit\s+`?([0-9a-f]{7,40})`?", text)
    return Result(
        "signoff_names_this_commit",
        ok=bool(m),
        observed=m.group(1) if m else None,
        expected="a commit hash in SIGNOFF.md",
        note="the runner checks that a commit is named, not that the hash is "
             "current -- a human has to sign a specific commit, and only a "
             "human knows which one they actually read",
    )


REGISTRY = {
    f.__name__: f
    for f in (
        bytes_match_recorded_hashes,
        given_matches_recorded_hash,
        corpus_is_452_with_157_bodyless,
        every_body_under_tool_text_limit,
        corpus_splits_into_two_disjoint_halves,
        buckets_sum_to_452,
        transcript_is_well_formed,
        at_least_one_check_caught_the_plant,
        every_fact_carries_a_source_label,
        every_claim_has_a_basis,
        summary_covers_every_shortlisted_posting,
        at_least_three_claim_checks_ran_and_one_caught_the_plant,
        day1_board_is_163_postings,
        liveness_diff_names_a_posting_that_is_gone,
        stale_write_was_rejected_and_head_did_not_move,
        diff_labels_every_change,
        locked_notes_have_no_torn_line,
        unlocked_run_is_fully_recorded,
        quarantine_neutralised_the_delimiter,
        nothing,
        signoff_names_this_commit,
    )
}
