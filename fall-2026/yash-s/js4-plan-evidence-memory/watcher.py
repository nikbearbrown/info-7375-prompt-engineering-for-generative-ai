#!/usr/bin/env python3
"""One worker's run, S1-S11 of PLAN.md v1.1 (section 2), for one board.

usage (from this folder):
  python3 watcher.py --worker anthropic --run-id <id> --mode live
  python3 watcher.py --worker openai --run-id <id> --mode seeded --replay <folder> \\
      --runs-dir demo/<name>/runs --memory-dir demo/<name>/memory

Live runs write only to runs/ and memory/. Seeded runs read saved responses, make no
request, and are refused in runs/ and memory/. Usually run_day.py starts both workers.
Standard library only. No step calls a language model.
"""
import argparse
import datetime
import hashlib
import json
import random
import re
import socket
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import claims as C
import pins
import shared_memory as SM

HERE = Path(__file__).resolve().parent
# PLAN.md v1.1 section 6. Only a dated entry there may change these (tests/test_plan_constants.py).
# PLAN.md section 10, entry A (2026-12-05): export_control is its own claim type.
FIELD_CLAIM_TYPES = ("location", "remote", "pay", "sponsorship", "export_control")
BUDGETS = {"listing_requests_per_worker": 2, "lookups_per_run": 10, "requests_per_run": 14, "seconds_per_worker": 180,
           "request_timeout": 30, "retry_wait": 5, "reserve": 20, "lookup_start_limit": 130, "rereads_after_stale": 1}
MAX_NOT_LISTED_LOOKUPS, MIN_CONTROLS = 8, 2
CONFIG_KEYS, WORKER_KEYS = {"_comment", "workers"}, {"name", "board", "ats", "slug"}
USER_AGENT = "js4-plan-evidence-memory (INFO 7375 coursework)"
BOARD_NAME = {"anthropic": "Anthropic", "openai": "OpenAI"}


class Stop(Exception):
    def __init__(self, status, reason):
        super().__init__(reason)
        self.status, self.reason = status, reason


def utc():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha(b):
    return hashlib.sha256(b).hexdigest()


class Run:
    """Holds one worker's run folder, trace, clock and budgets."""

    def __init__(self, run_dir, clock=time.monotonic, sleep=time.sleep):
        self.dir = Path(run_dir)
        self.dir.mkdir(parents=True, exist_ok=False)            # a run folder is never reused
        self.clock, self.sleep, self.started = clock, sleep, clock()
        self.trace, self.requests, self.steps_done = [], 0, []

    def elapsed(self):
        return round(self.clock() - self.started, 3)

    def log(self, step, event, **fields):
        self.trace.append({"t": self.elapsed(), "step": step, "event": event, **fields})

    def save(self, name, data):
        """Create-only evidence (PLAN §2): never overwrites."""
        if isinstance(data, str):
            data = data.encode("utf-8")                       # text (trace.jsonl, report.md) is written as text
        elif not isinstance(data, bytes):
            data = (json.dumps(data, indent=1, ensure_ascii=False) + "\n").encode("utf-8")
        with open(self.dir / name, "xb") as f:
            f.write(data)
        return name


def live_get(policy):
    """The network tool: path allow-list, then JS2's policy (GET, host, no redirects)."""
    def get(url, timeout):
        pins.check_url(url)
        policy.check_request("GET", url)
        opener = urllib.request.build_opener(policy.RefuseRedirects)
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        try:
            with opener.open(req, timeout=timeout) as r:
                return {"status": r.status, "body": r.read()}
        except policy.PolicyViolation as e:
            if "redirect" in str(e):
                return {"status": "redirect", "error": str(e)}
            raise
        except urllib.error.HTTPError as e:
            try:
                body = e.read()
            except Exception:
                body = b""
            return {"status": e.code, "body": body}
        except (socket.timeout, TimeoutError) as e:
            return {"status": None, "error": f"timeout: {e}"}
        except urllib.error.URLError as e:
            return {"status": None, "error": f"network error: {e.reason}"}
    return get


