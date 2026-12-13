"""JS4 workers: S4 (remember a day), S5 (filter Day 2 and diff), S6 (choose lookups, then look them up). PLAN.md sections 2, 5, 6, 10.

W-G handles the Greenhouse boards and W-L the Lever boards. Both write the one notes file through memory.update, which applies the
revision rule: a stale write is rejected, and the worker re-reads and recomputes its change on top of the current version.

- "New": on a board's Day-2 list and not in memory, on a board memory has already seen with at least one posting. A board's first
  non-empty day is a baseline (nothing new).
- "Dropped off the list (observed)": on the previous observed day's list and not on Day 2's. Never "gone"; only a 404 is "gone".
- More than 80% of a board's previous postings missing, or of its Day-2 postings new, means "needs review (mass change)": nothing on
  that board is recorded for that day.
- Posting text is stored as data (title and quoted spans). Nothing here routes on it or follows it.
"""
import argparse
import json
import random
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

from . import collect, filter as flt, js4claims, memory, providers, snapshot

ROOT = Path(__file__).resolve().parent.parent
WORKER_PROVIDER = {"W-G": providers.GREENHOUSE, "W-L": providers.LEVER}
GROUPS = ["day1_shortlist", "day2_newly_kept", "dropped_labeled", "dropped_data_title"]
POOL = re.compile(r"\b(data|analytics?|analyst|BI|business intelligence|ETL|warehouse|pipeline)\b", re.I)   # the JS3 label pool
SHORT = ("kept", "cannot_tell")


def _rel(path):
    p = Path(path).resolve()
    try:
        return p.relative_to(ROOT).as_posix()
    except ValueError:
        return p.as_posix()


def key(provider, board, pid):
    return f"{provider}:{board}:{pid}"


def _rows(snap_dir, provider):
    return [r for r in snapshot.manifest(snap_dir)["boards"] if r["provider"] == provider]


def _load(snap_dir, row):
    """[(raw dict, normalized posting)] for an observed board; the sha256 is checked by snapshot.raw_bytes."""
    data = snapshot.raw_bytes(snap_dir, row)
    raw = json.loads(data)
    raw_list = raw["jobs"] if row["provider"] == providers.GREENHOUSE else raw
    return list(zip(raw_list, providers.parse_list(row["provider"], data, row["board"])))


def posted_at(provider, raw):
    if provider == providers.GREENHOUSE:
        return raw.get("first_published")
    ms = raw.get("createdAt")
    return datetime.fromtimestamp(ms / 1000, timezone.utc).isoformat() if isinstance(ms, (int, float)) else None


def _facts(provider, raw, p, r, src, at, run, by):
    f = lambda v, kind="observed": memory.fact(v, kind, src, at, run, by)
    out = {"location": f(p["location"]["name"]),
           "f3": f({"result": r["rules"]["F3"]["result"], "why": r["rules"]["F3"]["why"]}, "derived"),
           "sponsorship": f({"result": r["visa"], "span": r["visa_span"]}, "derived"),
           "pay": f(js4claims.extract_pay(r["content"]), "derived")}
    if provider == providers.LEVER:
        out["country"] = f(raw.get("country"))
        out["workplace_type"] = f(raw.get("workplaceType"))
        out["salary_field"] = f(raw.get("salaryRange"))
    else:
        out["offices"] = f([o.get("name") for o in raw.get("offices") or []])
    return out


def _prepare(snap_dir, provider):
    """Everything that depends only on the snapshot: per board, its manifest row and [(key, raw, posting, filter result)]."""
    boards = []
    for row in _rows(snap_dir, provider):
        items = []
        if row.get("status") == 200 and row.get("file") and row.get("outcome") == "observed":
            for raw, p in _load(snap_dir, row):
                items.append((key(provider, row["board"], p["id"]), raw, p, flt.evaluate(p)))
        boards.append((row, items))
    return boards


def _src(snap_dir, row):
    return {"file": f"{_rel(snap_dir)}/{row['file']}", "sha256": row["sha256"]} if row.get("file") else {"manifest": _rel(snap_dir)}


def _record_postings(doc, provider, row, items, snap_dir, day, run, by, seeded=False):
    src = _src(snap_dir, row)
    at = row.get("fetched_at") or memory.now()
    for k, raw, p, r in items:
        e = doc["postings"].setdefault(k, {"board": row["board"], "provider": provider, "id": p["id"]})
        e["title"] = p["title"]
        if seeded:
            e["seeded"] = True
        listed = e.setdefault("listed", [])
        if not any(l["value"] == day for l in listed):
            listed.append(memory.fact(day, "observed", src, at, run, by))
        if r["bucket"] in SHORT:
            e.setdefault("filter", {})[day] = memory.fact({"bucket": r["bucket"], "score": r["score"], "version": flt.FILTER_VERSION},
                                                          "derived", dict(src, rule=flt.FILTER_VERSION), at, run, by)
            e["facts"] = _facts(provider, raw, p, r, src, at, run, by)


