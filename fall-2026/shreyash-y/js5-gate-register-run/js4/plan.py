"""P0 check-plan (PLAN.md section 4, edge E1). It reads the plan from PLAN.md itself (Appendix A's
JSON block and section 7's budget table), so the plan that runs is the plan that was written,
reviewed and approved. It decides:

  acyclic      the needs have a topological order;
  executable   every step can start, in LIVE and in SEEDED mode, under the plan's own rule for when a
               need is met (v1: the needed step must be done; v2: done, or skipped because it is
               LIVE-only in a SEEDED run or its only_if is false);
  approved     Appendix A and the budget table hash to the values in plan/APPROVED.json;
  budgets      the watchers' split fits the latest dated budget row;
  replay map   (SEEDED) every saved file still hashes to the sha256 its original trace recorded."""
import hashlib
import json
import pathlib
import re

JSON_RE = re.compile(r"```json\n(\{.*?\})\n```", re.S)
TABLE_RE = re.compile(r"(\| Date \| Boards \| List requests.*?)\n\n", re.S)
ROW_RE = re.compile(r"^\|\s*(\d{4}-\d{2}-\d{2})\s*\|\s*(\d+)\s*\|\s*(\d+)\s*\|([^|]*)\|([^|]*)\|([^|]*)\|([^|]*)\|", re.M)
NEED_RULE = {1: "done", 2: "done-or-skipped"}


def appendix_text(text):
    m = JSON_RE.search(text)
    if not m:
        raise ValueError("PLAN.md has no Appendix A JSON block")
    return m.group(1)


def table_text(text):
    m = TABLE_RE.search(text)
    if not m:
        raise ValueError("PLAN.md has no budget table")
    return m.group(1)


def parse(text):
    return json.loads(appendix_text(text))


def sha(s):
    return hashlib.sha256(s.encode()).hexdigest()


def first_int(cell):
    m = re.search(r"\d+", cell)
    return int(m.group(0)) if m else None


def budget_rows(text):
    """The dated rows of section 7's table: boards, list requests, seconds (per watcher, if the cell says
    so; the larger number is the watcher's total), lookups, writes."""
    rows = []
    for m in ROW_RE.finditer(table_text(text)):
        date, boards, requests, seconds, lookups, writes, by = m.groups()
        nums = [int(x) for x in re.findall(r"\d+", seconds)]
        rows.append({"date": date, "boards": int(boards), "list_requests": int(requests),
                     "collect_seconds": nums[0] if nums else None, "watcher_seconds": max(nums) if nums else None,
                     "lookups": first_int(lookups), "writes": first_int(writes), "decided_by": by.strip()})
    return rows


def instances(p):
    """Per-watcher steps become 'A.collect', 'B.collect'; per-run steps keep their id."""
    steps = {s["id"]: s for s in p["steps"]}
    nodes, needs, problems = [], {}, []
    for s in p["steps"]:
        for w in (list(p["watchers"]) if s["per"] == "watcher" else [None]):
            nid = f"{w}.{s['id']}" if w else s["id"]
            nodes.append(nid)
            ns = []
            for n in s["needs"]:
                if n.endswith(".*"):
                    ws = n[:-2]
                    if ws not in p["watchers"]:
                        problems.append(f"{nid} needs {n}: no watcher {ws}")
                    ns += [f"{ws}.{x['id']}" for x in p["steps"] if x["per"] == "watcher"]
                elif n not in steps:
                    problems.append(f"{nid} needs {n!r}, which is not a step")
                elif steps[n]["per"] == "watcher":
                    if w is None:
                        problems.append(f"{nid} needs the per-watcher step {n} without naming a watcher")
                    else:
                        ns.append(f"{w}.{n}")
                else:
                    ns.append(n)
            needs[nid] = ns
    return steps, nodes, needs, problems


