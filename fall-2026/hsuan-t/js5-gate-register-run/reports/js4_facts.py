"""Recompute every number the JS4 documents quote, straight from the saved run and state files.

Why this exists: EVIDENCE.md, MEMORY.md and the README cite counts (checks by status, diff sizes,
versions, write rejections). Writing them by hand invites a "42 in the trace, 99 in the doc" error,
the very thing JS4 checks for, so the documents are written from this script's output instead.
Usage: python reports/js4_facts.py > evidence/js4/facts.txt
"""
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))   # phrase_hits() reuses the repo's HTML stripper
RUNS = {
    "day1 SEEDED (2026-11-08 capture)": "js4-2026-12-06T183647Z",
    "day2 LIVE": "js4-2026-12-06T183700Z",
    "premortem gate off (scratch)": "js4-2026-12-06T183714Z",
    "premortem gate on (scratch)": "js4-2026-12-06T183715Z",
    "injection demo (scratch, fake fetcher, SIMULATED)": "js4-2026-12-06T193800Z",
    "planted stripe.fetched=99 (scratch)": "js4-2026-12-06T183717Z",
    "seeded replay on real state (refused)": "js4-2026-12-06T183718Z",
    "old capture over copy of real state (scratch)": "js4-2026-12-06T183729Z",
}


def load(path: Path):
    return json.loads(path.read_text())


def rows(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text().splitlines()] if path.exists() else []


def checks_of(run: Path) -> list[dict]:
    data = load(run / "checks.json")
    return data if isinstance(data, list) else data.get("checks", [])


def main() -> None:
    for label, name in RUNS.items():
        run = ROOT / "runs" / name
        print(f"\n== {label}: runs/{name}")
        if not (run / "checks.json").exists():
            print("  no checks.json"); continue
        checks = checks_of(run)
        print("  checks by status:", dict(Counter(c["status"] for c in checks)))
        # Board-level rows (key None: fetched/new/missing/kept counts) and posting-level rows are
        # counted apart, so a "new" count can't be added into two table rows at once.
        level = lambda c: "board" if c.get("key") is None else "posting"
        print("  checks by level/kind/status:", dict(sorted(Counter(f"{level(c)}:{c['kind']}:{c['status']}" for c in checks).items())))
        requests = [r for r in rows(run / "trace.jsonl") if r.get("event") == "request"]
        print("  requests:", len(requests), [(r["url"].rsplit("/", 1)[-1][:24], r["http"]) for r in requests])
        events = Counter(r.get("event") for r in rows(run / "trace.jsonl"))
        print("  trace events:", dict(events))
        if (run / "diff.json").exists():
            d = load(run / "diff.json")
            print("  diff versions:", d.get("pre_seen_version"), "->", d.get("post_seen_version"))
            for board, v in d.get("boards", {}).items():
                print(f"  diff {board}:", {k: (len(x) if isinstance(x, list) else x) for k, x in v.items()})
    phrase_hits()
    state = ROOT / "state" / "js4"
    print("\n== real state state/js4")
    for name in ("seen", "notes"):
        print(f"  {name}.json version:", load(state / f"{name}.json")["version"],
              "snapshots:", sorted(p.name for p in (state / "versions").glob(f"{name}.v*.json")))
    for r in rows(state / "writes.jsonl"):
        print("  write:", r["run"], r["board"], r["file"], "expected", r["expected_version"],
              "actual", r["actual_version"], r["status"], r["reason"])
    seen = load(state / "seen.json")["records"]
    print("  seen records by board/status:", dict(Counter(f"{k.split(':')[1]}:{v['status']}" for k, v in seen.items())))
    for key in ("greenhouse:stripe:5601879", "greenhouse:stripe:6606581", "greenhouse:stripe:6717520"):
        r = seen.get(key, {})
        print(f"  gone {key}: title={r.get('title')!r} status={r.get('status')} first_seen={r.get('first_seen')} last_seen={r.get('last_seen')}")
    for scratch in ("premortem-off", "premortem-on", "old-over-new"):
        print(f"\n== scratch {scratch} writes")
        for r in rows(ROOT / "state" / "js4-scratch" / scratch / "writes.jsonl")[-6:]:
            print("  write:", r["board"], r["file"], "expected", r["expected_version"], "actual",
                  r["actual_version"], r["status"], r["reason"])


def phrase_hits() -> None:
    """How often each phrase list fires on ALL postings of the live day, not only kept ones.
    Why: on kept postings the JS4 list found nothing, which alone can't tell a working check
    from a dead one."""
    from job_agent.judges.words import strip_html
    lists = {name: [p.lower() for p in (lambda d: d if isinstance(d, list) else d["phrases"])(load(ROOT / "data" / f))]
             for name, f in (("filter list", "no_sponsorship_phrases.json"), ("JS4 list", "js4_work_auth_phrases.json"))}
    run = ROOT / "runs" / RUNS["day2 LIVE"] / "raw"
    print("\n== phrase hits on all LIVE postings (day 2)")
    for board, field in (("stripe", "content"), ("openai", "descriptionHtml")):
        jobs = load(run / f"{board}.json")["jobs"]
        texts = [" ".join(strip_html(j.get(field) or "").split()).lower() for j in jobs]
        for name, phrases in lists.items():
            hits = sum(any(p in text for p in phrases) for text in texts)
            print(f"  {board} {name}: {hits} of {len(texts)} postings")


if __name__ == "__main__":
    main()
