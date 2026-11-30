"""One JS4 run, PLAN.md S1-S9.

    python -m agent.run_js4 --config config/boards.json
    python -m agent.run_js4 --config config/boards.json --replay-run out/runs/<run>   # SEEDED, no network

Outputs (all under out/, all writes through agent/policy.py):
    out/memory/<system>_<board>.json         versioned memory (S7)
    out/notes.md                             shared watcher notes (S4)
    out/js4/<run>/trace.jsonl                this run's step trace (S1 version + sha256 first)
    out/js4/<run>/memory_before/*.json       S1 snapshot the diff was computed against
    out/js4/<run>/diff.json                  S3
    out/js4/<run>/watchers/W1.json, W2.json  S4
    out/js4/<run>/decisions.jsonl            S5
    out/js4/<run>/checks.json                S6 (+ liveness/ raw responses)
    out/js4/<run>/report.json, report.md     S8
    out/js4/<run>/report_check.json          S9

Live mode also runs the JS2/JS3 loop unchanged (agent/loop.py), which writes its own
out/runs/<stamp>/ and its JS3 out/state/ seen_ids files as before. JS4 memory is separate.
"""

import argparse
import hashlib
import json
import multiprocessing
import os
import sys
import time
import traceback
from collections import Counter
from datetime import datetime
from pathlib import Path

import httpx

from agent import adapters, loop
from agent.checks import check_report, liveness_plan, location_verbatim, recompute_diff
from agent.filter import score_posting
from agent.memory import (MIGRATION_LABEL, StaleWrite, SuspiciousBoard, live_ids, migrate,
                          observe, read_state, write_state)
from agent.notes import read_notes
from agent.policy import (PolicyError, append_line, check_read, make_client, make_dir,
                          safe_key, write_atomic)
from agent.run_filter import DECISIONS, load_filter_config, score_run

PROJECT_ROOT = Path(__file__).resolve().parent.parent
FILTER_CONFIG = "config/filter_v1_1.json"
FILTER_LABEL = "FILTER v1.1 (FILTER.md v1.0 code + config/filter_v1_1.json overrides)"
JS3_STATE_DIR = "data/js3_state_nov25"
NOTES = "out/notes.md"
MAX_REQUESTS = loop.DEFAULT_BUDGETS["max_requests"]   # 10, PLAN.md section 5
MAX_SECONDS = loop.DEFAULT_BUDGETS["max_seconds"]     # 60
REQUEST_TIMEOUT = loop.DEFAULT_BUDGETS["request_timeout"]
LIVENESS_URLS = {
    "greenhouse:gleanwork": "https://boards-api.greenhouse.io/v1/boards/gleanwork/jobs/{id}",
    "lever:palantir": "https://api.lever.co/v0/postings/palantir/{id}",
}
VALIDATION_FILES = {
    "greenhouse:gleanwork": "evidence/js4/liveness_endpoint_validation_gleanwork.json",
    "lever:palantir": "evidence/js4/liveness_endpoint_validation_palantir.json",
}
EXIT_PRIORITY = (3, 2, 4, 1, 0)


