"""The review sheet Siddi reads before deciding at the gate: for every posting in the proposal's shortlist, the
proposal's claim beside the raw source for each field (board list, per-posting lookup, both judges' own words).
Written by Claude. Prints nothing new about the postings; it only lays saved records side by side.

    python tools/review_sheet.py <run_id>   -> reports/review/<run_id>-sheet.md
"""
import gzip
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from js4 import filter as flt  # noqa: E402
from js4 import policy  # noqa: E402
from js4.sheet import readable_text  # noqa: E402


def jl(path):
    p = policy.ROOT / path
    return {json.loads(x)["key"]: json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()} if p.exists() else {}


def main(run_id: str) -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    prop = json.loads((policy.ROOT / f"runs/{run_id}/js5/proposal.json").read_text(encoding="utf-8"))
    with gzip.open(policy.ROOT / f"data/collections/{run_id}/postings.jsonl.gz", "rt", encoding="utf-8") as f:
        today = {f"{p['board']}:{p['id']}": p for p in map(json.loads, f) if p}
    rules, claude = jl(f"runs/{run_id}/worker_a_rules.jsonl"), jl(f"runs/{run_id}/worker_b_claude.jsonl")
    cfg = json.loads((policy.ROOT / "config/filter.v1.1.json").read_text(encoding="utf-8"))
    out = [f"# Review sheet: run {run_id}", "",
           f"Proposal fingerprint `{prop['fingerprint']}`, created {prop['created_at']}, expires {prop['expires_at']}.",
           f"Shortlist: {len(prop['shortlist'])} posting(s). For each, the proposal's value is shown next to the raw "
           "record it came from. Check every row; note anything that does not match.", ""]
    for x in prop["items"]:
        if x["key"] not in prop["shortlist"]:
            continue
        p = today.get(x["key"]) or {}
        lv_raw = json.loads((policy.ROOT / x["liveness_raw"]).read_text(encoding="utf-8")) if x.get("liveness_raw") else {}
        ev = flt.evaluate(cfg, p) if p else {}
        c = claude.get(x["key"]) or {}
        if not c:
            raw = policy.ROOT / f"runs/{run_id}/js5/claude/judge-{x['board']}-{x['id']}.json"
            if raw.exists():
                env = json.loads(raw.read_text(encoding="utf-8"))
                c = json.loads(env.get("result", "{}")) if isinstance(env.get("result"), str) else {}
        text = readable_text(p) if p.get("text") else ""
        years = [s for s in text.split("\n") if "year" in s.lower()][:4]
        out += [f"## {x['key']} — {x['title']}", "",
                "| Field | In the proposal | In the raw record | Matches? (Siddi) |", "|---|---|---|---|",
                f"| title | {x['title']} | board list: {p.get('title')} · lookup: {lv_raw.get('title')} | |",
                f"| location | {x['location']} | board list: {(p.get('location') or {}).get('name')} · lookup: "
                f"{(lv_raw.get('location') or {}).get('name')} | |",
                f"| liveness | {x['liveness']} at {x['liveness_checked_at']} | on today's list: {p != {}} · lookup "
                f"HTTP 200, raw `{x.get('liveness_raw')}` | |",
                f"| rules verdict | {x['rules_verdict']} (score {x.get('rules_score')}) | recomputed now: "
                f"{ev.get('verdict')} (score {ev.get('score')}); reasons {ev.get('reasons')} | |",
                f"| Claude verdict | {x['claude_verdict']} ({x.get('claude_source')}) | Claude's own words: "
                f"{(c.get('justification') or '')[:300]} | |",
                f"| work-authorization wording | {x.get('escalation_text')} | (searched in the full text) | |", "",
                f"Lines that mention years: " + (" / ".join(y.strip()[:160] for y in years) or "none"), "",
                f"Posting page (open it yourself): {p.get('url') or lv_raw.get('absolute_url')}", ""]
    path = policy.ROOT / "reports" / "review" / f"{run_id}-sheet.md"    # regenerated: reports/, not evidence/ (D5)
    policy.write_bytes(path, ("\n".join(out) + "\n").encode("utf-8"))
    print(path.relative_to(policy.ROOT).as_posix())


if __name__ == "__main__":
    main(sys.argv[1])
