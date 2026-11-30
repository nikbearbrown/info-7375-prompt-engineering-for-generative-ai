"""Shared memory and shared notes: what is remembered, where each fact came from, and the two workers.

Memory (state/memory.json, versioned by store.VersionedStore) holds, per posting:
- first_seen: the run and fetch date it was first seen in;
- last_seen: the run, raw file, raw SHA-256, and fetch date of the latest snapshot it was in;
- present_latest: whether it is in the latest SUCCESSFUL, NON-SUSPECT snapshot of its board. This is kept
  separate from "seen at some point" (PLAN.md "Memory");
- absent_from: when it is missing from such a snapshot: that run and date. "Absent from this board
  response", never "confirmed closed".
Every fact names its source. A failed or suspect board changes nothing about its postings.

Notes (state/notes.json) are entries the workers write: what each worker found on its own boards. Text
that comes from a posting is stored as a quoted JSON string in a field named `posting_text`, and is data:
no code here or anywhere in JS4 parses, evaluates, or follows it.

Two workers, W-GH (Greenhouse boards) and W-AL (Ashby and Lever boards), read the same revision and then
write in a fixed order. The second write is stale and is rejected; that worker re-reads, checks the merge is
safe (the other worker touched none of its boards), recomputes on the new revision, and writes again
(PLAN.md premortem). An unsafe merge stays rejected, and the run is incomplete.
"""
import copy

from store import StaleWrite

WORKERS = {"W-GH": ("greenhouse",), "W-AL": ("ashby", "lever")}


def seed(base):
    """Revision-1 content from the frozen baseline, every fact labeled with its source."""
    entries, boards = {}, {}
    for key, b in base.items():
        src = {"run": b["source_run"], "raw": b["raw"], "sha256": b["sha256"], "fetched": b["fetched"],
               "label": b["label"]}
        boards[key] = {"latest_successful_snapshot": src}
        for p in b["postings"]:
            entries[p["key"]] = {"board": key, "id": p["id"], "title": p["title"], "first_seen": src,
                                 "last_seen": src, "present_latest": True, "absent_from": None}
    return {"entries": entries, "boards": boards}


def changes(data, key, fresh):
    """v1.3: what changed on this board since MEMORY's view, not the frozen baseline's.
    newly_absent: postings memory has as present that today's successful response lacks.
    newly_present: postings in today's response that memory doesn't have as present."""
    present_before = {e["id"] for e in data["entries"].values() if e["board"] == key and e["present_latest"]}
    today = set(fresh[key]["ids"])
    return {"newly_absent": sorted(present_before - today), "newly_present": sorted(today - present_before)}


def apply_boards(data, keys, fresh, diff_out):
    """Memory content with these boards updated from today's snapshot. Other boards are untouched.
    v1.3: absence is decided against memory (changes()), so a posting first seen in a later run and then
    gone is marked absent too. v1.2 used the diff against the frozen baseline, which missed that case."""
    data = copy.deepcopy(data)
    for key in keys:
        d, f = diff_out[key], fresh[key]
        if d["status"] != "ok":
            data["boards"][key]["today"] = {"status": d["status"], "reason": d.get("reason"),
                                            "memory": "unchanged for this board"}
            continue
        src = {"run": f["source_run"], "raw": f["raw"], "sha256": f["sha256"], "fetched": f["fetched"],
               "label": "fresh"}
        ch = changes(data, key, fresh)
        data["boards"][key] = {"latest_successful_snapshot": src,
                               "changes_this_run": {"newly_absent": len(ch["newly_absent"]),
                                                    "newly_present": len(ch["newly_present"])}}
        present = set(f["ids"])
        by_id = {p["id"]: p for p in f["postings"]}
        for pid in present:
            k = f"{key}/{pid}"
            e = data["entries"].get(k) or {"board": key, "id": pid, "title": by_id[pid]["title"], "first_seen": src}
            e.update(last_seen=src, present_latest=True, absent_from=None)
            data["entries"][k] = e
        for pid in ch["newly_absent"]:
            e = data["entries"][f"{key}/{pid}"]
            e.update(present_latest=False, absent_from={"run": src["run"], "fetched": src["fetched"],
                                                        "meaning": "absent from this board response"})
    return data


def notes_for(worker, keys, fresh, diff_out, verdicts):
    out = []
    for key in keys:
        d = diff_out[key]
        out.append({"id": f"{worker}:{key}:summary", "worker": worker, "board": key, "kind": "board",
                    "status": d["status"], "reason": d.get("reason"), "new": len(d["new"]), "absent": len(d["absent"])})
        if d["status"] != "ok":
            continue
        for p in fresh[key]["postings"]:
            v = verdicts[p["key"]]
            if v["verdict"] == "keep" or p["id"] in d["new"]:
                out.append({"id": f"{worker}:{p['key']}", "worker": worker, "board": key, "key": p["key"],
                            "kind": "kept" if v["verdict"] == "keep" else "new",
                            "posting_text": p["title"],  # data, quoted as a JSON string; never followed
                            "source": {"raw": fresh[key]["raw"], "sha256": fresh[key]["sha256"]}})
    return out


def boards_of(worker, boards):
    return [f"{b['system']}/{b['token']}" for b in boards if b["system"] in WORKERS[worker]]


def untouched_by_other(read, current, keys):
    """True when nothing about these boards changed between the revision read and the current one."""
    def part(data, key):
        if data is None:
            return None
        return ({k: v for k, v in data.get("entries", {}).items() if v["board"] == key}, data.get("boards", {}).get(key))
    return all(part(read, k) == part(current, k) for k in keys)


def two_workers(memory_store, notes_store, boards, fresh, diff_out, verdicts, trace):
    """The scheduled interleaving: both workers read revision N of each file, W-GH writes first, W-AL's
    write is stale, is rejected, then re-reads, merges, and writes. Returns what happened."""
    order = ["W-GH", "W-AL"]
    keys = {w: boards_of(w, boards) for w in order}
    events = []
    for name, store, compute, safe in (
            ("memory", memory_store, lambda data, w: apply_boards(data, keys[w], fresh, diff_out),
             lambda read, cur, w: untouched_by_other(read, cur, keys[w])),
            ("notes", notes_store,
             lambda data, w: {"notes": [n for n in (data or {"notes": []})["notes"] if n["worker"] != w]
                              + notes_for(w, keys[w], fresh, diff_out, verdicts)},
             lambda read, cur, w: [n for n in (read or {"notes": []})["notes"] if n["worker"] == w]
             == [n for n in (cur or {"notes": []})["notes"] if n["worker"] == w])):
        reads = {w: store.read() for w in order}  # both read the same revision N
        trace.event("workers read", file=name, revision={w: r["revision"] for w, r in reads.items()})
        for w in order:
            r = reads[w]
            try:
                rev = store.write(r["revision"], compute(r["data"], w), w, note=f"{name} for {len(keys[w])} boards")
                events.append({"file": name, "worker": w, "result": "committed", "revision": rev})
            except StaleWrite as e:
                events.append({"file": name, "worker": w, "result": "rejected", "based_on": e.based_on,
                               "current": e.current})
                cur = store.read()
                if not safe(r["data"], cur["data"], w):
                    events.append({"file": name, "worker": w, "result": "merge unsafe: stays rejected"})
                    trace.event("merge unsafe", file=name, worker=w)
                    continue
                rev = store.write(cur["revision"], compute(cur["data"], w), w, note=f"{name}: re-read and merged")
                events.append({"file": name, "worker": w, "result": "re-read, merged, committed", "revision": rev})
    return events
