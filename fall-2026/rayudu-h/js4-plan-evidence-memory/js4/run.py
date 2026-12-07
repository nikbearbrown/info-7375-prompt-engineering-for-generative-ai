"""One run of PLAN.md v2: two workers (A: Greenhouse, B: Ashby), steps S0-S10, one trace.

Every remembered fact in the notes carries its source: a snapshot (live or replay), a check (with
its HTTP status), FILTER.md (with its hash), or Claude (with model and time).
"""
from __future__ import annotations

import datetime as dt
import gzip
import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from jsagent import net
from jsagent.policy import Policy
from jsagent.providers import SYSTEMS
from js3 import filterdoc, score

from . import ROOT, checks, claims, plan_sha256
from .memory import Notes

WORKERS = {"A": ["greenhouse:anthropic"], "B": ["ashby:notion", "ashby:perplexity"]}
BUDGET = {"requests_per_worker": 15, "liveness_per_worker": 8, "claude_per_run": 10, "seconds": 300}


class Trace:
    def __init__(self, path: Path):
        self.path, self.events = path, []
        path.parent.mkdir(parents=True, exist_ok=True)

    def log(self, event: str, **d):
        rec = {"t": dt.datetime.now().astimezone().isoformat(timespec="seconds"), "event": event, **d}
        self.events.append(rec)
        with open(self.path, "a") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def _policy() -> Policy:
    p = Policy(ROOT)
    p.write_roots = tuple((ROOT / d).resolve() for d in ("runs-js4", "memory", "memory-seeded"))
    return p


def _raw(mode, system, board, snapshot, policy, trace, worker, budget_left):
    fname = f"{system}-{board}.json.gz"
    if mode == "replay":
        f = ROOT / snapshot / "raw" / fname
        if not f.exists():
            trace.log("S1-board-failed", worker=worker, board=f"{system}:{board}", reason=f"no saved response in {snapshot}")
            return None, 0
        trace.log("S1-read-saved", worker=worker, board=f"{system}:{board}", file=f"{snapshot}/raw/{fname}")
        return gzip.decompress(f.read_bytes()), 0
    url = SYSTEMS[system].url(board)
    for attempt in (1, 2):
        try:
            trace.log("S1-request", worker=worker, board=f"{system}:{board}", attempt=attempt)
            return net.fetch(policy, url, 30.0), attempt
        except net.Transient as e:
            if attempt == 2 or budget_left - attempt <= 0:
                trace.log("S1-board-failed", worker=worker, board=f"{system}:{board}", reason=str(e))
                return None, attempt
        except net.Permanent as e:
            trace.log("S1-board-failed", worker=worker, board=f"{system}:{board}", reason=str(e))
            return None, attempt
    return None, 2


