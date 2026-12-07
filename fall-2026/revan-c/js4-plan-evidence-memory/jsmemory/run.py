"""One JS4 invocation (PLAN.md §11a: day 1 seeded and day 2 live are separate runs).

S0 preflight → S1 seeded replay | S2 live fetch → S3 parse + JS3 filter → S4 claims → S5 checks
→ J0 all-board barrier → S6/S7 per watcher (S6′/S7′ once after a stale rejection) → J1 → S8 diff → S9 summary.
Every run writes a trace under runs/js4/, whatever its status.
"""
import copy
import datetime
import hashlib
import json
import threading
import time

from jsfilter import filter as jfilter
from jsloop.policy import BY_NAME, PolicyDenied

from . import claims, memory, notes as notes_mod, policy, seeded, summary as summary_mod
from .budget import EXIT_CODES, JS4_BUDGET
from .fetch import http_get

DAYS = {"day1-seeded": "seeded", "day2-live": "live"}
UNKNOWN = "unknown"


class Stop(Exception):
    def __init__(self, status, reason):
        super().__init__(reason)
        self.status, self.reason = status, reason


def _utc_now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")


def _dump(obj):
    return (json.dumps(obj, indent=1, ensure_ascii=True, default=sorted) + "\n").encode("ascii")


def find_baseline(ws):
    """The latest finished day-1 trace in runs/js4/, or None."""
    found = None
    for rel in ws.list_dir("runs/js4", "*_trace.json"):
        try:
            t = json.loads(ws.read_bytes(rel))
        except (OSError, ValueError):
            continue
        if t.get("day") == "day1-seeded" and t.get("status") == "finished":
            if found is None or t.get("started_at", "") > found.get("started_at", ""):
                found = {**t, "trace_path": rel}
    return found


def run_day(day, *, base, approve_state_write=False, fetcher=None, clock=None, now=None, run_id=None,
            hooks=None, budget=JS4_BUDGET):
    ws = policy.Workspace(base)
    clock, now, fetcher, hooks = clock or time.monotonic, now or _utc_now, fetcher or http_get, hooks or {}
    started_at = now()
    run_id = run_id or f"{started_at.replace(':', '-').replace('+00-00', 'Z')}_{day}"
    trace = {"agent": "jsmemory — Job-Search Agent 4", "plan": "PLAN.md (v1 5c89148, effective v2 c161b57)",
             "run_id": run_id, "day": day, "mode": DAYS.get(day), "started_at": started_at,
             "approve_state_write": approve_state_write,
             "budget": {k: getattr(budget, k) for k in ("max_boards", "max_requests", "max_seconds",
                                                        "request_timeout", "finalize_reserve")},
             "status": None, "exit_code": None, "stop_reason": None, "requests_made": 0,
             "elapsed_seconds": None, "steps": [], "boards": [], "filter": None, "checks": None,
             "memory": {"commits": [], "rejections": []}, "state_version_before": None,
             "state_version_after": None, "state_updated": False, "diff": None, "fresh_not_true": [],
             "summary_path": None, "summary_check": None, "notes_check": None, "outputs": {}}
    t0 = clock()
    store = memory.Store(ws, approve_state_write=approve_state_write, run_id=run_id, now=now)
    try:
        _run(day, ws, store, trace, fetcher, clock, t0, now, hooks, budget)
        trace["status"] = "finished"
    except Stop as s:
        trace["status"], trace["stop_reason"] = s.status, s.reason
    except memory.Refused as r:
        trace["status"], trace["stop_reason"] = "refused", str(r)
        trace["memory"]["rejections"] += [a for a in r.attempts if a["outcome"] == "rejected_stale"]
    except (PolicyDenied, OSError, ValueError, KeyError) as exc:
        trace["status"], trace["stop_reason"] = "error", f"{exc.__class__.__name__}: {exc}"
    finally:
        try:
            trace["state_version_after"] = store.read().version
        except (OSError, ValueError, PolicyDenied) as exc:
            trace["state_version_after"] = f"unreadable: {exc}"
        before = trace["state_version_before"]
        trace["state_updated"] = before is not None and trace["state_version_after"] != before
        trace["elapsed_seconds"] = round(clock() - t0, 3)
        trace["exit_code"] = EXIT_CODES[trace["status"]]
        path = ws.unique_path("runs/js4", f"{run_id}_trace", ".json")
        trace["trace_path"] = path
        ws.write_new(path, _dump(trace))
    return trace