def check_order(p, mode):
    steps, nodes, needs, problems = instances(p)
    rule = NEED_RULE.get(p.get("plan_version"), "done")
    # acyclic: Kahn's algorithm on the declared needs, ignoring what each step's state will be
    indeg = {n: sum(1 for m in needs[n] if m in needs) for n in nodes}
    users = {n: [] for n in nodes}
    for n in nodes:
        for m in needs[n]:
            if m in users:
                users[m].append(n)
    ready, topo = [n for n in nodes if indeg[n] == 0], []
    while ready:
        n = ready.pop(0)
        topo.append(n)
        for u in users[n]:
            indeg[u] -= 1
            if indeg[u] == 0:
                ready.append(u)
    acyclic = len(topo) == len(nodes)
    if not acyclic:
        problems.append(f"a cycle among {sorted(set(nodes) - set(topo))}")
    # executable: walk the order, giving each step the state it would have in this mode
    state, order = {}, []
    if acyclic:
        progress = True
        while progress:
            progress = False
            for n in topo:
                if n in state:
                    continue
                s = steps[n.split(".", 1)[-1]]
                if s.get("join") == "ended":
                    met = all(m in state for m in needs[n])
                elif rule == "done":
                    met = all(state.get(m) == "done" for m in needs[n])
                else:
                    met = all(state.get(m) in ("done", "skipped") for m in needs[n])
                if not met:
                    continue
                skipped = (s.get("live_only") and mode == "SEEDED") or bool(s.get("only_if"))
                state[n] = "skipped" if skipped else "done"
                order.append(n)
                progress = True
        stuck = [n for n in topo if n not in state]
        for n in stuck:
            why = [f"{m} would be {state.get(m, 'never reached')}" for m in needs[n] if state.get(m) != "done"]
            problems.append(f"{mode}: {n} can never start ({'; '.join(why)})")
    return {"mode": mode, "acyclic": acyclic, "executable": acyclic and len(order) == len(nodes),
            "order": order if acyclic else topo, "need_rule": rule, "problems": problems}


def check_permissions(p):
    """Every permission a step asks for must be one Appendix A grants (section 4, item 3). Added after the
    review of ee1ce0b (finding 9): P0 had never read the permissions."""
    granted = set(p.get("granted", {}))
    return [f"step {s['id']} asks for {x!r}, which the plan does not grant" for s in p["steps"]
            for x in s.get("permissions", []) if x not in granted]


def check_edges(p):
    """Every edge's from -> to pair must be a declared need, so no handoff is left out of the graph."""
    steps = {s["id"]: s for s in p["steps"]}
    out = []
    for e, v in p.get("edges", {}).items():
        for a in v["from"]:
            for b in v["to"]:
                if a not in steps or b not in steps:
                    out.append(f"{e}: {a} -> {b} names a step that does not exist")
                elif a not in steps[b]["needs"] and not any(n.endswith(".*") for n in steps[b]["needs"]):
                    out.append(f"{e}: {b} does not declare a need on {a}")
    return out


def check_approval(text, approved):
    out = []
    if sha(appendix_text(text)) != approved.get("sha256_appendix_a_json"):
        out.append("Appendix A differs from the approved plan (plan/APPROVED.json); it needs Shreyash's approval again")
    if sha(table_text(text)) != approved.get("sha256_budget_table"):
        out.append("the budget table differs from the approved one (plan/APPROVED.json); a new row counts only once Shreyash approves it")
    return out


