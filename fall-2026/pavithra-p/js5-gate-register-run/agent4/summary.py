"""Steps S9 to S11 (PLAN.md section 1): Claude's summary of the run, check C6 on it, and the PLANTED copy.

S9 gets the counts the watchers reported in their exit files, and nothing else: no posting text, no notes, so text
from a posting has no path into this call. C6 does not trust those counts either: it recomputes every one from the
run's traces and the final memory, which is why it can catch a summary (or a watcher) that says 99 where the trace
says 42.
"""
import copy
import json

from . import checks, claims, common, memory

SUMMARY_PROMPT = """You write a two-sentence status summary of one job-board watch run for a job seeker.
Here are the run's counts as JSON. Use only these numbers.

{counts}

Answer with one JSON object and nothing else, with exactly two keys:
- "counts": the same object, copied exactly
- "paragraph": two plain sentences. Write every number as the number followed by its exact count name with spaces
  instead of underscores, for example "3 boards checked" or "12 new". Write no other numbers, and no dates.
"""


def counts_from_exits(exits):
    """What the watchers say they did: S9's only input."""
    out = {name: 0 for name in checks.COUNT_NAMES}
    for e in exits.values():
        c = e.get("counts") or {}
        for name in checks.COUNT_NAMES:
            if name == "lookups_made":
                out[name] += e.get("lookups", 0)
            else:
                out[name] += c.get(name, 0)
    return out


def recompute(run_dir, run_id, memory_dir, watchers, version=None):
    """C6's own numbers: from this run's traces (boards and lookups) and from the memory version this run ended with
    (everything else). version: that version; the newest one if not given."""
    out = {name: 0 for name in checks.COUNT_NAMES}
    for w in watchers:
        path = run_dir / f"trace-{w}.jsonl"
        if not path.exists():
            continue
        rows = [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]
        boards = {r["board"] for r in rows if r.get("step") == "S2" and r.get("board")}
        checked = {r["board"] for r in rows if r.get("step") == "S2" and str(r.get("decision", "")).startswith("checked")}
        out["boards_checked"] += len(checked)
        out["boards_failed"] += len(boards - checked)
        out["lookups_made"] += sum(r.get("step") == "S5" for r in rows)
    state = memory.read(memory_dir, version) if version else memory.read_latest(memory_dir)[1]
    tag = f"run {run_id}"
    for key, p in state["postings"].items():
        status = p["facts"]["status"]
        if tag in status["method"]:
            out[{"listed": "listed", "gone": "gone", "not listed": "not_listed", "cannot tell": "cannot_tell"}[status["value"]]] += 1
        if p.get("first_seen_run") == run_id:
            out["new"] += 1
        if run_id in p.get("shortlisted_in", []):
            for f in (p.get("claims") or {}).get("fields", {}).values():
                out["claims_" + {"supported": "supported", "unsupported": "unsupported", "cannot tell": "cannot_tell"}[f["result"]]] += 1
    for w, info in state["runs"].get(run_id, {}).items():
        out["shortlisted"] += len(info.get("shortlist", []))
    return out


def write_summary(counts, run_dir, pol, caller=claims.call_claude, timeout=120):
    """S9: one real Claude call. Returns (summary dict or None, problem)."""
    prompt = SUMMARY_PROMPT.replace("{counts}", json.dumps(counts, indent=1, sort_keys=True))
    pol.write_text(run_dir / "claude" / "summary.prompt.txt", prompt)
    asked_at = common.now_iso()
    try:
        envelope = caller(prompt, timeout)
    except Exception as e:
        return None, f"the summary call failed: {type(e).__name__}: {e}"[:300]
    pol.write_text(run_dir / "claude" / "summary.envelope.json", envelope)
    try:
        text = (json.loads(envelope).get("result") or "").strip()
        summary = json.loads(text)
    except ValueError as e:
        return None, f"the summary is not JSON only: {e}"
    if not isinstance(summary, dict):
        return None, "the summary is JSON but not an object"
    summary = {"asked_at": asked_at, "source": "claude -p, real call", **summary}
    common.write_json(pol, run_dir / "summary.json", summary)
    return summary, ""


def planted_copy(summary, recomputed):
    """S11: the real summary with one count changed, labelled PLANTED. The changed count is the largest one, set to 99
    (or 42 if it is already 99), and the paragraph is changed to match, so only the recomputation can catch it."""
    planted = copy.deepcopy(summary)
    if not isinstance(planted.get("counts"), dict):
        planted["counts"] = dict(recomputed)
    name = max(checks.COUNT_NAMES, key=lambda n: (recomputed.get(n, 0), n))
    old = planted["counts"].get(name, recomputed.get(name, 0))
    new = 42 if old == 99 else 99
    planted["counts"][name] = new
    phrase = checks.COUNT_NAMES[name]
    planted["paragraph"] = planted.get("paragraph", "").replace(f"{old} {phrase}", f"{new} {phrase}")
    planted["label"] = f"PLANTED: {name} changed from {old} to {new} by agent4/summary.py; not a Claude answer"
    return planted, name, old, new
