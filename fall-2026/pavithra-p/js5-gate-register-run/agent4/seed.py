"""Step I0 (PLAN.md section 1): load Day 0 into memory version 1, once. SEEDED, not a JS4 run.

Day 0 is my JS3 run 20261125T204144Z. Its saved responses are copied byte for byte into evidence/raw/, and each one
must match the sha256 recorded from JS3 commit 3ba9255 (config/day0.json) or nothing is written.
"""
from . import common, memory, source

METHOD = "seeded Day 0 (saved JS3 response, run 20261125T204144Z)"


class SeedRefused(Exception):
    pass


def build_state(pol, day0=None):
    day0 = day0 or common.load_config("day0")
    report = __import__("json").loads((common.ROOT / "runs" / day0["run"] / "report.json").read_text(encoding="utf-8"))
    for rel, want in day0["files"].items():
        got = common.sha256_file(pol.check_read(common.ROOT / rel))
        if got != want:
            raise SeedRefused(f"refused: {rel} has sha256 {got[:12]}..., JS3 commit {day0['js3_commit']} has {want[:12]}...")
    at = day0["started_at"]
    state = memory.empty_state("day0-seed", common.now_iso())
    for b in report["boards"]:
        board = b["board"]
        raw_path = b["attempts"][-1]["raw"]
        if b["result"] != "checked":  # the failed board gets no entries, only its result
            state["boards"][board] = {"last_result": "failed", "last_checked_at": at, "last_success_at": None,
                                      "list_url": b["url"], "reason": b.get("reason", ""), "method": METHOD}
            continue
        body = (common.ROOT / raw_path).read_bytes()
        jobs, raws = source.parse_list(b["system"], body)
        state["boards"][board] = {"last_result": "checked", "last_checked_at": at, "last_success_at": at,
                                  "list_url": b["url"], "jobs": len(jobs), "raw": raw_path,
                                  "raw_sha256": common.sha256_bytes(body), "method": METHOD}
        for job in jobs:
            key = common.posting_key(board, job["id"])
            pub, field = source.published_at(b["system"], raws[job["id"]])
            state["postings"][key] = {
                "board": board, "id": job["id"], "url": job["url"],
                "first_seen_at": at, "first_seen_run": "day0-seed", "last_listed_at": at,
                "facts": {"title": common.fact(job["title"], b["url"], at, METHOD),
                          "location": common.fact(job["location"]["name"], b["url"], at, METHOD),
                          "status": common.fact("listed", b["url"], at, METHOD),
                          "published_at": common.fact(pub, b["url"], at, f"{METHOD}, field {field}") if pub else None},
                "history": [{"at": at, "status": "listed", "method": METHOD, "source_url": b["url"]}],
            }
    state["notes"].append({"by": "seed", "run": "day0-seed", "at": state["written_at"], "posting": None,
                           "kind": "seed", "text": f"Memory version 1 loaded from {day0['run']} (SEEDED).", "flags": []})
    state["runs"]["day0-seed"] = {"seed": {"status": "committed", "boards": {k: v["last_result"] for k, v in state["boards"].items()}}}
    return state


def run(pol=None, memory_dir=common.MEMORY):
    pol = pol or common.policy()
    if memory.versions(memory_dir):
        raise SeedRefused(f"refused: memory already has versions {memory.versions(memory_dir)}; I0 runs once")
    state = build_state(pol)
    path, digest = memory.write_next(pol, memory_dir, 0, state, writer="seed")
    return path, digest, state