def _day_info(row, outcome, count, snap_dir):
    return {"outcome": outcome, "count": count, "fetched_at": row.get("fetched_at"), "from": _src(snap_dir, row)}


def remember(store, worker, snap_dir, day, run, js4=None, seeded=False):
    """S4: record every posting on the worker's boards for `day` (the Day-1 version), with sources; full facts for kept/cannot-tell."""
    provider = WORKER_PROVIDER[worker]
    boards = _prepare(snap_dir, provider)

    def change(doc):
        for row, items in boards:
            b = doc["boards"].setdefault(row["board"], {"provider": provider, "worker": worker, "days": {}})
            b["days"][day] = _day_info(row, row["outcome"], len(items), snap_dir)
            _record_postings(doc, provider, row, items, snap_dir, day, run, worker, seeded)

    rereads = (js4 or {}).get("stale_rereads_per_write", 2)
    v = memory.update(store, worker, change, rereads=rereads, note=f"S4 {worker} remember {day}")
    return {"worker": worker, "day": day, "memory_version": v, "boards": {r["board"]: r["outcome"] for r, _ in boards}}


def diff(store, worker, snap_dir, day, run, js4, seeded=False):
    """S5: filter Day 2 on the worker's boards, diff against memory, and write the new memory version. Returns the diff."""
    provider = WORKER_PROVIDER[worker]
    boards = _prepare(snap_dir, provider)
    frac = js4["mass_change_fraction"]
    result = {}

    def change(doc):
        entries = []
        for row, items in boards:
            name = row["board"]
            b = doc["boards"].setdefault(name, {"provider": provider, "worker": worker, "days": {}})
            earlier = {d: i for d, i in b["days"].items() if d < day and i["outcome"] == "observed" and i["count"] > 0}
            prev_day = max(earlier) if earlier else None
            mine = {k: e for k, e in doc["postings"].items() if e["board"] == name and e["provider"] == provider}
            prev = {k for k, e in mine.items() if prev_day and any(l["value"] == prev_day for l in e.get("listed", []))}
            entry = {"board": name, "outcome": row["outcome"], "previous_day": prev_day, "previous_count": len(prev),
                     "day2_count": len(items), "baseline": False, "new": [], "dropped_off": [], "newly_kept": [],
                     "dated_keys": {}}
            if row["outcome"] != "observed" or not items:
                b["days"][day] = _day_info(row, row["outcome"], len(items), snap_dir)
                entries.append(entry)
                continue
            now_keys = {k for k, *_ in items}
            if prev_day is None:
                entry["baseline"] = True
                new, dropped = [], []
            else:
                new, dropped = sorted(now_keys - set(mine)), sorted(prev - now_keys)
            if prev_day and (len(dropped) > frac * len(prev) or len(new) > frac * len(now_keys)):
                entry.update(outcome="needs review (mass change)", flagged_new=len(new), flagged_dropped=len(dropped))
                b["days"][day] = _day_info(row, entry["outcome"], len(items), snap_dir)
                entries.append(entry)
                continue
            b["days"][day] = _day_info(row, "observed", len(items), snap_dir)
            _record_postings(doc, provider, row, items, snap_dir, day, run, worker, seeded)
            src, at = _src(snap_dir, row), row.get("fetched_at") or memory.now()
            by_key = {k: (raw, p, r) for k, raw, p, r in items}
            for k in new:
                raw, p, r = by_key[k]
                doc["postings"][k]["new_on"] = memory.fact(day, "derived", dict(src, rule="PLAN.md section 6: not in memory"),
                                                           at, run, worker)
                doc["postings"][k]["posted_at"] = memory.fact(posted_at(provider, raw), "observed", src, at, run, worker)
                if r["bucket"] in SHORT:
                    entry["newly_kept"].append(k)
            for k in dropped:
                doc["postings"][k]["dropped_off"] = memory.fact({"absent_from_list_on": day}, "observed", src, at, run, worker)
            entry.update(new=new, dropped_off=dropped)
            entries.append(entry)
        result["boards"] = entries

    v = memory.update(store, worker, change, rereads=js4["stale_rereads_per_write"], note=f"S5 {worker} diff {day}")
    return {"worker": worker, "day": day, "run": run, "memory_version": v, "boards": result["boards"]}


