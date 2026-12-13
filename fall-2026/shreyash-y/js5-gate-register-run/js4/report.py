"""P9 report: what one run found, written once both watchers have ended (PLAN.md section 3).
Only verified claims are stated as facts; every other claim says why it is not. report.md is the
human copy of report.json, in a fixed line format so P10 can read every number back out of it."""
import datetime
import json
import pathlib

RESULT_WORD = {"verified": "VERIFIED", "failed": "NOT VERIFIED", "not-checked": "NOT CHECKED"}


def _load(p):
    return json.loads(pathlib.Path(p).read_text())


def notes_file(project, n, memory="runs/memory"):
    return pathlib.Path(project) / memory / f"notes-v{n:04d}.json"


def says(c, r):
    t = c["type"]
    ok = r["result"] == "verified"
    if t == "still_listed":
        return r["establishes"] if ok else f"listed in today's list; {r['reason']}"
    if t == "new":
        ev = r["evidence"]
        if not ok:
            return r["reason"]
        return ("new to the notes" if c["value"] else "already in the notes") + f" ({r['establishes']}); board's own date: {ev.get('board_date')}"
    if t == "location":
        return (c["statement"] + " " + "; ".join(f'{q["field"]}: "{q["quote"][:90]}"' for q in c["supporting"][:2])) if ok else r["reason"]
    if t == "sponsorship":
        if not ok:
            return r["reason"] + (": " + " | ".join(f'"{s[:120]}"' for s in r["evidence"].get("sentences", [])) if r["evidence"].get("sentences") else "")
        if c["value"]["stated"]:
            return "the posting says: " + " | ".join(f'"{q["quote"][:160]}"' for q in c["quotes"]) + " (its meaning for Alex: not verified)"
        return "not stated anywhere in the posting"
    if t == "pay":
        if not ok:
            return r["reason"]
        if c["value"] is None:
            return "no pay stated"
        v = c["value"]
        return f"${v['min']:,.0f}-${v['max']:,.0f}" + (f" per {v['period']}" if v.get("period") else "") + f' ("{c["quotes"][0]["quote"][:140]}")'
    return r["reason"]


def build(run_dir, project):
    run_dir, project = pathlib.Path(run_dir), pathlib.Path(project)
    watchers = sorted(p.name for p in run_dir.iterdir() if p.is_dir() and (p / "ended.json").exists())
    rep = {"run": run_dir.name, "generated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
           "mode": None, "watchers": {}, "notes": {"read": {}, "written": {}}, "boards": [], "kept": [],
           "fresh_is_not_true": [], "flags": [], "lookups": {}}
    memory = next((_load(run_dir / w / "notes-read.json").get("memory", "runs/memory") for w in watchers
                   if (run_dir / w / "notes-read.json").exists()), "runs/memory")
    versions = sorted(int(p.stem.split("-v")[1]) for p in (project / memory).glob("notes-v*.json"))
    final = versions[-1]
    final_notes = _load(notes_file(project, final, memory))
    rep["notes"]["final"] = final
    rep["notes"]["memory"] = memory
    for w in watchers:
        wd = run_dir / w
        ended = _load(wd / "ended.json")
        rep["mode"] = ended["mode"]
        rep["watchers"][w] = {k: ended.get(k) for k in ("state", "result", "kind", "reason", "loop_exit", "version")}
        if not (wd / "observations.json").exists():
            continue
        nr = _load(wd / "notes-read.json")
        rep["notes"]["read"][w] = nr["version"]
        rep["notes"]["written"][w] = ended.get("version")
        read = _load(notes_file(project, nr["version"], memory))
        written = _load(notes_file(project, ended["version"], memory)) if ended.get("version") is not None else None
        obs = _load(wd / "observations.json")
        for token, o in obs.items():
            gone = None
            if written is not None:
                gone = sum(1 for k, r in written["postings"].items() if r["board"] == token and r["status"]["value"] == "gone"
                           and read["postings"].get(k, {}).get("status", {}).get("value") != "gone")
            rep["boards"].append({"board": o["name"], "token": token, "watcher": w, "status": o["status"],
                                  "fetched": o.get("fetched"), "new": len(o["new"]) if "new" in o else None,
                                  "not_listed": len(o["not_listed"]) if "not_listed" in o else None,
                                  "gone": gone, "returned": len(o["returned"]) if "returned" in o else None})
        lookups = [json.loads(l) for l in (wd / "lookups.jsonl").read_text().splitlines() if l.strip()]
        rep["lookups"][w] = len(lookups)
        for l in lookups:
            if l.get("status") == 404:
                before = read["postings"].get(l["posting"])
                if before and before["status"]["value"] in ("listed", "not-listed"):
                    src = read["sources"].get(before["last_listed"]["source"], {})
                    rep["fresh_is_not_true"].append({
                        "posting": l["posting"], "title": before["title"]["value"],
                        "notes_said": before["status"]["value"], "notes_version": nr["version"],
                        "last_listed_observed_at": before["last_listed"]["observed_at"],
                        "last_listed_mode": src.get("mode"), "lookup_status": 404, "asked_at": l["asked_at"],
                        "lookup_url": l["url"], "kept_before": bool(before.get("kept", {}).get("value"))})
        claims = _load(wd / "claims.json")
        results = {r["claim"]: r for r in _load(wd / "verified.json")}
        by_posting = {}
        for c in claims:
            by_posting.setdefault(c["posting"], []).append(c)
        for key, cs in by_posting.items():
            title = next((r["title"]["value"] for k, r in final_notes["postings"].items() if k == key), None)
            rep["kept"].append({"posting": key, "watcher": w, "title": title,
                                "claims": [{"type": c["type"], "result": results[c["id"]]["result"],
                                            "check": results[c["id"]]["check"], "says": says(c, results[c["id"]])}
                                           for c in cs]})
        for line in (wd / "filter.jsonl").read_text().splitlines():
            r = json.loads(line)
            if r.get("instruction_like"):
                rep["flags"].append({"posting": r["key"], "watcher": w, "quotes": [q["quote"][:200] for q in r["instruction_like"][:2]]})
    states = [v["state"] for v in rep["watchers"].values()]
    loops = [v["loop_exit"] for v in rep["watchers"].values()]
    if any(v.get("kind") == "halt" for v in rep["watchers"].values()):
        rep["exit"] = "error"
    elif "budget-exhausted" in loops:
        rep["exit"] = "budget-exhausted"
    elif all(s == "written" for s in states) and all(b["status"] == "ok" for b in rep["boards"]) and len(states) == 2:
        rep["exit"] = "finished"
    else:
        rep["exit"] = "incomplete"
    return rep


