"""Summary: one Claude call that produces checkable claims (PLAN.md step 6).

Reads ONLY this run's notes (filtered by run_id here, whatever it is given),
the step-3 counts, and, for postings Worker B judged in this run, their
title, location and content inside untrusted data blocks.

Output contract (JSON only):
  {"claims": [{"posting_id": <int|null>, "type": <type>, "value": ...,
               "text": <str>}]}
  live         value true/false     posting is on the board now
  new          value true/false     posting was not in memory
  location     value <str>          the posting's location
  sponsorship  value <str>          verbatim quote from the content
  pay          value <str>          pay as written in the content
  count        value {"of": <count name>, "n": <int>}, posting_id null
Every claim is checked in js4.checks; nothing here trusts the output.
"""

import json

from js4.budget import BudgetExhausted
from js4.claude import UNTRUSTED_PREAMBLE, sha256_text, untrusted_block
from js4.notes import entries_for_run

PROMPT_VERSION = "js4-summary-v1"
CLAIM_TYPES = ("live", "new", "location", "sponsorship", "pay", "count")
CLAIM_KEYS = frozenset({"posting_id", "type", "value", "text"})
MAX_CLAIMS = 30
MAX_CONTENT_CHARS = 6000

OK, REJECTED, NOT_RUN, BUDGET = "ok", "rejected", "not run", "budget"


class SummaryInvalid(Exception):
    pass


def build_prompt(run_id, notes, counts, postings_by_id):
    a = [e for e in notes if e["worker"] == "A"]
    b = [e for e in notes if e["worker"] == "B"]
    lines = [
        "You write a short, checkable summary of one job-board run for "
        "Priya Nair (fictional persona), an ML/AI engineer.",
        "Every claim you write is checked against the saved data; a claim "
        "that cannot be checked fails.",
        "",
        UNTRUSTED_PREAMBLE,
        "",
        f"run_id: {run_id}",
        "Counts for this run (name: number): " +
        ", ".join(f"{k}: {v}" for k, v in sorted(counts.items())),
        "",
        "Worker A rule scores (posting_id, score, decision):",
        *[f"- {e['posting_id']}, {e.get('score')}, {e.get('decision')}"
          for e in a],
        "",
        "Worker B judgments (posting_id, verdict):",
        *[f"- {e['posting_id']}, {e.get('verdict') or e.get('status')}"
          for e in b],
        "",
        "Postings Worker B judged:",
    ]
    for e in b:
        p = postings_by_id.get(e["posting_id"])
        if p is None:
            continue
        lines += [
            f"posting.id: {p['id']}",
            untrusted_block("field=title", p["title"]),
            untrusted_block("field=location", p["location"]),
            untrusted_block("field=content",
                            p["content_unescaped"][:MAX_CONTENT_CHARS]),
            "",
        ]
    lines += [
        "Respond with JSON only: no prose, no Markdown, no code fences.",
        'Exact shape: {"claims": [{"posting_id": <int or null>, "type": '
        '"live"|"new"|"location"|"sponsorship"|"pay"|"count", "value": ..., '
        '"text": <str>}]}',
        f"- At most {MAX_CLAIMS} claims.",
        "- live/new: value true or false. location: value is the location "
        "exactly as in the location block. sponsorship: value is a quote "
        "copied character for character from that posting's content block. "
        "pay: value is the pay text as written in the content block.",
        '- count: posting_id null, value {"of": <a count name above>, '
        '"n": <int>}.',
        "- text: one sentence for a human reader. Do not put posting ids or "
        "numbers in text that are not in the posting's content or the "
        "counts above.",
    ]
    return "\n".join(lines)


def _is_int(v):
    return isinstance(v, int) and not isinstance(v, bool)


def validate(raw):
    try:
        data = json.loads(raw.strip())
    except (AttributeError, json.JSONDecodeError) as exc:
        raise SummaryInvalid(f"not JSON-only output: {exc}") from None
    if not isinstance(data, dict) or set(data) != {"claims"}:
        raise SummaryInvalid('top level must be {"claims": [...]}')
    claims = data["claims"]
    if not isinstance(claims, list) or len(claims) > MAX_CLAIMS:
        raise SummaryInvalid(f"claims must be a list of at most {MAX_CLAIMS}")
    for i, c in enumerate(claims):
        if not isinstance(c, dict) or set(c) != CLAIM_KEYS:
            raise SummaryInvalid(f"claim {i}: wrong keys")
        if c["type"] not in CLAIM_TYPES:
            raise SummaryInvalid(f"claim {i}: unknown type {c['type']!r}")
        if not isinstance(c["text"], str):
            raise SummaryInvalid(f"claim {i}: text is not a string")
        if c["type"] == "count":
            v = c["value"]
            if (c["posting_id"] is not None or not isinstance(v, dict)
                    or set(v) != {"of", "n"} or not isinstance(v["of"], str)
                    or not _is_int(v["n"])):
                raise SummaryInvalid(f"claim {i}: count needs posting_id "
                                     f'null and value {{"of", "n"}}')
            continue
        if not _is_int(c["posting_id"]):
            raise SummaryInvalid(f"claim {i}: posting_id must be an int")
        if c["type"] in ("live", "new"):
            if not isinstance(c["value"], bool):
                raise SummaryInvalid(f"claim {i}: value must be a boolean")
        elif not isinstance(c["value"], str):
            raise SummaryInvalid(f"claim {i}: value must be a string")
    return claims


def summarize(notes_data, run_id, counts, postings_by_id, runner, budget,
              trace):
    """Return {"status", "claims", "prompt_version", "error"?}."""
    notes = entries_for_run(notes_data, run_id)
    result = {"status": OK, "claims": [], "prompt_version": PROMPT_VERSION,
              "notes_read": len(notes)}
    try:
        budget.take_claude_call()
    except BudgetExhausted as exc:
        trace.log("budget_exhausted", worker="summary", limit=exc.limit)
        return {**result, "status": BUDGET, "error": str(exc)}
    prompt = build_prompt(run_id, notes, counts, postings_by_id)
    raw = runner(prompt)
    trace.log("claude_call", worker="summary", prompt_version=PROMPT_VERSION,
              prompt_sha256=sha256_text(prompt), ok=raw is not None,
              raw_stdout=raw)
    if raw is None:
        return {**result, "status": NOT_RUN, "error": "claude -p did not run"}
    try:
        result["claims"] = validate(raw)
    except SummaryInvalid as exc:
        return {**result, "status": REJECTED, "error": str(exc)}
    return result
