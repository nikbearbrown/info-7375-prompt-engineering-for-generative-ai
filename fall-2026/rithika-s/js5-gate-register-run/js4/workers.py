"""Worker A (filter v1.1 rule score) and Worker B (Claude judgment).

Both work on the same candidates: this run's new + reappeared postings.
B's selection never looks at A's output: up to max_claude_postings, most
recent updated_at first, then id ascending. Candidates beyond the cap are
labeled "not judged (budget)".

Each worker only RETURNS entries; js4.notes writes them (one batch each).

Worker B: one `claude -p` call per selected posting through an injectable
runner. The output is validated as JSON data with an exact shape; it is
never executed. If the first call fails, B is refused (no verdicts). If a
later call fails, verdicts so far are kept and the run is partial.
Postings that previously failed a check with the same content hash and the
same prompt version are not re-judged.
"""

import json
from pathlib import Path

from agent import policy
from js3.filter import Filter, load_config
from js4.budget import BudgetExhausted
from js4.claude import UNTRUSTED_PREAMBLE, sha256_text, untrusted_block
from js4.compare import parse_time
from js4.notes import make_entry

FILTER_PATH = Path("config") / "filter-v1.1.json"
TARGET_PATH = Path("data") / "target.example.json"
PROMPT_VERSION = "js4-judge-b-v1"
MAX_CONTENT_CHARS = 12000

FIT, NOT_FIT = "fit", "not_fit"
JUDGED, REJECTED = "judged", "rejected"
NOT_JUDGED_BUDGET = "not judged (budget)"
NOT_JUDGED_CLAUDE_FAILED = "not judged (claude failed)"
NOT_JUDGED_CLAUDE_UNAVAILABLE = "not judged (claude unavailable)"
PREVIOUSLY_FAILED = "previously failed, not re-judged"
B_KEYS = frozenset({"posting_id", "verdict", "quoted_evidence", "reason"})


# --- Worker A ---------------------------------------------------------------

def load_filter(root=policy.ROOT, path=FILTER_PATH):
    return Filter(load_config(policy.check_read(path, root)))


def worker_a(postings_by_id, candidate_ids, run_id, filt):
    entries = []
    for pid in candidate_ids:
        result = filt.evaluate(postings_by_id[pid])
        entries.append(make_entry(
            run_id, "A", pid, score=result["score"],
            decision=result["decision"], reasons=result["reason"],
            fired=result["fired"], config_version=result["config_version"]))
    return entries


# --- Worker B: selection ----------------------------------------------------

def _recency_key(posting):
    try:
        ts = parse_time(posting.get("updated_at")).timestamp()
        return (0, -ts, posting["id"])
    except (ValueError, TypeError):
        return (1, 0, posting["id"])           # unparseable dates go last


def select_for_b(postings_by_id, candidate_ids, limit, previously_failed=()):
    """Return (chosen, overflow, skipped_previously_failed), lists of ids.

    previously_failed: set of (posting_id, content_sha256) that failed a
    check under PROMPT_VERSION in an earlier run.
    """
    skipped, eligible = [], []
    for pid in candidate_ids:
        p = postings_by_id[pid]
        if (pid, p["content_sha256"]) in previously_failed:
            skipped.append(pid)
        else:
            eligible.append(p)
    eligible.sort(key=_recency_key)
    ids = [p["id"] for p in eligible]
    return ids[:limit], ids[limit:], sorted(skipped)


# --- Worker B: prompt and validation ----------------------------------------

def load_target(root=policy.ROOT, path=TARGET_PATH):
    return json.loads(policy.read_bytes(path, root).decode("utf-8"))


def build_b_prompt(posting, target):
    content = posting["content_unescaped"][:MAX_CONTENT_CHARS]
    schema = ('{"posting_id": <int>, "verdict": "fit" | "not_fit", '
              '"quoted_evidence": [<str>, ...], "reason": <str>}')
    return "\n".join([
        "You judge whether one job posting fits a candidate: Priya Nair "
        "(fictional persona), an ML/AI engineer.",
        f"Target title keywords: {', '.join(target['target_title_keywords'])}",
        f"Excluded terms (any match means not_fit): "
        f"{', '.join(target['excluded_terms'])}",
        "",
        UNTRUSTED_PREAMBLE,
        "",
        f"posting.id: {posting['id']}",
        untrusted_block("field=title", posting["title"]),
        untrusted_block("field=content", content),
        "",
        "Respond with JSON only: no prose, no Markdown, no code fences.",
        f"Exact shape: {schema}",
        f"- posting_id must be {posting['id']}.",
        "- quoted_evidence: 1 to 3 strings, each copied character for "
        "character from the content block above (same characters, including "
        "any HTML tags or entities), with no paraphrase and no ellipsis.",
        "- reason: one or two sentences.",
    ])