def work(worker, boards, base, mode, snapshot, run_dir, trace, flt, claude_keys_left, caller=None, fetch_job=None):
    policy = _policy()
    requests, lookups = 0, 0
    seen_on = snapshot.split("/")[-1][:10] if mode == "replay" else dt.date.today().isoformat()
    src_snapshot = f"{'REPLAY of saved live response ' + snapshot if mode == 'replay' else 'live run ' + run_dir.name}"
    out = {"worker": worker, "boards": {}, "changes": {}, "claims": []}
    for label in boards:
        system, board = label.split(":", 1)
        raw, used = _raw(mode, system, board, snapshot, policy, trace, worker, BUDGET["requests_per_worker"] - requests)
        requests += used if mode == "live" else 0
        res = {"status": "ok"}
        out["boards"][label] = res
        if raw is None:
            res.update(status="no result")
            continue
        rawpath = run_dir / "raw" / f"{system}-{board}.json.gz"
        rawpath.parent.mkdir(parents=True, exist_ok=True)
        rawpath.write_bytes(gzip.compress(raw, mtime=0))
        res["raw_sha256"] = hashlib.sha256(raw).hexdigest()
        ids = checks.raw_ids(system, raw)                                          # independent reader (S10, R4)
        postings = SYSTEMS[system].parse(board, raw)                              # S2
        keys = [p["key"] for p in postings]
        res.update(parsed=len(postings), raw_count=len(ids), keys_unique=len(keys) == len(set(keys)))
        prev = {k: e for k, e in base["entries"].items() if e["board"] == label}  # R1: this worker's boards only
        prev_listed = [k for k, e in prev.items() if e["status"] == "listed"]
        if prev_listed and len(postings) < 0.5 * len(prev_listed):                # R5 shrink guard
            res.update(status="unverified", reason=f"{len(postings)} postings vs {len(prev_listed)} in the notes")
            trace.log("S1-shrink-guard", worker=worker, board=label, today=len(postings), notes=len(prev_listed))
            continue
        decisions = {p["key"]: score.score(p, flt) for p in postings}               # S3
        today = set(keys)
        new = sorted(today - set(prev))                                            # S4
        gone_q = sorted(set(prev_listed) - today)
        res.update(today=len(today), new=len(new), gone_candidates=len(gone_q),
                   new_kept=sum(1 for k in new if decisions[k]["decision"] == "kept"))
        trace.log("S4-diff", worker=worker, board=label, today=len(today), new=len(new), gone_candidates=len(gone_q))
        by_key = {p["key"]: p for p in postings}
        for k in keys:                                                             # entries for today's postings
            p, d = by_key[k], decisions[k]
            old = prev.get(k)
            out["changes"][k] = {
                "board": label, "title": p["title"], "url": p["url"], "location": p["location"], "status": "listed",
                "status_source": src_snapshot,
                "first_seen": old["first_seen"] if old else {"value": seen_on, "source": src_snapshot},
                "last_seen": {"value": seen_on, "source": src_snapshot},
                "decision": {"value": d["decision"], "rule": d["decided_by"], "score": d["score"],
                             "source": f"FILTER.md v{flt['filter_version']} sha256 {flt['filter_sha256'][:12]}"},
                "untrusted_text": p["text"][:200],
                "claims": (old or {}).get("claims"),
            }
        for k in gone_q:                                                           # S5 liveness
            e = dict(prev[k])
            if mode == "replay":
                e.update(status="listed when last seen", status_source="unchecked: replay makes no requests")
            elif lookups >= BUDGET["liveness_per_worker"] or requests >= BUDGET["requests_per_worker"]:
                e.update(status="listed when last seen", status_source="unchecked: liveness budget used")
            elif system == "greenhouse":
                lookups += 1
                requests += 1
                jid = k.split(":")[-1]
                url = f"https://boards-api.greenhouse.io/v1/boards/{board}/jobs/{jid}"
                try:
                    (fetch_job or net.fetch)(policy, url, 30.0)
                    e.update(status="listed", status_source=f"S5 job endpoint HTTP 200, {run_dir.name}")
                except net.Permanent as err:
                    e.update(status="gone" if "404" in str(err) else "unknown",
                             status_source=f"S5 job endpoint {err}, {run_dir.name}")
                except net.Transient as err:
                    e.update(status="unknown", status_source=f"S5 job endpoint {err}, {run_dir.name}")
            else:
                e.update(status="gone (absent from listing)",
                         status_source=f"S5 absent from the full {label} listing (passed the shrink guard), {run_dir.name}")
            trace.log("S5-liveness", worker=worker, key=k, status=e["status"], source=e["status_source"])
            out["changes"][k] = e
        res.update(gone=sum(1 for k in gone_q if out["changes"][k]["status"].startswith("gone")),
                   liveness_lookups=lookups)
        for k in [k for k in new if decisions[k]["decision"] == "kept"]:          # S6 candidates
            if claude_keys_left:
                out["claims"].append((k, by_key[k]))
                claude_keys_left.pop()
    out["requests"] = requests
    return out