def _run(day, ws, store, trace, fetcher, clock, t0, now, hooks, budget):
    steps = trace["steps"]
    # ---- S0 preflight
    steps.append("S0")
    if day not in DAYS:
        raise Stop("error", f"unknown day {day!r}; expected one of {sorted(DAYS)}")
    urls = {b: BY_NAME[b].url for b in policy.SELECTION}
    for b, url in urls.items():
        policy.check_request("GET", url)
    if len(policy.SELECTION) > budget.max_boards:
        raise Stop("error", "selection exceeds the board budget")
    pre = store.read()
    trace["state_version_before"] = pre.version
    baseline = find_baseline(ws)
    seeded_results = {r["board"]: r for r in seeded.verify(ws)}
    if day == "day1-seeded":
        if pre.version != 0 or baseline:
            raise Stop("error", f"a day-1 baseline already exists (state version {pre.version}); "
                                "day 1 is not re-run over it")
    else:
        if not baseline:
            raise Stop("error", "no finished day-1 baseline in runs/js4/; day 2 needs one")
        if pre.version != baseline["state_version_after"]:
            raise Stop("error", f"state version {pre.version} is not the baseline's "
                                f"{baseline['state_version_after']}; a later write exists")
        bad = [r for r in seeded_results.values() if not r["ok"]]
        if bad:
            raise Stop("error", f"seeded baseline body failed its check: {bad[0]['error']}")
        trace["baseline_trace"] = baseline["trace_path"]

    raw, obs = {}, {}
    exhausted = None
    # ---- S1 seeded replay or S2 live fetch
    if day == "day1-seeded":
        steps.append("S1")
        for b in policy.SELECTION:
            r = seeded_results[b]
            o = {"board": b, "ats": r["ats"], "watcher": policy.BOARD_WATCHER[b], "mode": "seeded",
                 "raw_path": r["path"], "sha256": r["sha256"], "raw_bytes": r["raw_bytes"],
                 "observed_at": r["observed_at"], "http_status": None,
                 "http_status_note": "200 as recorded by the JS2 trace; no request made in JS4",
                 "outcome": "ok" if r["ok"] else "failed", "error": r["error"], "postings": UNKNOWN}
            if r["ok"]:
                raw[b] = r["raw"]
            obs[b] = o
    else:
        steps.append("S2")
        for b in policy.SELECTION:
            o = {"board": b, "ats": BY_NAME[b].provider, "watcher": policy.BOARD_WATCHER[b], "mode": "live",
                 "url": urls[b], "raw_path": None, "sha256": None, "raw_bytes": None, "observed_at": None,
                 "http_status": None, "outcome": None, "error": None, "postings": UNKNOWN,
                 "baseline_raw_path": seeded_results[b]["path"], "baseline_sha256": seeded_results[b]["sha256"]}
            obs[b] = o
            remaining = budget.max_seconds - (clock() - t0)
            if exhausted or trace["requests_made"] >= budget.max_requests \
                    or remaining < budget.min_seconds_to_start_request:
                exhausted = exhausted or (f"request limit {budget.max_requests} reached"
                                          if trace["requests_made"] >= budget.max_requests else
                                          f"{remaining:.1f} s left, under the "
                                          f"{budget.min_seconds_to_start_request:.0f} s needed to start a request")
                o.update(outcome="unattempted", error=exhausted)
                continue
            policy.check_request("GET", urls[b])
            result = fetcher(urls[b], min(budget.request_timeout, remaining - budget.finalize_reserve))
            trace["requests_made"] += 1
            o.update(observed_at=now(), http_status=result.status, error=result.error)
            if result.body is not None:
                path = ws.unique_path("evidence/js4", f"{trace['run_id']}_{b}", ".body")
                o["raw_path"] = ws.write_new(path, result.body)          # saved before parsing
                o.update(sha256=hashlib.sha256(result.body).hexdigest(), raw_bytes=len(result.body))
            if result.status == 200 and result.body is not None:
                o["outcome"] = "ok"
                raw[b] = result.body
            else:
                o["outcome"] = "failed"
    trace["boards"] = [obs[b] for b in policy.SELECTION]

    # ---- S3 parse and JS3 filter v1
    steps.append("S3")
    resume = json.loads(ws.read_bytes(policy.RESUME_PATH))
    loaded, index = {}, {}
    for b in list(raw):
        o = obs[b]
        board = jfilter.load_board(b, o["ats"], raw[b], o["raw_path"])
        try:
            idx = claims.raw_index(o["ats"], raw[b])
        except ValueError as exc:
            idx, board = None, {**board, "status": "unknown", "error": f"raw index: {exc}"}
        if board["status"] != "ok":
            o.update(outcome="failed", error=board["error"])
            del raw[b]
            continue
        parsed = [p["id"] for p in board["postings"]]
        if len(parsed) != len(set(parsed)) or set(parsed) != set(idx):
            o.update(outcome="failed", error="parser IDs and raw IDs differ or repeat")
            del raw[b]
            continue
        o["postings"] = len(parsed)
        loaded[b], index[b] = board, idx
    filt = jfilter.run_filter(resume, list(loaded.values()))
    fates = {f"{r['board']}:{r['id']}": r["fate"] for r in filt["rows"]}
    kept = {(r["board"], r["id"]) for r in filt["kept"]}
    trace["filter"] = {"version": filt["filter_version"], "boards": filt["boards"],
                       "kept": sorted(f"{b}:{i}" for b, i in kept)}

    # ---- S4 claims and S5 checks
    steps.append("S4")
    probes = claims.select_probes({b: (obs[b]["ats"], raw[b]) for b in loaded}, kept)
    produced = []
    for b, board in loaded.items():
        ats = obs[b]["ats"]
        for p in board["postings"]:
            if fates.get(f"{b}:{p['id']}") == "unscorable":
                continue
            rec = index[b][p["id"]]
            produced += [claims.produce_title(b, ats, rec), claims.produce_location(b, ats, rec)]
            reasons = probes.get((b, p["id"]))
            if reasons:
                for c in (claims.produce_pay(b, ats, rec), claims.produce_authorization(b, ats, rec)):
                    c["probe_reasons"] = reasons
                    produced.append(c)
    steps.append("S5")
    checkers = {"title": claims.check_title, "location": claims.check_location, "pay": claims.check_pay,
                "authorization": claims.check_authorization}
    for c in produced:
        c["result"] = checkers[c["claim"]](c, index[c["board"]])
    presence = [{"board": b, "id": i, **claims.check_present(b, i, index[b])} for b in loaded for i in index[b]]
    tally = {}
    for c in produced:
        tally.setdefault(c["claim"], {}).setdefault(c["result"]["verdict"], 0)
        tally[c["claim"]][c["result"]["verdict"]] += 1
    contradicted = [c for c in produced if c["result"]["verdict"] == claims.CONTRADICTED]
    checks_path = ws.write_new(ws.unique_path("runs/js4", f"{trace['run_id']}_checks", ".json"),
                               _dump({"run_id": trace["run_id"], "claims": produced, "presence": presence}))
    trace["outputs"]["checks"] = checks_path
    trace["checks"] = {"tally": tally, "presence_checked": len(presence),
                       "probes": {f"{b}:{i}": r for (b, i), r in sorted(probes.items()) if b in loaded},
                       "contradicted": [{k: c[k] for k in ("board", "id", "claim", "value")} | {"detail":
                                        c["result"]["detail"]} for c in contradicted[:20]]}

    # ---- J0 all-board barrier
    steps.append("J0")
    failed = [o["board"] for o in obs.values() if o["outcome"] != "ok"]
    if exhausted:
        raise Stop("budget-exhausted", f"{exhausted}; unattempted or failed: {failed}")
    if failed:
        raise Stop("incomplete", f"J0 not met: board(s) without a valid observation: {failed}")
    if contradicted:
        raise Stop("refused", f"J0 not met: {len(contradicted)} claim(s) contradicted by their source")
    if not store.approve:
        raise Stop("incomplete", "observation only: --approve-state-write not given, so J1 cannot be met")

    # ---- S6/S7 per watcher (S6′/S7′ once after a stale rejection)
    facts = {}
    for c in produced:
        if c["result"]["verdict"] != claims.SUPPORTED:
            continue
        o = obs[c["board"]]
        facts.setdefault(f"{c['board']}:{c['id']}", []).append({
            "claim": c["claim"], "value": c["value"], "field_path": c["field_path"], "excerpt": c["excerpt"],
            "verdict": claims.SUPPORTED, "check": c["result"]["check"],
            "source": {"mode": o["mode"], "path": o["raw_path"], "sha256": o["sha256"],
                       "observed_at": o["observed_at"]}})
    titles = {f"{b}:{p['id']}": p["title"] for b, board in loaded.items() for p in board["postings"]}

    def build_ops(watcher, snap):
        ops = []
        for b in policy.WATCHERS[watcher]:
            o = obs[b]
            src = {"mode": o["mode"], "path": o["raw_path"], "sha256": o["sha256"], "observed_at": o["observed_at"]}
            live = set(index[b])
            for pid in sorted(live):
                key = f"{b}:{pid}"
                prev = snap.state["records"].get(key)
                ops.append({"op": "put", "key": key, "record": {
                    "board": b, "id": pid, "title": titles.get(key), "status": "present_at_fetch",
                    "observed_at": o["observed_at"], "status_sources": [{**src, "check": "raw_id_presence"}],
                    "first_seen": prev["first_seen"] if prev else src, "facts": facts.get(key, []),
                    "filter": {"version": filt["filter_version"], "fate": fates.get(key)},
                    "history": (prev.get("history", []) + [_history(prev)]) if prev else []}})
            for key, prev in sorted(snap.state["records"].items()):
                if prev["board"] == b and prev["status"] == "present_at_fetch" and prev["id"] not in live:
                    rec = copy.deepcopy(prev)
                    rec.update(status="gone_from_listing", observed_at=o["observed_at"],
                               status_sources=[prev["status_sources"][-1], {**src, "check": "raw_id_absence"}],
                               history=prev.get("history", []) + [_history(prev)])
                    ops.append({"op": "put", "key": key, "record": rec})
        return ops

    def message(watcher):
        parts = []
        for b in policy.WATCHERS[watcher]:
            live = set(index[b])
            known = {r["id"] for r in pre.state["records"].values() if r["board"] == b}
            new = sorted(live - known)
            gone = sorted(r["id"] for r in pre.state["records"].values()
                          if r["board"] == b and r["status"] == "present_at_fetch" and r["id"] not in live)
            line = f"{b}: {len(live)} present_at_fetch, {len(new)} new, {len(gone)} gone_from_listing"
            if new and pre.version:
                line += "; new titles (posting text, stored as data): " + " | ".join(
                    titles.get(f"{b}:{i}") or "" for i in new[:3])
            parts.append(line)
        return f"{watcher} {day}: " + "; ".join(parts)

    lock = threading.Lock()
    reads = {}

    def after_read(watcher, snap):
        with lock:
            reads[watcher] = reads.get(watcher, 0) + 1
            steps.append("S6" if reads[watcher] == 1 else "S6'")
        if hooks.get("after_read"):
            hooks["after_read"](watcher, snap)

    def after_commit(watcher, result):
        with lock:
            steps.append("S7" if result["attempt"] == 1 else "S7'")
            key = "commits" if result["outcome"] == "accepted" else "rejections"
            trace["memory"][key].append(result)
        if hooks.get("after_commit"):
            hooks["after_commit"](watcher, result)

    wrapped = {"after_read": after_read, "after_commit": after_commit, "before_commit": hooks.get("before_commit")}
    outcomes, errors = {}, {}

    def work(watcher):
        try:
            outcomes[watcher] = memory.propose_and_commit(
                store, watcher, lambda snap: build_ops(watcher, snap), message=message(watcher), hooks=wrapped)
        except BaseException as exc:                    # recorded and re-raised below, after both finish
            errors[watcher] = exc

    if hooks.get("serial"):
        for w in policy.WATCHERS:
            work(w)
    else:
        threads = [threading.Thread(target=work, args=(w,), name=w) for w in policy.WATCHERS]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
    for w, exc in errors.items():
        if isinstance(exc, memory.Refused):
            raise exc
    if errors:
        w, exc = next(iter(errors.items()))
        raise Stop("error", f"{w}: {exc.__class__.__name__}: {exc}; state left at version "
                            f"{store.read().version} (partial day if another watcher's write was accepted)")

    # ---- J1
    steps.append("J1")
    if set(outcomes) != set(policy.WATCHERS):
        raise Stop("error", "J1 not met: a watcher has no accepted write")

    # ---- S8 diff, recomputed from raw bodies
    steps.append("S8")
    if day == "day2-live":
        diff, fresh = {}, []
        for b in policy.SELECTION:
            o = obs[b]
            day1 = set(claims.raw_index(o["ats"], ws.read_bytes(o["baseline_raw_path"])))
            sets = claims.recompute_sets(day1, set(index[b]))
            assert sets["new"] | sets["retained"] == set(index[b]) and sets["gone"] | sets["retained"] == day1
            diff[b] = {k: sorted(v) for k, v in sets.items()}
            mem_new = {i for i in index[b] if f"{b}:{i}" not in pre.state["records"]}
            new_check = claims.check_new(mem_new, day1, set(index[b]))
            diff[b]["memory_new_check"] = new_check
            if new_check["verdict"] != claims.SUPPORTED:
                raise Stop("refused", f"{b}: memory's new set disagrees with the raw bodies: {new_check['detail']}")
            for key, prev in sorted(pre.state["records"].items()):
                if prev["board"] == b and prev["status"] == "present_at_fetch":
                    res = claims.check_present(b, prev["id"], index[b])
                    if res["verdict"] == claims.CONTRADICTED:
                        fresh.append({"board": b, "id": prev["id"], "title": prev.get("title"),
                                      "memory_said": prev["status"], "memory_observed_at": prev["observed_at"],
                                      "memory_source": prev["status_sources"][-1], "source_says": "absent",
                                      "source": {"mode": o["mode"], "path": o["raw_path"], "sha256": o["sha256"],
                                                 "observed_at": o["observed_at"]},
                                      "check": res["check"]})
        trace["diff"], trace["fresh_not_true"] = diff, fresh
        trace["outputs"]["diff"] = ws.write_new(ws.unique_path("runs/js4", f"{trace['run_id']}_diff", ".json"),
                                                _dump({"run_id": trace["run_id"], "diff": diff,
                                                       "fresh_not_true": fresh}))

    # ---- S9 summary, checked by recount
    steps.append("S9")
    summ = summary_mod.build_summary(trace)
    trace["summary_path"] = ws.write_new(ws.unique_path("runs/js4", f"{trace['run_id']}_summary", ".json"),
                                         _dump(summ))
    trace["summary_text"] = summ["text"]
    trace["summary_check"] = summary_mod.check_summary(summ, trace, ws)
    trace["notes_check"] = notes_mod.check_consistency(notes_mod.read_notes(ws.check_read(memory.NOTES_PATH)),
                                                       store.read().version)
    if trace["notes_check"]:
        raise Stop("error", f"notes and state disagree: {trace['notes_check']}")
    if not trace["summary_check"]["ok"]:
        raise Stop("refused", f"summary contradicts the recount: {trace['summary_check']['mismatches']}")
    if clock() - t0 > budget.max_seconds:
        raise Stop("budget-exhausted", f"run overran {budget.max_seconds} s")


def _history(prev):
    last = prev["status_sources"][-1]
    return {"status": prev["status"], "observed_at": prev["observed_at"], "mode": last["mode"],
            "sha256": last["sha256"]}
