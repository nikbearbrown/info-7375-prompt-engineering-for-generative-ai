"""Builds the offline (SIMULATED) fixtures: a small extract of the JS5 run's saved public listings.

NEW, written by Claude Code on 2026-12-17. Run once; its output is committed:

    python3 -B fixtures/build_fixtures.py

It takes postings ONLY from the 1,090 the evaluation design removed from the pool (JS3 tuning postings and JS5's
evaluation cases, EVALUATION-DESIGN.md section 2), so an offline run never computes an agent outcome for a
posting that could be in the held-out sample. It checks that no pool posting is included and stops otherwise.

Included (all HISTORICAL public postings observed by the JS5 live run on 2026-12-12):
  * every removed posting the JS5 agent proposed or escalated (so an offline run has items to review);
  * every JS5 evaluation case found in that run;
  * the first 12 skipped removed postings per board, by posting key as text (so the run also skips some).
Writes, create-only: fixtures/listings/greenhouse-anthropic.json and ashby-openai.json (the listing format the
boards send, with each posting's fields byte-for-byte as JS5 saved them) and fixtures/MANIFEST.json (each posting's
source file, SHA-256 and JSON path, so it can be checked against the original).
"""
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "evaluation"))
import build_pool as POOL      # noqa: E402

LISTING_FILES = {"anthropic": "greenhouse-anthropic.json", "openai": "ashby-openai.json"}   # = liveness.LISTING_FILES
SKIPPED_PER_BOARD = 12


def select(pool_keys, outcomes, cases, keys_by_board):
    """Pure: {board: sorted keys} of the removed postings to include, with why each was included."""
    why = {}
    for board, keys in keys_by_board.items():
        removed = sorted(k for k in keys if k not in pool_keys)
        for k in removed:
            if outcomes[k] in ("proposed", "escalate"):
                why[k] = f"js5_{outcomes[k]}"
            elif k in cases:
                why[k] = "js5_case"
        for k in [k for k in removed if outcomes[k] == "skip" and k not in why][:SKIPPED_PER_BOARD]:
            why[k] = "js5_skipped_sample"
    if set(why) & set(pool_keys):
        raise RuntimeError("a pool posting was selected; nothing is written")
    return why


def main():
    for name in list(LISTING_FILES.values()) + ["MANIFEST.json"]:
        if (HERE / ("listings" if name != "MANIFEST.json" else "") / name).exists():
            print(f"REFUSED: fixtures/{name} exists; the fixtures are built once", file=sys.stderr)
            return 1
    pool, counts = POOL.build()
    if counts != POOL.EXPECTED:
        print(f"REFUSED: the pool differs from the design: {counts}", file=sys.stderr)
        return 1
    prop = json.loads(POOL.read_pinned(*POOL.PROPOSAL))
    outcomes = {}
    for item in prop["items"]:
        outcomes[item["key"]] = "proposed"
    for item in prop["deferred"]["items"]:
        outcomes.setdefault(item["key"], "proposed")
    for item in prop["pre_review"]:
        outcomes.setdefault(item["key"], item["outcome"])
    cases = {c["key"] for c in json.loads(POOL.read_pinned(*POOL.CASES))["cases"]}
    raw = {b: json.loads(POOL.read_pinned(rel, sha)) for b, (rel, sha) in POOL.RAW.items()}
    keys_by_board = {b: [f"{b}:{j['id']}" for j in doc["jobs"]] for b, doc in raw.items()}
    why = select(set(pool), outcomes, cases, keys_by_board)
    manifest = {"record": "fixtures", "data_label": "HISTORICAL public postings observed by the JS5 live run on "
                "2026-12-12. An offline run that uses them is SIMULATED (CONTRACT C10.4).",
                "built_by": "fixtures/build_fixtures.py", "postings": []}
    (HERE / "listings").mkdir(exist_ok=True)
    for board, doc in raw.items():
        rel, sha = POOL.RAW[board]
        jobs, n = [], 0
        for i, job in enumerate(doc["jobs"]):
            key = f"{board}:{job['id']}"
            if key in why:
                jobs.append(job)
                manifest["postings"].append({"key": key, "included_as": why[key], "fixture": f"listings/{LISTING_FILES[board]}",
                                             "fixture_json_path": f"jobs[{n}]", "source_file": rel,
                                             "source_sha256": sha, "source_json_path": f"jobs[{i}]"})
                n += 1
        listing = {k: v for k, v in doc.items() if k != "jobs"}
        listing["jobs"] = jobs
        if "meta" in listing:
            listing["meta"] = dict(listing["meta"], total=len(jobs))
        data = (json.dumps(listing, indent=1, ensure_ascii=False) + "\n").encode("utf-8")
        with open(HERE / "listings" / LISTING_FILES[board], "xb") as f:
            f.write(data)
        manifest.setdefault("listings", {})[LISTING_FILES[board]] = {"postings": len(jobs),
                                                                      "sha256": hashlib.sha256(data).hexdigest()}
    with open(HERE / "MANIFEST.json", "x", encoding="utf-8") as f:
        f.write(json.dumps(manifest, indent=1, ensure_ascii=False) + "\n")
    from collections import Counter
    print(f"fixtures: {len(why)} postings, none from the 532-posting pool; "
          f"{dict(Counter(why.values()))}; by board {dict(Counter(k.split(':')[0] for k in why))}")
    for name, info in manifest["listings"].items():
        print(f"  {info['sha256']}  listings/{name} ({info['postings']} postings)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
