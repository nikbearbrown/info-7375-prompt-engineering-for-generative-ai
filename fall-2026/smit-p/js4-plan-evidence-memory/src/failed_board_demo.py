"""PLAN.md's headline counterexample, exercised: a board fails and its memory must survive the write.

    python3 src/failed_board_demo.py

SEEDED: in a temporary folder, a copy of the real memory (version 4) is given to worker GH with
Airbnb replayed from the real 2026-11-28 response and Figma made to fail (a hand-written HTTP 503,
no request made). Records Figma's memory section hash before and after GH's write, and check C5.
Writes evidence/failed-board-SEEDED.json. The real memory is not touched.
"""
import hashlib
import json
import os
import shutil
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import agent  # noqa: E402
import checks  # noqa: E402

REAL = agent.ROOT


def section_sha(path, board):
    with open(path, encoding="utf-8") as f:
        return hashlib.sha256(json.dumps(json.load(f)["data"]["boards"].get(board), sort_keys=True).encode()).hexdigest()


def main():
    with tempfile.TemporaryDirectory() as tmp:
        os.makedirs(os.path.join(tmp, "memory"))
        shutil.copy(os.path.join(REAL, "memory", "state.json"), os.path.join(tmp, "memory", "state.json"))
        src = os.path.join(tmp, "runs", "seeded-src")
        os.makedirs(os.path.join(src, "raw"))
        shutil.copy(os.path.join(REAL, "runs", "live-20261128", "raw", "airbnb.json"), os.path.join(src, "raw", "airbnb.json"))
        with open(os.path.join(src, "raw", "figma.json"), "w") as f:
            f.write("<html>503 Service Unavailable (SEEDED)</html>")
        with open(os.path.join(REAL, "runs", "live-20261128", "trace-GH.jsonl"), encoding="utf-8") as f:
            real_airbnb = next(json.loads(x) for x in f if '"S2"' in x and '"airbnb"' in x)
        with open(os.path.join(src, "manifest.json"), "w") as f:
            json.dump({"boards": [{"board": "airbnb", "url": real_airbnb["url"], "http": 200, "at": real_airbnb["fetched_at"],
                                   "raw": "raw/airbnb.json"},
                                  {"board": "figma", "url": "SEEDED failure, no request made", "http": 503, "at": "SEEDED",
                                   "raw": "raw/figma.json"}]}, f)
        agent.ROOT, checks.ROOT = tmp, tmp
        agent.STATE = os.path.join(tmp, "memory", "state.json")
        agent.NOTES = os.path.join(tmp, "memory", "notes.json")
        run_dir = os.path.join(tmp, "runs", "seeded-figma-fails")
        os.makedirs(run_dir)
        shutil.copy(agent.STATE, os.path.join(run_dir, "memory-before.json"))
        before = {b: section_sha(agent.STATE, b) for b in ("airbnb", "figma", "spotify", "linear")}
        v_before = agent.memory.read(agent.STATE)["version"]
        budgets = {"liveness_lookups_per_worker": 20, "wall_clock_seconds": 600}
        boards = [{"board": "airbnb", "ats": "greenhouse", "slug": "airbnb", "url": "https://boards-api.greenhouse.io/v1/boards/airbnb/jobs?content=true"},
                  {"board": "figma", "ats": "greenhouse", "slug": "figma", "url": "https://boards-api.greenhouse.io/v1/boards/figma/jobs?content=true"}]
        agent.Worker("GH", boards, "seeded-figma-fails", budgets, replay="seeded-src").run()
        shutil.copy(agent.STATE, os.path.join(run_dir, "memory-after.json"))
        after = {b: section_sha(agent.STATE, b) for b in before}
        v_after = agent.memory.read(agent.STATE)["version"]
        with open(os.path.join(run_dir, "trace-GH.jsonl"), encoding="utf-8") as f:
            trace = [json.loads(x) for x in f]
        res = checks.run_all("seeded-figma-fails")
    out = {"label": "SEEDED: Figma's failure is hand-written; Airbnb is the real 2026-11-28 response replayed; "
                    "run on a copy of memory v4 in a temporary folder",
           "memory_version": [v_before, v_after],
           "figma_S2": next(t for t in trace if t["step"] == "S2" and t.get("board") == "figma")["status"],
           "section_unchanged": {b: before[b] == after[b] for b in before},
           "C5_untouched": res["C5_untouched"]}
    with open(os.path.join(REAL, "evidence", "failed-board-SEEDED.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
