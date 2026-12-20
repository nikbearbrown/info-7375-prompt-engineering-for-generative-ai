"""Recomputes the clean evaluation pool and its three strata (EVALUATION-DESIGN.md sections 2 and 3.2). Read-only.

NEW, written by Claude Code on 2026-12-17. The computation is the one Claude Code ran read-only on 2026-12-14 to
size the pool (the design's "must print 532 again"), saved as code.

    python3 -B evaluation/build_pool.py

It prints COUNTS ONLY: never a posting key, title or text, and never the JS5 outcome of a single posting.
It exits 1 if any input file's SHA-256 differs from its pin, or if the counts differ from the design's.

Inputs (read from the sibling JS3 and JS5 folders; nothing there is imported or changed):
  * the JS5 live run of 2026-12-12: the two raw listings (1,622 postings) and the JS5 proposal (their outcomes);
  * the JS3 tuning results, filter-v1.1 and filter-v1.2 (board names are lower-cased to match the keys);
  * JS5's 53 evaluation cases.
Strata (section 3.2): S1 = the JS5 agent proposed it; S2 = skipped, and the title matches TECH; S3 = skipped, and
the title does not match. A posting the JS5 agent ESCALATED would fit none of these, so it stops the build
(there were 0 in the pool on 2026-12-14).
"""
import hashlib
import json
import os
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent            # evaluation/
PROJECT = HERE.parent                             # final-project/
SIBLINGS = Path(os.environ.get("FINAL_PROJECT_SIBLINGS") or PROJECT.parent)   # fall-2026/yash-s/; the override
                                                  # is for wrong_versions.py, whose copies live elsewhere

RAW = {   # board -> (path below SIBLINGS, SHA-256), as in REUSE-MAP.md (commit 4c71974c)
    "anthropic": ("js5-gate-register-run/runs/js5-live-2026-12-12/anthropic/raw-greenhouse-anthropic-attempt1-http200.json",
                  "fffd230f096fbd2334d28005d679745e0cad6159ddba74751de9f8cf3a7caa8e"),
    "openai": ("js5-gate-register-run/runs/js5-live-2026-12-12/openai/raw-ashby-openai-attempt1-http200.json",
               "2a86ccea38da4c3128c44cb60bcd14a281b5dcda368961c5ce35fb0c63ccb321"),
}
PROPOSAL = ("js5-gate-register-run/proposals/prop-js5-live-2026-12-12.json",                      # 4c71974c
            "9f3c5344668d067d92aab55855500fd9f2a8ade826c588eb4a891551a3cb586b")
CASES = ("js5-gate-register-run/evaluation/cases.json",                                           # 35e67247
         "0a6bf8d13caa0ce28becc7388172691648ba076f86ba2f1ce87bae22c99f6c2a")
TUNING = [("js3-filter-tool-score/runs/filter-v1.1-2026-11-18T212545Z/results.json",               # c5dd2f44
           "a0997e3f1b1f4bce1091fc8c55dda15368ab82596266a3bfc644ae5e27a6a592"),
          ("js3-filter-tool-score/runs/filter-v1.2-2026-11-25T203343Z/results.json",               # 7757d59c
           "381270d2532a92f5b71a4bc28832e9fa9bdb8116d5f5567a5d559fddc7f75411")]

TECH = re.compile(r"\b(engineer\w*|scientist|developer|research\w*|machine learning|ML|AI|data|software|"
                  r"infrastructure|platform|security)\b", re.I)
EXPECTED = {"run": 1622, "removed_tuning": 1077, "removed_cases": 31, "removed": 1090, "pool": 532,
            "S1": 8, "S2": 187, "S3": 337}                                  # EVALUATION-DESIGN.md sections 2, 3.2


class PoolError(Exception):
    pass


def read_pinned(rel, sha, base=SIBLINGS):
    data = (Path(base) / rel).read_bytes()
    got = hashlib.sha256(data).hexdigest()
    if got != sha:
        raise PoolError(f"{rel}: SHA-256 {got[:12]}... is not the pinned {sha[:12]}...")
    return data


def compute(jobs, outcomes, tuning, cases):
    """Pure. jobs: {key: (board, job, raw_rel, raw_sha, index)}; outcomes: {key: "proposed" | "skip" | "escalate"};
    tuning, cases: sets of keys. Returns (pool, counts). pool: {key: {"stratum", "board", "job", "evidence"}}."""
    if set(jobs) != set(outcomes):
        raise PoolError(f"the raw listings and the JS5 proposal disagree on {len(set(jobs) ^ set(outcomes))} keys")
    run = set(jobs)
    removed = run & (tuning | cases)
    pool = {}
    for key in sorted(run - removed):
        board, job, raw_rel, raw_sha, index = jobs[key]
        outcome = outcomes[key]
        if outcome == "proposed":
            stratum = "S1"
        elif outcome == "skip":
            stratum = "S2" if TECH.search(job.get("title") or "") else "S3"
        else:
            raise PoolError(f"a pool posting has the JS5 outcome {outcome!r}, which fits no stratum (section 3.2)")
        pool[key] = {"stratum": stratum, "board": board, "job": job,
                     "evidence": {"raw_file": raw_rel, "raw_sha256": raw_sha, "json_path": f"jobs[{index}]"}}
    by = Counter(v["stratum"] for v in pool.values())
    counts = {"run": len(run), "removed_tuning": len(run & tuning), "removed_cases": len(run & cases),
              "removed": len(removed), "pool": len(pool), "S1": by["S1"], "S2": by["S2"], "S3": by["S3"]}
    return pool, counts


def build(base=SIBLINGS):
    jobs = {}
    for board, (rel, sha) in RAW.items():
        for i, job in enumerate(json.loads(read_pinned(rel, sha, base))["jobs"]):
            jobs[f"{board}:{job['id']}"] = (board, job, rel, sha, i)
    prop = json.loads(read_pinned(*PROPOSAL, base))
    outcomes = {}
    for item in prop["items"]:
        outcomes[item["key"]] = "proposed"
    for item in prop["deferred"]["items"]:
        outcomes.setdefault(item["key"], "proposed")
    for item in prop["pre_review"]:
        outcomes.setdefault(item["key"], item["outcome"])
    tuning = set()
    for rel, sha in TUNING:
        for r in json.loads(read_pinned(rel, sha, base)):
            tuning.add(f"{r['board'].lower()}:{r['id']}")
    cases = {c["key"] for c in json.loads(read_pinned(*CASES, base))["cases"]}
    return compute(jobs, outcomes, tuning, cases)


def main():
    try:
        pool, counts = build()
    except (OSError, ValueError, KeyError, PoolError) as e:
        print(f"REFUSED: {e}", file=sys.stderr)
        return 1
    for name in EXPECTED:
        mark = "ok" if counts[name] == EXPECTED[name] else f"DIFFERS from the design's {EXPECTED[name]}"
        print(f"{name:15} {counts[name]:5}  {mark}")
    boards = Counter((v["stratum"], v["board"]) for v in pool.values())
    print("by board: " + ", ".join(f"{s} {b} {n}" for (s, b), n in sorted(boards.items())))
    return 0 if counts == EXPECTED else 1


if __name__ == "__main__":
    sys.exit(main())