def sha256_file(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def id_key(pid):
    """Lowest id first: numeric ids by value, then string ids (UUIDs) alphabetically."""
    return (0, int(pid), "") if pid.isdigit() else (1, 0, pid)


def memory_path(board, root):
    return Path(root) / "out" / "memory" / f"{safe_key(board)}.json"


def board_today_ids(system, raw_abs):
    postings = adapters.parse(system, json.loads(Path(raw_abs).read_text(encoding="utf-8")))
    ids = []
    for p in postings:
        if adapters._usable_posting_id(p.get("id")):
            ids.append(str(p["id"]))
    return postings, ids


def trace_requests(trace_path):
    """Requests in a loop trace: one per 'request' event plus each followed redirect."""
    n = 0
    for line in Path(trace_path).read_text(encoding="utf-8").splitlines():
        ev = json.loads(line)
        if ev.get("event") == "request":
            n += 1
        elif ev.get("event") == "response":
            n += ev.get("redirects", 0) or 0
    return n


def trace_ok_raw_files(trace_path):
    """raw_file -> HTTP status recorded in the loop trace (S2 -> S3 evidence)."""
    out = {}
    for line in Path(trace_path).read_text(encoding="utf-8").splitlines():
        ev = json.loads(line)
        if ev.get("event") == "response" and ev.get("raw_file"):
            out[ev["raw_file"]] = ev.get("status")
    return out


class Js4Run:
    def __init__(self, root, config_path, replay_run=None, client=None):
        self.root = Path(root)
        self.config_path = config_path
        self.replay_run = replay_run
        self.seeded = replay_run is not None
        self.client = client
        self.t0 = time.monotonic()
        stamp = datetime.now().strftime("%Y-%m-%dT%H%M%S")
        self.run_id = stamp + ("-SEEDED" if self.seeded else "")
        self.label = (f"SEEDED: replay of saved responses in {replay_run}; no network"
                      if self.seeded else "live run")
        self.dir = None
        self.exit_reasons = []      # (code, reason)
        self.boards = {}            # per-board record for the report
        self.mem = {}               # board -> {"state", "expected", "path", ...}
        self.diff = {}
        self.proposed = {}
        self.requests_s2 = 0
        self.requests_liveness = 0
        self.checks = {}
        self.loop_run_dir = None
        self.loop_status = None

    # ---------- utilities ----------

    def elapsed(self):
        return time.monotonic() - self.t0

    def rel(self, p):
        return str(Path(p).resolve().relative_to(self.root.resolve()))

    def trace(self, step, event, **fields):
        line = {"t": round(self.elapsed(), 3), "step": step, "event": event,
                "run": self.run_id, "seeded": self.seeded, **fields}
        append_line(self.dir / "trace.jsonl", json.dumps(line, ensure_ascii=False), self.root)

    def save_json(self, rel_name, obj):
        path = self.dir / rel_name
        make_dir(path.parent, self.root)
        write_atomic(path, json.dumps(obj, indent=2, ensure_ascii=False, default=sorted) + "\n", self.root)
        return path

    def flag(self, code, reason):
        self.exit_reasons.append((code, reason))

    def make_run_dir(self):
        base = make_dir(self.root / "out" / "js4", self.root)
        n = 0
        while True:
            name = self.run_id if n == 0 else f"{self.run_id}-{n}"
            try:
                os.mkdir(base / name)
                break
            except FileExistsError:
                n += 1
        self.run_id = name
        self.dir = base / name

    # ---------- S1 ----------

    def s1_load(self):
        cfg = json.loads(check_read(Path(self.config_path).absolute(), self.root).read_text(encoding="utf-8"))
        self.config_boards = cfg["boards"] if isinstance(cfg, dict) else cfg
        self.filter_stem, self.filter_overrides = load_filter_config(FILTER_CONFIG, self.root)
        self.trace("S1", "config", config=self.config_path, config_sha256=sha256_file(self.config_path),
                   filter=FILTER_LABEL, filter_overrides=self.filter_overrides)
        for b in self.config_boards:
            key = b["key"]
            path = memory_path(key, self.root)
            js3 = self.root / JS3_STATE_DIR / f"{safe_key(key)}.json"
            if path.exists():
                state = read_state(check_read(path, self.root))
                rec = {"origin": self.rel(path), "sha256": sha256_file(path),
                       "expected": state["version"]}
            elif js3.exists():
                old = json.loads(check_read(js3, self.root).read_text(encoding="utf-8"))
                state = migrate(old, key, MIGRATION_LABEL)
                rec = {"origin": f"{self.rel(js3)} ({MIGRATION_LABEL})", "sha256": sha256_file(js3),
                       "expected": 0}  # nothing on disk under out/memory yet
            else:
                state = {"version": 0, "board": key, "postings": {}}
                rec = {"origin": "none (no JS4 memory, no JS3 state): baseline", "sha256": None,
                       "expected": 0}
            rec.update(state=state, path=path, live=len(live_ids(state)), state_version=state["version"])
            self.mem[key] = rec
            self.save_json(f"memory_before/{safe_key(key)}.json", state)
            self.trace("S1", "memory_loaded", board=key, origin=rec["origin"], sha256=rec["sha256"],
                       state_version=state["version"], expected_disk_version=rec["expected"],
                       live=rec["live"], postings=len(state["postings"]))

    # ---------- S2 ----------

    def s2_fetch(self):
        if self.seeded:
            src = check_read(self.root / self.replay_run, self.root)
            if not src.is_relative_to((self.root / "out" / "runs").resolve()):
                raise PolicyError(f"--replay-run must be under out/runs/: {self.replay_run}")
            self.loop_run_dir = src
            summary = json.loads((src / "summary.json").read_text(encoding="utf-8"))
            self.loop_status = "SEEDED replay"
            self.requests_s2 = 0
            self.trace("S2", "replay", source_run=self.rel(src), requests=0,
                       note="SEEDED: saved raw files reused, no network")
        else:
            client = self.client or make_client()
            try:
                summary = loop.run_loop(self.config_boards, self.root, client)
            finally:
                if self.client is None:
                    client.close()
            if summary["run_dir"] is None:
                raise RuntimeError(f"loop could not start: {summary['reason']}")
            self.loop_run_dir = Path(summary["run_dir"])
            self.loop_status = summary["status"]
            self.requests_s2 = trace_requests(self.loop_run_dir / "trace.jsonl")
            if summary["status"] == "budget-exhausted":
                self.flag(2, f"S2 budget: {summary['reason']}")
            elif summary["status"] == "error":
                self.flag(3, f"S2 error: {summary['reason']}")
            self.trace("S2", "fetched", loop_run=self.rel(self.loop_run_dir), status=summary["status"],
                       requests_from_trace=self.requests_s2, requests_loop_summary=summary["requests_used"])

        statuses = trace_ok_raw_files(self.loop_run_dir / "trace.jsonl")
        for b in self.config_boards:
            key = b["key"]
            info = summary["boards"].get(key)
            rec = {"system": b["system"]}
            if info is None:
                rec.update(fetch="failed", reason="board not in the S2 run")
            elif info["status"] != "ok":
                rec.update(fetch="failed", reason=info.get("reason"), detail=info.get("detail"))
            elif info.get("source") == "live" and statuses.get(info["raw_file"]) != 200:
                rec.update(fetch="failed", reason="trace has no HTTP 200 for the raw file")
            else:
                rec.update(fetch="ok", raw_file=self.rel(self.loop_run_dir / info["raw_file"]),
                           http_status=statuses.get(info["raw_file"]))
            if rec["fetch"] != "ok":
                self.flag(1, f"{key}: fetch failed ({rec.get('reason')})")
            self.boards[key] = rec
            self.trace("S2", "board", board=key, **{k: v for k, v in rec.items() if k != "system"})

    # ---------- S3 ----------

    def s3_diff(self):
        doc = {"run": self.run_id, "seeded": self.seeded, "label": self.label, "boards": {}}
        for key, rec in self.boards.items():
            if rec["fetch"] != "ok":
                doc["boards"][key] = {"status": "not_observed", "reason": "fetch failed"}
                continue
            postings, today = board_today_ids(rec["system"], self.root / rec["raw_file"])
            rec["postings"] = len(postings)
            rec["today_ids"] = today
            mem = self.mem[key]
            src_label = self.label if self.seeded else None
            try:
                proposed, diff = observe(mem["state"], key, self.run_id, rec["raw_file"], today,
                                         label=src_label)
            except SuspiciousBoard as e:
                rec["memory"] = {"outcome": "refused", "reason": str(e)}
                self.flag(4, f"{key}: memory refused: {e}")
                doc["boards"][key] = {"status": "refused", "reason": str(e), "raw_file": rec["raw_file"]}
                self.trace("S3", "suspicious_board", board=key, reason=str(e))
                continue
            self.proposed[key] = proposed
            self.diff[key] = diff
            doc["boards"][key] = {
                "status": "observed", "raw_file": rec["raw_file"],
                "memory_before": f"{self.rel(self.dir)}/memory_before/{safe_key(key)}.json",
                "new": sorted(diff["new"], key=id_key), "gone": sorted(diff["gone"], key=id_key),
                "still_count": len(diff["still"]),
            }
            self.trace("S3", "diff", board=key, new=len(diff["new"]), gone=len(diff["gone"]),
                       still=len(diff["still"]))
        self.diff_path = self.save_json("diff.json", doc)

    # ---------- S4 ----------

    def s4_watch(self):
        ctx = multiprocessing.get_context("spawn")
        procs = {}
        notes_abs = self.root / NOTES
        before_version, _ = read_notes(notes_abs)
        for w in ("W1", "W2"):
            result_path = self.dir / "watchers" / f"{w}.json"
            make_dir(result_path.parent, self.root)
            p = ctx.Process(target=_watcher_entry,
                            args=(w, self.rel(self.diff_path), str(notes_abs), str(self.root), str(result_path)))
            p.start()
            procs[w] = (p, result_path)
            self.trace("S4", "watcher_started", worker=w, pid=p.pid)
        self.watchers = {}
        for w, (p, result_path) in procs.items():
            p.join(timeout=max(1.0, MAX_SECONDS - self.elapsed()))
            if p.is_alive():
                p.terminate()
                self.flag(2, f"watcher {w} exceeded the time budget")
            res = json.loads(result_path.read_text()) if result_path.exists() else {"ok": False}
            res["exitcode"] = p.exitcode
            self.watchers[w] = res
            if not res.get("ok"):
                self.flag(1, f"watcher {w} failed: {res.get('error')}")
            self.trace("S4", "watcher_done", **{k: v for k, v in res.items() if k != "boards"})
        after_version, entries = read_notes(notes_abs)
        mine = [e for e in entries if e.get("run") == self.run_id]
        self.notes_info = {"file": NOTES, "version_before": before_version, "version_after": after_version,
                           "entries_this_run": sorted(e["worker"] for e in mine)}

    # ---------- S5 ----------

    def s5_filter(self):
        records, per_board, skipped = score_run(self.loop_run_dir, self.root, self.filter_overrides)
        self.decisions = []
        lines = []
        for board, p, r in records:
            if board not in self.boards or self.boards[board]["fetch"] != "ok":
                continue
            pid = str(p.get("id"))
            if board in self.diff:
                cls = "new" if pid in self.diff[board]["new"] else "still"
            else:
                cls = "unclassified (memory refused)"
            d = {"board": board, "id": pid, "title": p.get("title"), "location_raw": p.get("location"),
                 "decision": r["decision"], "score": r["score"], "location_points": r["location_points"],
                 "location_class": r["location_class"], "diff": cls, "reasons": r["reasons"]}
            self.decisions.append((d, p))
            lines.append(json.dumps(d, ensure_ascii=False))
        path = self.dir / "decisions.jsonl"
        write_atomic(path, "".join(l + "\n" for l in lines), self.root)
        counts = Counter(d["decision"] for d, _ in self.decisions)
        self.trace("S5", "filtered", filter=FILTER_LABEL, scored=len(lines),
                   **{k: counts[k] for k in DECISIONS})

    # ---------- S6 ----------

    def s6_checks(self):
        # Diff recomputation (EVIDENCE "New"): plain set arithmetic over the S1 snapshot.
        diff_checks = {}
        for key, diff in self.diff.items():
            before = json.loads((self.dir / "memory_before" / f"{safe_key(key)}.json").read_text())
            prior = {pid for pid, p in before["postings"].items() if p["status"] == "live"}
            rd = recompute_diff(prior, self.boards[key]["today_ids"])
            ok = all(rd[k] == diff[k] for k in ("new", "gone", "still"))
            diff_checks[key] = {"passed": ok, **{k: len(rd[k]) for k in ("new", "gone", "still")}}
            if not ok:
                self.flag(1, f"{key}: diff recomputation mismatch")
        self.checks["recompute_diff"] = diff_checks

        # Re-score determinism (PLAN S5 -> S6). Same code: catches nondeterminism only.
        mism = sum(1 for d, p in self.decisions
                   if score_posting(p, self.filter_overrides)["decision"] != d["decision"])
        self.checks["rescore_same_code"] = {"mismatches": mism, "note": "same code path; determinism only"}

        # Location verbatim for every KEEP (no aliases).
        loc = []
        for d, _ in self.decisions:
            if d["decision"] == "KEEP":
                r = location_verbatim(d["location_raw"], d["location_points"])
                loc.append({"board": d["board"], "id": d["id"], **r})
        self.checks["location_verbatim"] = {
            "checked": len(loc), "supported": sum(1 for r in loc if r["supported"]),
            "unsupported": [r for r in loc if not r["supported"]], "all": loc}

        # Notes: both watcher entries present (S4 -> S6).
        self.checks["notes"] = dict(self.notes_info, passed=self.notes_info["entries_this_run"] == ["W1", "W2"])
        if not self.checks["notes"]["passed"]:
            self.flag(1, "notes: not both watcher entries present")

        self.s6_liveness()
        self.save_json("checks.json", self.checks)
        self.trace("S6", "checks", recompute_diff={k: v["passed"] for k, v in diff_checks.items()},
                   location_checked=len(loc), location_supported=self.checks["location_verbatim"]["supported"],
                   liveness=self.checks["liveness"]["plan"])

    def s6_liveness(self):
        result = {"targets": [], "results": [], "same_source_only": ["ashby:openai"]}
        self.checks["liveness"] = result
        if self.seeded:
            result.update(plan="not_run_seeded", note="SEEDED replay: no liveness requests")
            return
        validated, not_validated = [], []
        for board in LIVENESS_URLS:
            vf = self.root / VALIDATION_FILES[board]
            ok = False
            if vf.exists():
                try:
                    ok = json.loads(check_read(vf, self.root).read_text()).get("usable") is True
                except (ValueError, OSError):
                    ok = False
            (validated if ok else not_validated).append(board)
        result["endpoints_validated"] = validated
        result["endpoints_not_validated"] = not_validated

        gone = [(id_key(pid), b, pid) for b in validated if b in self.diff for pid in self.diff[b]["gone"]]
        keep = [(id_key(d["id"]), d["board"], d["id"]) for d, _ in self.decisions
                if d["decision"] == "KEEP" and d["board"] in validated]
        targets = []
        if gone:
            _, b, pid = min(gone)
            targets.append({"board": b, "id": pid, "claim": "gone"})
        for _, b, pid in sorted(keep)[:2]:
            targets.append({"board": b, "id": pid, "claim": "live (KEEP)"})
        result["targets"] = targets
        if not gone:
            result["gone_target"] = "none available: no gone posting on a validated board"
        remaining = MAX_REQUESTS - self.requests_s2
        plan = liveness_plan(len(targets), remaining)
        if plan == "run" and self.elapsed() + REQUEST_TIMEOUT * len(targets) > MAX_SECONDS:
            plan = "skip_time"
        result.update(plan=plan, remaining_before=remaining)
        if plan == "skip_budget":
            self.flag(1, "liveness not checked due to request budget")
        if plan == "skip_time":
            self.flag(1, "liveness not checked due to time budget")
        if plan != "run":
            for t in targets:
                result["results"].append(dict(t, sent=False, verdict="not checked"))
            return

        client = self.client or make_client()
        make_dir(self.dir / "liveness", self.root)
        try:
            for t in targets:  # no retries (PLAN.md 2)
                url = LIVENESS_URLS[t["board"]].format(id=t["id"])
                self.trace("S6", "liveness_request", board=t["board"], id=t["id"], url=url)
                rec = dict(t, url=url, sent=True)
                try:
                    resp = client.get(url, follow_redirects=True,
                                      timeout=min(REQUEST_TIMEOUT, max(1.0, MAX_SECONDS - self.elapsed())))
                    self.requests_liveness += 1 + len(resp.history)
                    rec["status"] = resp.status_code
                    raw_name = f"liveness/{safe_key(t['board'])}_{t['id']}.json"
                    write_atomic(self.dir / raw_name, resp.text, self.root)
                    rec["raw_file"] = raw_name
                except (httpx.HTTPError, PolicyError) as e:
                    self.requests_liveness += 1
                    rec["status"] = None
                    rec["error"] = f"{type(e).__name__}: {e}"
                st = rec["status"]
                if t["claim"] == "gone":
                    rec["verdict"] = ("supported" if st == 404 else "contradicted" if st == 200 else "inconclusive")
                else:
                    rec["verdict"] = ("supported" if st == 200 else "contradicted" if st == 404 else "inconclusive")
                result["results"].append(rec)
                self.trace("S6", "liveness_result", board=t["board"], id=t["id"], status=st,
                           verdict=rec["verdict"])
        finally:
            if self.client is None:
                client.close()
        write_atomic(self.dir / "liveness" / "results.jsonl",
                     "".join(json.dumps(r) + "\n" for r in result["results"]), self.root)

    # ---------- S7 ----------

    def s7_remember(self):
        contradicted = {r["board"] for r in self.checks["liveness"]["results"] if r.get("verdict") == "contradicted"}
        for key, rec in self.boards.items():
            mem = self.mem[key]
            if rec["fetch"] != "ok":
                rec["memory"] = {"outcome": "skipped", "reason": "fetch failed; memory untouched"}
                continue
            if "memory" in rec:  # refused in S3
                continue
            if not self.checks["recompute_diff"][key]["passed"]:
                rec["memory"] = {"outcome": "refused", "reason": "diff recomputation failed"}
                self.flag(4, f"{key}: memory refused (diff check)")
                continue
            if key in contradicted:
                rec["memory"] = {"outcome": "refused", "reason": "liveness lookup contradicted a claim"}
                self.flag(4, f"{key}: memory refused (liveness contradicted)")
                continue
            if self.elapsed() > MAX_SECONDS:
                rec["memory"] = {"outcome": "skipped", "reason": "time budget exceeded"}
                self.flag(2, "time budget exceeded before memory write")
                continue
            try:
                v = write_state(mem["path"], self.proposed[key], mem["expected"], self.root)
                rec["memory"] = {"outcome": "written", "version_before": mem["expected"], "version_after": v,
                                 "file": self.rel(mem["path"])}
            except StaleWrite as e:
                rec["memory"] = {"outcome": "rejected_stale", "reason": str(e)}
                self.flag(4, f"{key}: stale memory write rejected")
            self.trace("S7", "memory", board=key, **rec["memory"])

    # ---------- S8 ----------

    def counts(self):
        c = {"requests.s2": self.requests_s2, "requests.liveness": self.requests_liveness,
             "requests.total": self.requests_s2 + self.requests_liveness}
        for key, rec in self.boards.items():
            if rec["fetch"] == "ok":
                c[f"postings.{key}"] = rec["postings"]
            if key in self.diff:
                for k in ("new", "gone", "still"):
                    c[f"diff.{key}.{k}"] = len(self.diff[key][k])
        total = Counter()
        for d, _ in self.decisions:
            c.setdefault(f"filter.{d['board']}.{d['decision']}", 0)
            c[f"filter.{d['board']}.{d['decision']}"] += 1
            total[d["decision"]] += 1
        for k in DECISIONS:
            c[f"filter.total.{k}"] = total[k]
        return c

    def exit_code(self):
        codes = {code for code, _ in self.exit_reasons}
        return next(c for c in EXIT_PRIORITY if c in codes or c == 0)

    def s8_report(self):
        boards = {k: {kk: vv for kk, vv in v.items() if kk != "today_ids"} for k, v in self.boards.items()}
        report = {
            "run": self.run_id,
            "seeded": self.seeded,
            "label": self.label,
            "s2_run": self.rel(self.loop_run_dir),
            "s2_status": self.loop_status,
            "filter": FILTER_LABEL,
            "memory_loaded": {k: {"origin": m["origin"], "sha256": m["sha256"],
                                  "state_version": m["state_version"], "expected_disk_version": m["expected"],
                                  "live_before": m["live"]} for k, m in self.mem.items()},
            "boards": boards,
            "counts": self.counts(),
            "watchers": self.watchers,
            "notes": self.notes_info,
            "checks": {"recompute_diff": self.checks["recompute_diff"],
                       "rescore_same_code": self.checks["rescore_same_code"],
                       "location_verbatim": {k: v for k, v in self.checks["location_verbatim"].items() if k != "all"},
                       "liveness": self.checks["liveness"]},
            "exit_code": self.exit_code(),
            "exit_reasons": [{"code": c, "reason": r} for c, r in self.exit_reasons],
            "elapsed_seconds": round(self.elapsed(), 3),
        }
        self.report = report
        self.save_json("report.json", report)
        write_atomic(self.dir / "report.md", render_md(report), self.root)
        self.trace("S8", "report", exit_code=report["exit_code"])

    # ---------- whole run ----------

    def run(self):
        self.make_run_dir()
        try:
            self.trace("run", "start", label=self.label)
            self.s1_load()
            self.s2_fetch()
            self.s3_diff()
            self.s4_watch()
            self.s5_filter()
            self.s6_checks()
            self.s7_remember()
            self.s8_report()
        except Exception as e:
            self.flag(3, f"{type(e).__name__}: {e}")
            self.trace("run", "error", detail=traceback.format_exc())
            write_atomic(self.dir / "error.txt", traceback.format_exc(), self.root)
            print(json.dumps({"run": self.run_id, "exit_code": 3, "error": str(e)}, indent=2))
            return 3
        check = s9_check(self.dir, self.root)
        final = self.report["exit_code"]
        if check["mismatches"]:
            final = next(c for c in EXIT_PRIORITY if c in {final, 1})
        check["final_exit_code"] = final
        self.save_json("report_check.json", check)
        self.trace("S9", "report_check", mismatches=len(check["mismatches"]), final_exit_code=final)
        print(render_md(self.report))
        print(f"S9 report check: {len(check['mismatches'])} mismatch(es) over {check['fields_checked']} fields")
        print(f"final exit code: {final}   outputs: {self.rel(self.dir)}/")
        return final


def _watcher_entry(worker, diff_rel, notes_path, root, result_path):
    from agent.watchers import process_main
    process_main(worker, diff_rel, notes_path, root, result_path)


# ---------- S9: recompute from saved files only ----------

def recompute_counts(run_dir, root=PROJECT_ROOT):
    """Every report count, recomputed from saved files (not from report.json's numbers).

    Sources: the S2 loop trace, the raw responses, the S1 memory snapshot, decisions.jsonl,
    liveness/results.jsonl. report.json is read only for the S2 run folder and seeded flag."""
    root = Path(root)
    run_dir = Path(run_dir)
    report = json.loads(check_read(run_dir / "report.json", root).read_text(encoding="utf-8"))
    diff_doc = json.loads(check_read(run_dir / "diff.json", root).read_text(encoding="utf-8"))
    c = {}
    s2 = 0 if report["seeded"] else trace_requests(check_read(root / report["s2_run"] / "trace.jsonl", root))
    lv_path = run_dir / "liveness" / "results.jsonl"
    lv = 0
    if lv_path.exists():
        for line in lv_path.read_text().splitlines():
            if line.strip() and json.loads(line).get("sent"):
                lv += 1
    c["requests.s2"], c["requests.liveness"], c["requests.total"] = s2, lv, s2 + lv
    for key, info in diff_doc["boards"].items():
        if info["status"] == "not_observed":
            continue
        system = key.split(":", 1)[0]
        postings, today = board_today_ids(system, check_read(root / info["raw_file"], root))
        c[f"postings.{key}"] = len(postings)
        if info["status"] != "observed":
            continue
        before = json.loads(check_read(root / info["memory_before"], root).read_text())
        prior = [pid for pid, p in before["postings"].items() if p["status"] == "live"]
        rd = recompute_diff(prior, today)
        for k in ("new", "gone", "still"):
            c[f"diff.{key}.{k}"] = len(rd[k])
    total = Counter()
    for line in (run_dir / "decisions.jsonl").read_text(encoding="utf-8").splitlines():
        d = json.loads(line)
        c[f"filter.{d['board']}.{d['decision']}"] = c.get(f"filter.{d['board']}.{d['decision']}", 0) + 1
        total[d["decision"]] += 1
    for k in DECISIONS:
        c[f"filter.total.{k}"] = total[k]
    return c


def s9_check(run_dir, root=PROJECT_ROOT, report_name="report.json"):
    root = Path(root)
    report = json.loads(check_read(Path(run_dir) / report_name, root).read_text(encoding="utf-8"))
    recomputed = recompute_counts(run_dir, root)
    mism = check_report(report["counts"], recomputed)
    return {"report": report_name, "seeded": report["seeded"], "fields_checked": len(recomputed),
            "mismatches": [{"field": k, "reported": a, "recomputed": b} for k, a, b in mism],
            "recomputed": recomputed}


def render_md(r):
    banner = "**SEEDED RUN** — " + r["label"] if r["seeded"] else "Live run"
    out = [f"# JS4 run {r['run']}", "", banner, "",
           f"- S2 source: `{r['s2_run']}` ({r['s2_status']})", f"- Filter: {r['filter']}",
           f"- Exit code: **{r['exit_code']}** (priority 3>2>4>1>0)", "", "## Memory loaded (S1)", "",
           "| board | origin | version on disk | live before | sha256 |", "|---|---|---|---|---|"]
    for k, m in r["memory_loaded"].items():
        out.append(f"| {k} | {m['origin']} | {m['expected_disk_version']} | {m['live_before']} | "
                   f"{(m['sha256'] or '-')[:12]} |")
    out += ["", "## Boards", "", "| board | fetch | postings | new | gone | still | memory |",
            "|---|---|---|---|---|---|---|"]
    c = r["counts"]
    for k, b in r["boards"].items():
        mem = b.get("memory", {})
        memtxt = mem.get("outcome", "-") + (f" v{mem['version_after']}" if "version_after" in mem else "") \
            + (f" ({mem['reason']})" if "reason" in mem else "")
        out.append(f"| {k} | {b['fetch']} | {c.get(f'postings.{k}', '-')} | {c.get(f'diff.{k}.new', '-')} | "
                   f"{c.get(f'diff.{k}.gone', '-')} | {c.get(f'diff.{k}.still', '-')} | {memtxt} |")
    out += ["", "## Counts", "", "| field | value |", "|---|---|"]
    out += [f"| {k} | {v} |" for k, v in c.items()]
    lv = r["checks"]["liveness"]
    loc = r["checks"]["location_verbatim"]
    out += ["", "## Checks (S6)", "",
            f"- recompute_diff: " + ", ".join(f"{k} {'pass' if v['passed'] else 'FAIL'}"
                                              for k, v in r["checks"]["recompute_diff"].items()),
            f"- location_verbatim: {loc['supported']}/{loc['checked']} KEEP locations supported verbatim",
            f"- rescore (same code, determinism only): {r['checks']['rescore_same_code']['mismatches']} mismatches",
            f"- liveness: {lv['plan']}" + (f" — {lv.get('note')}" if lv.get("note") else ""),
            f"- Ashby liveness: same-source only (no independent endpoint)"]
    for t in lv.get("results", []):
        out.append(f"  - {t['board']} {t['id']} claim={t['claim']} status={t.get('status')} -> {t['verdict']}")
    n = r["notes"]
    out += ["", "## Watchers (S4)", "",
            f"- notes `{n['file']}` version {n['version_before']} -> {n['version_after']}, "
            f"entries this run: {', '.join(n['entries_this_run'])}",
            "- W1 and W2 run the same code on different boards: not independent opinions."]
    for w, res in r["watchers"].items():
        out.append(f"  - {w}: ok={res.get('ok')} attempts={res.get('attempts')} "
                   f"read v{res.get('read_version')} wrote v{res.get('written_version')}")
    out += ["", "## Exit reasons", ""] + [f"- [{e['code']}] {e['reason']}" for e in r["exit_reasons"]] + [""]
    return "\n".join(out)


def main(argv=None, root=None, client=None):
    ap = argparse.ArgumentParser(prog="python -m agent.run_js4")
    ap.add_argument("--config", required=True)
    ap.add_argument("--replay-run", default=None, help="out/runs/<run>: reuse saved raw files (SEEDED)")
    args = ap.parse_args(argv)
    return Js4Run(root or PROJECT_ROOT, args.config, args.replay_run, client).run()


if __name__ == "__main__":
    sys.exit(main())