def select_lookups(doc, diffs, shortlist_keys, labeled_keys, js4):
    """S6: at most s6_max_lookups postings, by group in PLAN.md section 10's order; a group larger than the room left is sampled
    with the seed. Seeded postings are never looked up."""
    rng, cap, chosen, seen = random.Random(js4["lookup_seed"]), js4["s6_max_lookups"], [], set()
    boards = [b for d in diffs.values() for b in d["boards"]]
    dropped = sorted(k for b in boards for k in b["dropped_off"])
    groups = {"day1_shortlist": list(shortlist_keys),
              "day2_newly_kept": sorted(k for b in boards for k in b["newly_kept"]),
              "dropped_labeled": [k for k in dropped if k in labeled_keys],
              "dropped_data_title": [k for k in dropped if POOL.search(doc["postings"].get(k, {}).get("title", ""))]}
    for g in GROUPS:
        keys = [k for k in groups[g] if k in doc["postings"] and k not in seen and not doc["postings"][k].get("seeded")]
        room = cap - len(chosen)
        if room <= 0:
            break
        if len(keys) > room:
            keys = sorted(rng.sample(keys, room))
        for k in keys:
            e = doc["postings"][k]
            chosen.append({"key": k, "provider": e["provider"], "board": e["board"], "id": e["id"], "group": g})
            seen.add(k)
    return chosen


def lookups(store, worker, chosen, fetcher, counter, retry_budget, deadline, sleep, run, timeout):
    """S6G/S6L: look up the worker's selected postings. 200 live, 404 gone, otherwise cannot tell; never started: not checked."""
    import hashlib
    provider, lines = WORKER_PROVIDER[worker], []
    for c in [c for c in chosen if c["provider"] == provider]:
        url = collect.liveness_url(c["provider"], c["board"], c["id"])
        line = dict(c, url=url, status=None, outcome=None, at=memory.now(), body_sha256=None, attempts=[], worker=worker)
        if deadline is not None and not deadline.can_start():
            line["outcome"] = "not checked (time budget)"
        elif not counter.can(1):
            line["outcome"] = "not checked (budget)"
        else:
            res = collect.get_with_retries(fetcher, url, timeout, sleep, counter, max_retries=retry_budget["left"])
            retry_budget["left"] -= max(0, len(res.attempts) - 1)
            r = res.response
            line["attempts"] = res.attempts
            if r is None:
                line["outcome"] = "not checked (budget)"
            else:
                line.update(status=r.status, body_sha256=hashlib.sha256(r.body).hexdigest() if r.body is not None else None,
                            outcome="live" if r.status == 200 else "gone" if r.status == 404 else "cannot tell")
        lines.append(line)
    checked = [l for l in lines if l["outcome"] in ("live", "gone", "cannot tell")]

    def change(doc):
        for l in checked:
            e = doc["postings"].get(l["key"])
            if e is None:
                continue
            e.setdefault("lookups", []).append(memory.fact({"status": l["status"], "outcome": l["outcome"]}, "checked",
                                                           {"url": l["url"], "body_sha256": l["body_sha256"]}, l["at"], run, worker))

    if checked:
        memory.update(store, worker, change, note=f"S6 {worker} lookups")
    return lines


# ---------------------------------------------------------------- command line (one worker process)

def main(argv=None):
    ap = argparse.ArgumentParser(description="JS4 worker process (S4 remember / S5 diff)")
    ap.add_argument("step", choices=["remember", "diff"])
    ap.add_argument("--worker", required=True, choices=sorted(WORKER_PROVIDER))
    ap.add_argument("--snapshot", required=True)
    ap.add_argument("--day", required=True)
    ap.add_argument("--run", required=True)
    ap.add_argument("--memory", default=str(ROOT / "memory"))
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    js4 = json.loads((ROOT / "config" / "js4_budgets.json").read_text())
    store = memory.Store(a.memory, lock_wait_s=js4["lock_wait_s"])
    if a.step == "remember":
        res = remember(store, a.worker, a.snapshot, a.day, a.run, js4)
    else:
        res = diff(store, a.worker, a.snapshot, a.day, a.run, js4)
    text = json.dumps(res, indent=1, sort_keys=True) + "\n"
    if a.out:
        with open(a.out, "x") as f:
            f.write(text)
    print(json.dumps({k: v for k, v in res.items() if k != "boards"}))


if __name__ == "__main__":
    sys.exit(main())