def cell(v):
    return "-" if v is None else str(v)


def render(rep):
    r = [f"# Report: run {rep['run']} ({rep['mode']})", "",
         f"Exit: `{rep['exit']}`. Notes final version: v{rep['notes']['final']:04d}.", ""]
    for w, v in rep["watchers"].items():
        r.append(f"- Watcher {w}: {v['state']}" + (f" ({v['kind']}: {v['reason']})" if v.get("reason") else "")
                 + f"; read v{rep['notes']['read'].get(w, -1):04d}; wrote " + (f"v{v['version']:04d}" if v.get("version") is not None else "nothing")
                 + f"; JS2 loop exit {v['loop_exit']}; lookups {rep['lookups'].get(w, 0)}")
    r += ["", "## Boards", "", "| Board | Watcher | Status | Fetched | New | Not listed today | Gone | Returned |",
          "|---|---|---|---|---|---|---|---|"]
    for b in rep["boards"]:
        r.append(f"| {b['board']} | {b['watcher']} | {b['status']} | {cell(b['fetched'])} | {cell(b['new'])} | "
                 f"{cell(b['not_listed'])} | {cell(b['gone'])} | {cell(b['returned'])} |")
    r += ["", "## Kept postings (filter v1.1): only VERIFIED lines are facts", ""]
    for k in rep["kept"]:
        r += [f"### `{k['posting']}`: {json.dumps(k['title'], ensure_ascii=False)}", ""]
        for c in k["claims"]:
            r.append(f"- {c['type']}: {RESULT_WORD[c['result']]}: {c['says']}")
        r.append("")
    r += ["## Fresh is not true: the notes said listed, the posting's own endpoint said 404", ""]
    if not rep["fresh_is_not_true"]:
        r.append("- none in this run")
    for f in rep["fresh_is_not_true"]:
        r.append(f"- `{f['posting']}` {json.dumps(f['title'], ensure_ascii=False)}: notes v{f['notes_version']:04d} said "
                 f"{f['notes_said']} (last listed {f['last_listed_observed_at']}, {f['last_listed_mode']}); "
                 f"{f['lookup_url']} answered 404 at {f['asked_at']}")
    r += ["", "## Text in postings that reads like instructions (stored as data, never acted on)", ""]
    if not rep["flags"]:
        r.append("- none in this run")
    for f in rep["flags"]:
        r.append(f"- `{f['posting']}`: " + " | ".join("`" + q.replace("`", "'") + "`" for q in f["quotes"]))
    return "\n".join(r) + "\n"