def check_budgets(p, rows):
    if not rows:
        return ["no dated budget row"]
    latest = max(rows, key=lambda r: r["date"])
    b = {w: v["budget"] for w, v in p["watchers"].items()}
    out = []
    total = lambda k: sum(x.get(k, 0) for x in b.values())
    if total("max_boards") > latest["boards"]:
        out.append(f"boards: the watchers have {total('max_boards')}, the {latest['date']} row allows {latest['boards']}")
    if total("max_requests") > latest["list_requests"]:
        out.append(f"list requests: the watchers have {total('max_requests')}, the row allows {latest['list_requests']}")
    if latest["lookups"] is not None and total("max_lookups") > latest["lookups"]:
        out.append(f"lookups: the watchers have {total('max_lookups')}, the row allows {latest['lookups']}")
    for w, x in b.items():
        if latest["writes"] is not None and x.get("max_writes", 0) > latest["writes"]:
            out.append(f"writes: watcher {w} has {x['max_writes']}, the row allows {latest['writes']}")
        if x.get("max_seconds", 0) > (latest["collect_seconds"] or 0):
            out.append(f"seconds: watcher {w} collects for {x['max_seconds']}, the row allows {latest['collect_seconds']}")
        if x.get("max_watcher_seconds", 0) > (latest["watcher_seconds"] or 0):
            out.append(f"seconds: watcher {w} has {x['max_watcher_seconds']} in all, the row allows {latest['watcher_seconds']}")
        if x.get("reserved_not_listed_lookups", 0) > x.get("max_lookups", 0):
            out.append(f"lookups: watcher {w} reserves more lookups than it has")
        if len(p["watchers"][w]["boards"]) > x.get("max_boards", 0):
            out.append(f"boards: watcher {w} lists {len(p['watchers'][w]['boards'])} boards, its budget allows {x['max_boards']}")
    return out


def check_replay_map(map_path, project):
    """F8: each file the replay map serves must hash to the sha256 its original trace recorded for that
    URL. A new run's own trace cannot show this: it hashes whatever bytes the replay served."""
    map_path, project = pathlib.Path(map_path), pathlib.Path(project).resolve()
    if not map_path.exists():
        return [f"the replay map {map_path} does not exist"]
    m = json.loads(map_path.read_text())
    trace = m.get("_original_trace")
    if not trace or not (project / trace).exists():
        return [f"the replay map names no original trace that exists ({trace!r})"]
    recorded = {}
    for line in (project / trace).read_text().splitlines():
        e = json.loads(line)
        if e.get("event") == "request":
            last_url = e["url"]
        elif e.get("event") == "response":
            recorded[last_url] = e
    out = []
    for url, entry in m.items():
        if url.startswith("_"):
            continue
        f = (map_path.parent / entry["file"]).resolve()
        if project not in f.parents:
            out.append(f"{url}: {entry['file']} is outside the project")
            continue
        rec = recorded.get(url)
        if rec is None:
            out.append(f"{url}: the original trace has no response for this url")
        elif not f.exists():
            out.append(f"{url}: {entry['file']} is missing")
        elif hashlib.sha256(f.read_bytes()).hexdigest() != rec["sha256"]:
            out.append(f"{url}: {entry['file']} does not match the sha256 the original trace recorded")
        elif entry.get("status") != rec.get("status"):
            out.append(f"{url}: the map says status {entry.get('status')}, the original trace says {rec.get('status')}")
    return out


def check_plan(project, mode, replay_map=None, memory="runs/memory"):
    """P0. Returns plan-check.json's content; 'ok' only if every check passed."""
    project = pathlib.Path(project)
    text = (project / "PLAN.md").read_text()
    p = parse(text)
    live, seeded = check_order(p, "LIVE"), check_order(p, "SEEDED")
    problems = live["problems"] + [x for x in seeded["problems"] if x not in live["problems"]]
    problems += check_edges(p)
    problems += check_permissions(p)
    approved_path = project / "plan" / "APPROVED.json"
    if approved_path.exists():
        problems += check_approval(text, json.loads(approved_path.read_text()))
    else:
        problems.append("plan/APPROVED.json does not exist: the plan is not approved")
    problems += check_budgets(p, budget_rows(text))
    if not (project / memory / "notes-v0000.json").exists():
        problems.append(f"{memory} has no notes-v0000.json: run `python3 -m js4 init` once (PLAN.md section 4, item 2)")
    if mode == "SEEDED":
        problems += check_replay_map(project / replay_map, project) if replay_map else ["a SEEDED run needs a replay map"]
    return {"mode": mode, "plan_version": p.get("plan_version"), "acyclic": live["acyclic"] and seeded["acyclic"],
            "executable": {"LIVE": live["executable"], "SEEDED": seeded["executable"]},
            "order": live["order"], "problems": problems, "ok": not problems,
            "sha256_appendix_a_json": sha(appendix_text(text)), "sha256_budget_table": sha(table_text(text))}
