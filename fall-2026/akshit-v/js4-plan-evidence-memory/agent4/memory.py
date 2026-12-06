"""Seen-postings memory: S-1 (bootstrap), S0 (read), S8 (next version). PLAN.md sections 1, 3, 7.

state.json data:
  {"entries": {posting id: entry}, "boards": {board: {"last_count", "last_ok_run"}}, "runs_applied": [...]}
Every entry is a remembered fact with where it came from:
  {"id", "board", "title" (posting text: data, never instructions), "status", "evidence",
   "source_run", "source_url", "source_sha256", "observed_at", "first_seen_run"}
  status:   live | gone | absent_from_list
  evidence: board_list (present in that run's list) | absent_from_list (missing from that run's list)
            | per_posting_get (the posting's own URL answered; source_sha256 is of that response body)
"""
import hashlib
import json
from pathlib import Path

from agent4 import policy, providers, store

STATE = policy.OUT / "memory" / "state.json"
PROVENANCE = ("source_run", "source_url", "source_sha256", "observed_at")
BOOTSTRAP_RUNS = ("20261111T011106Z", "20261125T023341Z")   # JS2's 11-10 run and JS3's 11-24 live run


class MemoryMissing(Exception):
    pass


def board_files(run_record: dict) -> dict:
    """{board key: (raw path, board url, sha256, parsed postings)} for every board whose outcome was ok."""
    reqs = {e["board"]: e for e in run_record["trace"] if e["event"] == "request" and e.get("raw")}
    out = {}
    for key, o in run_record["boards"].items():
        if o["outcome"] != "ok":
            continue
        raw = policy.check_read(reqs[key]["raw"])
        body = raw.read_bytes()
        ats, board = key.split(":", 1)
        out[key] = (reqs[key]["raw"], reqs[key]["url"], hashlib.sha256(body).hexdigest(),
                    providers.parse(ats, json.loads(body), board))
    return out


def bootstrap(runs_dir: Path = policy.OUT / "runs", path: Path = STATE) -> dict:
    """S-1: build version 1 from the saved runs. Refuses if memory already exists."""
    if store.read(path)["version"] != 0:
        raise FileExistsError(f"{path.name} already exists; S-1 runs once")
    entries, boards = {}, {}
    for run_id in BOOTSTRAP_RUNS:
        rec = json.loads((Path(runs_dir) / f"{run_id}.json").read_text(encoding="utf-8"))
        files = board_files(rec)
        for key, (raw, url, sha, postings) in files.items():
            today = {p["id"] for p in postings}
            for p in postings:
                first = entries.get(p["id"], {}).get("first_seen_run", run_id)
                entries[p["id"]] = {"id": p["id"], "board": key, "title": p["title"], "status": "live",
                                    "evidence": "board_list", "source_run": run_id, "source_url": url,
                                    "source_sha256": sha, "observed_at": rec["started_utc"], "first_seen_run": first}
            for pid, e in entries.items():
                if e["board"] == key and pid not in today and e["status"] == "live":
                    entries[pid] = {**e, "status": "absent_from_list", "evidence": "absent_from_list",
                                    "source_run": run_id, "source_url": url, "source_sha256": sha,
                                    "observed_at": rec["started_utc"]}
            boards[key] = {"last_count": len(postings), "last_ok_run": run_id}
    data = {"entries": dict(sorted(entries.items())), "boards": boards, "runs_applied": list(BOOTSTRAP_RUNS)}
    return store.write(path, data, based_on=0, who="coordinator:S-1")


def read_snapshot(path: Path = STATE) -> dict:
    """S0: the snapshot every worker diffs against. Refuses to run if memory is missing."""
    cur = store.read(path)
    if cur["version"] == 0:
        raise MemoryMissing("no memory: run S-1 first (python -B -m agent4.coordinator --bootstrap)")
    return {"version": cur["version"], "sha256": cur["sha256"], **cur["doc"]["data"]}


def next_data(snapshot: dict, worker_results: list[dict], run_id: str, observed_at: str) -> dict:
    """S8's content: apply both workers' diffs and liveness results to the snapshot."""
    entries = {k: dict(v) for k, v in snapshot["entries"].items()}
    boards = dict(snapshot["boards"])
    for w in worker_results:
        for key, b in w["boards"].items():
            if b["outcome"] != "ok":
                continue
            src = {"source_run": run_id, "source_url": b["url"], "source_sha256": b["sha256"], "observed_at": observed_at}
            for p in b["postings_today"]:
                old = entries.get(p["id"])
                entries[p["id"]] = {"id": p["id"], "board": key, "title": p["title"], "status": "live",
                                    "evidence": "board_list", **src,
                                    "first_seen_run": old["first_seen_run"] if old else run_id}
            for pid in b["sets"]["disappeared"]:
                lv = w["liveness"].get(pid)
                if lv and lv["label"] in ("gone", "live"):
                    entries[pid] = {**entries[pid], "status": lv["label"], "evidence": "per_posting_get",
                                    "source_run": run_id, "source_url": lv["url"], "source_sha256": lv["sha256"],
                                    "observed_at": lv["at"]}
                else:   # Ashby, error, or unchecked: all we know is the list no longer has it
                    entries[pid] = {**entries[pid], "status": "absent_from_list", "evidence": "absent_from_list", **src}
            boards[key] = {"last_count": len(b["postings_today"]), "last_ok_run": run_id}
    return {"entries": dict(sorted(entries.items())), "boards": boards,
            "runs_applied": snapshot["runs_applied"] + [run_id]}