def run_claims(pending, flt, trace, caller=None):
    """S6 + S7 for the claim candidates of both workers (shared budget, key order)."""
    def one(kp):
        k, p = kp
        rec = claims.ask(p, caller=caller)
        c = rec["claims"] or {}
        checked = {
            "location": {**(c.get("location") or {}), **checks.check_location(c.get("location"), p)},
            "sponsorship": {**(c.get("sponsorship") or {}), **checks.check_sponsorship(c.get("sponsorship"), p["text"])},
            "pay": {**(c.get("pay") or {}), **checks.check_pay(c.get("pay"), p["text"])},
            "experience_years": {**(c.get("experience_years") or {}),
                                 **checks.check_experience(c.get("experience_years"), p, flt)},
        }
        for name, v in checked.items():
            v["quote_found"] = checks.check_quote(c.get(name), p)
            if not v["quote_found"] and v["status"] == "verified":
                v["status"] = "unverified"
        return k, {"source": f"Claude {','.join(rec['models_used'])} at {rec['started_at']}", "raw_reply": rec["result"],
                   "prompt_sha256": rec["prompt_sha256"], "checked": checked}
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(one, pending))
    for k, r in results:
        trace.log("S6-S7-claims", key=k, **{n: v["status"] for n, v in r["checked"].items()})
    return dict(results)


def run(mode: str, snapshot: str = None, memory_dir: Path = None, label: str = "", check_version: bool = True,
        claude_budget: int = BUDGET["claude_per_run"], caller=None, fetch_job=None, base_override: dict = None) -> dict:
    run_id = dt.datetime.now().strftime("%Y-%m-%dT%H%M%S") + f"-{mode}" + (f"-{label}" if label else "")
    run_dir = ROOT / "runs-js4" / run_id
    trace = Trace(run_dir / "trace.jsonl")
    flt = filterdoc.load()
    notes = Notes(memory_dir or ROOT / "memory")
    trace.log("run-start", mode=mode, snapshot=snapshot, plan_sha256=plan_sha256(), filter_version=flt["filter_version"],
              filter_sha256=flt["filter_sha256"], budgets=BUDGET, version_check=check_version)
    bases = {w: (base_override or notes.read()) for w in WORKERS}               # S0: both read version V
    (run_dir / "notes-before.json").write_text(json.dumps(bases["A"], ensure_ascii=False) + "\n")
    trace.log("S0-read", version=bases["A"]["version"], entries=len(bases["A"]["entries"]))
    keys_left = list(range(claude_budget))
    results = {w: work(w, b, bases[w], mode, snapshot, run_dir, trace, flt, keys_left, caller, fetch_job)
               for w, b in WORKERS.items()}
    pending = [kp for w in WORKERS for kp in results[w]["claims"]]
    claimed = run_claims(pending, flt, trace, caller) if pending else {}
    for w in WORKERS:
        for k, c in claimed.items():
            if k in results[w]["changes"]:
                results[w]["changes"][k]["claims"] = c
    writes = {}
    for w in WORKERS:                                                             # S8, serialized
        if check_version:
            r = notes.write_with_retry(bases[w], results[w]["changes"], f"worker {w} ({run_id})", trace)
        else:
            r = {"status": "written WITHOUT version check",
                 "notes": notes.write(bases[w], results[w]["changes"], f"worker {w} ({run_id})", check_version=False)}
        writes[w] = {k: v for k, v in r.items() if k != "notes"}
        writes[w]["version_after"] = notes.read()["version"]
        trace.log("S8-write", worker=w, **writes[w])
    report = {"run": run_id, "mode": mode, "snapshot": snapshot, "plan_sha256": plan_sha256(),
              "filter_version": flt["filter_version"],
              "boards": {lb: r for w in WORKERS for lb, r in results[w]["boards"].items()},
              "writes": writes, "claims": claimed, "requests": {w: results[w]["requests"] for w in WORKERS},
              "notes_version_before": bases["A"]["version"], "notes_version_after": notes.read()["version"]}
    (run_dir / "report.json").write_text(json.dumps(report, indent=1, ensure_ascii=False) + "\n")
    from .reconcile import reconcile                                              # S10
    rec = reconcile(run_dir)
    (run_dir / "reconcile.json").write_text(json.dumps(rec, indent=1) + "\n")
    trace.log("S10-reconcile", ok=rec["ok"], mismatches=len(rec["mismatches"]))
    trace.log("exit", status="published" if rec["ok"] else "REFUSED: report does not reconcile")
    return {"run_dir": run_dir, "report": report, "reconcile": rec}