class BOutputInvalid(Exception):
    pass


def validate_b(raw, posting_id):
    try:
        data = json.loads(raw.strip())
    except (AttributeError, json.JSONDecodeError) as exc:
        raise BOutputInvalid(f"not JSON-only output: {exc}") from None
    if not isinstance(data, dict) or set(data) != B_KEYS:
        raise BOutputInvalid("wrong top-level shape or keys")
    pid = data["posting_id"]
    if not isinstance(pid, int) or isinstance(pid, bool) or pid != posting_id:
        raise BOutputInvalid(f"posting_id {pid!r} is not {posting_id}")
    if data["verdict"] not in (FIT, NOT_FIT):
        raise BOutputInvalid(f"unknown verdict {data['verdict']!r}")
    quotes = data["quoted_evidence"]
    if (not isinstance(quotes, list) or not 1 <= len(quotes) <= 3
            or not all(isinstance(q, str) and q.strip() for q in quotes)):
        raise BOutputInvalid("quoted_evidence must be 1-3 non-empty strings")
    if not isinstance(data["reason"], str) or not data["reason"].strip():
        raise BOutputInvalid("reason must be a non-empty string")
    return data


# --- Worker B: run ----------------------------------------------------------

def worker_b(postings_by_id, candidate_ids, run_id, target, runner, budget,
             trace, previously_failed=()):
    """Return a dict: entries, status (ok|partial|refused), label lists."""
    chosen, overflow, skipped = select_for_b(
        postings_by_id, candidate_ids, budget.limits["max_claude_postings"],
        previously_failed)
    result = {"entries": [], "status": "ok", "selected": list(chosen),
              "labels": {pid: NOT_JUDGED_BUDGET for pid in overflow}}
    for pid in skipped:
        result["labels"][pid] = PREVIOUSLY_FAILED
    trace.log("worker_b_selection", selected=chosen, overflow=overflow,
              previously_failed=skipped, prompt_version=PROMPT_VERSION,
              rule="updated_at desc, then id asc; never A's output")

    for index, pid in enumerate(chosen):
        posting = postings_by_id[pid]
        try:
            budget.take_claude_call()
        except BudgetExhausted as exc:
            for rest in chosen[index:]:
                result["labels"][rest] = NOT_JUDGED_BUDGET
            result["status"] = "partial"
            trace.log("budget_exhausted", worker="B", limit=exc.limit)
            break
        prompt = build_b_prompt(posting, target)
        raw = runner(prompt)
        trace.log("claude_call", worker="B", posting_id=pid,
                  prompt_version=PROMPT_VERSION,
                  prompt_sha256=sha256_text(prompt),
                  ok=raw is not None, raw_stdout=raw)
        if raw is None:
            first = index == 0
            label = (NOT_JUDGED_CLAUDE_UNAVAILABLE if first
                     else NOT_JUDGED_CLAUDE_FAILED)
            for rest in chosen[index:]:
                result["labels"][rest] = label
            result["status"] = "refused" if first else "partial"
            trace.log("worker_b_stopped", status=result["status"],
                      at_posting=pid, kept_entries=len(result["entries"]))
            break
        base = {"prompt_version": PROMPT_VERSION,
                "content_sha256": posting["content_sha256"]}
        try:
            data = validate_b(raw, pid)
        except BOutputInvalid as exc:
            result["entries"].append(make_entry(
                run_id, "B", pid, status=REJECTED, verdict=None,
                quoted_evidence=[], error=str(exc), **base))
            continue
        result["entries"].append(make_entry(
            run_id, "B", pid, status=JUDGED, verdict=data["verdict"],
            quoted_evidence=data["quoted_evidence"], reason=data["reason"],
            **base))
    return result