def replay_get(folder):
    """SEEDED: the listing comes from <folder>/<ats>-<slug>.json. No lookup is answered."""
    def get(url, timeout):
        pins.check_url(url)
        for board, u in pins.LISTING_URLS.items():
            if u == url:
                ats = "greenhouse" if board == "anthropic" else "ashby"
                p = Path(folder) / f"{ats}-{board}.json"
                return {"status": 200, "body": p.read_bytes()} if p.is_file() else {"status": 404, "body": b""}
        return {"status": None, "error": "seeded run: no lookups are made"}
    return get


# ------------------------------------------------------------------ S1
def s1_load(run, worker, config_path, memory_dir, mode):
    problems = pins.verify()
    if problems:
        raise Stop("error", "pinned files differ: " + "; ".join(problems))
    try:
        cfg = json.loads(Path(config_path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise Stop("error", f"config cannot be read: {e}")
    if not isinstance(cfg, dict) or set(cfg) - CONFIG_KEYS:
        raise Stop("error", f"config has keys outside {sorted(CONFIG_KEYS)}")
    w = next((x for x in cfg.get("workers", []) if x.get("board") == worker), None)
    if not w or set(w) - WORKER_KEYS or pins.LISTING_URLS.get(w["board"]) is None:
        raise Stop("error", f"worker {worker!r} is not configured correctly")
    persona = json.loads((pins.JS2 / "persona" / "priya-nair.resume.example.json").read_text(encoding="utf-8"))
    p = persona.get("personal", {}) if isinstance(persona, dict) else {}
    if not str(p.get("email", "")).lower().endswith("@example.com") or not re.search(r"55501\d\d$", re.sub(r"\D", "", str(p.get("phone", "")))):
        raise Stop("error", "the persona is not the fictional one (JS2 rule: @example.com and a 555-01xx phone)")
    postings_store, notes_store = SM.stores(memory_dir)
    try:
        pdoc, psha = postings_store.check()
        ndoc, nsha = notes_store.check()
    except SM.MemoryError_ as e:
        raise Stop("error", f"memory cannot be trusted: {e}")
    v, n = pdoc["version"], ndoc["version"]
    log = SM.read_log(memory_dir)
    passed = {ver for r in log if r.get("event") == "verification" and r.get("result") == "passed"
              for ver in r.get("postings_versions_checked", [])}
    baseline = "S0 cross-checked" if v == 1 else ("verified by S12" if v in passed else "unverified baseline")
    load = {"worker": worker, "board": w["board"], "ats": w["ats"], "slug": w["slug"], "mode": mode,
            "listing_url": pins.LISTING_URLS[w["board"]], "postings_version": v, "postings_sha256": psha,
            "notes_version": n, "notes_sha256": nsha, "baseline": baseline, "persona": "fictional check passed",
            "pins": "all match", "budgets": BUDGETS}
    run.save("load.json", load)
    run.log("S1", "loaded", postings_version=v, notes_version=n, baseline=baseline)
    return load, persona


# ------------------------------------------------------------------ S2
def s2_fetch(run, load, get):
    url, ats, slug = load["listing_url"], load["ats"], load["slug"]
    for attempt in (1, 2):
        if run.requests >= BUDGETS["listing_requests_per_worker"]:
            raise Stop("budget", "listing request budget used")
        timeout = min(BUDGETS["request_timeout"], BUDGETS["seconds_per_worker"] - run.elapsed())
        if timeout <= 0:
            raise Stop("budget", "time budget used before the listing")
        run.requests += 1
        run.log("S2", "request", url=url, attempt=attempt, requests_used=run.requests)
        r = get(url, timeout)
        if r["status"] == "redirect":
            raise Stop("error", f"the listing answered with a redirect, which is not followed: {r['error']}")
        if r["status"] is None:
            run.log("S2", "observation", attempt=attempt, outcome="temporary failure", detail=r["error"])
            retry = True
        else:
            name = run.save(f"raw-{ats}-{slug}-attempt{attempt}-http{r['status']}.json", r["body"])
            run.log("S2", "observation", attempt=attempt, http_status=r["status"], bytes=len(r["body"]),
                    sha256=sha(r["body"]), raw_file=name)
            if r["status"] == 200:
                return name, r["body"]
            if r["status"] == 429:
                raise Stop("unavailable", "HTTP 429: not retried")
            retry = 500 <= r["status"] < 600
            if not retry:
                raise Stop("failed", f"HTTP {r['status']}")
        if attempt == 1 and retry:
            run.log("S2", "retry", wait_s=BUDGETS["retry_wait"])
            run.sleep(BUDGETS["retry_wait"])
    raise Stop("unavailable", "the listing failed twice")


# ------------------------------------------------------------------ S3, S4
def s3_parse(run, load, providers, raw_name, body):
    try:
        postings = providers.parse(load["ats"], body)
    except providers.ResponseError as e:
        raise Stop("failed", f"unexpected response: {e}")
    board = load["board"]
    entries = []
    for i, p in enumerate(postings):
        field = "content" if load["ats"] == "greenhouse" else ("descriptionHtml" if p["original"].get("descriptionHtml") else "descriptionPlain")
        entries.append({"key": f"{board}:{p['id']}", "id": str(p["id"]), "id_type": type(p["id"]).__name__,
                        "json_path": f"jobs[{i}]", "content_field": field, "title": p["title"], "location": p["location"], "url": p["url"]})
    keys = [e["key"] for e in entries]
    if len(keys) != len(set(keys)):
        raise Stop("error", "duplicate posting ids in the listing")
    run.save("parsed.json", {"raw_file": raw_name, "raw_sha256": sha(body), "count": len(entries), "postings": entries})
    run.log("S3", "parsed", count=len(entries))
    return entries


def s4_recount(run, raw_name, body):
    n = len(json.loads(body)["jobs"])            # counted without the S3 parser
    run.save("recount.json", {"raw_file": raw_name, "raw_sha256": sha(body), "count": n})
    run.log("S4", "recounted", count=n)
    return n


# ------------------------------------------------------------------ S5
def listing_status(facts):
    """The latest listing fact decides: 'listed' or 'not_listed' (lookup facts do not change it)."""
    for f in reversed(facts):
        if f["type"] in ("listed", "not_listed"):
            return f["type"]
    return None


def s5_diff(run, load, entries, recount, memory_dir):
    if recount != len(entries):
        raise Stop("error", f"parse mismatch: parsed {len(entries)}, recount {recount}")
    board, v = load["board"], load["postings_version"]
    snap = Path(memory_dir) / f"postings.v{v}.json"
    mem = json.loads(snap.read_bytes())
    known = {k: p for k, p in mem["postings"].items() if p.get("board") == board}
    listed_v = {k for k, p in known.items() if listing_status(p["facts"]) == "listed"}
    today = {e["key"] for e in entries}
    diff = {"snapshot": snap.name, "snapshot_sha256": sha(snap.read_bytes()),
            "new": sorted(today - set(known)), "reappeared": sorted(today & (set(known) - listed_v)),
            "still_listed": sorted(today & listed_v), "not_listed": sorted(listed_v - today)}
    diff["suspicious"] = bool(listed_v) and (len(diff["not_listed"]) > 0.5 * len(listed_v) or not today)
    diff["counts"] = {k: len(diff[k]) for k in ("new", "reappeared", "still_listed", "not_listed")}
    diff["counts"]["listed_in_memory"] = len(listed_v)
    run.save("diff.json", diff)
    run.log("S5", "diffed", **diff["counts"], suspicious=diff["suspicious"])
    return diff


# ------------------------------------------------------------------ S6
def s6_lookups(run, load, diff, get, seed):
    if load["board"] != "anthropic" or load["mode"] not in ("live", "test"):   # "test": temporary folders only
        why = ("not applicable: no single-posting endpoint is on the allow-list for Ashby (PLAN §9, C8)"
               if load["board"] != "anthropic" else "seeded run: no lookups are made")
        out = {"applicable": False, "reason": why, "lookups": []}
        run.save("lookups.json", out)
        run.log("S6", "skipped", reason=why)
        return out
    rng = random.Random(seed)
    not_listed, still = sorted(diff["not_listed"]), sorted(diff["still_listed"])
    pick_nl = rng.sample(not_listed, min(MAX_NOT_LISTED_LOOKUPS, len(not_listed)))
    pick_c = rng.sample(still, min(MIN_CONTROLS, len(still)))
    planned = [(k, "not_listed") for k in pick_nl] + [(k, "control") for k in pick_c]
    out = {"applicable": True, "seed": seed, "draw": "random.Random(seed).sample over sorted keys: not_listed first, then controls",
           "controls_short_by": MIN_CONTROLS - len(pick_c), "lookups": []}
    made = 0
    for key, role in planned:
        pid = key.split(":", 1)[1]
        url = f"https://boards-api.greenhouse.io/v1/boards/anthropic/jobs/{pid}"
        rec = {"key": key, "role": role, "url": url}
        if run.elapsed() > BUDGETS["lookup_start_limit"] or made >= BUDGETS["lookups_per_run"]:
            rec["outcome"] = "not looked up"
            rec["why"] = "time rule" if run.elapsed() > BUDGETS["lookup_start_limit"] else "lookup budget"
        else:
            made += 1
            run.requests += 1
            run.log("S6", "request", url=url, requests_used=run.requests)
            r = get(url, BUDGETS["request_timeout"])
            if r.get("status") in (None, "redirect"):
                rec.update(outcome="unknown", detail=r.get("error"))
            else:
                name = run.save(f"lookup-{pid}-http{r['status']}.json", r["body"])
                rec.update(status=r["status"], raw_file=name, raw_sha256=sha(r["body"]),
                           outcome={200: "listed (lookup)", 404: "gone (lookup)"}.get(r["status"], "unknown"))
            run.log("S6", "observation", key=key, outcome=rec["outcome"])
        rec["conflict"] = (role == "control" and rec["outcome"] == "gone (lookup)") or \
                          (role == "not_listed" and rec["outcome"] == "listed (lookup)")
        out["lookups"].append(rec)
    run.save("lookups.json", out)
    return out


# ------------------------------------------------------------------ S7
def s7_claims(run, load, raw_name, body, entries, diff, lookups):
    doc, raw_sha = json.loads(body), sha(body)
    index = {e["key"]: int(e["json_path"][5:-1]) for e in entries}
    board, ats = load["board"], load["ats"]
    kept, dropped = [], []
    for key in diff["new"] + diff["reappeared"]:
        i = index[key]
        base = {"posting_key": key, "posting_id": key.split(":", 1)[1], "board": board}
        listed_ev = {"raw_file": raw_name, "raw_sha256": raw_sha, "items": [C.item(doc, f"jobs[{i}].id")]}
        cands = [dict(base, type="listed", value=f"listed in run {run.dir.parent.name} at {utc()}", status="stated", evidence=listed_ev),
                 dict(base, type="new" if key in diff["new"] else "reappeared",
                      value=f"not in memory snapshot {diff['snapshot']}" if key in diff["new"] else f"not listed in {diff['snapshot']}",
                      status="stated", evidence=listed_ev, memory_snapshot=diff["snapshot"], memory_sha256=diff["snapshot_sha256"])]
        cands += C.field_claims(board, ats, doc, i, raw_name, raw_sha)
        for c in cands:
            why = C.check(doc, raw_sha, c)
            (dropped if why else kept).append(dict(c, dropped_because=why) if why else c)
    for key in diff["not_listed"]:
        kept.append({"posting_key": key, "posting_id": key.split(":", 1)[1], "board": board, "type": "not_listed",
                     "value": "unconfirmed: suspicious drop" if diff["suspicious"] else "missing from today's listing",
                     "status": "listing only", "evidence": {"raw_file": raw_name, "raw_sha256": raw_sha, "absent_from": "jobs[*].id",
                                                            "memory_snapshot": diff["snapshot"], "memory_sha256": diff["snapshot_sha256"]}})
    for lk in lookups.get("lookups", []):
        kept.append({"posting_key": lk["key"], "posting_id": lk["key"].split(":", 1)[1], "board": board, "type": "lookup",
                     "value": lk["outcome"], "status": "conflict" if lk.get("conflict") else lk["outcome"],
                     "evidence": {k: lk.get(k) for k in ("url", "status", "raw_file", "raw_sha256")}})
    company = None
    if ats == "greenhouse":
        company = {"sentence": C.COMPANY_SENTENCE, "postings_containing": sum(C.COMPANY_SENTENCE in (j.get("content") or "") for j in doc["jobs"]),
                   "postings": len(doc["jobs"])}
    out = {"raw_file": raw_name, "raw_sha256": raw_sha, "company_sponsorship_sentence": company, "claims": kept, "dropped": dropped}
    run.save("claims.json", out)
    run.log("S7", "claims", kept=len(kept), dropped=len(dropped))
    return out


# ------------------------------------------------------------------ S8
def s8_score(run, load, job_filter, js3_postings, persona, raw_name, body, diff, entries):
    rules = job_filter.load_rules(rules_dir=pins.JS3 / "rules", persona=persona)
    doc = json.loads(body)
    index = {e["key"]: int(e["json_path"][5:-1]) for e in entries}
    scores = []
    for key in diff["new"] + diff["reappeared"]:
        job = doc["jobs"][index[key]]
        p = js3_postings.to_posting(BOARD_NAME[load["board"]], load["ats"], job, run.dir.parent.name, raw_name)
        r = job_filter.evaluate(p, rules)
        scores.append({"posting_key": key, "decision": r["decision"], "score": r["score"], "points": r["points"],
                       "reasons": r["hard_exclusions"] or r["review_reasons"]})
    out = {"filter_version": rules["filter"]["version"], "pinned": "checked in S1", "scores": scores}
    run.save("scores.json", out)
    run.log("S8", "scored", count=len(scores), filter_version=out["filter_version"])
    return out


# ------------------------------------------------------------------ S9, S10
def label(load, run, raw_file, raw_sha, json_path=None):
    return {"kind": load["mode"], "run": run.dir.parent.name, "raw_file": raw_file, "raw_sha256": raw_sha,
            "json_path": json_path, "observed_at": utc(), "verified": "pending"}


def s9_memory(run, load, memory_dir, entries, raw_name, body, diff, lookups, claims_out):
    board, raw_sha = load["board"], sha(body)
    by_key = {e["key"]: e for e in entries}

    def build(doc):
        P = doc["postings"]
        for key in diff["new"] + diff["reappeared"] + diff["still_listed"]:
            e = by_key[key]
            P.setdefault(key, {"board": board, "id": e["id"], "quoted_untrusted": {"title": e["title"], "location": e["location"]},
                               "facts": []})["facts"].append({"type": "listed", "label": label(load, run, raw_name, raw_sha, e["json_path"])})
        for key in diff["not_listed"]:
            P[key]["facts"].append({"type": "not_listed", "label": label(load, run, raw_name, raw_sha),
                                    "flag": "unconfirmed: suspicious drop" if diff["suspicious"] else None})
        for lk in lookups.get("lookups", []):
            t = {"listed (lookup)": "lookup_200", "gone (lookup)": "lookup_404", "not looked up": "not_looked_up"}.get(lk["outcome"], "lookup_unknown")
            P[lk["key"]]["facts"].append({"type": t, "label": label(load, run, lk.get("raw_file"), lk.get("raw_sha256"))})
            if lk.get("conflict"):
                P[lk["key"]]["facts"].append({"type": "conflict", "detail": f"{lk['role']} answered {lk['outcome']}",
                                              "label": label(load, run, lk.get("raw_file"), lk.get("raw_sha256"))})
        for c in claims_out["claims"]:
            if c["type"] in FIELD_CLAIM_TYPES:
                P[c["posting_key"]]["facts"].append({"type": "claim", "claim": c["type"], "status": c["status"],
                                                     "quoted_untrusted": {"value": c["value"]}, "evidence": c["evidence"],
                                                     "label": label(load, run, raw_name, raw_sha)})
        doc.setdefault("boards", {})[board] = {"last_run": run.dir.parent.name, "last_listing_sha256": raw_sha,
                                               "suspicious": diff["suspicious"]}
        return doc

    store = SM.Store(memory_dir, "postings", "postings")
    final, attempts = store.write_with_one_rebuild(load["postings_version"], build, who=f"{board} {run.dir.parent.name}")
    run.save("memory-write.json", {"final": final, "attempts": attempts})
    run.log("S9", "memory write", attempts=[(a["accepted"], a["expected"], a["found"]) for a in attempts])
    if not final["accepted"]:
        raise Stop("contention", f"memory write rejected twice: {attempts}")
    return final


def s10_notes(run, load, memory_dir, claims_out, scores, mem_final, body):
    board = load["board"]
    doc = json.loads(body)
    texts = {}
    for i, j in enumerate(doc["jobs"]):
        texts[f"{board}:{j['id']}"] = (j.get("content") or j.get("descriptionHtml") or j.get("descriptionPlain") or "")
    score_by = {s["posting_key"]: s for s in scores["scores"]}
    notes = []
    for c in claims_out["claims"]:
        if c["type"] in ("new", "reappeared"):
            s = score_by.get(c["posting_key"], {})
            flagged = C.instruction_like(texts.get(c["posting_key"], ""))
            notes.append({"worker": board, "run": run.dir.parent.name, "posting_key": c["posting_key"], "kind": c["type"],
                          "decision": s.get("decision"), "score": s.get("score"), "memory_version": mem_final.get("new_version"),
                          "quoted_untrusted": {"claims": [{"type": x["type"], "value": x["value"]} for x in claims_out["claims"]
                                                          if x["posting_key"] == c["posting_key"] and x["type"] in FIELD_CLAIM_TYPES],
                                               "flagged_text": flagged},
                          "flags": ["instruction-like text in the posting (stored as data under quoted_untrusted.flagged_text)"] if flagged else []})
        elif c["type"] == "lookup" and c["status"] == "conflict":
            notes.append({"worker": board, "run": run.dir.parent.name, "posting_key": c["posting_key"], "kind": "conflict",
                          "memory_version": mem_final.get("new_version"), "quoted_untrusted": {}, "flags": []})

    def build(nd):
        nd["notes"].extend(notes)
        return nd

    store = SM.Store(memory_dir, "notes", "notes")
    final, attempts = store.write_with_one_rebuild(load["notes_version"], build, who=f"{board} {run.dir.parent.name}")
    run.save("notes-write.json", {"final": final, "attempts": attempts, "notes_added": len(notes)})
    run.log("S10", "notes write", attempts=[(a["accepted"], a["expected"], a["found"]) for a in attempts], notes=len(notes))
    if not final["accepted"]:
        raise Stop("contention", f"notes write rejected twice: {attempts}")
    return final, notes


# ------------------------------------------------------------------ S11
def s11_summary(run, status, reason, ctx):
    counts = dict((ctx.get("diff") or {}).get("counts", {}))
    if "entries" in ctx:
        counts["postings"] = len(ctx["entries"])
    lk = (ctx.get("lookups") or {}).get("lookups", [])
    summary = {
        "run": run.dir.parent.name, "worker": ctx.get("worker"), "mode": (ctx.get("load") or {}).get("mode"),
        "status": status, "reason": reason, "steps_done": run.steps_done, "elapsed_s": run.elapsed(),
        "requests_used": run.requests, "budgets": BUDGETS,
        "counts": counts, "counts_from": {"postings": "parsed.json", "new/reappeared/still_listed/not_listed": "diff.json"},
        "suspicious_drop": (ctx.get("diff") or {}).get("suspicious"),
        "lookups": {o: sum(1 for x in lk if x["outcome"] == o) for o in ("listed (lookup)", "gone (lookup)", "unknown", "not looked up")},
        "conflicts": sum(1 for x in lk if x.get("conflict")),
        "claims_kept": len((ctx.get("claims") or {}).get("claims", [])), "claims_dropped": len((ctx.get("claims") or {}).get("dropped", [])),
        "memory_write": ctx.get("mem_final"), "notes_write": ctx.get("notes_final"),
        "verified": "not by this worker: see S12's checks.json",
    }
    run.save("trace.jsonl", "".join(json.dumps(e, ensure_ascii=False) + "\n" for e in run.trace))
    run.save("summary.json", summary)
    lines = [f"# {summary['run']} / {summary['worker']}: {status.upper()}", "", f"- Mode: {summary['mode']}", f"- Reason: {reason or '-'}",
             f"- Steps done: {', '.join(run.steps_done)}", f"- Requests: {run.requests}; elapsed {summary['elapsed_s']} s",
             f"- Counts: {counts}", f"- Suspicious drop: {summary['suspicious_drop']}", f"- Lookups: {summary['lookups']}; conflicts {summary['conflicts']}",
             f"- Claims kept {summary['claims_kept']}, dropped {summary['claims_dropped']}",
             f"- Memory write: {summary['memory_write']}", f"- Notes write: {summary['notes_write']}",
             "", "Nothing here is verified until S12 (`s12_checks.py`) passes."]
    run.save("report.md", "\n".join(lines) + "\n")
    return summary


# ------------------------------------------------------------------ the run
def run_worker(worker, run_id, runs_dir, memory_dir, config_path, mode, make_get, seed, clock=time.monotonic, sleep=time.sleep):
    """make_get(policy) returns the network function: live_get, a replay, or a test fake."""
    run = Run(Path(runs_dir) / run_id / worker, clock=clock, sleep=sleep)
    ctx, status, reason = {"worker": worker}, "finished", None
    try:
        policy, providers, job_filter, js3_postings = pins.import_reused()
        ctx["load"], persona = s1_load(run, worker, config_path, memory_dir, mode); run.steps_done.append("S1")
        get = make_get(policy)
        raw_name, body = s2_fetch(run, ctx["load"], get); run.steps_done.append("S2")
        ctx["entries"] = s3_parse(run, ctx["load"], providers, raw_name, body); run.steps_done.append("S3")
        recount = s4_recount(run, raw_name, body); run.steps_done.append("S4")
        ctx["diff"] = s5_diff(run, ctx["load"], ctx["entries"], recount, memory_dir); run.steps_done.append("S5")
        ctx["lookups"] = s6_lookups(run, ctx["load"], ctx["diff"], get, seed); run.steps_done.append("S6")
        ctx["claims"] = s7_claims(run, ctx["load"], raw_name, body, ctx["entries"], ctx["diff"], ctx["lookups"]); run.steps_done.append("S7")
        ctx["scores"] = s8_score(run, ctx["load"], job_filter, js3_postings, persona, raw_name, body, ctx["diff"], ctx["entries"]); run.steps_done.append("S8")
        ctx["mem_final"] = s9_memory(run, ctx["load"], memory_dir, ctx["entries"], raw_name, body, ctx["diff"], ctx["lookups"], ctx["claims"]); run.steps_done.append("S9")
        ctx["notes_final"], _ = s10_notes(run, ctx["load"], memory_dir, ctx["claims"], ctx["scores"], ctx["mem_final"], body); run.steps_done.append("S10")
    except Stop as e:
        status, reason = e.status, e.reason
        run.log("stop", status, reason=reason)
    except pins.PathNotAllowed as e:
        status, reason = "error", str(e)
        run.log("stop", "error", reason=reason)
    finally:
        summary = s11_summary(run, status, reason, ctx)
    return summary, run.dir


def main(argv=None):
    ap = argparse.ArgumentParser(description="One worker's run (S1-S11).")
    ap.add_argument("--worker", required=True, choices=["anthropic", "openai"])
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--mode", required=True, choices=["live", "seeded"])
    ap.add_argument("--replay", help="SEEDED: folder with <ats>-<slug>.json")
    ap.add_argument("--runs-dir", default=str(HERE / "runs"))
    ap.add_argument("--memory-dir", default=str(HERE / "memory"))
    ap.add_argument("--config", default=str(HERE / "config" / "watch.json"))
    ap.add_argument("--seed", type=int, help="default: the UTC date as YYYYMMDD")
    a = ap.parse_args(argv)
    real_runs, real_mem = (HERE / "runs").resolve(), (HERE / "memory").resolve()
    runs_dir, mem_dir = Path(a.runs_dir).resolve(), Path(a.memory_dir).resolve()
    if a.mode == "live":
        if runs_dir != real_runs or mem_dir != real_mem:
            print("REFUSED: a live run writes only to runs/ and memory/", file=sys.stderr)
            return 2
        make_get = live_get
    else:
        if not a.replay or runs_dir == real_runs or mem_dir == real_mem:
            print("REFUSED: a seeded run needs --replay and may not use runs/ or memory/", file=sys.stderr)
            return 2
        make_get = lambda policy: replay_get(a.replay)
    seed = a.seed or int(datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%d"))
    summary, run_dir = run_worker(a.worker, a.run_id, runs_dir, mem_dir, a.config, a.mode, make_get, seed)
    print(f"{summary['status'].upper()}  {a.worker}  {run_dir}  requests={summary['requests_used']}  counts={summary['counts']}")
    return 0 if summary["status"] == "finished" else 1


if __name__ == "__main__":
    sys.exit(main())
